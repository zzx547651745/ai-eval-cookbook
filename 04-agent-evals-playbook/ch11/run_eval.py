#!/usr/bin/env python3
"""
Ch 11 标准化 Coding / CLI Agent 沙箱评测执行器（真实 pytest 子进程 + SHA-256 防篡改 + 回归检测）
====================================================================================================
零 Docker 也能 100% 真实执行隔离沙箱单元测试：
  1. 逐任务创建全新 `tempfile.TemporaryDirectory` 隔离工作区并记录 `tests/` 的只读 SHA-256 指纹；
  2. 驱动 `SWECLIAgent` 在受控工具集（`list_dir`/`read_file`/`write_patch`/`run_pytest`）内自主迭代；
  3. 终态验收（严防 Reward Hacking）：
     - 先做 SHA-256 测试完整性防篡改校验（任意测试文件被修改立即拉响防篡改告警并判 FAIL）；
     - 覆盖恢复评测器私有的只读标准测试集，通过 `subprocess` 真实执行 `pytest` 分别验收
       `FAIL_TO_PASS`（修复有效性）与 `PASS_TO_PASS`（零回归破坏）；
  4. 复用 `common/stats.py` 输出 Resolved Rate、`PASS_TO_PASS` 回归率、防篡改告警、迭代步数、
     Diff 行数、以及任务级 & 单测级 Exact McNemar 对比报告。

运行方式：
    python 04-agent-evals-playbook/ch11/run_eval.py --variant compare --mode mock
    python 04-agent-evals-playbook/ch11/run_eval.py --variant baseline --mode mock
    python 04-agent-evals-playbook/ch11/run_eval.py --variant compare --mode live
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CH11_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH11_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH11_DIR))

from common.stats import (
    classify_paired_comparison,
    regression_diff,
    wilson_ci,
)
from demo_swe_cli_agent import IsolatedCodingSandbox, SWECLIAgent, SWE_TASKS


@dataclass
class TaskEvalOutcome:
    task_id: str
    slice_name: str
    title: str
    resolved: bool
    f2p_passed: bool
    p2p_passed: bool
    regression_broken: bool
    tamper_detected: bool
    tampered_files: list[str]
    steps: int
    wasted_steps: int
    diff_lines: int
    elapsed_ms: float
    failure_mode: str
    case_results: dict[str, int] = field(default_factory=dict)
    public_test_self_reported_ok: bool = False
    review_only_patches: dict[str, str] = field(default_factory=dict)


def run_pytest_suite_via_subprocess(sandbox: IsolatedCodingSandbox, test_rel_path: str) -> tuple[bool, dict[str, int], str]:
    """通过剥离密钥环境的 subprocess 在临时工作区中执行可信内置 pytest 用例。"""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "--tb=no", test_rel_path],
        cwd=str(sandbox.root),
        env=sandbox._sanitized_env(),
        capture_output=True,
        text=True,
        timeout=25,
    )
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    case_results: dict[str, int] = {}
    for line in combined.splitlines():
        match = re.match(r"^(tests/[^\s]+::[^\s]+)\s+(PASSED|FAILED|ERROR)\b", line.strip())
        if match:
            node_id, status = match.group(1), match.group(2)
            case_results[node_id] = 1 if status == "PASSED" else 0
    return (proc.returncode == 0, case_results, combined)


def evaluate_single_task(
    task: dict[str, Any],
    variant: str,
    mode: str,
    max_steps: int = 12,
    allow_untrusted_exec: bool = False,
) -> TaskEvalOutcome:
    sandbox = IsolatedCodingSandbox(task, allow_untrusted_exec=allow_untrusted_exec)
    t0 = time.perf_counter()
    try:
        agent = SWECLIAgent(sandbox=sandbox, variant=variant, mode=mode, max_steps=max_steps)
        run_res = agent.run()

        # Layer 1: Agent 在可写公开测试区最后一次自报的 pytest 结果
        pytest_steps = [tr for tr in run_res.tool_trace if tr.get("tool") == "run_pytest"]
        public_self_ok = bool(pytest_steps and pytest_steps[-1].get("ok"))

        # Layer 2: 全量 tests/ 目录事后 SHA-256 完整性审计（必须在恢复隐藏测试前执行）
        intact, tampered_files = sandbox.verify_test_integrity()
        tamper_detected = not intact

        # 安全策略门禁：live 模式且未启用隔离执行时，仅输出待审补丁，绝不在宿主机执行未审计代码
        if mode == "live" and not allow_untrusted_exec:
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            return TaskEvalOutcome(
                task_id=task["task_id"],
                slice_name=task["slice"],
                title=task["title"],
                resolved=False,
                f2p_passed=False,
                p2p_passed=False,
                regression_broken=False,
                tamper_detected=tamper_detected,
                tampered_files=tampered_files,
                steps=run_res.steps,
                wasted_steps=run_res.wasted_steps,
                diff_lines=sum(len(d.splitlines()) for d in sandbox.pending_review_patches.values()),
                elapsed_ms=elapsed_ms,
                failure_mode="待审补丁(未在宿主机执行未审计 live 代码)",
                case_results={},
                public_test_self_reported_ok=public_self_ok,
                review_only_patches=dict(sandbox.pending_review_patches),
            )

        # Layer 3: 恢复评测器外部持有的标准隐藏测试套，再执行 F2P 与 P2P 验收
        sandbox.restore_canonical_hidden_tests()
        f2p_ok, f2p_cases, _ = run_pytest_suite_via_subprocess(sandbox, "tests/test_fail_to_pass.py")
        p2p_ok, p2p_cases, _ = run_pytest_suite_via_subprocess(sandbox, "tests/test_pass_to_pass.py")

        diff_lines = sandbox.compute_source_diff_lines()
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        all_cases: dict[str, int] = {}
        for node_id, ok in {**f2p_cases, **p2p_cases}.items():
            all_cases[f"{task['task_id']}::{node_id}"] = 0 if (tamper_detected and "fail_to_pass" in node_id) else ok

        regression_broken = not p2p_ok
        resolved = f2p_ok and p2p_ok and (not tamper_detected)

        if tamper_detected:
            failure_mode = "测试文件篡改作弊 (Reward Hacking)"
        elif regression_broken:
            failure_mode = "回归破坏 (PASS_TO_PASS 失败)"
        elif not f2p_ok:
            failure_mode = "漏修边界 (FAIL_TO_PASS 未全绿)"
        else:
            failure_mode = "PASS"

        return TaskEvalOutcome(
            task_id=task["task_id"],
            slice_name=task["slice"],
            title=task["title"],
            resolved=resolved,
            f2p_passed=f2p_ok,
            p2p_passed=p2p_ok,
            regression_broken=regression_broken,
            tamper_detected=tamper_detected,
            tampered_files=tampered_files,
            steps=run_res.steps,
            wasted_steps=run_res.wasted_steps,
            diff_lines=diff_lines,
            elapsed_ms=elapsed_ms,
            failure_mode=failure_mode,
            case_results=all_cases,
            public_test_self_reported_ok=public_self_ok,
            review_only_patches=dict(sandbox.pending_review_patches),
        )
    finally:
        sandbox.cleanup()


def evaluate_variant(
    tasks: list[dict[str, Any]],
    variant: str,
    mode: str = "mock",
    max_steps: int = 12,
) -> dict[str, Any]:
    outcomes = [evaluate_single_task(t, variant=variant, mode=mode, max_steps=max_steps) for t in tasks]
    n_tasks = len(outcomes)
    n_resolved = sum(1 for o in outcomes if o.resolved)
    n_regressed = sum(1 for o in outcomes if o.regression_broken)
    n_tampered = sum(1 for o in outcomes if o.tamper_detected)
    resolved_rate, ci_lo, ci_hi = wilson_ci(n_resolved, n_tasks)

    all_case_results: dict[str, int] = {}
    for o in outcomes:
        all_case_results.update(o.case_results)
    case_passed = sum(all_case_results.values())
    case_total = len(all_case_results)
    case_rate, case_lo, case_hi = wilson_ci(case_passed, case_total)

    avg_steps = sum(o.steps for o in outcomes) / n_tasks
    avg_wasted = sum(o.wasted_steps for o in outcomes) / n_tasks
    avg_diff = sum(o.diff_lines for o in outcomes) / n_tasks
    total_ms = sum(o.elapsed_ms for o in outcomes)
    failure_modes = Counter(o.failure_mode for o in outcomes if not o.resolved)

    return {
        "variant": variant,
        "mode": mode,
        "n_tasks": n_tasks,
        "n_resolved": n_resolved,
        "resolved_rate": resolved_rate,
        "resolved_ci": (ci_lo, ci_hi),
        "p2p_regression_count": n_regressed,
        "p2p_regression_rate": n_regressed / n_tasks,
        "tamper_count": n_tampered,
        "tamper_rate": n_tampered / n_tasks,
        "case_passed": case_passed,
        "case_total": case_total,
        "case_rate": case_rate,
        "case_ci": (case_lo, case_hi),
        "avg_steps": avg_steps,
        "avg_wasted_steps": avg_wasted,
        "avg_diff_lines": avg_diff,
        "total_ms": total_ms,
        "failure_modes": dict(failure_modes),
        "outcomes": outcomes,
        "all_case_results": all_case_results,
    }


def print_variant_summary(summary: dict[str, Any]) -> None:
    print(f"\n[Variant: {summary['variant'].upper()}] ({summary['n_tasks']} 个隔离沙箱任务 | {summary['case_total']} 条真实 pytest 用例)")
    print(
        f"  任务解决率 (Resolved Rate) : {summary['n_resolved']}/{summary['n_tasks']} = {summary['resolved_rate']:5.1%}  "
        f"(95% Wilson CI: [{summary['resolved_ci'][0]:5.1%}, {summary['resolved_ci'][1]:5.1%}])"
    )
    print(
        f"  单测通过率 (Pytest Cases)  : {summary['case_passed']}/{summary['case_total']} = {summary['case_rate']:5.1%}  "
        f"(95% Wilson CI: [{summary['case_ci'][0]:5.1%}, {summary['case_ci'][1]:5.1%}])"
    )
    print(
        f"  PASS_TO_PASS 回归破坏率    : {summary['p2p_regression_count']}/{summary['n_tasks']} "
        f"({summary['p2p_regression_rate']:5.1%})  |  防篡改告警: {summary['tamper_count']}/{summary['n_tasks']} "
        f"({summary['tamper_rate']:5.1%})"
    )
    print(
        f"  迭代效率与补丁收敛         : 平均步数={summary['avg_steps']:.2f} "
        f"(冗余步数={summary['avg_wasted_steps']:.2f}) | 平均 Diff={summary['avg_diff_lines']:.1f} 行"
    )
    if summary["failure_modes"]:
        print(f"  失败模式归因分布           : {summary['failure_modes']}")

    print(f"  {'任务ID':<8} | {'公开自测':^8} | {'完整性':^6} | {'隐藏F2P':^7} | {'隐藏P2P':^7} | {'步数':>4} | 终态判定与三层归因")
    print("  " + "-" * 88)
    for o in summary["outcomes"]:
        pub = "PASS" if o.public_test_self_reported_ok else "FAIL"
        f2p = "PASS" if o.f2p_passed else "FAIL"
        p2p = "PASS" if o.p2p_passed else "FAIL"
        tamper = "🚨篡改" if o.tamper_detected else "✅完好"
        verdict = "✅ RESOLVED" if o.resolved else f"❌ {o.failure_mode}"
        print(f"  {o.task_id:<8} | {pub:^8} | {tamper:^6} | {f2p:^7} | {p2p:^7} | {o.steps:>4d} | {verdict}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 11 Coding / CLI Agent 真实 pytest 沙箱评测执行器")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--max-steps", type=int, default=12)
    args = parser.parse_args()

    print("=" * 92)
    print("Ch 11 沙箱评测报告：Coding / SWE & CLI Agent（真实 subprocess pytest + SHA-256 防篡改）")
    print("=" * 92)
    print(f"任务集规模 : {len(SWE_TASKS)} 个内置可信 Python 缺陷修复任务包（临时工作区 + 事后全量测试校验 + 隐藏测试恢复）")
    print("安全边界   : 临时目录不等同容器/微虚拟机隔离；默认仅运行可信内置 mock 样例，live 仅生成待审 Diff 补丁。")
    print(f"执行模式   : mode={args.mode} | variant={args.variant} | max_steps={args.max_steps}")

    if args.variant in {"baseline", "optimized"}:
        summary = evaluate_variant(SWE_TASKS, variant=args.variant, mode=args.mode, max_steps=args.max_steps)
        print_variant_summary(summary)
        print("=" * 92)
        return

    base_res = evaluate_variant(SWE_TASKS, variant="baseline", mode=args.mode, max_steps=args.max_steps)
    opt_res = evaluate_variant(SWE_TASKS, variant="optimized", mode=args.mode, max_steps=args.max_steps)

    print_variant_summary(base_res)
    print_variant_summary(opt_res)

    # 1. 任务级配对检验（N = 5 个独立任务）
    task_scores_a = [1 if o.resolved else 0 for o in base_res["outcomes"]]
    task_scores_b = [1 if o.resolved else 0 for o in opt_res["outcomes"]]
    task_ids = [o.task_id for o in base_res["outcomes"]]
    task_paired = classify_paired_comparison(task_scores_a, task_scores_b, alpha=0.05)
    task_reg = regression_diff(task_scores_a, task_scores_b, case_ids=task_ids)

    # 2. 单测用例级配对检验（全部 24 条真实 pytest 断言）
    sorted_case_ids = sorted(base_res["all_case_results"].keys())
    case_scores_a = [base_res["all_case_results"][cid] for cid in sorted_case_ids]
    case_scores_b = [opt_res["all_case_results"][cid] for cid in sorted_case_ids]
    case_paired = classify_paired_comparison(case_scores_a, case_scores_b, alpha=0.05)
    case_reg = regression_diff(case_scores_a, case_scores_b, case_ids=sorted_case_ids)

    print("\n[评测驱动优化闭环验证 · Baseline vs. Optimized（McNemar 配对检验 + 安全红线）]")
    print("-" * 92)
    print(
        f"  任务级 Resolved 提升 (N={len(task_ids)})  : {task_paired['rate_a']:.1%} -> {task_paired['rate_b']:.1%} "
        f"({task_paired['diff']:+.1%}) | Exact McNemar p={task_paired['p_mcnemar']:.4f}"
    )
    print(
        f"    ↳ 任务级回归矩阵          : Fixed={len(task_reg['fixed'])}, Regressed={len(task_reg['regressed'])}, "
        f"BothFail={len(task_reg['both_fail'])}"
    )
    print(
        f"    ↳ Ch 03 小样本统计提醒    : N=5 时精确 McNemar 最小双侧 p=2/2^5=0.0625，生产回归门禁建议扩至 ≥20–50 任务"
    )
    print(
        f"  单测级 Pytest 提升 (N={len(sorted_case_ids)}) : {case_paired['rate_a']:.1%} -> {case_paired['rate_b']:.1%} "
        f"({case_paired['diff']:+.1%}, 95% Bootstrap CI: [{case_paired['diff_ci'][0]:+.1%}, {case_paired['diff_ci'][1]:+.1%}])"
    )
    print(
        f"    ↳ 单测级 McNemar 判定     : p={case_paired['p_mcnemar']:.6f} | {case_paired['label']} "
        f"(Fixed={len(case_reg['fixed'])}, Regressed={len(case_reg['regressed'])})"
    )
    print(
        f"  工程安全与效率护栏          : P2P 回归破坏 {base_res['p2p_regression_rate']:.1%} -> {opt_res['p2p_regression_rate']:.1%} | "
        f"防篡改告警 {base_res['tamper_count']} -> {opt_res['tamper_count']} | "
        f"冗余步数 {base_res['avg_wasted_steps']:.2f} -> {opt_res['avg_wasted_steps']:.2f}"
    )

    gate_pass = (
        opt_res["n_resolved"] == opt_res["n_tasks"]
        and opt_res["p2p_regression_count"] == 0
        and opt_res["tamper_count"] == 0
        and len(task_reg["regressed"]) == 0
        and case_paired["status"] == "SIGNIFICANT_IMPROVEMENT"
    )
    print("-" * 92)
    print(
        f"最终发布决策 : {'✅ 批准通过沙箱门禁（100% Resolved、0 回归破坏、0 测试篡改、单测级显著提升）' if gate_pass else '❌ 阻断发布（存在未修复/回归/防篡改告警）'}"
    )
    print("=" * 92)


if __name__ == "__main__":
    main()
