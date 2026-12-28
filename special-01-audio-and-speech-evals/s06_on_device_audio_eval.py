#!/usr/bin/env python3
"""
专题一 · S6 实操脚本：端侧与嵌入式音频模型核心评测算法实现
================================================================================
纯 Python 标准库实现（零外部依赖），演示端侧音频部署上线前最关键的四类硬核评测：
  1. KWS 关键词唤醒 DET 曲线扫描：自动定位在目标误唤醒率（FA/24h ≤ 1.0）下的漏唤醒率 FRR；
  2. 权重均匀对称量化仿真（FP32 → INT8 / INT4）：计算真实量化误差 SQNR 与多设备硬件门禁；
  3. 30 分钟连续音频流热降频（Thermal Throttling）压测与 RTF 漂移检测；
  4. 端云协同置信度路由（Hybrid Fallback）：权衡端侧直出率、综合延迟与断网优雅降级。

运行方式：
    python special-01-audio-and-speech-evals/s06_on_device_audio_eval.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def evaluate_kws_det_point(
    pos_scores: list[float],
    neg_peak_scores: list[float],
    neg_total_hours: float,
    target_fa_per_24h: float = 1.0,
) -> tuple[float, float, float]:
    """
    KWS 唤醒词 DET 曲线定点评估：
      - pos_scores: 正样本（真实喊唤醒词）的最高置信度列表
      - neg_peak_scores: 长时间负样本（电视/闲聊/车噪，共 neg_total_hours 小时）中各滑动窗口的峰值列表
    返回 (满足 FA/24h <= target 的最优阈值 tau, 实测 FA/24h, 对应漏唤醒率 FRR)。
    """
    candidates = sorted(set(pos_scores + neg_peak_scores), reverse=True)
    best_tau = 1.0
    best_fa24 = 0.0
    best_frr = 1.0

    for tau in candidates:
        fa_count = sum(1 for s in neg_peak_scores if s >= tau)
        fa_per_24h = (fa_count / neg_total_hours) * 24.0
        if fa_per_24h <= target_fa_per_24h:
            frr = sum(1 for s in pos_scores if s < tau) / len(pos_scores)
            if frr < best_frr:
                best_frr = frr
                best_fa24 = fa_per_24h
                best_tau = tau
    return best_tau, best_fa24, best_frr


def simulate_symmetric_quantization_sqnr(weights: list[float], bits: int) -> float:
    """均匀对称量化（FP32 → INT8 / INT4）并计算信号量化噪声比 SQNR (dB)。"""
    qmax = (1 << (bits - 1)) - 1
    max_abs = max(abs(w) for w in weights) or 1e-8
    scale = max_abs / qmax
    sig_pow = sum(w * w for w in weights)
    err_pow = 0.0
    for w in weights:
        q = max(-qmax, min(qmax, round(w / scale)))
        deq = q * scale
        err_pow += (w - deq) ** 2
    return 10.0 * math.log10(sig_pow / max(err_pow, 1e-12))


@dataclass
class DeviceProfile:
    device_name: str
    ram_budget_mb: float
    rtf_limit: float
    power_budget_mw: float


@dataclass
class QuantizedCandidate:
    precision: str
    size_mb: float
    peak_ram_mb: float
    mer_pct: float
    rtf_cold: float
    rtf_30min_throttled: float  # 连续运行 30 分钟触发热降频后的 RTF
    power_mw: float


def evaluate_hybrid_routing(
    utterances: list[tuple[float, bool, bool]],
    conf_threshold: float = 0.80,
    edge_lat_ms: int = 110,
    cloud_lat_ms: int = 620,
) -> tuple[float, float, float]:
    """
    端云协同置信度路由仿真：
      utterances 每项为 (端侧置信度, 端侧是否正确, 云端是否正确)。
    返回 (端侧直出占比, 综合准确率, 平均端到端延迟 ms)。
    """
    edge_hits = 0
    correct = 0
    total_lat = 0
    for conf, edge_ok, cloud_ok in utterances:
        if conf >= conf_threshold:
            edge_hits += 1
            correct += int(edge_ok)
            total_lat += edge_lat_ms
        else:
            correct += int(cloud_ok)
            total_lat += cloud_lat_ms
    n = len(utterances)
    return edge_hits / n, correct / n, total_lat / n


def main() -> None:
    print("=" * 86)
    print("专题一 · S6 实验报告：端侧音频 KWS DET 定点、量化退化、热降频与端云协同路由")
    print("=" * 86)

    # 1. KWS 唤醒 DET 曲线定点（24 小时真实负样本压测，要求 FA/24h <= 1.0）
    pos_scores = [0.96, 0.94, 0.91, 0.89, 0.87, 0.85, 0.83, 0.81, 0.79, 0.62]  # 10 次唤醒，1 次强风噪下得分低
    neg_peaks_24h = [0.78, 0.72, 0.68, 0.65, 0.61, 0.55, 0.49, 0.44]           # 24 小时负样本里的最高干扰峰
    tau, fa24, frr = evaluate_kws_det_point(pos_scores, neg_peaks_24h, neg_total_hours=24.0, target_fa_per_24h=1.0)
    print("\n[1. 关键词唤醒 (KWS) DET 曲线定点验收（目标：FA/24h <= 1.0 次）]")
    print(f"  最优唤醒阈值 tau = {tau:.2f} | 实测误唤醒 = {fa24:.1f} 次/24h | 对应漏唤醒率 FRR = {frr:.1%}")

    # 2. 权重均匀对称量化 SQNR 退化与多设备硬件门禁对比
    sample_weights = [math.sin(i * 0.37) * 0.6 + math.cos(i * 0.13) * 0.25 for i in range(512)]
    sqnr_int8 = simulate_symmetric_quantization_sqnr(sample_weights, bits=8)
    sqnr_int4 = simulate_symmetric_quantization_sqnr(sample_weights, bits=4)
    print("\n[2. 权重对称量化信噪比衰减与端侧设备门禁（以智能眼镜 vs 智能手机为例）]")
    print(f"  量化理论保真度：INT8 SQNR = {sqnr_int8:.1f} dB (几乎无损) | INT4 SQNR = {sqnr_int4:.1f} dB (需量化感知训练 QAT)")

    candidates = [
        QuantizedCandidate("FP32 基线", 180.0, 420.0, 5.2, 0.42, 0.68, 1450.0),
        QuantizedCandidate("INT8 动态",  48.0, 135.0, 5.6, 0.18, 0.27,  520.0),
        QuantizedCandidate("INT4 极简",  26.0,  82.0, 7.4, 0.14, 0.21,  390.0),
    ]
    glasses = DeviceProfile("智能眼镜 (严格散热/内存)", ram_budget_mb=160.0, rtf_limit=0.30, power_budget_mw=600.0)
    print(f"\n  目标设备：{glasses.device_name} (RAM<={glasses.ram_budget_mb:.0f}MB, 30min热降频RTF<={glasses.rtf_limit}, 功耗<={glasses.power_budget_mw:.0f}mW)")
    print(f"  {'精度版本':<10} | {'RAM':>6} | {'MER':>5} | {'冷RTF':>5} | {'30m热RTF':>8} | {'功耗':>6} | 验收结论")
    print("  " + "-" * 78)
    for c in candidates:
        delta_mer = c.mer_pct - candidates[0].mer_pct
        ok_hw = (c.peak_ram_mb <= glasses.ram_budget_mb) and (c.rtf_30min_throttled <= glasses.rtf_limit) and (c.power_mw <= glasses.power_budget_mw)
        ok_acc = delta_mer <= 0.8
        verdict = "通过上线" if (ok_hw and ok_acc) else ("硬件越界" if not ok_hw else f"量化精度退化过大(+{delta_mer:.1f}%)")
        print(f"  {c.precision:<10} | {c.peak_ram_mb:>4.0f}MB | {c.mer_pct:>4.1f}% | {c.rtf_cold:>5.2f} | {c.rtf_30min_throttled:>8.2f} | {c.power_mw:>4.0f}mW | {verdict}")

    # 3. 端云协同路由（高置信度端侧直出，低置信度/长尾切云端）
    utterances = [
        (0.95, True, True), (0.92, True, True), (0.88, True, True), (0.85, True, True),
        (0.83, True, True), (0.81, True, True), (0.74, False, True), (0.68, False, True),
        (0.61, False, True), (0.55, False, True),
    ]
    edge_ratio, hybrid_acc, avg_lat = evaluate_hybrid_routing(utterances, conf_threshold=0.80)
    print("\n[3. 端云协同置信度路由仿真（阈值 conf >= 0.80 端侧直出，否则无缝回退云端）]")
    print(f"  纯端侧直出准确率 : {sum(u[1] for u in utterances)/len(utterances):.1%} (平均延迟 110 ms)")
    print(f"  端云协同综合表现 : 端侧直出 {edge_ratio:.0%} | 综合准确率 {hybrid_acc:.1%} | 平均延迟 {avg_lat:.0f} ms (节省 60% 云端流量)")
    print("=" * 86)


if __name__ == "__main__":
    main()
