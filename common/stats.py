"""Zero-dependency statistical utilities for AI evaluations.

Covers:
- Wilson 95% confidence intervals
- Theoretical & unbiased finite-sample pass@k / pass^k (Codex & tau-bench)
- Exact McNemar test, paired bootstrap test, directional verdict & non-inferiority check
- Sample size estimation via standard-library NormalDist
- LLM Judge calibration metrics (TPR/TNR with Wilson CI, Cohen's kappa, Rogan-Gladen correction)
- Slice evaluation & regression diff (fixed / regressed / persistent failures)

References:
- Evan Miller (Anthropic), "Adding Error Bars to Evals" (arXiv:2411.00640)
- Shunyu Yao et al., "tau-bench" (arXiv:2406.12045)
- Mark Chen et al., "Evaluating Large Language Models Trained on Code" (arXiv:2107.03374)
- Rogan & Gladen (1978), "Estimating Prevalence from the Results of a Screening Test"
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from statistics import NormalDist
from typing import Any, Sequence


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    """Return (point_estimate, lower, upper) using the Wilson score interval."""
    if total <= 0:
        return (0.0, 0.0, 0.0)
    if successes < 0 or successes > total:
        raise ValueError(f"successes ({successes}) must be within [0, {total}].")
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (p, max(0.0, center - margin), min(1.0, center + margin))


def pass_at_k_theoretical(p: float, k: int) -> float:
    """Theoretical pass@k = 1 - (1 - p)^k assuming known i.i.d. success rate p."""
    if k <= 0:
        return 0.0
    p_clamped = max(0.0, min(1.0, p))
    return 1.0 - (1.0 - p_clamped) ** k


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased estimator of pass@k: probability at least 1 of k trials succeeds."""
    if k <= 0 or n <= 0 or c <= 0:
        return 0.0
    if k > n:
        raise ValueError(f"k ({k}) cannot exceed total trials n ({n}).")
    if c > n:
        raise ValueError(f"c ({c}) cannot exceed total trials n ({n}).")
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_pow_k(p: float, k: int) -> float:
    """Theoretical pass^k = p^k assuming known i.i.d. success rate p.

    Note: For empirical estimation from n trials with c successes on a single task,
    use `pass_pow_k_unbiased(n, c, k)` instead of plugging in c / n.
    """
    if k <= 0:
        return 1.0
    return max(0.0, min(1.0, p)) ** k


def pass_pow_k_unbiased(n: int, c: int, k: int) -> float:
    """Unbiased estimator of pass^k from tau-bench: C(c, k) / C(n, k)."""
    if k <= 0:
        return 1.0
    if n <= 0 or c <= 0:
        return 0.0
    if k > n:
        raise ValueError(f"k ({k}) cannot exceed total trials n ({n}).")
    if c > n:
        raise ValueError(f"c ({c}) cannot exceed total trials n ({n}).")
    if c < k:
        return 0.0
    return math.comb(c, k) / math.comb(n, k)


def estimate_min_sample_size(
    p0: float,
    delta: float,
    alpha: float = 0.05,
    power: float = 0.80,
) -> int:
    """Normal-approximation minimum per-group N for two-sided independent proportion test.

    Paired tests on identical prompts typically require 30%-60% fewer samples
    depending on positive cross-model correlation.
    """
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1).")
    if not (0.0 < power < 1.0):
        raise ValueError("power must be in (0, 1).")
    if abs(delta) < 1e-9:
        return 0

    std_norm = NormalDist()
    z_alpha = std_norm.inv_cdf(1.0 - alpha / 2.0)
    z_beta = std_norm.inv_cdf(power)
    p1 = min(0.999, max(0.001, p0 + delta))
    p_bar = (p0 + p1) / 2.0
    numerator = z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_beta * math.sqrt(
        p0 * (1.0 - p0) + p1 * (1.0 - p1)
    )
    return math.ceil((numerator / abs(delta)) ** 2)


def mcnemar_exact_pvalue(scores_a: Sequence[int], scores_b: Sequence[int]) -> float:
    """Two-sided exact McNemar test p-value for paired binary evaluation results (0/1)."""
    if len(scores_a) != len(scores_b):
        raise ValueError("Paired sequences must have identical length.")
    b01 = sum(1 for a, b in zip(scores_a, scores_b) if a == 0 and b == 1)
    b10 = sum(1 for a, b in zip(scores_a, scores_b) if a == 1 and b == 0)
    n = b01 + b10
    if n == 0:
        return 1.0
    k = min(b01, b10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def paired_bootstrap_pvalue(
    scores_a: Sequence[float],
    scores_b: Sequence[float],
    n_resamples: int = 5000,
    seed: int = 42,
) -> tuple[float, float]:
    """Return (mean_diff_b_minus_a, two_sided_pvalue) via paired bootstrap resampling."""
    if len(scores_a) != len(scores_b) or not scores_a:
        raise ValueError("Paired sequences must be non-empty and identical in length.")
    diffs = [b - a for a, b in zip(scores_a, scores_b)]
    n = len(diffs)
    obs = sum(diffs) / n
    centered = [d - obs for d in diffs]
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_resamples):
        sample_mean = sum(rng.choice(centered) for _ in range(n)) / n
        if abs(sample_mean) >= abs(obs) - 1e-12:
            extreme += 1
    return (obs, (extreme + 1) / (n_resamples + 1))


