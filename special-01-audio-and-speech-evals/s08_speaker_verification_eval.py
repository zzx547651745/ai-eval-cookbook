#!/usr/bin/env python3
"""
专题一 · S8 实操脚本：声纹对比（SV）、AS-Norm 校准、EER/minDCF 与联合防伪 SASV 核心实现
==================================================================================================
纯 Python 标准库实现（零外部依赖），完整演示工业级声纹方案与评测算法：
  1. 原始余弦相似度 vs AS-Norm（Cohort Top-K Z-Score 对称校准）：直观演示消除跨信道基线漂移；
  2. 1:1 声纹确认（SV）三大核心指标：精确扫描 EER、NIST 标准 minDCF (P_target=0.01) 与定点 FRR@FAR<=5%；
  3. 1:N 开放集声纹检索（Open-Set SID）：Rank-1 准确率 + 库外陌生人拒识率；
  4. 联合防伪声纹评测（SASV-EER）：对比“无防伪声纹系统”在遭遇克隆伪造音时 EER 如何暴涨，以及融合反欺骗后的修复效果。

运行方式：
    python special-01-audio-and-speech-evals/s08_speaker_verification_eval.py
"""
from __future__ import annotations

import math


def cosine_sim(u: list[float], v: list[float]) -> float:
    dot = sum(a * b for a, b in zip(u, v))
    nu = math.sqrt(sum(a * a for a in u))
    nv = math.sqrt(sum(b * b for b in v))
    return 0.0 if nu == 0 or nv == 0 else dot / (nu * nv)


def as_norm_score(
    enroll_vec: list[float],
    trial_vec: list[float],
    cohort_vecs: list[list[float]],
    top_k: int = 4,
) -> tuple[float, float]:
    """
    AS-Norm（Adaptive Symmetric Score Normalization）：
      取注册向量与测试向量分别对冒认库（Cohort）得分最高的 Top-K 个分值计算均值与标准差，
      消除不同说话人或跨信道（手机 vs 电话）造成的相似度基线漂移。
    """
    raw = cosine_sim(enroll_vec, trial_vec)

    def _mean_std_top_k(vec: list[float]) -> tuple[float, float]:
        scores = sorted((cosine_sim(vec, c) for c in cohort_vecs), reverse=True)[:top_k]
        mu = sum(scores) / len(scores)
        var = sum((x - mu) ** 2 for x in scores) / max(1, len(scores))
        return mu, math.sqrt(var) or 1e-6

    mu_e, std_e = _mean_std_top_k(enroll_vec)
    mu_t, std_t = _mean_std_top_k(trial_vec)
    normed = 0.5 * ((raw - mu_e) / std_e + (raw - mu_t) / std_t)
    return raw, normed


def evaluate_sv_metrics(
    target_scores: list[float],
    nontarget_scores: list[float],
    p_target: float = 0.01,
    c_miss: float = 1.0,
    c_fa: float = 1.0,
    max_far_point: float = 0.05,
) -> dict[str, float]:
    """
    计算 1:1 声纹确认三大标准指标：
      - EER (Equal Error Rate) 及最优阈值 tau_eer
      - NIST 归一化 minDCF（默认 P_target = 0.01，严惩错误接受冒充者）
      - 定点 FRR @ FAR <= max_far_point
    """
    thresholds = sorted(set(target_scores + nontarget_scores))
    best_eer, tau_eer, min_gap = 1.0, 0.0, float("inf")
    c_default = min(c_miss * p_target, c_fa * (1.0 - p_target))
    best_min_dcf = float("inf")
    best_frr_at_far = 1.0

    for tau in thresholds:
        far = sum(1 for s in nontarget_scores if s >= tau) / len(nontarget_scores)
        frr = sum(1 for s in target_scores if s < tau) / len(target_scores)
        if abs(far - frr) < min_gap:
            min_gap = abs(far - frr)
            best_eer = (far + frr) / 2.0
            tau_eer = tau
        dcf = (c_miss * p_target * frr + c_fa * (1.0 - p_target) * far) / c_default
        if dcf < best_min_dcf:
            best_min_dcf = dcf
        if far <= max_far_point and frr < best_frr_at_far:
            best_frr_at_far = frr

    return {
        "eer": best_eer,
        "tau_eer": tau_eer,
        "min_dcf": best_min_dcf,
        "frr_at_far": best_frr_at_far,
    }


def evaluate_open_set_sid(
    gallery: dict[str, list[float]],
    queries: list[tuple[str | None, list[float]]],
    reject_threshold: float = 0.72,
) -> tuple[float, float]:
    """
    1:N 开放集声纹检索（Open-Set Speaker Identification）：
      - 已知库内人员（label != None）：计算 Rank-1 准确命中率
      - 库外陌生人（label is None）：计算正确拒识率（不得强行匹配成 Top-1）
    """
    known_total = known_hit = 0
    unknown_total = unknown_rej = 0
    for true_spk, q_vec in queries:
        best_spk, best_sim = max(
            ((spk, cosine_sim(q_vec, g_vec)) for spk, g_vec in gallery.items()),
            key=lambda x: x[1],
        )
        pred = best_spk if best_sim >= reject_threshold else None
        if true_spk is not None:
            known_total += 1
            known_hit += int(pred == true_spk)
        else:
            unknown_total += 1
            unknown_rej += int(pred is None)
    return known_hit / known_total, unknown_rej / unknown_total


