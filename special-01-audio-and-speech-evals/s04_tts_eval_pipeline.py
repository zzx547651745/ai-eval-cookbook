#!/usr/bin/env python3
"""
专题一 · S4 实操脚本：TTS 与声音克隆多维客观评测卡（回环 CER / SECS / UTMOS / 多音字 TN / TTFB）
==================================================================================================
纯 Python 标准库实现，演示发版前如何用自动化客观指标拦截 90% 的 TTS 缺陷，
再把通过客观门禁的候选版本送入人工双盲 CMOS 听测。

运行方式：
    python special-01-audio-and-speech-evals/s04_tts_eval_pipeline.py
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TTSCandidateReport:
    model_name: str
    roundtrip_cer: float      # 回环 ASR 字符错误率 (%) — 越低越好（抓吞字/漏读/复读）
    secs_similarity: float    # 声纹余弦相似度 (0-1) — 越高越好（声音克隆核心）
    utmos_score: float        # 自动自然度预测 (1-5) — 越高越好
    polyphone_tn_acc: float   # 多音字与数字/符号 TN 读音准确率 (%)
    ttfb_ms: int              # 流式首包音频到达延迟 (ms)
    repeat_loop_cases: int    # 长文本自回归复读死循环条数


CANDIDATES: list[TTSCandidateReport] = [
    TTSCandidateReport("TTS-A (开源自回归 Codec v1)", 4.8, 0.84, 4.18, 91.5, 290, 3),
    TTSCandidateReport("TTS-B (Flow Matching v2)",    1.9, 0.82, 4.26, 98.4, 165, 0),
    TTSCandidateReport("TTS-C (轻量非自回归 VITS)",    1.4, 0.68, 3.72, 97.0,  75, 0),
]


def evaluate_tts_gate(c: TTSCandidateReport) -> tuple[str, list[str]]:
    reasons: list[str] = []
    if c.roundtrip_cer > 3.0:
        reasons.append(f"回环 CER {c.roundtrip_cer:.1f}% > 3.0%")
    if c.repeat_loop_cases > 0:
        reasons.append(f"长文本复读崩音 {c.repeat_loop_cases} 条")
    if c.secs_similarity < 0.75:
        reasons.append(f"音色相似度 SECS {c.secs_similarity:.2f} < 0.75")
    if c.utmos_score < 4.0:
        reasons.append(f"自然度 UTMOS {c.utmos_score:.2f} < 4.00")
    if c.polyphone_tn_acc < 96.0:
        reasons.append(f"多音字/TN 准确率 {c.polyphone_tn_acc:.1f}% < 96.0%")
    if c.ttfb_ms > 220:
        reasons.append(f"首包延迟 TTFB {c.ttfb_ms}ms > 220ms")
    return ("✅ 准入人工双盲听测" if not reasons else "❌ 客观门禁拦截"), reasons


def main() -> None:
    print("=" * 86)
    print("专题一 · S4 实验报告：TTS 与声音克隆自动化四维客观评测卡（N = 200 专项句）")
    print("=" * 86)
    print(f"{'候选模型':<26} | {'CER':>5} | {'SECS':>5} | {'UTMOS':>5} | {'TN/多音':>7} | {'TTFB':>6} | 门禁结论")
    print("-" * 86)
    for c in CANDIDATES:
        verdict, reasons = evaluate_tts_gate(c)
        print(
            f"{c.model_name:<26} | {c.roundtrip_cer:>4.1f}% | {c.secs_similarity:>5.2f} | "
            f"{c.utmos_score:>5.2f} | {c.polyphone_tn_acc:>6.1f}% | {c.ttfb_ms:>4d}ms | {verdict}"
        )
        if reasons:
            print(f"    └─ 拦截项: {'; '.join(reasons)}")
    print("-" * 86)
    print("说明：TTS-C 虽极快且可懂度高，但音色克隆相似度与自然度偏低，更适合播报型通知；")
    print("      TTS-B 全部客观指标达标，进入下一步人工双盲 CMOS / ABX 终审。")


if __name__ == "__main__":
    main()