def paired_diff_bootstrap_ci(
    scores_a: Sequence[float],
    scores_b: Sequence[float],
    confidence: float = 0.95,
    n_resamples: int = 5000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Return (mean_diff, ci_lower, ci_upper) for paired difference B - A."""
    if len(scores_a) != len(scores_b) or not scores_a:
        raise ValueError("Paired sequences must be non-empty and identical in length.")
    if not (0.0 < confidence < 1.0):
        raise ValueError("confidence must be in (0, 1).")
    diffs = [b - a for a, b in zip(scores_a, scores_b)]
    n = len(diffs)
    obs = sum(diffs) / n
    rng = random.Random(seed)
    boot_means = sorted(sum(rng.choice(diffs) for _ in range(n)) / n for _ in range(n_resamples))
    alpha = 1.0 - confidence
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    return (obs, boot_means[lo_idx], boot_means[hi_idx])


def classify_paired_comparison(
    scores_a: Sequence[int],
    scores_b: Sequence[int],
    alpha: float = 0.05,
    non_inferiority_margin: float | None = None,
    n_resamples: int = 5000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run directional paired statistical test with optional non-inferiority check.

    Status values:
    - "SIGNIFICANT_IMPROVEMENT": p < alpha and diff > 0
    - "SIGNIFICANT_REGRESSION":  p < alpha and diff < 0
    - "INCONCLUSIVE":            p >= alpha (insufficient evidence to confirm difference)
    """
    n = len(scores_a)
    if n == 0 or len(scores_b) != n:
        raise ValueError("Paired sequences must be non-empty and identical in length.")

    pa, loa, hia = wilson_ci(sum(scores_a), n)
    pb, lob, hib = wilson_ci(sum(scores_b), n)
    b01 = sum(1 for a, b in zip(scores_a, scores_b) if a == 0 and b == 1)
    b10 = sum(1 for a, b in zip(scores_a, scores_b) if a == 1 and b == 0)
    p_mc = mcnemar_exact_pvalue(scores_a, scores_b)
    diff, p_boot = paired_bootstrap_pvalue(scores_a, scores_b, n_resamples=n_resamples, seed=seed)
    _, diff_lo, diff_hi = paired_diff_bootstrap_ci(
        scores_a, scores_b, confidence=1.0 - alpha, n_resamples=n_resamples, seed=seed
    )

    if p_mc < alpha and diff > 0:
        status = "SIGNIFICANT_IMPROVEMENT"
        label = f"统计显著提升（p < {alpha:g}，B 显著优于 A）"
    elif p_mc < alpha and diff < 0:
        status = "SIGNIFICANT_REGRESSION"
        label = f"统计显著退化（p < {alpha:g}，B 显著差于 A，应阻断发布）"
    else:
        status = "INCONCLUSIVE"
        label = f"证据不足（p >= {alpha:g}，无法在当前样本量下确认真实差异）"

    non_inferior: bool | None = None
    if non_inferiority_margin is not None:
        if non_inferiority_margin < 0:
            raise ValueError("non_inferiority_margin should be a non-negative tolerance (e.g., 0.02).")
        # Conservative two-sided (1 - alpha) CI lower bound above -margin implies one-sided alpha/2 non-inferiority
        non_inferior = diff_lo >= -non_inferiority_margin

    return {
        "n": n,
        "rate_a": pa,
        "ci_a": (loa, hia),
        "rate_b": pb,
        "ci_b": (lob, hib),
        "diff": diff,
        "diff_ci": (diff_lo, diff_hi),
        "b01": b01,
        "b10": b10,
        "p_mcnemar": p_mc,
        "p_bootstrap": p_boot,
        "status": status,
        "label": label,
        "non_inferiority_margin": non_inferiority_margin,
        "non_inferior": non_inferior,
    }


def calibration_summary(
    human: Sequence[int],
    judge: Sequence[int],
    z: float = 1.959963984540054,
) -> dict[str, Any]:
    """Compute Judge calibration metrics including Wilson CIs for TPR and TNR."""
    if not human or len(human) != len(judge):
        raise ValueError("human and judge labels must be non-empty and identical in length.")

    tp = sum(1 for h, j in zip(human, judge) if h == 1 and j == 1)
    tn = sum(1 for h, j in zip(human, judge) if h == 0 and j == 0)
    fp = sum(1 for h, j in zip(human, judge) if h == 0 and j == 1)
    fn = sum(1 for h, j in zip(human, judge) if h == 1 and j == 0)

    n = len(human)
    pos_total = tp + fn
    neg_total = tn + fp
    tpr, tpr_lo, tpr_hi = wilson_ci(tp, pos_total, z=z) if pos_total else (0.0, 0.0, 0.0)
    tnr, tnr_lo, tnr_hi = wilson_ci(tn, neg_total, z=z) if neg_total else (0.0, 0.0, 0.0)
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (tn + fn) * (tn + fp)) / (n * n)
    kappa = (po - pe) / (1.0 - pe) if abs(1.0 - pe) > 1e-9 else 1.0

    return {
        "n": n,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "pos_total": pos_total,
        "neg_total": neg_total,
        "tpr": tpr,
        "tpr_ci": (tpr_lo, tpr_hi),
        "tnr": tnr,
        "tnr_ci": (tnr_lo, tnr_hi),
        "acc": po,
        "kappa": kappa,
    }


