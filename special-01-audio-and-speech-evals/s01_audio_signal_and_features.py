#!/usr/bin/env python3
"""
专题一 · S1 实操脚本：纯标准库声学信号处理入门（波形生成 / 分帧加窗 / 能量 VAD / 梅尔刻度）
============================================================================================
无需安装 librosa 或 numpy，用纯 Python 标准库直观演示：
  1. 采样率与奈奎斯特定理：对比 16kHz 宽带与 8kHz 窄带对高频辅音（5.5kHz）的混叠失真；
  2. 分帧加窗（25ms 帧长 / 10ms 帧移 + 汉明窗）与短时能量 VAD 语音活动检测；
  3. 赫兹（Hz）到梅尔（Mel）非线性刻度的压缩映射表。

运行方式：
    python special-01-audio-and-speech-evals/s01_audio_signal_and_features.py
"""
from __future__ import annotations

import math


def hz_to_mel(hz: float) -> float:
    """将物理频率 (Hz) 映射为人耳感知的梅尔刻度 (Mel)。"""
    return 2595.0 * math.log10(1.0 + hz / 700.0)


def synthesize_speech_clip(sample_rate: int = 16000) -> list[float]:
    """合成一段 0.5 秒模拟音频：0.0-0.1s 静音、0.1-0.35s 元音+高频辅音、0.35-0.5s 静音。"""
    n_samples = int(sample_rate * 0.5)
    signal: list[float] = []
    for i in range(n_samples):
        t = i / sample_rate
        if 0.10 <= t < 0.35:
            # 基频 220Hz + 共振峰 880Hz + 高频清擦音 5500Hz
            val = 0.55 * math.sin(2 * math.pi * 220 * t) + 0.25 * math.sin(2 * math.pi * 880 * t) + 0.15 * math.sin(2 * math.pi * 5500 * t)
        else:
            # 极低背景底噪
            val = 0.005 * math.sin(2 * math.pi * 60 * t)
        signal.append(val)
    return signal


def frame_and_vad(
    signal: list[float],
    sample_rate: int = 16000,
    frame_ms: float = 25.0,
    hop_ms: float = 10.0,
    energy_threshold: float = 0.02,
) -> list[tuple[float, float, bool]]:
    """按 25ms 帧长 / 10ms 帧移切分音频并加汉明窗，计算短时能量与简易 VAD 判定。"""
    frame_len = int(sample_rate * frame_ms / 1000.0)
    hop_len = int(sample_rate * hop_ms / 1000.0)
    hamming = [0.54 - 0.46 * math.cos(2 * math.pi * n / (frame_len - 1)) for n in range(frame_len)]

    frames: list[tuple[float, float, bool]] = []
    pos = 0
    while pos + frame_len <= len(signal):
        windowed = [signal[pos + n] * hamming[n] for n in range(frame_len)]
        rms = math.sqrt(sum(x * x for x in windowed) / frame_len)
        t_start = pos / sample_rate
        frames.append((t_start, rms, rms >= energy_threshold))
        pos += hop_len
    return frames


def main() -> None:
    print("=" * 78)
    print("专题一 · S1 实验报告：数字音频采样、分帧 VAD 与梅尔频率压缩")
    print("=" * 78)

    # 1. 奈奎斯特采样边界演示
    print("\n[1. 采样率与奈奎斯特上限（为什么 8kHz 电话音频会丢高频辅音）]")
    for sr, scene in [(8000, "传统电话窄带"), (16000, "标准 ASR 宽带"), (24000, "主流 TTS/S2S"), (48000, "高清播客/音乐")]:
        nyquist = sr / 2
        keeps_fricative = "✓ 完整保留 5.5kHz 清擦音 (s/sh/f)" if nyquist > 5500 else "✗ 截断/混叠丢失 5.5kHz 高频辅音！"
        print(f"  {sr:>5d} Hz ({scene:<8}) -> 奈奎斯特上限 {nyquist:>7.0f} Hz | {keeps_fricative}")

    # 2. 分帧加窗 + 能量 VAD
    sig = synthesize_speech_clip(16000)
    frames = frame_and_vad(sig, sample_rate=16000)
    active = [f for f in frames if f[2]]
    print(f"\n[2. 0.5s 模拟语音分帧与能量 VAD（帧长 25ms / 帧移 10ms，共 {len(frames)} 帧）]")
    print(f"  检出有效人声帧 : {len(active)}/{len(frames)} 帧 | 语音起止区间: {active[0][0]:.2f}s ~ {active[-1][0] + 0.025:.2f}s")
    print("  能量包络示意   : " + "".join("█" if is_speech else "·" for _, _, is_speech in frames))

    # 3. 梅尔刻度非线性压缩
    print("\n[3. 赫兹 (Hz) → 梅尔 (Mel) 非线性压缩（人耳对低频更敏感）]")
    prev_mel = 0.0
    for hz in (500, 1000, 2000, 4000, 8000):
        mel = hz_to_mel(hz)
        print(f"  {hz:>5d} Hz -> {mel:>7.1f} Mel  (较上一档增幅: +{mel - prev_mel:>5.1f} Mel)")
        prev_mel = mel
    print("=" * 78)


if __name__ == "__main__":
    main()
