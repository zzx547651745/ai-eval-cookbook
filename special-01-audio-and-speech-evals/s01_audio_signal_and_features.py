#!/usr/bin/env python3
"""
专题一 · S1 实操脚本：数字声学 DSP 全链路与神经音频 RVQ 量化底层实现
================================================================================
纯 Python 标准库实现（零外部依赖），完整演示从物理声波到神经网络输入特征的每一步数学实现：
  1. 采样率与奈奎斯特定理 + PCM 位深理论量化信噪比（SQNR = 6.02B + 1.76 dB）；
  2. 预加重（Pre-emphasis）、分帧加汉明窗、短时能量 VAD 与实测信噪比（SNR）计算；
  3. 真实 DFT 功率谱 → 三角梅尔滤波器组（Mel Filterbank）→ Log-Mel 频谱 → DCT-II 提取 MFCC；
  4. 残差向量量化（RVQ）多码本逐层逼近演示：量化误差（MSE）衰减与音频 Token 码率核算。

运行方式：
    python special-01-audio-and-speech-evals/s01_audio_signal_and_features.py
"""
from __future__ import annotations

import math


def hz_to_mel(hz: float) -> float:
    """将物理频率 (Hz) 映射为人耳感知的梅尔刻度 (Mel)。"""
    return 2595.0 * math.log10(1.0 + hz / 700.0)


def mel_to_hz(mel: float) -> float:
    """将梅尔刻度逆映射回物理频率 (Hz)。"""
    return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)


def synthesize_speech_clip(sample_rate: int = 16000) -> list[float]:
    """合成 0.5 秒模拟音频：0.0-0.1s 底噪、0.1-0.35s 元音共振峰+高频清擦音、0.35-0.5s 底噪。"""
    n_samples = int(sample_rate * 0.5)
    signal: list[float] = []
    for i in range(n_samples):
        t = i / sample_rate
        noise = 0.008 * math.sin(2 * math.pi * 60 * t) + 0.004 * math.cos(2 * math.pi * 173 * t)
        if 0.10 <= t < 0.35:
            # 基频 220Hz + 第一/二共振峰 880Hz/2400Hz + 高频清擦音 5500Hz
            speech = (
                0.50 * math.sin(2 * math.pi * 220 * t)
                + 0.25 * math.sin(2 * math.pi * 880 * t)
                + 0.12 * math.sin(2 * math.pi * 2400 * t)
                + 0.10 * math.sin(2 * math.pi * 5500 * t)
            )
            signal.append(speech + noise)
        else:
            signal.append(noise)
    return signal


def pre_emphasis(signal: list[float], coeff: float = 0.97) -> list[float]:
    """一阶高通预加重滤波器：y[n] = x[n] - alpha * x[n-1]，补偿高频能量衰减。"""
    if not signal:
        return []
    return [signal[0]] + [signal[i] - coeff * signal[i - 1] for i in range(1, len(signal))]


def dft_power_spectrum(frame: list[float], n_fft: int = 256) -> list[float]:
    """计算单帧实信号的 DFT 功率谱 |X[k]|^2 / N_fft（仅取前 N_fft//2 + 1 个非负频点）。"""
    padded = frame[:n_fft] + [0.0] * max(0, n_fft - len(frame))
    half = n_fft // 2 + 1
    power: list[float] = []
    for k in range(half):
        re_sum = 0.0
        im_sum = 0.0
        angle_step = -2.0 * math.pi * k / n_fft
        for n, x in enumerate(padded):
            ang = angle_step * n
            re_sum += x * math.cos(ang)
            im_sum += x * math.sin(ang)
        power.append((re_sum * re_sum + im_sum * im_sum) / n_fft)
    return power


def build_mel_filterbank(sample_rate: int, n_fft: int, n_mels: int = 8) -> list[list[float]]:
    """构造三角梅尔滤波器组矩阵 [n_mels x (n_fft//2 + 1)]。"""
    low_mel = hz_to_mel(0.0)
    high_mel = hz_to_mel(sample_rate / 2.0)
    mel_points = [low_mel + i * (high_mel - low_mel) / (n_mels + 1) for i in range(n_mels + 2)]
    hz_points = [mel_to_hz(m) for m in mel_points]
    bin_points = [int(math.floor((n_fft + 1) * hz / sample_rate)) for hz in hz_points]

    half = n_fft // 2 + 1
    fbank = [[0.0] * half for _ in range(n_mels)]
    for m in range(1, n_mels + 1):
        left, center, right = bin_points[m - 1], bin_points[m], bin_points[m + 1]
        for k in range(left, center):
            if center > left:
                fbank[m - 1][k] = (k - left) / (center - left)
        for k in range(center, right):
            if right > center:
                fbank[m - 1][k] = (right - k) / (right - center)
    return fbank


def compute_log_mel_and_mfcc(
    frame: list[float], sample_rate: int = 16000, n_fft: int = 256, n_mels: int = 8, n_mfcc: int = 5
) -> tuple[list[float], list[float]]:
    """完整特征链路：加汉明窗 → DFT 功率谱 → 梅尔三角滤波 → 取对数 Log-Mel → DCT-II 得 MFCC。"""
    n = len(frame)
    windowed = [frame[i] * (0.54 - 0.46 * math.cos(2 * math.pi * i / (n - 1))) for i in range(n)]
    power = dft_power_spectrum(windowed, n_fft=n_fft)
    fbank = build_mel_filterbank(sample_rate, n_fft=n_fft, n_mels=n_mels)

    log_mel: list[float] = []
    for filt in fbank:
        energy = sum(p * w for p, w in zip(power, filt))
        log_mel.append(math.log(max(energy, 1e-12)))

    # DCT-II：去相关并压缩为低维倒谱系数 MFCC
    mfcc: list[float] = []
    for c in range(n_mfcc):
        val = sum(log_mel[m] * math.cos(math.pi * c * (m + 0.5) / n_mels) for m in range(n_mels))
        mfcc.append(val)
    return log_mel, mfcc


