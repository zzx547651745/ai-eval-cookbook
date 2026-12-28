#!/usr/bin/env python3
"""
专题一 · S3 实操脚本：语音翻译（ST）评测核心算法全栈实现
================================================================================
纯 Python 标准库实现（零外部依赖），完整演示语音翻译与同声传译的底层指标原理：
  1. 语料级 & 句级 Clipped N-gram BLEU-4（含截断计数、几何平均与长度惩罚 BP）；
  2. chrF++ 实现原理（字符 1~6-gram + 词 1~2-gram 的 F-beta=2 调和平均，更适合形态丰富与中日文）；
  3. 级联语音翻译（ASR + MT）误差归因拆解（对比 Cascade MT vs Oracle-ASR MT）；
  4. 同声传译（SimulST）真实毫秒时间轴上的 Average Lagging (AL) 与 Length-Adaptive AL (LAAL) 计算。

运行方式：
    python special-01-audio-and-speech-evals/s03_speech_translation_eval.py
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass


def _ngrams(tokens: list[str], n: int) -> Counter:
    return Counter(tuple(tokens[i : i + n]) for i in range(max(0, len(tokens) - n + 1)))


def bleu4_sentence(reference: str, hypothesis: str, smooth: bool = True) -> tuple[float, float, list[float]]:
    """
    标准 Clipped N-gram BLEU-4：
    返回 (BLEU_score_0_100, Brevity_Penalty, [p1, p2, p3, p4])。
    """
    ref = reference.lower().split()
    hyp = hypothesis.lower().split()
    if not hyp:
        return 0.0, 0.0, [0.0, 0.0, 0.0, 0.0]

    precisions: list[float] = []
    for n in range(1, 5):
        ref_ng = _ngrams(ref, n)
        hyp_ng = _ngrams(hyp, n)
        # 关键点：Clipped Count —— 候选译文中同一 n-gram 的命中数不能超过参考译文中的出现次数
        clipped = sum(min(cnt, ref_ng[ng]) for ng, cnt in hyp_ng.items())
        total = sum(hyp_ng.values())
        if smooth:
            p = (clipped + 1.0) / (total + 1.0)
        else:
            p = clipped / total if total > 0 else 0.0
        precisions.append(p)

    # 长度惩罚（Brevity Penalty）：防止模型只吐 1~2 个高把握词来刷高精度
    bp = 1.0 if len(hyp) >= len(ref) else math.exp(1.0 - len(ref) / len(hyp))
    if any(p == 0.0 for p in precisions):
        return 0.0, bp, precisions
    score = bp * math.exp(sum(math.log(p) for p in precisions) / 4.0) * 100.0
    return score, bp, precisions


def chrf_plusplus(reference: str, hypothesis: str, char_order: int = 6, word_order: int = 2, beta: float = 2.0) -> float:
    """
    chrF++ 核心实现：结合字符级 1..6-gram 与词级 1..2-gram 的宏平均 F_beta（beta=2 偏重召回）。
    对中文/日文及词形变化丰富的语言比 BLEU 稳定得多。
    """
    ref_chars = list(reference.lower().replace(" ", ""))
    hyp_chars = list(hypothesis.lower().replace(" ", ""))
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()

    prec_list: list[float] = []
    rec_list: list[float] = []

    for n in range(1, char_order + 1):
        r_ng, h_ng = _ngrams(ref_chars, n), _ngrams(hyp_chars, n)
        if not r_ng and not h_ng:
            continue
        ov = sum(min(cnt, r_ng[g]) for g, cnt in h_ng.items())
        prec_list.append(ov / sum(h_ng.values()) if h_ng else 0.0)
        rec_list.append(ov / sum(r_ng.values()) if r_ng else 0.0)

    for n in range(1, word_order + 1):
        r_ng, h_ng = _ngrams(ref_words, n), _ngrams(hyp_words, n)
        if not r_ng and not h_ng:
            continue
        ov = sum(min(cnt, r_ng[g]) for g, cnt in h_ng.items())
        prec_list.append(ov / sum(h_ng.values()) if h_ng else 0.0)
        rec_list.append(ov / sum(r_ng.values()) if r_ng else 0.0)

    avg_p = sum(prec_list) / len(prec_list) if prec_list else 0.0
    avg_r = sum(rec_list) / len(rec_list) if rec_list else 0.0
    if avg_p + avg_r == 0.0:
        return 0.0
    beta_sq = beta * beta
    return (1.0 + beta_sq) * avg_p * avg_r / (beta_sq * avg_p + avg_r) * 100.0


def compute_al_and_laal(
    emit_delays_sec: list[float],
    src_duration_sec: float,
    ref_len: int,
) -> tuple[float, float]:
    """
    同声传译核心延迟指标实现：
      - AL   (Average Lagging, Ma et al. 2019): 按输出长度 |Y| 推算理想匀速斜率 gamma = |Y| / T_src
      - LAAL (Length-Adaptive AL, Papi et al. 2022): 按 max(|Y|, |Y*|) 修正译文过长/过短时的延迟失真
    emit_delays_sec[t-1] 表示第 t 个目标词吐出时已经读取的源音频时长 d(t)（秒）。
    """
    n_hyp = len(emit_delays_sec)
    if n_hyp == 0 or src_duration_sec <= 0:
        return 0.0, 0.0

    def _calc(denom_len: int) -> float:
        # 找到首次读完整个源音频的词索引 tau（1-indexed）
        tau = next((idx + 1 for idx, d in enumerate(emit_delays_sec) if d >= src_duration_sec), n_hyp)
        rate = denom_len / src_duration_sec  # 理想匀速产出速率 (words / sec)
        lags = [emit_delays_sec[t - 1] - (t - 1) / rate for t in range(1, tau + 1)]
        return sum(lags) / tau

    al = _calc(n_hyp)
    laal = _calc(max(n_hyp, ref_len))
    return al, laal


@dataclass
class CascadeCase:
    cid: str
    gold_src: str
    asr_out: str
    gold_tgt: str
    cascade_mt: str
    oracle_mt: str


CASES: list[CascadeCase] = [
    CascadeCase(
        "ST-01",
        "请发往星河科技总部",
        "请发往新河客机总部",  # ASR 听错
        "Please ship to Xinghe Tech headquarters",
        "Please ship to Xinhe Airliner headquarters",
        "Please ship to Xinghe Tech headquarters",
    ),
    CascadeCase(
        "ST-02",
        "这项功能下周一灰度发布",
        "这项功能下周一灰度发布",  # ASR 听对
        "This feature will roll out in canary next Monday",
        "This function will publish gray degree next Monday",  # MT 术语直译翻车
        "This function will publish gray degree next Monday",
    ),
    CascadeCase(
        "ST-03",
        "请原路退回全部款项",
        "请原路退回全部款项",
        "Please refund the full amount to the original payment method",
        "Please send all the money back via the original payment channel",  # 合法意译！
        "Please send all the money back via the original payment channel",
    ),
]


def main() -> None:
    print("=" * 86)
    print("专题一 · S3 实验报告：BLEU-4 / chrF++ 实现、级联归因与同传 AL/LAAL 延迟计算")
    print("=" * 86)

    # 1. 级联归因 + BLEU-4 vs chrF++ 对比（含 ST-03 合法意译盲区暴露）
    print("\n[1. 级联语音翻译误差归因与 BLEU-4 vs chrF++ 对比]")
    print(f"  {'ID':<6} | {'级联BLEU':>8} | {'OracleBLEU':>10} | {'chrF++':>6} | 归因判定")
    print("  " + "-" * 78)
    for c in CASES:
        b_cas, _, _ = bleu4_sentence(c.gold_tgt, c.cascade_mt)
        b_ora, _, _ = bleu4_sentence(c.gold_tgt, c.oracle_mt)
        chrf = chrf_plusplus(c.gold_tgt, c.cascade_mt)
        gap = b_ora - b_cas
        if c.asr_out != c.gold_src and gap > 10.0:
            cause = "ASR 听错引发级联雪崩（优先修 ASR 热词）"
        elif c.cid == "ST-03":
            cause = "语义正确但表层意译！BLEU 偏低，需用 COMET/裁判复核"
        elif b_ora < 50.0:
            cause = "ASR 听对但 MT 术语直译翻车（优先修 MT 术语表）"
        else:
            cause = "端到端翻译准确"
        print(f"  {c.cid:<6} | {b_cas:>7.1f}  | {b_ora:>9.1f}  | {chrf:>6.1f} | {cause}")

    # 2. 真实毫秒吐词时间轴上的 AL 与 LAAL 计算（源音频时长 4.0s，参考译文 8 词）
    src_dur = 4.0
    ref_len = 8
    strategies = [
        ("Wait-1 (极速抢翻)", [0.6, 1.1, 1.6, 2.1, 2.6, 3.1, 3.6, 4.0], 24.5, 0.76),
        ("Wait-3 (均衡甜点)", [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.0, 4.0], 31.8, 0.84),
        ("Wait-5 (偏重准确)", [2.5, 3.0, 3.5, 4.0, 4.0, 4.0, 4.0, 4.0], 34.1, 0.87),
        ("Offline (整句精翻)", [4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0], 35.6, 0.89),
    ]
    print(f"\n[2. 同声传译（SimulST）真实吐词轨迹的 AL / LAAL 延迟计算（源音频 {src_dur:.1f}s，参考 {ref_len} 词）]")
    print(f"  {'策略':<18} | {'AL (s)':>7} | {'LAAL (s)':>8} | {'BLEU':>6} | {'COMET':>6} | 轨迹特征")
    print("  " + "-" * 78)
    for name, delays, bleu, comet in strategies:
        al, laal = compute_al_and_laal(delays, src_dur, ref_len)
        note = f"首词 {delays[0]:.1f}s 起翻，末词 {delays[-1]:.1f}s 完成"
        print(f"  {name:<18} | {al:>6.2f}s | {laal:>7.2f}s | {bleu:>6.1f} | {comet:>6.2f} | {note}")
    print("=" * 86)


if __name__ == "__main__":
    main()
