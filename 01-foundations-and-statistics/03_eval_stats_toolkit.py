#!/usr/bin/env python3
"""
Ch 03 Cookbook 实验：AI 评测统计学工具箱（误差棒 / 配对检验 / pass^k / 样本量反推）
================================================================================
直接复用仓库底座 `common/stats.py`，支持：
  1. 默认演示模式：对比“30 题小样本假提升（80% -> 86.7%）”与“100 题显著真提升”
  2. 自定义 JSONL 模式：读取包含 `{"a": 0/1, "b": 0/1}` 的逐题配对结果文件
  3. 输出 Wilson 95% 置信区间、精确 McNemar 检验、配对 Bootstrap p-value、
     `pass@k` vs `pass^k` 剪刀差，以及 80% 功效所需的最小样本量建议。

运行方式：
    python 01-foundations-and-statistics/03_eval_stats_toolkit.py
    python 01-foundations-and-statistics/03_eval_stats_toolkit.py --jsonl my_paired_eval.jsonl
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.stats import (
    mcnemar_exact_pvalue,
    paired_bootstrap_pvalue,
    pass_at_k,
    pass_pow_k,
    wilson_ci,
)


def estimate_min_sample_size(p0: float, delta: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """用正态近似反推检测 delta 提升所需的最小独立样本量（单组 N，双侧 alpha=0.05, power=0.80）。"""
    z_alpha = 1.959963984540054 if abs(alpha - 0.05) < 1e-6 else 1.96
    z_beta = 0.8416212335729143 if abs(power - 0.80) < 1e-6 else 0.84
    p1 = min(0.999, max(0.001, p0 + delta))
    p_bar = (p0 + p1) / 2.0
    if abs(delta) < 1e-6:
        return 0
    # 独立双样本基准 N（配对检验实际所需往往可再省 30%–60%）
    n = ((z_alpha * math.sqrt(2 * p_bar * (1 - p_bar)) + z_beta * math.sqrt(p0 * (1 - p0) + p1 * (1 - p1))) / delta) ** 2
    return math.ceil(n)


def analyze_paired(name: str, scores_a: list[int], scores_b: list[int]) -> None:
    n = len(scores_a)
    pa, loa, hia = wilson_ci(sum(scores_a), n)
    pb, lob, hib = wilson_ci(sum(scores_b), n)
    b01 = sum(1 for a, b in zip(scores_a, scores_b) if a == 0 and b == 1)
    b10 = sum(1 for a, b in zip(scores_a, scores_b) if a == 1 and b == 0)
    p_mc = mcnemar_exact_pvalue(scores_a, scores_b)
    diff, p_boot = paired_bootstrap_pvalue(scores_a, scores_b, n_resamples=5000, seed=42)

    verdict = "统计显著（p < 0.05，可信提升）" if p_mc < 0.05 else "不显著（p >= 0.05，很可能是随机波动！）"
    print(f"\n[{name}] (N = {n})")
    print(f"  模型 A (Baseline)  : {pa:5.1%}  (95% Wilson CI: [{loa:5.1%}, {hia:5.1%}])")
    print(f"  模型 B (Candidate) : {pb:5.1%}  (95% Wilson CI: [{lob:5.1%}, {hib:5.1%}])")
    print(f"  配对差值 (B - A)   : {diff:+5.1%}  (分歧题: A错B对={b01} 题, A对B错={b10} 题)")
    print(f"  Exact McNemar p    : {p_mc:.4f}")
    print(f"  Paired Bootstrap p : {p_boot:.4f}")
    print(f"  统计学判定         : {verdict}")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 评测统计学工具箱（Ch 03）")
    parser.add_argument("--jsonl", type=Path, default=None, help="可选：逐题配对结果 JSONL，每行含 {\"a\": 0/1, \"b\": 0/1}")
    args = parser.parse_args()

    print("=" * 78)
    print("Ch 03 实验报告：给 AI 评测加上误差棒与显著性检验")
    print("=" * 78)

    if args.jsonl:
        rows = [json.loads(line) for line in args.jsonl.read_text(encoding="utf-8").splitlines() if line.strip()]
        analyze_paired(f"自定义数据集 {args.jsonl.name}", [int(r["a"]) for r in rows], [int(r["b"]) for r in rows])
    else:
        # 场景 1：痛点复现——30 题上从 80.0% 涨到 86.7%（多对 2 题）
        a_30 = [1] * 24 + [0] * 6
        b_30 = [1] * 23 + [0] * 1 + [1] * 3 + [0] * 3  # 26/30 = 86.7%, b01=3, b10=1
        analyze_paired("场景 1 · 30 题小样本涨 6.7%（多对 2 题）", a_30, b_30)

        # 场景 2：100 题上从 80.0% 涨到 90.0%（配对分歧 b01=12, b10=2）
        a_100 = [1] * 80 + [0] * 20
        b_100 = [1] * 78 + [0] * 2 + [1] * 12 + [0] * 8
        analyze_paired("场景 2 · 100 题配对涨 10.0%（A错B对=12, A对B错=2）", a_100, b_100)

    print("\n[多试次可靠性对比：当单次成功率 p = 90.0% 时]")
    for k in (1, 3, 5, 10):
        # 用大样本 n=100, c=90 近似 pass@k 理论值
        print(f"  k = {k:<2d} -> pass@{k:<2d} = {pass_at_k(100, 90, k):6.2%} (至少1次成功)  |  pass^{k:<2d} = {pass_pow_k(0.90, k):6.1%} (连续全成功)")

    print("\n[最小样本量速查（基线 p0 = 80%, 双侧 alpha = 0.05, 检验功效 power = 80%）]")
    for delta in (0.10, 0.05, 0.02, 0.01):
        n_ind = estimate_min_sample_size(0.80, delta)
        print(f"  想稳妥测出 {delta:+5.1%} 提升 -> 独立测试约需 N >= {n_ind:>5d} 题（同题配对检验可再省 30%–60%）")
    print("=" * 78)


if __name__ == "__main__":
    main()
