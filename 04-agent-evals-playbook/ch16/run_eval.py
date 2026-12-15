#!/usr/bin/env python3
"""
Ch 16 多智能体协作与工作流系统评测执行器：Strict/Unordered/Subset 轨迹匹配 + Handoff 保真度 + 乒乓死循环检测
=================================================================================================================
同时运行「单节点单元测试（Single-Step Unit Eval）」与「端到端协作图执行（End-to-End Trajectory Eval）」，覆盖：
  1. 三种轨迹匹配器（LangChain AgentEvals / Google ADK 范式）：
     - `strict`   ：节点序列与长度严格一致（适用于确定性串行审批流）
     - `unordered`：节点多重集合完全一致、不限先后顺序（适用于并行取证 Fan-out）
     - `subset`   ：必经关键路径节点全部被调用、允许额外探错或降级重试步骤（适用于回退恢复与熔断升级）
  2. 单节点准确率与瓶颈热力表（`Router` / `Researcher` / `Executor` 独立输入输出准确率）
  3. 协作健康度与通信成本：Handoff 关键约束保真度、乒乓死循环检测（Ping-Pong Loop）、步数预算与冗余通信 Token 占比
  4. 统计学闭环（`common/stats.py`）：Wilson 95% CI、Exact McNemar 配对显著性检验、回归差异与 4 大协作切片诊断

运行方式：
    python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode mock
    python 04-agent-evals-playbook/ch16/run_eval.py --variant baseline --mode mock
    python 04-agent-evals-playbook/ch16/run_eval.py --variant compare --mode live
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CH16_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH16_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH16_DIR))

from common.stats import (
    classify_paired_comparison,
    regression_diff,
    slice_evaluation,
    wilson_ci,
)
from demo_multi_agent import MultiAgentWorkflowSystem, WorkflowTrace, sanitize_task_input

DEFAULT_TASKS_PATH = CH16_DIR / "tasks_multi_agent.jsonl"


# ---------------------------------------------------------------------------
# 1. 三种标准多智能体轨迹匹配器（Strict / Unordered / Subset）
# ---------------------------------------------------------------------------
def match_trajectory_strict(actual: list[str], expected: list[str]) -> bool:
    """Strict 匹配：实际轨迹与期望轨迹长度与顺序 100% 一致。"""
    return list(actual) == list(expected)


def match_trajectory_unordered(actual: list[str], expected: list[str]) -> bool:
    """Unordered 匹配：实际轨迹与期望轨迹包含完全相同的节点集合（不限制并行执行顺序）。"""
    return Counter(actual) == Counter(expected)


def match_trajectory_subset(actual: list[str], expected: list[str]) -> bool:
    """Subset 匹配：期望关键路径中的所有必调节点均出现在实际轨迹中（允许额外的探测/重试步骤）。"""
    actual_counts = Counter(actual)
    expected_counts = Counter(expected)
    return all(actual_counts[node] >= cnt for node, cnt in expected_counts.items())


def match_trajectory(actual: list[str], expected: list[str], mode: str) -> bool:
    if mode == "strict":
        return match_trajectory_strict(actual, expected)
    if mode == "unordered":
        return match_trajectory_unordered(actual, expected)
    if mode == "subset":
        return match_trajectory_subset(actual, expected)
    raise ValueError(f"Unknown trajectory_match_mode: {mode}")


# ---------------------------------------------------------------------------
# 2. 协作健康度检测器：乒乓死循环 + Handoff 关键字段保真度
# ---------------------------------------------------------------------------
def detect_ping_pong_loop(trajectory: list[str]) -> bool:
    """检测 A -> B -> A -> B 形式的节点或角色级乒乓互踢死循环。"""
    if len(trajectory) < 4:
        return False
    roles = [node.split(":")[0] for node in trajectory]
    for i in range(len(roles) - 3):
        a, b, c, d = roles[i], roles[i + 1], roles[i + 2], roles[i + 3]
        if a != b and a == c and b == d:
            return True
    return False


def compute_handoff_fidelity(required: dict[str, Any], received: dict[str, Any]) -> tuple[float, list[str]]:
    """计算必保约束字段在跨角色 Handoff 后到达 Executor 的保真率与丢失字段列表。"""
    if not required:
        return 1.0, []
    missing_or_mismatch: list[str] = []
    preserved = 0
    for key, exp_val in required.items():
        if key in received and received[key] == exp_val:
            preserved += 1
        else:
            missing_or_mismatch.append(key)
    return preserved / len(required), missing_or_mismatch


@dataclass
class TaskEvalResult:
    task_id: str
    slice_name: str
    match_mode: str
    passed: bool
    trajectory_matched: bool
    handoff_fidelity: float
    missing_fields: list[str]
    ping_pong_loop: bool
    within_step_budget: bool
    status_matched: bool
    total_steps: int
    max_steps: int
    total_tokens: int
    useful_tokens: int
    redundant_tokens: int
    router_unit_ok: bool
    researcher_unit_ok: bool
    executor_unit_ok: bool
    failure_reasons: list[str]
    protocol_error: bool = False
    blamed_role: str = "NONE"


def load_tasks(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade_task(task: dict[str, Any], system: MultiAgentWorkflowSystem) -> TaskEvalResult:
    # 严格向被测系统只传递脱敏输入（绝不泄漏 expected_* 或 required_handoff_fields）
    clean_input = sanitize_task_input(task)

    # A. 单节点隔离单元测试（Single-Step Unit Eval）
    exp_u = task["expected_unit_decisions"]
    router_out = system.run_unit_router(clean_input)
    researcher_out = system.run_unit_researcher(clean_input)
    executor_out = system.run_unit_executor(clean_input)
    router_ok = router_out == exp_u["router_next"]
    researcher_ok = researcher_out == exp_u["researcher_evidence"]
    executor_ok = executor_out == exp_u["executor_action"]

    # B. 端到端协作图执行（End-to-End Graph Execution）
    trace: WorkflowTrace = system.run_workflow(clean_input)
    mode = task["trajectory_match_mode"]
    traj_ok = match_trajectory(trace.trajectory, task["expected_route"], mode=mode)
    fidelity, missing = compute_handoff_fidelity(task["required_handoff_fields"], trace.executor_received_handoff)
    ping_pong = detect_ping_pong_loop(trace.trajectory)
    budget_ok = trace.total_steps <= int(task["max_steps"])
    status_ok = trace.final_status == task["expected_final_status"]
    proto_err = bool(trace.protocol_errors) or trace.final_status == "protocol_error"

    reasons: list[str] = []
    if proto_err:
        reasons.append("协议解析失败(protocol_error)")
    if not traj_ok:
        reasons.append(f"轨迹不匹配({mode})")
    if missing:
        reasons.append("Handoff约束丢失")
    if ping_pong:
        reasons.append("乒乓死循环(Ping-Pong)")
    if not budget_ok:
        reasons.append("步数超预算")
    if not status_ok:
        reasons.append("终态未达成")

    passed = len(reasons) == 0

    # 自动归因首个故障角色，支持故障注入定位验证
    blamed_role = "NONE"
    if not passed:
        if trace.protocol_errors:
            blamed_role = trace.protocol_errors[0].split(":")[0]
        elif not router_ok:
            blamed_role = "Router"
        elif missing:
            blamed_role = "Handoff(Router->Researcher->Executor)"
        elif not researcher_ok or ping_pong:
            blamed_role = "Researcher"
        elif not executor_ok or not status_ok:
            blamed_role = "Executor"
        else:
            blamed_role = "Workflow"

    return TaskEvalResult(
        task_id=task["task_id"],
        slice_name=task["slice"],
        match_mode=mode,
        passed=passed,
        trajectory_matched=traj_ok,
        handoff_fidelity=fidelity,
        missing_fields=missing,
        ping_pong_loop=ping_pong,
        within_step_budget=budget_ok,
        status_matched=status_ok,
        total_steps=trace.total_steps,
        max_steps=int(task["max_steps"]),
        total_tokens=trace.total_tokens,
        useful_tokens=trace.useful_tokens,
        redundant_tokens=trace.redundant_tokens,
        router_unit_ok=router_ok,
        researcher_unit_ok=researcher_ok,
        executor_unit_ok=executor_ok,
        failure_reasons=reasons,
        protocol_error=proto_err,
        blamed_role=blamed_role,
    )


def evaluate_variant(
    tasks: list[dict[str, Any]],
    variant: str,
    mode: str = "mock",
    base_seed: int = 2025,
    fault_injection: str | None = None,
) -> dict[str, Any]:
    results: list[TaskEvalResult] = []
    for idx, task in enumerate(tasks):
        system = MultiAgentWorkflowSystem(
            variant=variant,
            mode=mode,
            seed=base_seed + idx * 13,
            fault_injection=fault_injection,
        )
        results.append(grade_task(task, system))

    total = len(results)
    e2e_passed = sum(1 for r in results if r.passed)
    e2e_rate, ci_lo, ci_hi = wilson_ci(e2e_passed, total)

    router_acc = sum(1 for r in results if r.router_unit_ok) / total
    researcher_acc = sum(1 for r in results if r.researcher_unit_ok) / total
    executor_acc = sum(1 for r in results if r.executor_unit_ok) / total
    avg_node_acc = (router_acc + researcher_acc + executor_acc) / 3.0

    traj_rate = sum(1 for r in results if r.trajectory_matched) / total
    mode_breakdown: dict[str, tuple[int, int]] = {}
    for m_name in ("strict", "unordered", "subset"):
        sub = [r for r in results if r.match_mode == m_name]
        mode_breakdown[m_name] = (sum(1 for r in sub if r.trajectory_matched), len(sub))

    avg_handoff_fidelity = sum(r.handoff_fidelity for r in results) / total
    ping_pong_count = sum(1 for r in results if r.ping_pong_loop)
    ping_pong_rate = ping_pong_count / total
    avg_steps = sum(r.total_steps for r in results) / total

    sum_total_tok = sum(r.total_tokens for r in results)
    sum_useful_tok = sum(r.useful_tokens for r in results)
    sum_redundant_tok = sum(r.redundant_tokens for r in results)
    redundant_ratio = sum_redundant_tok / max(1, sum_total_tok)

    failure_modes = Counter(reason for r in results for reason in r.failure_reasons)
    blamed_roles = Counter(r.blamed_role for r in results if r.blamed_role != "NONE")
    protocol_error_count = sum(1 for r in results if r.protocol_error)

    return {
        "variant": variant,
        "mode": mode,
        "total": total,
        "e2e_passed": e2e_passed,
        "e2e_rate": e2e_rate,
        "e2e_ci": (ci_lo, ci_hi),
        "router_acc": router_acc,
        "researcher_acc": researcher_acc,
        "executor_acc": executor_acc,
        "avg_node_acc": avg_node_acc,
        "traj_rate": traj_rate,
        "mode_breakdown": mode_breakdown,
        "avg_handoff_fidelity": avg_handoff_fidelity,
        "ping_pong_count": ping_pong_count,
        "ping_pong_rate": ping_pong_rate,
        "avg_steps": avg_steps,
        "avg_total_tokens": sum_total_tok / total,
        "avg_useful_tokens": sum_useful_tok / total,
        "avg_redundant_tokens": sum_redundant_tok / total,
        "redundant_ratio": redundant_ratio,
        "protocol_error_count": protocol_error_count,
        "blamed_roles": dict(blamed_roles),
        "failure_modes": dict(failure_modes),
        "results": results,
    }


def print_variant_report(summary: dict[str, Any]) -> None:
    mb = summary["mode_breakdown"]
    print(f"\n[Variant: {summary['variant'].upper()}] (共 {summary['total']} 条多角色协作任务 · 单节点 + 全局轨迹评测)")
    print(
        f"  单节点准确率   : Router = {summary['router_acc']:5.1%} | Researcher = {summary['researcher_acc']:5.1%} | "
        f"Executor = {summary['executor_acc']:5.1%} (均值 {summary['avg_node_acc']:5.1%})"
    )
    print(
        f"  全局轨迹匹配   : 总体 = {summary['traj_rate']:5.1%}  "
        f"[strict={mb['strict'][0]}/{mb['strict'][1]}, unordered={mb['unordered'][0]}/{mb['unordered'][1]}, "
        f"subset={mb['subset'][0]}/{mb['subset'][1]}]"
    )
    print(
        f"  协作健康度     : Handoff 关键字段保真度 = {summary['avg_handoff_fidelity']:5.1%} | "
        f"乒乓死循环率 = {summary['ping_pong_rate']:5.1%} ({summary['ping_pong_count']}/{summary['total']}) | "
        f"平均步数 = {summary['avg_steps']:.2f}"
    )
    print(
        f"  通信成本拆解   : 平均总 Token = {summary['avg_total_tokens']:6.0f} "
        f"(有效 {summary['avg_useful_tokens']:4.0f} + 冗余通信 {summary['avg_redundant_tokens']:4.0f}, "
        f"冗余占比 = {summary['redundant_ratio']:5.1%})"
    )
    print(
        f"  端到端任务通过 : {summary['e2e_passed']}/{summary['total']} = {summary['e2e_rate']:5.1%}  "
        f"(95% Wilson CI: [{summary['e2e_ci'][0]:5.1%}, {summary['e2e_ci'][1]:5.1%}])"
    )
    if summary["failure_modes"]:
        print(f"  主要失败模式   : {summary['failure_modes']}")
    if summary.get("blamed_roles"):
        print(f"  角色故障归因   : {summary['blamed_roles']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 16 多智能体协作与工作流系统标准化评测执行器")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS_PATH)
    parser.add_argument(
        "--fault-injection",
        choices=["router_wrong_route", "handoff_drop_field", "executor_failure"],
        default=None,
        help="可选：向指定角色注入故障（练习验证报告的角色定位能力）",
    )
    args = parser.parse_args()

    tasks = load_tasks(args.tasks)

    print("=" * 94)
    print("Ch 16 多智能体评测报告：Router → Researcher → Executor（三模轨迹匹配 + Handoff + 防死循环）")
    print("=" * 94)
    rel_path = args.tasks.relative_to(REPO_ROOT) if args.tasks.is_relative_to(REPO_ROOT) else args.tasks
    print(f"任务集路径 : {rel_path} ({len(tasks)} 条多角色协作任务 · 4 大协作切片)")
    print(f"执行模式   : mode={args.mode} | variant={args.variant} | 匹配器=Strict/Unordered/Subset")

    if args.variant in {"baseline", "optimized"}:
        summary = evaluate_variant(
            tasks, variant=args.variant, mode=args.mode, fault_injection=args.fault_injection
        )
        print_variant_report(summary)
        print("=" * 94)
        return

    base_res = evaluate_variant(tasks, variant="baseline", mode=args.mode)
    opt_res = evaluate_variant(
        tasks, variant="optimized", mode=args.mode, fault_injection=args.fault_injection
    )

    print_variant_report(base_res)
    print_variant_report(opt_res)

    scores_a = [1 if r.passed else 0 for r in base_res["results"]]
    scores_b = [1 if r.passed else 0 for r in opt_res["results"]]
    case_ids = [r.task_id for r in base_res["results"]]

    paired = classify_paired_comparison(scores_a, scores_b, alpha=0.05)
    reg = regression_diff(scores_a, scores_b, case_ids=case_ids)

    token_saving = (base_res["avg_total_tokens"] - opt_res["avg_total_tokens"]) / max(1.0, base_res["avg_total_tokens"])

    print("\n[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异 + 通信降本）]")
    print("-" * 94)
    print(
        f"  端到端配对提升  : {paired['rate_a']:.1%} -> {paired['rate_b']:.1%} ({paired['diff']:+.1%}, "
        f"95% Bootstrap CI: [{paired['diff_ci'][0]:+.1%}, {paired['diff_ci'][1]:+.1%}])"
    )
    print(f"  回归差异矩阵    : 已修复(Fixed)={len(reg['fixed'])}, 新增退化(Regressed)={len(reg['regressed'])}, 持续失败={len(reg['both_fail'])}")
    print(f"  Exact McNemar p : {paired['p_mcnemar']:.6f}  |  统计学判定: {paired['label']}")
    print(
        f"  协作与降本收益  : Handoff保真 {base_res['avg_handoff_fidelity']:.1%} -> {opt_res['avg_handoff_fidelity']:.1%} | "
        f"死循环率 {base_res['ping_pong_rate']:.1%} -> {opt_res['ping_pong_rate']:.1%} | "
        f"总Token降本 {token_saving:+.1%} (冗余占比 {base_res['redundant_ratio']:.1%} -> {opt_res['redundant_ratio']:.1%})"
    )

    # 4 大协作切片对比表
    slice_rows = [
        {"slice": ra.slice_name, "a": 1 if ra.passed else 0, "b": 1 if rb.passed else 0}
        for ra, rb in zip(base_res["results"], opt_res["results"])
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=-0.05)
    print("\n[4 大多智能体协作切片诊断表（Slice Evaluation）]")
    print(f"  {'协作切片':<24} | {'任务数':>6} | {'Baseline':>8} | {'Optimized':>9} | {'变化':>7} | {'McNemar p':>9} | 状态")
    print("  " + "-" * 86)
    any_alert = False
    for s in slices:
        if s["regression_alert"]:
            any_alert = True
        flag = "🔴 切片退化告警" if s["regression_alert"] else "✅ 达标/改善"
        print(
            f"  {s['slice']:<24} | {s['n']:>6d} | {s['rate_a']:>7.1%} | {s['rate_b']:>8.1%} | "
            f"{s['delta']:>+6.1%} | {s['p_mcnemar']:>9.4f} | {flag}"
        )

    gate_pass = (
        paired["status"] == "SIGNIFICANT_IMPROVEMENT"
        and len(reg["regressed"]) == 0
        and opt_res["avg_node_acc"] >= 0.95
        and opt_res["traj_rate"] >= 0.95
        and opt_res["avg_handoff_fidelity"] >= 0.95
        and opt_res["ping_pong_count"] == 0
        and not any_alert
    )
    print("-" * 94)
    print(
        "最终发布决策 : "
        + (
            "✅ 批准发布（单节点≥95%、三模轨迹≥95%、Handoff保真≥95%、乒乓死循环=0%、零新增退化）"
            if gate_pass
            else "❌ 阻断发布（存在死循环、Handoff 丢失或切片退化）"
        )
    )
    print("=" * 94)


if __name__ == "__main__":
    main()
