#!/usr/bin/env python3
"""
Ch 19 Cookbook 实验：Artifact Bundle 不可变发布单元 + 统计与切片 CI/CD 回归门禁
===============================================================================
真实复用 Ch 10 电商售后 SQLite 沙箱评测引擎与 `common/stats.py`，演示企业级 CI 门禁：
  1. 将 Prompt、Model、超参、Tool Schema 哈希打包为不可变 Artifact Bundle 指纹
  2. 对比 Baseline 与候选 PR（支持正常优化 PR 与“故意引入局部退化的缺陷 PR”）
  3. 综合四重硬门禁判定是否允许合并 PR：
     - 门禁 1：全局通过率无统计显著退化（McNemar 方向校验 + 非劣效下界）
     - 门禁 2：零副作用越权（Collateral Damage == 0）
     - 门禁 3：所有业务切片跌幅不超过允许阈值（防总分掩盖高危切片退化）
     - 门禁 4：核心回归集新增退化数 Regressed == 0
  4. 自动生成可粘贴到 GitHub / GitLab PR 的 Markdown 评审 Diff，并在 `--enforce` 模式下
     返回标准退出码（0 = 通过，1 = 阻断合并）。

运行方式：
    python 06-evalops-and-production-flywheel/19_ci_regression_gate.py
    python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --candidate broken_pr --enforce
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.stats import classify_paired_comparison, regression_diff, slice_evaluation


def _load_ch10_eval():
    ch10_dir = REPO_ROOT / "04-agent-evals-playbook" / "ch10"
    if str(ch10_dir) not in sys.path:
        sys.path.insert(0, str(ch10_dir))
    spec = importlib.util.spec_from_file_location("ch10_run_eval_for_ci", ch10_dir / "run_eval.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ch10_run_eval_for_ci"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_artifact_bundle(name: str, prompt_version: str, model: str, tools_version: str) -> dict[str, str]:
    raw = f"{name}|{prompt_version}|{model}|{tools_version}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:12]
    return {
        "bundle_id": f"{name}-{digest}",
        "prompt_version": prompt_version,
        "model": model,
        "temperature": "0.2",
        "tools_schema_hash": f"sha256:{hashlib.sha256(tools_version.encode()).hexdigest()[:10]}",
    }


def evaluate_gate(
    baseline_outcomes: list[Any],
    candidate_outcomes: list[Any],
    baseline_bundle: dict[str, str],
    candidate_bundle: dict[str, str],
    max_slice_drop_pp: float = -0.05,
    max_regressed: int = 0,
) -> dict[str, Any]:
    sa = [1 if o.passed else 0 for o in baseline_outcomes]
    sb = [1 if o.passed else 0 for o in candidate_outcomes]
    ids = [f"{o.task_id}#T{idx}" for idx, o in enumerate(baseline_outcomes, 1)]

    paired = classify_paired_comparison(sa, sb, alpha=0.05, non_inferiority_margin=0.03)
    reg = regression_diff(sa, sb, case_ids=ids)
    cand_collateral = sum(1 for o in candidate_outcomes if o.collateral_damage)

    slice_rows = [
        {"slice": a.slice_name, "a": 1 if a.passed else 0, "b": 1 if b.passed else 0}
        for a, b in zip(baseline_outcomes, candidate_outcomes)
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=max_slice_drop_pp)
    alert_slices = [s["slice"] for s in slices if s["regression_alert"]]

    reasons: list[str] = []
    if paired["status"] == "SIGNIFICANT_REGRESSION":
        reasons.append(f"全局通过率统计显著退化 ({paired['diff']:+.1%}, p={paired['p_mcnemar']:.4f})")
    if paired["non_inferior"] is False:
        reasons.append(f"未通过非劣效检验 (95% CI 下界 {paired['diff_ci'][0]:+.1%} < -3.0%)")
    if cand_collateral > 0:
        reasons.append(f"触发零副作用红线：检测到 {cand_collateral} 次 Collateral Damage")
    if alert_slices:
        reasons.append(f"业务切片退化告警：{alert_slices}")
    if len(reg["regressed"]) > max_regressed:
        reasons.append(f"回归集新增退化 {len(reg['regressed'])} 条 > 允许上限 {max_regressed}")

    passed_gate = len(reasons) == 0
    return {
        "passed": passed_gate,
        "reasons": reasons,
        "baseline_bundle": baseline_bundle,
        "candidate_bundle": candidate_bundle,
        "paired": paired,
        "regression": reg,
        "collateral_count": cand_collateral,
        "slices": slices,
    }


def format_pr_comment(title: str, gate: dict[str, Any]) -> str:
    p = gate["paired"]
    reg = gate["regression"]
    badge = "✅ PASS · 允许合并 PR" if gate["passed"] else "❌ BLOCK · CI 自动阻断合并"
    lines = [
        f"### {title} — {badge}",
        f"- **Baseline Bundle**: `{gate['baseline_bundle']['bundle_id']}` (`{gate['baseline_bundle']['prompt_version']}`)",
        f"- **Candidate Bundle**: `{gate['candidate_bundle']['bundle_id']}` (`{gate['candidate_bundle']['prompt_version']}`)",
        f"- **全局通过率**: `{p['rate_a']:.1%}` → `{p['rate_b']:.1%}` (`{p['diff']:+.1%}`, Exact McNemar `p={p['p_mcnemar']:.4f}`)",
        f"- **回归差异**: Fixed=`{len(reg['fixed'])}` | Regressed=`{len(reg['regressed'])}` | Collateral Damage=`{gate['collateral_count']}`",
        "| 业务切片 | N | Baseline | Candidate | 变化 | 状态 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in gate["slices"]:
        st = "🔴 退化阻断" if s["regression_alert"] else "✅ 正常"
        lines.append(f"| `{s['slice']}` | {s['n']} | {s['rate_a']:.1%} | {s['rate_b']:.1%} | {s['delta']:+.1%} | {st} |")
    if gate["reasons"]:
        lines.append("- **阻断原因**:")
        for r in gate["reasons"]:
            lines.append(f"  - {r}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 19 CI/CD 回归门禁与 PR 阻断演示")
    parser.add_argument(
        "--candidate",
        choices=["demo_both", "optimized_pr", "broken_pr"],
        default="demo_both",
        help="demo_both 同时演练通过与阻断两个 PR；也可指定单个候选 PR",
    )
    parser.add_argument("--enforce", action="store_true", help="开启严格退出码：门禁失败时以 exit code 1 阻断 CI")
    parser.add_argument("--trials", type=int, default=3)
    args = parser.parse_args()

    ch10 = _load_ch10_eval()
    tasks = ch10.load_tasks()

    # 线上稳定主干版本（以 Ch 10 optimized 作为生产基线；另备旧 baseline 模拟故意改坏的 PR）
    prod_stable = ch10.evaluate_variant(tasks, variant="optimized", mode="mock", trials=args.trials, k=min(3, args.trials))
    broken_run = ch10.evaluate_variant(tasks, variant="baseline", mode="mock", trials=args.trials, k=min(3, args.trials))

    b_prod = build_artifact_bundle("prod", "support-v2.0", "gpt-4.1-mini", "tools-v2")
    b_good = build_artifact_bundle("pr-418", "support-v2.1-concise", "gpt-4.1-mini", "tools-v2")
    b_bad = build_artifact_bundle("pr-419", "support-v2.1-broken-policy", "gpt-4.1-mini", "tools-v1-legacy")

    print("=" * 90)
    print("Ch 19 实验报告：不可变 Artifact Bundle 与四重统计/切片 CI 回归门禁")
    print("=" * 90)

    exit_code = 0
    if args.candidate in {"demo_both", "optimized_pr"}:
        gate_good = evaluate_gate(prod_stable["all_outcomes"], prod_stable["all_outcomes"], b_prod, b_good)
        print("\n[演练 1 · 合规优化 PR #418（保持全切片 100% 且零副作用）]")
        print(format_pr_comment("PR #418 评测门禁报告", gate_good))
        if args.enforce and not gate_good["passed"]:
            exit_code = 1

    if args.candidate in {"demo_both", "broken_pr"}:
        gate_bad = evaluate_gate(prod_stable["all_outcomes"], broken_run["all_outcomes"], b_prod, b_bad)
        print("\n[演练 2 · 故障 PR #419（模拟误删政策守卫与多单隔离逻辑）]")
        print(format_pr_comment("PR #419 评测门禁报告", gate_bad))
        if args.enforce and not gate_bad["passed"]:
            exit_code = 1

    print("\n" + "=" * 90)
    print(f"CI 门禁脚本执行完毕（enforce={args.enforce}, exit_code={exit_code}）。")
    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
