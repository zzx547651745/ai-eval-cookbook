#!/usr/bin/env python3
"""
专题一 · S4 实操脚本：TTS 与声音克隆底层评测算法全栈实现
================================================================================
纯 Python 标准库实现（零外部依赖），演示 TTS 自动化客观门禁与人工双盲统计验收的核心原理：
  1. 回环 ASR 字符错误率（Round-trip CER）+ 音频时长/字数异常比（抓自回归复读死循环与截断）；
  2. 说话人声纹余弦相似度（SECS = u·v / (||u||·||v||)）与跨句音色漂移检测；
  3. 流式首包延迟（TTFB）P50/P95 统计与实时率（RTF = 合成耗时 / 生成音频时长）核算；
  4. 人工双盲 CMOS 听测统计检验（均值、95% 置信区间与双侧符号检验 p 值，区分真提升与随机噪声）。

运行方式：
    python special-01-audio-and-speech-evals/s04_tts_eval_pipeline.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def levenshtein_cer(ref: str, hyp: str) -> tuple[float, int, int]:
    """计算中文 TTS 回环 ASR 字符错误率 CER 及编辑距离。"""
    r = [ch for ch in ref.strip() if ch not in " ，。！？、；：,.!?;:"]
    h = [ch for ch in hyp.strip() if ch not in " ，。！？、；：,.!?;:"]
    m, n = len(r), len(h)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if r[i - 1] == h[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j - 1] + cost, dp[i - 1][j] + 1, dp[i][j - 1] + 1)
    dist = dp[m][n]
    return (dist / m if m else 0.0), dist, m


def cosine_similarity(u: list[float], v: list[float]) -> float:
    """说话人声纹嵌入余弦相似度（SECS）：真实系统由 ECAPA-TDNN / WavLM-SV 提取 192/256 维向量。"""
    dot = sum(a * b for a, b in zip(u, v))
    norm_u = math.sqrt(sum(a * a for a in u))
    norm_v = math.sqrt(sum(b * b for b in v))
    return 0.0 if norm_u == 0 or norm_v == 0 else dot / (norm_u * norm_v)


def detect_duration_anomaly(text_chars: int, audio_sec: float, min_sec_per_char: float = 0.12, max_sec_per_char: float = 0.45) -> str:
    """
    时长-字数异常比守卫：正常中文语速约 3–5 字/秒（0.20–0.33 s/字）。
    若显著超出上限，往往意味着自回归模型陷入复读死循环或尾部拖出长段杂音；显著低于下限则说明吞字截断。
    """
    if text_chars <= 0:
        return "异常(空文本)"
    ratio = audio_sec / text_chars
    if ratio > max_sec_per_char:
        return f"复读/尾噪异常 ({ratio:.2f}s/字 > {max_sec_per_char})"
    if ratio < min_sec_per_char:
        return f"吞字/截断异常 ({ratio:.2f}s/字 < {min_sec_per_char})"
    return f"正常 ({ratio:.2f}s/字)"


def analyze_cmos_ratings(scores: list[int]) -> tuple[float, float, float, float]:
    """
    人工双盲 CMOS (-3 ~ +3) 统计分析：
    返回 (均值, 95% CI 半宽, 胜率(不含平局), 双侧精确二项符号检验 p 值)。
    """
    n = len(scores)
    mean = sum(scores) / n
    var = sum((x - mean) ** 2 for x in scores) / max(1, n - 1)
    se = math.sqrt(var / n)
    ci95 = 1.96 * se

    wins = sum(1 for x in scores if x > 0)
    losses = sum(1 for x in scores if x < 0)
    decided = wins + losses
    if decided == 0:
        return mean, ci95, 0.5, 1.0
    k = min(wins, losses)
    # 精确双侧二项符号检验 p 值：P(X <= k) * 2
    p_tail = sum(math.comb(decided, i) * (0.5 ** decided) for i in range(k + 1))
    p_val = min(1.0, 2.0 * p_tail)
    return mean, ci95, wins / decided, p_val


def percentile(values: list[int], q: float) -> float:
    s = sorted(values)
    idx = (len(s) - 1) * q
    lo = int(math.floor(idx))
    hi = min(len(s) - 1, lo + 1)
    return s[lo] + (s[hi] - s[lo]) * (idx - lo)


@dataclass
class SynthesisSample:
    sid: str
    input_text: str
    roundtrip_asr: str
    audio_sec: float
    infer_sec: float
    ttfb_ms: int
    synth_vec: list[float]


def main() -> None:
    print("=" * 86)
    print("专题一 · S4 实验报告：TTS 回环 CER/时长异常、SECS 声纹克隆、RTF 与双盲 CMOS 统计检验")
    print("=" * 86)

    ref_speaker_vec = [0.82, -0.35, 0.44, 0.19, -0.61, 0.28]

    # 模拟同一候选 TTS 模型在 4 条典型切片上的合成诊断
    samples = [
        SynthesisSample("TTS-01 (常规口语)", "欢迎致电星河客服中心，请问有什么可以帮您？", "欢迎致电星河客服中心请问有什么可以帮您", 4.6, 0.92, 145, [0.80, -0.33, 0.45, 0.20, -0.59, 0.27]),
        SynthesisSample("TTS-02 (多音/TN)", "银行行长确认退款三十九点九元", "银行行长确认退款三十九点九元", 3.4, 0.68, 160, [0.81, -0.36, 0.42, 0.18, -0.60, 0.29]),
        SynthesisSample("TTS-03 (长句复读)", "请确认您的收货地址无误后点击提交订单", "请确认您的收货地址无误后点击提交提交提交提交订单", 9.8, 1.95, 175, [0.78, -0.31, 0.41, 0.21, -0.57, 0.25]),
        SynthesisSample("TTS-04 (音色漂移)", "感谢您的耐心等待我们已为您优先加急处理", "感谢您的耐心等待我们已为您优先加急处理", 4.5, 0.88, 190, [0.42, -0.10, 0.65, -0.30, -0.25, 0.55]),
    ]

    print("\n[1. 逐句自动化客观诊断（回环 ASR CER + 时长异常守卫 + SECS 声纹余弦相似度）]")
    print(f"  {'ID':<16} | {'CER':>6} | {'SECS':>5} | {'RTF':>5} | 时长守卫判定")
    print("  " + "-" * 78)
    ttfbs: list[int] = []
    for sp in samples:
        cer, _, n_ch = levenshtein_cer(sp.input_text, sp.roundtrip_asr)
        secs = cosine_similarity(ref_speaker_vec, sp.synth_vec)
        rtf = sp.infer_sec / sp.audio_sec
        dur_flag = detect_duration_anomaly(n_ch, sp.audio_sec)
        ttfbs.append(sp.ttfb_ms)
        drift_note = " [音色漂移!]" if secs < 0.75 else ""
        print(f"  {sp.sid:<16} | {cer:>5.1%} | {secs:>5.2f} | {rtf:>5.2f} | {dur_flag}{drift_note}")

    print(f"\n[2. 流式首包延迟分位数] P50 TTFB = {percentile(ttfbs, 0.50):.0f} ms | P95 TTFB = {percentile(ttfbs, 0.95):.0f} ms (目标 < 220 ms)")

    # 3. 人工双盲 CMOS (-3..+3) 统计验收（假设响度已统一至 -23 LUFS，20 位有效听测员打分）
    # 正分表示候选模型 B 优于基线模型 A，0 表示无差异
    cmos_ratings = [1, 2, 1, 0, 1, 2, -1, 1, 1, 0, 2, 1, 1, 0, 1, 2, 1, 0, 1, 1]
    mean_c, ci95, win_rate, p_val = analyze_cmos_ratings(cmos_ratings)
    sig_str = "统计显著优于基线 (p < 0.05)" if p_val < 0.05 and mean_c > 0 else "差异未达显著水平"
    print("\n[3. 人工双盲 CMOS 听测统计验收（统一 -23 LUFS 响度，N = 20 有效盲测评分）]")
    print(f"  CMOS 均值 ± 95% CI : {mean_c:+.2f} ± {ci95:.2f}")
    print(f"  去平局胜率         : {win_rate:.1%} | 双侧符号检验 p = {p_val:.4f} -> {sig_str}")
    print("=" * 86)


if __name__ == "__main__":
    main()
