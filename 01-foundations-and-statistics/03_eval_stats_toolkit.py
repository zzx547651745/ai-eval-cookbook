#!/usr/bin/env python3
"""
Ch 03 Cookbook 实验：AI 评测统计学工具箱（误差棒 / 方向性配对检验 / 非劣效 / 切片回归 / pass^k）
============================================================================================
直接复用仓库底座 `common/stats.py`，支持：
  1. 默认演示模式：
     - 场景 1：30 题小样本证据不足（80.0% -> 86.7%）
     - 场景 2：100 题显著提升（80.0% -> 90.0%）
     - 场景 3：100 题显著退化反例（100.0% -> 85.0%，验证工具能正确报警而非误报“可信提升”）
     - 场景 4：换用低成本模型时的非劣效检验（允许最大退化容忍度 -3.0pp）
     - 切片评测（Slice Evaluation）与回归差异矩阵（Fixed vs. Regressed）
  2. 自定义 JSONL 模式：读取包含 `{"a": 0/1, "b": 0/1, "slice": "...", "case_id": "..."}` 的逐题配对结果文件
  3. 区分理论 `pass@k / pass^k` 曲线与有限试次无偏估计量，并输出精确最小样本量建议。

运行方式：
    python 01-foundations-and-statistics/03_eval_stats_toolkit.py
    python 01-foundations-and-statistics/03_eval_stats_toolkit.py --jsonl my_paired_eval.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.stats import (
    classify_paired_comparison,
    estimate_min_sample_size,
    pass_at_k,
    pass_at_k_theoretical,
    pass_pow_k,
    pass_pow_k_unbiased,
    regression_diff,
    slice_evaluation,
)


def analyze_paired(
    name: str,
    scores_a: list[int],
    scores_b: list[int],
    non_inferiority_margin: float | None = None,
) -> dict[str, Any]:
    res = classify_paired_comparison(
        scores_a,
        scores_b,
        alpha=0.05,
        non_inferiority_margin=non_inferiority_margin,
        n_resamples=5000,
        seed=42,
    )
    print(f"\n[{name}] (N = {res['n']})")
    print(f"  模型 A (Baseline)  : {res['rate_a']:5.1%}  (95% Wilson CI: [{res['ci_a'][0]:5.1%}, {res['ci_a'][1]:5.1%}])")
    print(f"  模型 B (Candidate) : {res['rate_b']:5.1%}  (95% Wilson CI: [{res['ci_b'][0]:5.1%}, {res['ci_b'][1]:5.1%}])")
    print(
        f"  配对差值 (B - A)   : {res['diff']:+5.1%}  "
        f"(95% Bootstrap CI: [{res['diff_ci'][0]:+5.1%}, {res['diff_ci'][1]:+5.1%}])"
    )
    print(f"  分歧题分布         : A错B对(Fixed)={res['b01']} 题, A对B错(Regressed)={res['b10']} 题")
    print(f"  Exact McNemar p    : {res['p_mcnemar']:.4f}")
    print(f"  Paired Bootstrap p : {res['p_bootstrap']:.4f}")
    print(f"  统计学判定         : {res['label']}")
    if non_inferiority_margin is not None:
        ni_status = res.get("non_inferior_status")
        if ni_status == "PASS":
            ni_text = "✅ 通过非劣效检验（CI 下界未突破退化容忍底线）"
        elif ni_status == "INSUFFICIENT_SAMPLE":
            ni_text = (
                f"⚠️ 样本量不足或区间退化（保守下界 {res['conservative_diff_lo']:+.1%}），不自动准入"
            )
        else:
            ni_text = "❌ 未通过非劣效检验（可能存在超容忍退化）"
        print(f"  非劣效判定 (Δ=-{non_inferiority_margin:.1%}) : {ni_text}")
    return res


def print_slice_report(rows: list[dict[str, Any]]) -> None:
    slices = slice_evaluation(rows, slice_key="slice", a_key="a", b_key="b", regression_alert_pp=-0.05)
    sa = [int(r["a"]) for r in rows]
    sb = [int(r["b"]) for r in rows]
    diff_summary = regression_diff(sa, sb, [str(r.get("case_id", f"CASE-{i+1:03d}")) for i, r in enumerate(rows)])

    print("\n[业务切片评测（Slice Evaluation）与回归差异分析]")
    print(
        f"  总体通过率: V1={sum(sa)/len(sa):.1%} -> V2={sum(sb)/len(sb):.1%} ({(sum(sb)-sum(sa))/len(sa):+.1%}) | "
        f"已修复={len(diff_summary['fixed'])}, 新增退化={len(diff_summary['regressed'])}, "
        f"持续失败={len(diff_summary['both_fail'])}"
    )
    print(f"  {'业务切片':<16} | {'N':>3} | {'V1':>6} | {'V2':>6} | {'变化':>7} | {'McNemar p':>9} | 业务阈值 / 统计显著性")
    print("  " + "-" * 84)
    for s in slices:
        if s["alert_level"] == "STAT_SIGNIFICANT_REGRESSION":
            flag = "🔴 统计显著退化 (p<0.05) + 业务越线"
        elif s["alert_level"] == "BUSINESS_THRESHOLD_ALERT":
            flag = "🟡 业务阈值告警 (统计暂未显著，需扩样复测)"
        else:
            flag = "✅ 正常"
        print(
            f"  {s['slice']:<16} | {s['n']:>3d} | {s['rate_a']:>5.1%} | {s['rate_b']:>5.1%} | "
            f"{s['delta']:>+6.1%} | {s['p_mcnemar']:>9.4f} | {flag}"
        )


def build_slice_demo_rows() -> list[dict[str, Any]]:
    """构造总分微涨但关键高危切片大跌的典型案例（展示切片评测为何不可或缺）。"""
    rows: list[dict[str, Any]] = []
    idx = 1
    specs = [
        ("普通问答", 50, 44, 49, 0),      # 88% -> 98% (+10pp)
        ("多轮工具调用", 50, 41, 46, 1),  # 82% -> 92% (+10pp)
        ("长期记忆", 50, 39, 44, 1),      # 78% -> 88% (+10pp)
        ("复杂退款", 50, 46, 38, 8),      # 92% -> 76% (-16pp) -> 关键切片退化！
        ("无答案拒答", 50, 43, 40, 4),    # 86% -> 80% (-6pp)  -> 拒答退化！
    ]
    for name, n, pass_a, pass_b, regressed in specs:
        fixed = (pass_b - pass_a) + regressed
        both_pass = pass_a - regressed
        both_fail = n - both_pass - regressed - fixed
        pairs = [(1, 1)] * both_pass + [(1, 0)] * regressed + [(0, 1)] * fixed + [(0, 0)] * both_fail
        for a, b in pairs:
            rows.append({"case_id": f"SL-{idx:03d}", "slice": name, "a": a, "b": b})
            idx += 1
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 评测统计学工具箱（Ch 03）")
    parser.add_argument(
        "--jsonl",
        type=Path,
        default=None,
        help='可选：逐题配对结果 JSONL，每行含 {"a": 0/1, "b": 0/1}，可选 "slice" 与 "case_id"',
    )
    parser.add_argument(
        "--non-inferiority-margin",
        type=float,
        default=None,
        help="可选：非劣效检验的最大允许退化幅度（例如 0.03 表示最多容忍 -3.0pp）",
    )
    args = parser.parse_args()

    print("=" * 82)
    print("Ch 03 实验报告：误差棒、方向性配对检验、非劣效与切片回归分析")
    print("=" * 82)

    if args.jsonl:
        rows = [json.loads(line) for line in args.jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
        analyze_paired(
            f"自定义数据集 {args.jsonl.name}",
            [int(r["a"]) for r in rows],
            [int(r["b"]) for r in rows],
            non_inferiority_margin=args.non_inferiority_margin,
        )
        if any("slice" in r for r in rows):
            print_slice_report(rows)
    else:
        # 场景 1：30 题小样本证据不足（80.0% -> 86.7%，多对 2 题）
        a_30 = [1] * 24 + [0] * 6
        b_30 = [1] * 23 + [0] * 1 + [1] * 3 + [0] * 3
        analyze_paired("场景 1 · 30 题小样本 (+6.7pp，证据不足)", a_30, b_30)

        # 场景 2：100 题显著提升（80.0% -> 90.0%，A错B对=12, A对B错=2）
        a_100 = [1] * 80 + [0] * 20
        b_100 = [1] * 78 + [0] * 2 + [1] * 12 + [0] * 8
        analyze_paired("场景 2 · 100 题配对显著提升 (+10.0pp)", a_100, b_100)

        # 场景 3：显著退化反例（100.0% -> 85.0%，-15.0pp，严防仅看 p<0.05 误判为提升）
        a_deg = [1] * 100
        b_deg = [1] * 85 + [0] * 15
        analyze_paired("场景 3 · 显著退化反例 (-15.0pp，方向校验)", a_deg, b_deg)

        # 场景 4：换便宜模型时的非劣效检验（N=400，基线 90.0% vs 候选 89.5%，容忍退化 <= 3.0pp）
        a_ni = [1] * 360 + [0] * 40
        b_ni = [1] * 355 + [0] * 5 + [1] * 3 + [0] * 37
        analyze_paired(
            "场景 4 · 降本换模非劣效检验 (N=400，容忍下界 -3.0pp)",
            a_ni,
            b_ni,
            non_inferiority_margin=0.03,
        )

        # 切片评测示例
        print_slice_report(build_slice_demo_rows())

    print("\n[理论多试次可靠性对比：当已知单次独立成功率 p = 90.0% 时]")
    for k in (1, 3, 5, 10):
        print(
            f"  k = {k:<2d} -> 理论 pass@{k:<2d} = {pass_at_k_theoretical(0.90, k):7.3%} (至少1次成功)  |  "
            f"理论 pass^{k:<2d} = {pass_pow_k(0.90, k):6.1%} (连续全成功)"
        )

    print("\n[有限次实测的无偏估计对比（tau-bench 组合公式 C(c,k)/C(n,k) vs 错误代入 (c/n)^k）]")
    for n, c, k in ((3, 2, 3), (5, 4, 3), (5, 5, 3)):
        naive = pass_pow_k(c / n, k)
        unbiased_pow = pass_pow_k_unbiased(n, c, k)
        unbiased_at = pass_at_k(n, c, k)
        print(
            f"  n={n}, c={c}, k={k} -> pass@{k}(无偏)={unbiased_at:6.1%} | "
            f"pass^{k}(无偏)={unbiased_pow:6.1%} (错误代入 (c/n)^k 会高估为 {naive:6.1%})"
        )

    print("\n[最小样本量速查（基线 p0 = 80%, 双侧 alpha = 0.05, 检验功效 power = 80%）]")
    for delta in (0.10, 0.05, 0.02, 0.01):
        n_ind = estimate_min_sample_size(0.80, delta, alpha=0.05, power=0.80)
        print(
            f"  想稳妥测出 {delta:+5.1%} 提升 -> 独立双样本每组约需 N_per_group >= {n_ind:>5d} 题"
            f"（同题配对节省幅度取决于分歧率，建议由预实验估算）"
        )
    print("=" * 82)


if __name__ == "__main__":
    main()