def main() -> None:
    print("=" * 86)
    print("专题一 · S8 实验报告：声纹对比 (SV)、AS-Norm 校准、EER/minDCF 与联合防伪 SASV")
    print("=" * 86)

    # 1. AS-Norm 分数校准演示
    cohort = [
        [0.10, 0.90, 0.20, -0.30], [0.25, -0.80, 0.40, 0.15],
        [-0.70, 0.20, 0.60, 0.30], [0.40, 0.30, -0.75, 0.20],
        [-0.30, -0.40, -0.20, 0.85], [0.55, 0.10, 0.50, -0.60],
    ]
    alice_enroll = [0.85, 0.25, 0.35, -0.15]
    alice_phone_trial = [0.76, 0.32, 0.42, -0.10]   # 同人跨信道（电话录音）
    impostor_trial = [0.45, 0.40, 0.20, -0.45]      # 声音略相近的冒充者
    raw_t, norm_t = as_norm_score(alice_enroll, alice_phone_trial, cohort)
    raw_n, norm_n = as_norm_score(alice_enroll, impostor_trial, cohort)
    print("\n[1. 原始余弦相似度 vs AS-Norm 跨信道分数校准]")
    print(f"  本人跨信道对 (Target)     : Cosine = {raw_t:.3f} -> AS-Norm Z-score = {norm_t:+.2f}")
    print(f"  困难冒充者对 (Non-target) : Cosine = {raw_n:.3f} -> AS-Norm Z-score = {norm_n:+.2f}  (区分间隔显著拉大)")

    # 2. 1:1 声纹确认核心指标：EER / minDCF / 定点 FRR
    target_sv = [0.89, 0.86, 0.84, 0.81, 0.78, 0.76, 0.74, 0.71, 0.68, 0.62]
    impostor_sv = [0.18, 0.24, 0.31, 0.36, 0.41, 0.46, 0.52, 0.57, 0.61, 0.66]
    sv_res = evaluate_sv_metrics(target_sv, impostor_sv, p_target=0.01, max_far_point=0.05)
    print("\n[2. 1:1 声纹确认 (SV) 核心评测指标（纯真人冒充负样本）]")
    print(f"  等错误率 EER              : {sv_res['eer']:>6.1%}  (均衡阈值 tau = {sv_res['tau_eer']:.2f})")
    print(f"  NIST minDCF (P_tgt=0.01)  : {sv_res['min_dcf']:>6.3f}  (金融高安全加权代价)")
    print(f"  高安全定点 FRR @ FAR<=5%  : {sv_res['frr_at_far']:>6.1%}")

    # 3. 联合防伪声纹评测（SASV-EER）：混入声音克隆伪造样本后的攻防对比
    spoof_sv_only = [0.79, 0.82, 0.85, 0.77, 0.81]  # 克隆音在纯 SV 模型上骗出极高相似度！
    spoof_with_cm = [0.22, 0.29, 0.35, 0.18, 0.31]  # 融合反欺骗 CM 模块后，克隆音得分被强力压低
    sasv_no_cm = evaluate_sv_metrics(target_sv, impostor_sv + spoof_sv_only)
    sasv_fused = evaluate_sv_metrics(target_sv, impostor_sv + spoof_with_cm)
    print("\n[3. 联合防伪声纹评测 (SASV-EER)：遭遇 3 秒声音克隆攻击的攻防对比]")
    print(f"  仅用声纹模型 (无防伪 CM)  : SASV-EER = {sasv_no_cm['eer']:>5.1%}  <-- 被克隆音轻松击穿！")
    print(f"  声纹 + 反欺骗融合 (SASV)  : SASV-EER = {sasv_fused['eer']:>5.1%}  <-- 恢复高安全防线")

    # 4. 1:N 开放集声纹检索（Open-Set SID）
    gallery = {
        "Alice": [0.90, 0.20, 0.30, -0.10],
        "Bob":   [-0.15, 0.88, -0.25, 0.30],
        "Carol": [0.20, -0.30, 0.86, 0.25],
    }
    queries = [
        ("Alice", [0.87, 0.22, 0.34, -0.08]),
        ("Bob",   [-0.12, 0.85, -0.20, 0.34]),
        (None,    [0.10, 0.15, -0.10, -0.92]),  # 库外陌生人
        (None,    [-0.85, -0.10, 0.20, 0.30]),  # 库外陌生人
    ]
    rank1_acc, unknown_rej = evaluate_open_set_sid(gallery, queries, reject_threshold=0.72)
    print("\n[4. 1:N 开放集声纹检索 (Open-Set SID，拒识阈值 = 0.72)]")
    print(f"  库内人员 Rank-1 命中率 : {rank1_acc:.1%} | 库外陌生人正确拒识率 : {unknown_rej:.1%}")
    print("=" * 86)


if __name__ == "__main__":
    main()
