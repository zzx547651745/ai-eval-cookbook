#!/usr/bin/env python3
"""
专题一 · S7 实操脚本：广义音频事件检测（SED mAP/IoU）与音乐生成（FAD / CLAP）核心算法实现
==================================================================================================
纯 Python 标准库实现（零外部依赖），演示非纯语音音频模型评测的三大底层算法：
  1. 多标签声音事件检测（SED / Audio Tagging）：按置信度降序精确计算每类 AP 与宏观 mAP；
  2. 帧级/时间段声音事件定位：基于时间区间交并比（Temporal IoU >= 0.5）计算事件级 F1；
  3. 文本生成音乐与音效（Text-to-Music / SFX）：
     - 嵌入空间 Fréchet Audio Distance (FAD) 分布距离计算；
     - 文本-音频跨模态对齐分 CLAP Cosine Score 计算。

运行方式：
    python special-01-audio-and-speech-evals/s07_general_audio_and_music_eval.py
"""
from __future__ import annotations

import math


def compute_average_precision(y_true: list[int], y_score: list[float]) -> float:
    """精确计算单类别 Precision-Recall 曲线下面积（AP，AudioSet mAP 核心算子）。"""
    pairs = sorted(zip(y_score, y_true), key=lambda x: x[0], reverse=True)
    total_pos = sum(y_true)
    if total_pos == 0:
        return 0.0
    tp = 0
    ap_sum = 0.0
    for rank, (_, label) in enumerate(pairs, start=1):
        if label == 1:
            tp += 1
            ap_sum += tp / rank
    return ap_sum / total_pos


def temporal_iou(span_a: tuple[float, float], span_b: tuple[float, float]) -> float:
    """计算两个音频事件时间段 [start, end] 的交并比（Temporal IoU）。"""
    inter = max(0.0, min(span_a[1], span_b[1]) - max(span_a[0], span_b[0]))
    union = max(span_a[1], span_b[1]) - min(span_a[0], span_b[0])
    return 0.0 if union <= 0 else inter / union


def event_level_f1(
    ref_events: list[tuple[float, float]],
    hyp_events: list[tuple[float, float]],
    iou_threshold: float = 0.5,
) -> tuple[float, float, float]:
    """贪心一对一匹配时间事件段，返回 (Precision, Recall, Event-F1)。"""
    matched_ref: set[int] = set()
    tp = 0
    for h in hyp_events:
        best_idx = -1
        best_iou = 0.0
        for i, r in enumerate(ref_events):
            if i in matched_ref:
                continue
            ov = temporal_iou(r, h)
            if ov > best_iou:
                best_iou = ov
                best_idx = i
        if best_idx >= 0 and best_iou >= iou_threshold:
            matched_ref.add(best_idx)
            tp += 1
    prec = tp / len(hyp_events) if hyp_events else 0.0
    rec = tp / len(ref_events) if ref_events else 0.0
    f1 = 0.0 if (prec + rec) == 0 else 2 * prec * rec / (prec + rec)
    return prec, rec, f1


def compute_diag_fad(real_embs: list[list[float]], gen_embs: list[list[float]]) -> float:
    """
    Fréchet Audio Distance (FAD) 教学实现（各维度独立对角协方差情形）：
      FAD = ||mu_r - mu_g||^2 + sum_d (var_r[d] + var_g[d] - 2 * sqrt(var_r[d] * var_g[d]))
    越接近 0 表示生成音乐/音效的特征分布越贴近真实母带分布。
    """
    dim = len(real_embs[0])

    def _mean_var(embs: list[list[float]]) -> tuple[list[float], list[float]]:
        n = len(embs)
        mu = [sum(v[d] for v in embs) / n for d in range(dim)]
        var = [sum((v[d] - mu[d]) ** 2 for v in embs) / max(1, n - 1) for d in range(dim)]
        return mu, var

    mu_r, var_r = _mean_var(real_embs)
    mu_g, var_g = _mean_var(gen_embs)
    mean_diff_sq = sum((a - b) ** 2 for a, b in zip(mu_r, mu_g))
    cov_term = sum(vr + vg - 2.0 * math.sqrt(max(0.0, vr * vg)) for vr, vg in zip(var_r, var_g))
    return mean_diff_sq + cov_term