def rogan_gladen_corrected_rate(observed_pass_rate: float, tpr: float, tnr: float) -> float:
    """Estimate true pass rate from noisy judge pass rate using Rogan-Gladen correction."""
    denom = tpr + tnr - 1.0
    if denom <= 0.0:
        raise ValueError("Rogan-Gladen correction requires TPR + TNR > 1.0.")
    corrected = (observed_pass_rate + tnr - 1.0) / denom
    return max(0.0, min(1.0, corrected))


def regression_diff(
    scores_a: Sequence[int],
    scores_b: Sequence[int],
    case_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Classify paired binary outcomes into fixed, regressed, both_pass, both_fail."""
    if len(scores_a) != len(scores_b):
        raise ValueError("Paired sequences must have identical length.")
    ids = list(case_ids) if case_ids is not None else [f"CASE-{i + 1:03d}" for i in range(len(scores_a))]
    if len(ids) != len(scores_a):
        raise ValueError("case_ids length must match score sequences.")

    fixed: list[str] = []
    regressed: list[str] = []
    both_pass: list[str] = []
    both_fail: list[str] = []

    for cid, a, b in zip(ids, scores_a, scores_b):
        if a == 0 and b == 1:
            fixed.append(cid)
        elif a == 1 and b == 0:
            regressed.append(cid)
        elif a == 1 and b == 1:
            both_pass.append(cid)
        else:
            both_fail.append(cid)

    return {
        "total": len(ids),
        "fixed": fixed,
        "regressed": regressed,
        "both_pass": both_pass,
        "both_fail": both_fail,
    }


def slice_evaluation(
    rows: Sequence[dict[str, Any]],
    slice_key: str = "slice",
    a_key: str = "a",
    b_key: str = "b",
    regression_alert_pp: float = -0.05,
) -> list[dict[str, Any]]:
    """Compute per-slice pass rates, deltas, and regression alerts across business buckets."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(slice_key, "default"))].append(row)

    report: list[dict[str, Any]] = []
    for name, items in grouped.items():
        sa = [int(x[a_key]) for x in items]
        sb = [int(x[b_key]) for x in items]
        n = len(items)
        pa, _, _ = wilson_ci(sum(sa), n)
        pb, _, _ = wilson_ci(sum(sb), n)
        delta = pb - pa
        p_mc = mcnemar_exact_pvalue(sa, sb)
        report.append(
            {
                "slice": name,
                "n": n,
                "rate_a": pa,
                "rate_b": pb,
                "delta": delta,
                "p_mcnemar": p_mc,
                "regression_alert": delta <= regression_alert_pp,
            }
        )
    return report


def _demo() -> None:
    baseline = [1] * 40 + [0] * 10  # 80.0%
    candidate = [1] * 39 + [0] * 1 + [1] * 6 + [0] * 4  # 90.0%
    res = classify_paired_comparison(baseline, candidate, non_inferiority_margin=0.02)

    print("=== AI Eval Cookbook · Statistical Quick Demo (N=50) ===")
    print(f"Baseline : {res['rate_a']:.1%} (95% Wilson CI: [{res['ci_a'][0]:.1%}, {res['ci_a'][1]:.1%}])")
    print(f"Candidate: {res['rate_b']:.1%} (95% Wilson CI: [{res['ci_b'][0]:.1%}, {res['ci_b'][1]:.1%}])")
    print(
        f"Paired Diff (B - A): {res['diff']:+.1%} "
        f"(95% Bootstrap CI: [{res['diff_ci'][0]:+.1%}, {res['diff_ci'][1]:+.1%}])"
    )
    print(f"Exact McNemar p-value    : {res['p_mcnemar']:.4f}")
    print(f"Paired Bootstrap p-value : {res['p_bootstrap']:.4f}")
    print(f"Verdict                  : {res['label']}")
    print(
        f"Theoretical Reliability @ p=90%, k=5 -> "
        f"pass@5={pass_at_k_theoretical(0.90, 5):.3%} vs pass^5={pass_pow_k(0.90, 5):.1%}"
    )
    print(
        f"Empirical Unbiased @ n=5, c=4, k=3 -> "
        f"pass@3={pass_at_k(5, 4, 3):.1%} vs pass^3={pass_pow_k_unbiased(5, 4, 3):.1%}"
    )


if __name__ == "__main__":
    _demo()
