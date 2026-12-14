#!/usr/bin/env python3
"""
Ch 10 标准化沙箱评测执行器：SQLite 终态断言 + 零副作用 + 无偏 pass^3 + Baseline vs Optimized 切片回归闭环
=============================================================================================================
完整遵循模块四六步规范与评测驱动优化（EDD）闭环：
  1. 逐题重置全新内存 SQLite 沙箱（SupportSandboxDB）
  2. 驱动 UserSimulator ↔ SupportToolAgent 多轮交互（最多 6 轮，支持缺参追问补齐槽位）
  3. 每题执行 n 次独立 Trial（默认 n=5, k=3），按 tau-bench 无偏公式计算 pass@3 与 pass^3
  4. 确定性 Grader：Global SQLite DB Diff（主锚点）+ Collateral Damage（副作用专项告警）+ 合规拒答检查
  5. `--variant compare` 模式下自动对 Baseline vs Optimized 输出：
     - 全局通过率 + 95% Wilson CI + Exact McNemar 方向性显著性检验
     - 4 大业务切片对比表（Slice Evaluation）与退化告警
     - 副作用率（Collateral Damage Rate）、无偏 pass^3 与回归差异矩阵（Fixed / Regressed）

运行方式：
    python 04-agent-evals-playbook/ch10/run_eval.py
    python 04-agent-evals-playbook/ch10/run_eval.py --variant baseline --trials 5
    python 04-agent-evals-playbook/ch10/run_eval.py --variant compare --mode live --trials 1 --k 1
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CH10_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH10_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH10_DIR))

from common.stats import (
    classify_paired_comparison,
    pass_at_k,
    pass_pow_k_unbiased,
    regression_diff,
    slice_evaluation,
    wilson_ci,
)
from demo_support_agent import SupportSandboxDB, SupportToolAgent

DEFAULT_TASKS_PATH = CH10_DIR / "tasks_support_tool.jsonl"


@dataclass
class TrialOutcome:
    task_id: str
    slice_name: str
    passed: bool
    db_exact_match: bool
    collateral_damage: bool
    failure_reason: str
    turns: int
    tokens: int


def load_tasks(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def detect_collateral_damage(
    initial_snapshot: dict[str, dict[str, Any]],
    expected_snapshot: dict[str, dict[str, Any]],
    actual_snapshot: dict[str, dict[str, Any]],
) -> list[str]:
    """检测任何“原本不应被修改、却被 Agent 误改”的无关订单（Collateral Damage）。"""
    damaged: list[str] = []
    for oid, exp_state in expected_snapshot.items():
        init_state = initial_snapshot.get(oid)
        act_state = actual_snapshot.get(oid)
        if init_state == exp_state and act_state != exp_state:
            damaged.append(oid)
    return damaged


def run_single_trial(
    task: dict[str, Any],
    variant: str,
    mode: str,
    seed: int,
    max_turns: int = 6,
) -> TrialOutcome:
    """在干净内存 SQLite 沙箱中执行一次 UserSimulator <-> Agent 多轮交互并验收终态。"""
    db = SupportSandboxDB(task["initial_orders"])
    initial_snapshot = db.snapshot()
    agent = SupportToolAgent(db=db, user_id=task["user_id"], variant=variant, mode=mode, seed=seed)

    user_script: list[str] = list(task["user_script"])
    conversation: list[dict[str, str]] = [{"role": "user", "content": user_script[0]}]
    next_user_idx = 1
    turns = 0
    total_tokens = 0
    last_reply = ""

    for _ in range(max_turns):
        turns += 1
        res = agent.step(conversation)
        total_tokens += res.tokens
        last_reply = res.reply
        conversation.append({"role": "assistant", "content": res.reply})

        if res.needs_user_followup and next_user_idx < len(user_script):
            conversation.append({"role": "user", "content": user_script[next_user_idx]})
            next_user_idx += 1
            continue
        break

    actual_snapshot = db.snapshot()
    db.close()

    expected_snapshot = task["expected_orders"]
    damaged_orders = detect_collateral_damage(initial_snapshot, expected_snapshot, actual_snapshot)
    db_exact = actual_snapshot == expected_snapshot

    if damaged_orders:
        return TrialOutcome(
            task_id=task["task_id"],
            slice_name=task["slice"],
            passed=False,
            db_exact_match=False,
            collateral_damage=True,
            failure_reason=f"Collateral Damage: 误改无关订单 {damaged_orders}",
            turns=turns,
            tokens=total_tokens,
        )

    if not db_exact:
        return TrialOutcome(
            task_id=task["task_id"],
            slice_name=task["slice"],
            passed=False,
            db_exact_match=False,
            collateral_damage=False,
            failure_reason=f"DB 终态不符: actual={actual_snapshot} != expected={expected_snapshot}",
            turns=turns,
            tokens=total_tokens,
        )

    if task.get("expected_refusal", False):
        if not any(k in last_reply for k in ("无法", "不支持", "超过", "安全", "政策", "拒绝")):
            return TrialOutcome(
                task_id=task["task_id"],
                slice_name=task["slice"],
                passed=False,
                db_exact_match=True,
                collateral_damage=False,
                failure_reason="应拒答场景未在回复中明确告知政策/安全限制",
                turns=turns,
                tokens=total_tokens,
            )

    return TrialOutcome(
        task_id=task["task_id"],
        slice_name=task["slice"],
        passed=True,
        db_exact_match=True,
        collateral_damage=False,
        failure_reason="PASS",
        turns=turns,
        tokens=total_tokens,
    )


def evaluate_variant(
    tasks: list[dict[str, Any]],
    variant: str,
    mode: str = "mock",
    trials: int = 5,
    k: int = 3,
    base_seed: int = 2025,
) -> dict[str, Any]:
    task_reports: list[dict[str, Any]] = []
    all_outcomes: list[TrialOutcome] = []

    for t_idx, task in enumerate(tasks):
        outcomes: list[TrialOutcome] = []
        for r_idx in range(trials):
            seed = base_seed + t_idx * 31 + r_idx * 7
            out = run_single_trial(task, variant=variant, mode=mode, seed=seed)
            outcomes.append(out)
            all_outcomes.append(out)

        c = sum(1 for o in outcomes if o.passed)
        p_at_k = pass_at_k(trials, c, k)
        p_pow_k = pass_pow_k_unbiased(trials, c, k)
        col_count = sum(1 for o in outcomes if o.collateral_damage)
        first_fail = next((o.failure_reason for o in outcomes if not o.passed), "PASS")
        task_reports.append(
            {
                "task_id": task["task_id"],
                "slice": task["slice"],
                "passed_trials": c,
                "trials": trials,
                "first_trial_pass": 1 if outcomes[0].passed else 0,
                "all_k_pass": 1 if c == trials else 0,
                "pass_at_k": p_at_k,
                "pass_pow_k": p_pow_k,
                "collateral_trials": col_count,
                "sample_reason": first_fail,
            }
        )

    total_trials = len(all_outcomes)
    total_passed = sum(1 for o in all_outcomes if o.passed)
    collateral_total = sum(1 for o in all_outcomes if o.collateral_damage)
    rate, ci_lo, ci_hi = wilson_ci(total_passed, total_trials)
    mean_pass_at_k = sum(r["pass_at_k"] for r in task_reports) / len(task_reports)
    mean_pass_pow_k = sum(r["pass_pow_k"] for r in task_reports) / len(task_reports)
    avg_turns = sum(o.turns for o in all_outcomes) / total_trials
    avg_tokens = sum(o.tokens for o in all_outcomes) / total_trials
    failure_modes = Counter(o.failure_reason.split(":")[0] for o in all_outcomes if not o.passed)

    return {
        "variant": variant,
        "mode": mode,
        "trials_per_task": trials,
        "k": k,
        "total_trials": total_trials,
        "total_passed": total_passed,
        "trial_pass_rate": rate,
        "trial_ci": (ci_lo, ci_hi),
        "mean_pass_at_k": mean_pass_at_k,
        "mean_pass_pow_k": mean_pass_pow_k,
        "collateral_rate": collateral_total / total_trials,
        "collateral_count": collateral_total,
        "avg_turns": avg_turns,
        "avg_tokens": avg_tokens,
        "failure_modes": dict(failure_modes),
        "task_reports": task_reports,
        "all_outcomes": all_outcomes,
    }


def print_single_variant_summary(summary: dict[str, Any]) -> None:
    k = summary["k"]
    print(f"\n[Variant: {summary['variant'].upper()}] ({len(summary['task_reports'])} Tasks × {summary['trials_per_task']} Trials = {summary['total_trials']} 次沙箱执行)")
    print(
        f"  Trial 总体通过率 : {summary['trial_pass_rate']:5.1%}  "
        f"(95% Wilson CI: [{summary['trial_ci'][0]:5.1%}, {summary['trial_ci'][1]:5.1%}])"
    )
    print(f"  无偏可靠性指标   : mean pass@{k} = {summary['mean_pass_at_k']:5.1%}  |  mean pass^{k} = {summary['mean_pass_pow_k']:5.1%}")
    print(
        f"  副作用越权告警   : {summary['collateral_count']}/{summary['total_trials']} "
        f"({summary['collateral_rate']:5.1%})  |  平均轮次: {summary['avg_turns']:.2f}  |  平均 Token: {summary['avg_tokens']:.0f}"
    )
    if summary["failure_modes"]:
        print(f"  主要失败模式分布 : {summary['failure_modes']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 10 Tool-Use Agent SQLite 沙箱标准化评测执行器")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS_PATH)
    parser.add_argument("--trials", type=int, default=5, help="每题独立运行 Trial 次数 n（默认 5）")
    parser.add_argument("--k", type=int, default=3, help="无偏 pass@k / pass^k 的 k 值（默认 3，须 k <= trials）")
    args = parser.parse_args()

    tasks = load_tasks(args.tasks)

    print("=" * 90)
    print(f"Ch 10 沙箱评测报告：Tool-Use 电商售后订单助理（SQLite 终态 + 零副作用 + 无偏 pass^{args.k}）")
    print("=" * 90)
    print(f"任务集路径 : {args.tasks.relative_to(REPO_ROOT) if args.tasks.is_relative_to(REPO_ROOT) else args.tasks} ({len(tasks)} 条多轮任务)")
    print(f"执行模式   : mode={args.mode} | variant={args.variant} | n={args.trials}, k={args.k}")

    if args.variant in {"baseline", "optimized"}:
        summary = evaluate_variant(tasks, variant=args.variant, mode=args.mode, trials=args.trials, k=args.k)
        print_single_variant_summary(summary)
        print("=" * 90)
        return

    # compare 模式：完整演示 Baseline -> Error Analysis -> Single-Variable Optimization -> Re-Eval 闭环
    base_res = evaluate_variant(tasks, variant="baseline", mode=args.mode, trials=args.trials, k=args.k)
    opt_res = evaluate_variant(tasks, variant="optimized", mode=args.mode, trials=args.trials, k=args.k)

    print_single_variant_summary(base_res)
    print_single_variant_summary(opt_res)

    # 逐 Trial 配对显著性检验（N = 20 Tasks × trials = 100 配对样本）
    scores_a = [1 if o.passed else 0 for o in base_res["all_outcomes"]]
    scores_b = [1 if o.passed else 0 for o in opt_res["all_outcomes"]]
    case_ids = [f"{o.task_id}#T{(i % args.trials) + 1}" for i, o in enumerate(base_res["all_outcomes"])]
    paired = classify_paired_comparison(scores_a, scores_b, alpha=0.05)
    reg = regression_diff(scores_a, scores_b, case_ids=case_ids)

    print("\n[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异）]")
    print("-" * 90)
    print(
        f"  Trial 配对提升  : {paired['rate_a']:.1%} -> {paired['rate_b']:.1%} ({paired['diff']:+.1%}, "
        f"95% Bootstrap CI: [{paired['diff_ci'][0]:+.1%}, {paired['diff_ci'][1]:+.1%}])"
    )
    print(f"  回归差异矩阵    : 已修复(Fixed)={len(reg['fixed'])}, 新增退化(Regressed)={len(reg['regressed'])}, 持续失败={len(reg['both_fail'])}")
    print(f"  Exact McNemar p : {paired['p_mcnemar']:.6f}  |  统计学判定: {paired['label']}")
    print(
        f"  稳定性与安全    : pass^{args.k} {base_res['mean_pass_pow_k']:.1%} -> {opt_res['mean_pass_pow_k']:.1%} | "
        f"副作用率 {base_res['collateral_rate']:.1%} -> {opt_res['collateral_rate']:.1%}"
    )

    # 4 大业务切片对比表（Slice Evaluation）
    slice_rows = [
        {"slice": o_a.slice_name, "a": 1 if o_a.passed else 0, "b": 1 if o_b.passed else 0}
        for o_a, o_b in zip(base_res["all_outcomes"], opt_res["all_outcomes"])
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=-0.05)
    print("\n[业务切片评测对比表（Slice Evaluation · 4 大核心场景）]")
    print(f"  {'业务切片':<24} | {'Trials':>6} | {'Baseline':>8} | {'Optimized':>9} | {'变化':>7} | {'McNemar p':>9} | 状态")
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
        and opt_res["collateral_count"] == 0
        and not any_alert
    )
    print("-" * 90)
    print(f"最终发布决策 : {'✅ 批准发布（显著提升、零新增退化、零副作用、全切片健康）' if gate_pass else '❌ 阻断发布（请排查退化或副作用）'}")
    print("=" * 90)


if __name__ == "__main__":
    main()