def cosine_sim(u: list[float], v: list[float]) -> float:
    dot = sum(a * b for a, b in zip(u, v))
    nu = math.sqrt(sum(a * a for a in u))
    nv = math.sqrt(sum(b * b for b in v))
    return 0.0 if nu == 0 or nv == 0 else dot / (nu * nv)


def main() -> None:
    print("=" * 86)
    print("专题一 · S7 实验报告：声音事件检测 (mAP / Event-F1) 与音乐生成 (FAD / CLAP)")
    print("=" * 86)

    # 1. 多标签声音事件检测 mAP（3 类高频/长尾安全与工业事件）
    sed_eval = {
        "警笛声 (Siren)":      ([1, 1, 0, 0, 1, 0], [0.95, 0.88, 0.40, 0.25, 0.72, 0.10]),
        "玻璃破碎 (Glass)":    ([0, 1, 0, 1, 0, 0], [0.35, 0.91, 0.60, 0.52, 0.20, 0.15]),
        "轴承异响 (Anomaly)":  ([1, 0, 1, 0, 0, 1], [0.92, 0.45, 0.83, 0.30, 0.22, 0.79]),
    }
    print("\n[1. 多标签音频分类 / 事件检测 (Clip-level AP & mAP)]")
    aps: list[float] = []
    for cls_name, (y_true, y_score) in sed_eval.items():
        ap = compute_average_precision(y_true, y_score)
        aps.append(ap)
        print(f"  {cls_name:<20} -> AP = {ap:.3f}")
    print(f"  全类别宏观 mAP         -> {sum(aps) / len(aps):.3f}")

    # 2. 时间段事件定位 Event-level F1 (Temporal IoU >= 0.5)
    ref_spans = [(1.0, 3.2), (6.0, 8.5), (12.0, 14.0)]
    hyp_spans = [(1.2, 3.0), (5.8, 7.1), (12.1, 13.8)]  # 第 2 段截断严重导致 IoU < 0.5
    p, r, f1 = event_level_f1(ref_spans, hyp_spans, iou_threshold=0.5)
    print("\n[2. 时间段事件定位 (Event-level Temporal IoU >= 0.5)]")
    print(f"  Precision = {p:.1%} | Recall = {r:.1%} | Event-F1 = {f1:.1%} (第 2 段因预测过短未达 IoU 门槛)")

    # 3. 文本生成音乐：FAD 分布距离 + CLAP 文本-音频对齐分
    real_music = [
        [1.02, 0.48, -0.31, 0.80], [0.95, 0.55, -0.25, 0.76],
        [1.08, 0.44, -0.36, 0.85], [0.99, 0.51, -0.29, 0.79],
    ]
    good_gen = [
        [1.00, 0.50, -0.30, 0.78], [0.96, 0.53, -0.27, 0.77],
        [1.05, 0.46, -0.34, 0.83], [0.98, 0.49, -0.28, 0.80],
    ]
    collapsed_gen = [
        [0.40, 0.10, 0.15, 0.25], [0.42, 0.11, 0.14, 0.26],
        [0.41, 0.09, 0.16, 0.24], [0.39, 0.10, 0.15, 0.25],
    ]
    fad_good = compute_diag_fad(real_music, good_gen)
    fad_bad = compute_diag_fad(real_music, collapsed_gen)

    prompt_vec = [0.85, 0.42, -0.25, 0.60]  # Prompt: "赛博朋克合成器电子乐，120 BPM"
    clap_good = cosine_sim(prompt_vec, [0.83, 0.40, -0.22, 0.58])
    clap_bad = cosine_sim(prompt_vec, [0.20, -0.50, 0.65, 0.15])

    print("\n[3. 音乐与音效生成评测：FAD 分布距离（越低越好）+ CLAP 语义对齐（越高越好）]")
    print(f"  高保真生成模型 A : FAD = {fad_good:>6.4f} | CLAP Score = {clap_good:.3f}  (贴近母带分布且忠实 Prompt)")
    print(f"  失真/跑题模型 B : FAD = {fad_bad:>6.4f} | CLAP Score = {clap_bad:.3f}  (分布坍塌且风格严重跑偏)")
    print("=" * 86)


if __name__ == "__main__":
    main()
