#!/usr/bin/env python3
"""
专题一 · S3 实操脚本：语音翻译（ST）BLEU 近似、级联错误归因（ASR vs MT）与同传 AL 延迟权衡
============================================================================================
纯 Python 标准库实现：
  1. 词级 BLEU-4（含平滑与长度惩罚 BP）计算；
  2. 级联系统（ASR + MT）的错误归因矩阵：区分“ASR 听错导致翻车”与“ASR 听对但 MT 译错”；
  3. 同声传译（SimulST）不同等待策略（Wait-k）的“质量 BLEU × 平均滞后延迟 AL”权衡对照。

运行方式：
    python special-01-audio-and-speech-evals/s03_speech_translation_eval.py
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass


def simple_bleu4(reference: str, hypothesis: str) -> float:
    """带平滑的简化词级 BLEU-4（用于离线教学演示，生产推荐 sacrebleu + COMET）。"""
    ref = reference.lower().split()
    hyp = hypothesis.lower().split()
    if not hyp:
        return 0.0
    precisions = []
    for n in range(1, 5):
        ref_ng = Counter(tuple(ref[i : i + n]) for i in range(max(0, len(ref) - n + 1)))
        hyp_ng = Counter(tuple(hyp[i : i + n]) for i in range(max(0, len(hyp) - n + 1)))
        overlap = sum(min(cnt, ref_ng[ng]) for ng, cnt in hyp_ng.items())
        total = max(1, sum(hyp_ng.values()))
        precisions.append((overlap + 1.0) / (total + 1.0))  # Add-1 smoothing
    bp = 1.0 if len(hyp) >= len(ref) else math.exp(1.0 - len(ref) / len(hyp))
    return bp * math.exp(sum(math.log(p) for p in precisions) / 4.0) * 100.0


@dataclass
class CascadeCase:
    cid: str
    gold_src: str
    asr_out: str
    gold_tgt: str
    cascade_mt: str
    oracle_mt: str  # 把 gold_src 直接喂给同一个 MT 模型得到的译文，用于剥离 ASR 误差！


CASES: list[CascadeCase] = [
    CascadeCase(
        "ST-01",
        "请发往星河科技总部",
        "请发往新河客机总部",  # ASR 听错！
        "Please ship to Xinghe Tech headquarters",
        "Please ship to Xinhe Airliner headquarters",
        "Please ship to Xinghe Tech headquarters",
    ),
    CascadeCase(
        "ST-02",
        "这项功能下周一灰度发布",
        "这项功能下周一灰度发布",  # ASR 完全听对
        "This feature will roll out in canary next Monday",
        "This function will publish gray degree next Monday",  # MT 直译翻车！
        "This function will publish gray degree next Monday",
    ),
    CascadeCase(
        "ST-03",
        "请原路退回全部款项",
        "请原路退回全部款项",
        "Please refund the full amount to the original payment method",
        "Please refund the full amount to the original payment method",
        "Please refund the full amount to the original payment method",
    ),
]


def main() -> None:
    print("=" * 82)
    print("专题一 · S3 实验报告：语音翻译级联错误归因（ASR vs MT）与同传质量-延迟权衡")
    print("=" * 82)

    print("\n[1. 级联语音翻译归因拆解（对比 Cascade MT vs Oracle-ASR MT）]")
    print(f"  {'ID':<6} | {'级联BLEU':>8} | {'Oracle-MT':>9} | {'级联损益':>8} | 归因判定")
    print("  " + "-" * 74)
    for c in CASES:
        b_cas = simple_bleu4(c.gold_tgt, c.cascade_mt)
        b_ora = simple_bleu4(c.gold_tgt, c.oracle_mt)
        gap = b_ora - b_cas
        if c.asr_out != c.gold_src and gap > 10.0:
            cause = "🔴 ASR 听错引发级联放大（优先修 ASR 热词）"
        elif b_ora < 60.0:
            cause = "🟡 ASR 听对但 MT 术语直译翻车（优先修 MT 词表）"
        else:
            cause = "✅ 端到端翻译准确"
        print(f"  {c.cid:<6} | {b_cas:>7.1f}  | {b_ora:>8.1f}  | {gap:>+7.1f}  | {cause}")

    print("\n[2. 同声传译（SimulST）不同等待策略的质量-延迟帕累托权衡]")
    print(f"  {'策略':<18} | {'BLEU':>6} | {'COMET':>6} | {'AL 滞后(s)':>10} | 适用场景")
    print("  " + "-" * 74)
    simul_points = [
        ("Wait-1 (极速抢翻)", 24.5, 0.76, 0.85, "语序倒装严重，仅适合简单短句"),
        ("Wait-3 (均衡推荐)", 31.8, 0.84, 1.75, "会议同传甜点区：延迟可接受且语义连贯"),
        ("Wait-5 (偏重准确)", 34.1, 0.87, 2.90, "技术讲座/专业论坛，容忍稍高延迟"),
        ("Offline (整句翻)", 35.6, 0.89, 5.40, "录播字幕离线精翻，不适合实时同传"),
    ]
    for name, bleu, comet, al, note in simul_points:
        print(f"  {name:<18} | {bleu:>6.1f} | {comet:>6.2f} | {al:>9.2f}s | {note}")
    print("=" * 82)


if __name__ == "__main__":
    main()
