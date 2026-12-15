#!/usr/bin/env python3
"""
Ch 04 Cookbook 实验：三层指标相关性分析与 Goodhart's Law 归因演示
=================================================================
纯 Python 标准库实现：模拟某智能客服从 v1 到 v5 的 5 次版本迭代数据，
计算离线指标（相关性得分、平均字数、P95 延迟）与线上 UX / 业务指标
（中途取消率、转人工率）之间的 Pearson 相关系数矩阵，自动揪出
“离线刷分涨到 95%，线上转人工率却暴涨 12%”的真正元凶。

运行方式：
    python 01-foundations-and-statistics/04_metric_correlation_demo.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class ReleaseMetrics:
    version: str
    # L1: 模型/离线层
    offline_relevance: float   # 离线 LLM Judge 相关性得分 (%)
    avg_reply_chars: int       # 平均回复字数（冗长指标）
    p95_latency_sec: float     # P95 响应耗时 (秒)
    # L2: 用户体验层
    cancel_rate: float         # 用户中途取消/重生成率 (%)
    # L3: 业务结果层
    handoff_rate: float        # 转人工客服率 (%) — 越低越好


RELEASES: list[ReleaseMetrics] = [
    ReleaseMetrics("v1 (Baseline)",   82.0, 185, 1.4,  6.2, 18.0),
    ReleaseMetrics("v2 (+CoT细节)",   86.5, 290, 2.1,  8.5, 19.4),
    ReleaseMetrics("v3 (+长背景)",    90.2, 410, 3.0, 12.8, 22.8),
    ReleaseMetrics("v4 (+过度谨慎)",  93.1, 530, 3.9, 17.4, 26.5),
    ReleaseMetrics("v5 (刷分峰值)",   95.0, 620, 4.8, 22.1, 30.2),
]


@dataclass
class ControlledArm:
    """相同流量分布下的单变量受控对照实验组（用于拆解共线性混杂因素）。"""
    arm_name: str
    avg_reply_chars: int
    p95_latency_sec: float
    handoff_rate: float


CONTROLLED_AB_ARMS: list[ControlledArm] = [
    ControlledArm("Control (基线短回复 + 低延迟)", 200, 1.5, 18.2),
    ControlledArm("Arm A (仅拉长字数，固定延迟 1.5s)", 560, 1.5, 22.9),
    ControlledArm("Arm B (仅增加延迟，固定字数 200字)", 200, 4.5, 26.8),
    ControlledArm("Arm C (长回复 + 高延迟叠加)", 560, 4.5, 30.4),
]


def pearson_r(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return 0.0 if den == 0 else num / den


def main() -> None:
    print("=" * 80)
    print("Ch 04 实验报告：v1 -> v5 三层指标演化与 Goodhart's Law 相关性归因")
    print("=" * 80)

    print(f"{'版本':<16} | {'L1相关性':>7} | {'L1字数':>6} | {'L1-P95':>6} | {'L2取消率':>7} | {'L3转人工':>7}")
    print("-" * 80)
    for m in RELEASES:
        print(
            f"{m.version:<16} | {m.offline_relevance:>6.1f}% | {m.avg_reply_chars:>5d}字 | "
            f"{m.p95_latency_sec:>5.1f}s | {m.cancel_rate:>6.1f}% | {m.handoff_rate:>6.1f}%"
        )

    handoff = [m.handoff_rate for m in RELEASES]
    candidates = [
        ("L1 离线相关性得分", [m.offline_relevance for m in RELEASES]),
        ("L1 平均回复字数",   [float(m.avg_reply_chars) for m in RELEASES]),
        ("L1 P95 响应延迟",   [m.p95_latency_sec for m in RELEASES]),
        ("L2 中途取消率",     [m.cancel_rate for m in RELEASES]),
    ]

    print("\n[各指标与 L3 线上转人工率（越低越好）的观测相关系数 r（模拟教学数据，存在多重共线性）]")
    print("-" * 80)
    for label, vals in candidates:
        r = pearson_r(vals, handoff)
        tag = "⚠ 强共变（待受控实验拆解，不可直接断定为单一因果）" if r > 0.90 else "相关"
        print(f"  {label:<18} vs L3 转人工率 : r = {r:+.4f}   {tag}")

    r_rel = pearson_r([m.offline_relevance for m in RELEASES], handoff)
    print("-" * 80)
    print("观测阶段结论（待检验假设，非因果定论）：")
    print(f"  1. 离线相关性看似从 82% 涨到 95%，但与转人工率呈现 r = {r_rel:+.4f} 的强正相关。")
    print("  2. 由于 5 个版本中相关性、字数与 P95 延迟同步上升（多重共线性），仅凭相关系数无法判断谁是主因。")
    print("  3. 提出可检验假设：H1=回复过长推高转人工率；H2=P95 延迟过高推高转人工率。")

    print("\n[受控单变量对照实验（相同流量组合下分别改变字数与延迟）]")
    print("-" * 80)
    ctrl = CONTROLLED_AB_ARMS[0]
    for arm in CONTROLLED_AB_ARMS:
        delta = arm.handoff_rate - ctrl.handoff_rate
        print(
            f"  {arm.arm_name:<34} | 字数={arm.avg_reply_chars:>3d} | "
            f"P95={arm.p95_latency_sec:>3.1f}s | 转人工={arm.handoff_rate:>4.1f}% ({delta:+.1f}pp)"
        )
    print("-" * 80)
    print("受控验证结论：仅在固定其他变量做单因素对照后，才可确认延迟 (+8.6pp) 与冗长 (+4.7pp) 各自贡献，")
    print("进而据此设置裁判反冗长校准与线上 P95/字数双护栏。")


if __name__ == "__main__":
    main()