def simulate_rvq(target_vec: list[float], n_layers: int = 4) -> list[tuple[int, float]]:
    """
    残差向量量化（RVQ）原理演示：
    每一层码本仅量化上一层留下的“残差向量”，逐层逼近原始声学连续隐向量。
    """
    # 教学用每层正交小码本（真实 EnCodec / Mimi 每层有 K=1024 或 2048 个聚类中心）
    codebooks = [
        [[1.0, 0.0, 0.0, 0.0], [0.5, 0.5, 0.0, 0.0], [0.8, 0.4, -0.2, 0.1]],
        [[0.0, 0.2, -0.2, 0.0], [0.1, -0.1, 0.3, -0.2], [-0.1, 0.15, -0.15, 0.2]],
        [[0.05, -0.05, 0.05, -0.05], [-0.04, 0.02, -0.03, 0.05], [0.02, 0.04, 0.01, -0.02]],
        [[0.01, 0.01, -0.01, 0.01], [-0.01, 0.02, 0.01, -0.01], [0.02, -0.01, 0.0, 0.01]],
    ]
    residual = list(target_vec)
    reconstructed = [0.0] * len(target_vec)
    history: list[tuple[int, float]] = []

    for layer in range(n_layers):
        cb = codebooks[layer]
        best_idx = min(range(len(cb)), key=lambda idx: sum((r - c) ** 2 for r, c in zip(residual, cb[idx])))
        chosen = cb[best_idx]
        reconstructed = [rec + c for rec, c in zip(reconstructed, chosen)]
        residual = [r - c for r, c in zip(residual, chosen)]
        mse = sum((t - rec) ** 2 for t, rec in zip(target_vec, reconstructed)) / len(target_vec)
        history.append((best_idx, mse))
    return history


def main() -> None:
    print("=" * 84)
    print("专题一 · S1 实验报告：数字声学 DSP 全链路（采样/预加重/Log-Mel/MFCC）与 RVQ 量化")
    print("=" * 84)

    # 1. 采样率奈奎斯特上限 & PCM 量化信噪比
    print("\n[1. 采样率奈奎斯特边界与 PCM 位深理论信噪比 (SQNR = 6.02B + 1.76 dB)]")
    for sr, bits, scene in [
        (8000, 8, "传统电话窄带 (G.711)"),
        (16000, 16, "标准 ASR 宽带 PCM"),
        (24000, 16, "主流 TTS / 全双工 S2S"),
        (48000, 24, "录音棚高清母带"),
    ]:
        sqnr = 6.02 * bits + 1.76
        fricative = "✓ 保留 5.5kHz 清擦音" if sr / 2 > 5500 else "✗ 混叠/截断 5.5kHz 辅音"
        print(f"  {sr:>5d}Hz / {bits:>2d}-bit ({scene:<18}) | 上限 {sr/2:>6.0f}Hz | SQNR {sqnr:>5.1f} dB | {fricative}")

    # 2. 预加重 + 分帧能量 VAD + 实测 SNR
    raw_sig = synthesize_speech_clip(16000)
    emph_sig = pre_emphasis(raw_sig, coeff=0.97)
    speech_part = raw_sig[1600:5600]
    noise_part = raw_sig[:1600]
    p_speech = sum(x * x for x in speech_part) / len(speech_part)
    p_noise = sum(x * x for x in noise_part) / len(noise_part)
    snr_db = 10.0 * math.log10(p_speech / max(p_noise, 1e-12))
    print(f"\n[2. 语音段 vs 底噪段实测信噪比与预加重]")
    print(f"  语音平均功率: {p_speech:.5f} | 底噪平均功率: {p_noise:.6f} | 实测 SNR = {snr_db:.1f} dB")

    # 3. 真实 DFT -> Mel Filterbank -> Log-Mel -> DCT-II MFCC
    mid_frame = emph_sig[2400 : 2400 + 256]  # 位于有效语音段中段的一帧 (16ms)
    log_mel, mfcc = compute_log_mel_and_mfcc(mid_frame, sample_rate=16000, n_fft=256, n_mels=8, n_mfcc=5)
    print("\n[3. 单帧语音真实特征提取：预加重 → 汉明窗 → DFT → 8 维 Log-Mel → 5 维 MFCC]")
    print("  8 维 Log-Mel 能量 : " + ", ".join(f"{v:+.2f}" for v in log_mel))
    print("  5 维 MFCC (DCT-II): " + ", ".join(f"{v:+.2f}" for v in mfcc))

    # 4. 神经音频编解码器 RVQ 残差量化与码率计算
    target_latent = [0.87, 0.46, -0.33, 0.25]
    rvq_hist = simulate_rvq(target_latent, n_layers=4)
    fps, num_q, codebook_size = 50, 8, 1024
    bitrate_kbps = fps * num_q * math.log2(codebook_size) / 1000.0
    print("\n[4. 神经音频编解码器 RVQ 逐层残差量化与码率核算]")
    for layer, (code_idx, mse) in enumerate(rvq_hist, start=1):
        role = "语义骨架 (粗粒度)" if layer == 1 else f"残差声学细节 Layer-{layer}"
        print(f"  Layer {layer} ({role:<16}) -> 命中码字 #{code_idx} | 重建 MSE = {mse:.6f}")
    print(f"  典型工业码率示例 ({fps}Hz × {num_q} 码本 × log2({codebook_size}) bit) = {bitrate_kbps:.1f} kbps")
    print("=" * 84)


if __name__ == "__main__":
    main()
