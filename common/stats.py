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
from fractions import Fraction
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
    """Return (mean_diff_b_minus_a, two_sided_pvalue) via paired sign-flip randomization.

    Uses exact enumeration when the number of non-zero paired differences k <= 12
    (or exact binomial sign test when all non-zero magnitudes are identical), so
    tiny samples (e.g., n=1) or zero-variance differences never fabricate small
    p-values from ``1 / (n_resamples + 1)``.
    """
    if len(scores_a) != len(scores_b) or not scores_a:
        raise ValueError("Paired sequences must be non-empty and identical in length.")
    diffs = [b - a for a, b in zip(scores_a, scores_b)]
    n = len(diffs)
    obs = sum(diffs) / n
    nz = [d for d in diffs if abs(d) > 1e-12]
    k = len(nz)
    if k == 0:
        return (0.0, 1.0)

    obs_sum = abs(sum(nz))
    if k <= 12:
        total = 1 << k
        extreme = 0
        for mask in range(total):
            s = 0.0
            for idx, val in enumerate(nz):
                s += val if ((mask >> idx) & 1) else -val
            if abs(s) >= obs_sum - 1e-12:
                extreme += 1
        return (obs, extreme / total)

    first_abs = abs(nz[0])
    if all(abs(abs(d) - first_abs) <= 1e-12 for d in nz):
        pos = sum(1 for d in nz if d > 0)
        m = min(pos, k - pos)
        tail = sum(math.comb(k, i) for i in range(m + 1)) / (2**k)
        return (obs, min(1.0, 2.0 * tail))

    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_resamples):
        s = sum(val if rng.getrandbits(1) else -val for val in nz)
        if abs(s) >= obs_sum - 1e-12:
            extreme += 1
    exact_floor = 2.0 / (2**k)
    return (obs, max(exact_floor, (extreme + 1) / (n_resamples + 1)))


def _tango_score_z(n: int, b01: int, b10: int, margin: float) -> float:
    """Tango (1998) paired score statistic for H0: p10 - p01 = margin."""
    d = margin
    if d >= 1.0:
        return -float("inf")
    if d <= -1.0:
        return float("inf")
    a_coef = 2.0 * n
    b_coef = -(b10 * (1.0 + d) + b01 * (1.0 - d) - 2.0 * n * d)
    c_coef = -b01 * d * (1.0 - d)
    disc = max(0.0, b_coef * b_coef - 4.0 * a_coef * c_coef)
    p01_hat = (-b_coef + math.sqrt(disc)) / (2.0 * a_coef)
    upper_p01 = max(0.0, (1.0 - abs(d)) / 2.0)
    p01_hat = max(0.0, min(upper_p01, p01_hat))
    var_h0 = n * (2.0 * p01_hat + d * (1.0 - d))
    if var_h0 <= 1e-15:
        return 0.0
    return (b10 - b01 - n * d) / math.sqrt(var_h0)


def tango_paired_diff_ci_lower(
    n: int,
    b01: int,
    b10: int,
    alpha: float = 0.05,
) -> float:
    """Conservative two-sided (1 - alpha) Tango (1998) score lower bound for (p01 - p10).

    Unlike naive bootstrap, this bound never collapses to 0.0 when ``b10 == 0``
    (zero observed regressions) or ``b01 + b10 == 0`` (all pairs tied).
    """
    if n <= 0:
        return -1.0
    z_crit = NormalDist().inv_cdf(1.0 - alpha / 2.0)
    if b01 == 0 and b10 == 0:
        _, _, zero_err_upper = wilson_ci(0, n, z=z_crit)
        return -zero_err_upper

    lo = max(-1.0, (b10 - b01) / n)
    hi = 1.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if _tango_score_z(n, b01, b10, mid) <= -z_crit:
            hi = mid
        else:
            lo = mid
    return -hi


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
    min_n_non_inferiority: int = 20,
    n_resamples: int = 5000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run directional paired statistical test with optional non-inferiority check.

    Status values:
    - "SIGNIFICANT_IMPROVEMENT": p < alpha and diff > 0
    - "SIGNIFICANT_REGRESSION":  p < alpha and diff < 0
    - "INCONCLUSIVE":            p >= alpha (insufficient evidence to confirm difference)

    Non-inferiority guardrails:
    - Never auto-approves when n < min_n_non_inferiority.
    - When paired differences have zero variance (b01 + b10 == 0), bootstrap CIs
      collapse to [0.0, 0.0]; a conservative Wilson upper bound on unobserved
      regressions (-wilson_ci(0, n)[2]) is used instead so tiny samples cannot
      pass non-inferiority by accident.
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

    ci_degenerate = (b01 + b10) == 0
    sparse_discordant = (b01 == 0) or (b10 == 0) or ((b01 + b10) < 5)
    tango_lo = tango_paired_diff_ci_lower(n, b01, b10, alpha=alpha)
    conservative_diff_lo = min(diff_lo, tango_lo)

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
    non_inferior_status: str | None = None
    if non_inferiority_margin is not None:
        if non_inferiority_margin < 0:
            raise ValueError("non_inferiority_margin should be a non-negative tolerance (e.g., 0.02).")
        if n < min_n_non_inferiority:
            non_inferior = False
            non_inferior_status = "INSUFFICIENT_SAMPLE"
        elif conservative_diff_lo >= -non_inferiority_margin:
            # Conservative two-sided (1 - alpha) bound (min of Bootstrap & Tango score)
            # staying above -margin implies one-sided alpha/2 non-inferiority without
            # sparse-discordant / zero-regression bootstrap collapse.
            non_inferior = True
            non_inferior_status = "PASS"
        elif ci_degenerate or (b10 == 0 and diff >= 0.0):
            non_inferior = False
            non_inferior_status = "INSUFFICIENT_SAMPLE"
        else:
            non_inferior = False
            non_inferior_status = "FAIL"

    return {
        "n": n,
        "rate_a": pa,
        "ci_a": (loa, hia),
        "rate_b": pb,
        "ci_b": (lob, hib),
        "diff": diff,
        "diff_ci": (diff_lo, diff_hi),
        "tango_diff_lo": tango_lo,
        "conservative_diff_lo": conservative_diff_lo,
        "ci_degenerate": ci_degenerate,
        "sparse_discordant": sparse_discordant,
        "b01": b01,
        "b10": b10,
        "p_mcnemar": p_mc,
        "p_bootstrap": p_boot,
        "status": status,
        "label": label,
        "non_inferiority_margin": non_inferiority_margin,
        "non_inferior": non_inferior,
        "non_inferior_status": non_inferior_status,
    }


def cluster_paired_comparison(
    task_scores_a: dict[str, Sequence[int]],
    task_scores_b: dict[str, Sequence[int]],
    alpha: float = 0.05,
    n_resamples: int = 5000,
    seed: int = 42,
    min_tasks: int = 6,
) -> dict[str, Any]:
    """Paired inference clustered at the task level (for multi-trial agent evaluations).

    Resamples tasks rather than flattening repeated trials into pseudo-independent
    pairs. When the number of independent tasks is below ``min_tasks`` or task-level
    variance is not estimable, avoids fabricating significance from resampling count
    and reports descriptive statistics / degenerate-interval flags honestly.
    """
    keys_a = set(task_scores_a.keys())
    keys_b = set(task_scores_b.keys())
    if not keys_a or keys_a != keys_b:
        raise ValueError("task_scores_a and task_scores_b must be non-empty and contain identical task IDs.")

    task_ids = sorted(keys_a)
    means_a: list[float] = []
    means_b: list[float] = []
    trials_a = 0
    trials_b = 0
    within_var_a: list[float] = []
    within_var_b: list[float] = []

    for tid in task_ids:
        sa = list(task_scores_a[tid])
        sb = list(task_scores_b[tid])
        if not sa or not sb:
            raise ValueError(f"Task {tid} has empty trial list.")
        trials_a += len(sa)
        trials_b += len(sb)
        ma = sum(sa) / len(sa)
        mb = sum(sb) / len(sb)
        means_a.append(ma)
        means_b.append(mb)
        within_var_a.append(ma * (1.0 - ma))
        within_var_b.append(mb * (1.0 - mb))

    n_tasks = len(task_ids)
    diffs = [mb - ma for ma, mb in zip(means_a, means_b)]
    diff = sum(diffs) / n_tasks
    mean_rate_a = sum(means_a) / n_tasks
    mean_rate_b = sum(means_b) / n_tasks

    if n_tasks < max(2, min_tasks):
        return {
            "n_tasks": n_tasks,
            "n_trials_a": trials_a,
            "n_trials_b": trials_b,
            "mean_task_rate_a": mean_rate_a,
            "mean_task_rate_b": mean_rate_b,
            "within_task_instability_a": sum(within_var_a) / n_tasks,
            "within_task_instability_b": sum(within_var_b) / n_tasks,
            "diff": diff,
            "diff_ci": (None, None),
            "p_cluster_bootstrap": None,
            "inference_valid": False,
            "variance_estimable": False,
            "status": "DESCRIPTIVE_ONLY",
            "label": f"独立任务数不足（N_tasks={n_tasks} < {min_tasks}），仅输出描述统计，不进行显著性推断",
        }

    between_var = sum((d - diff) ** 2 for d in diffs) / (n_tasks - 1)
    variance_estimable = between_var > 1e-15

    _, p_boot = paired_bootstrap_pvalue(means_a, means_b, n_resamples=n_resamples, seed=seed)
    if variance_estimable:
        _, diff_lo, diff_hi = paired_diff_bootstrap_ci(
            means_a, means_b, confidence=1.0 - alpha, n_resamples=n_resamples, seed=seed
        )
        diff_ci: tuple[float | None, float | None] = (diff_lo, diff_hi)
    else:
        diff_ci = (None, None)

    if p_boot < alpha and diff > 0:
        status = "SIGNIFICANT_IMPROVEMENT"
        label = f"任务级聚类显著提升（p < {alpha:g}，N_tasks={n_tasks}）"
    elif p_boot < alpha and diff < 0:
        status = "SIGNIFICANT_REGRESSION"
        label = f"任务级聚类显著退化（p < {alpha:g}，N_tasks={n_tasks}）"
    else:
        status = "INCONCLUSIVE"
        label = f"任务级聚类证据不足（p >= {alpha:g}，N_tasks={n_tasks}）"

    return {
        "n_tasks": n_tasks,
        "n_trials_a": trials_a,
        "n_trials_b": trials_b,
        "mean_task_rate_a": mean_rate_a,
        "mean_task_rate_b": mean_rate_b,
        "within_task_instability_a": sum(within_var_a) / n_tasks,
        "within_task_instability_b": sum(within_var_b) / n_tasks,
        "diff": diff,
        "diff_ci": diff_ci,
        "p_cluster_bootstrap": p_boot,
        "inference_valid": True,
        "variance_estimable": variance_estimable,
        "status": status,
        "label": label,
    }


def calibration_summary(
    human: Sequence[int],
    judge: Sequence[int | None],
    z: float = 1.959963984540054,
) -> dict[str, Any]:
    """Compute Judge calibration metrics including Wilson CIs, parse coverage, and undefined-kappa handling.

    Any ``None`` entry in ``judge`` is counted as a parse/runtime error rather than
    silently coerced into a negative verdict (0). When expected chance agreement
    ``pe == 1.0`` (single-class agreement), Cohen's kappa is mathematically
    undefined and returned as ``None`` instead of 1.0.
    """
    if not human or len(human) != len(judge):
        raise ValueError("human and judge labels must be non-empty and identical in length.")

    total_records = len(human)
    valid_pairs = [(int(h), int(j)) for h, j in zip(human, judge) if j is not None]
    parse_error_count = total_records - len(valid_pairs)
    valid_coverage = len(valid_pairs) / total_records
    parse_error_rate = parse_error_count / total_records

    if not valid_pairs:
        return {
            "n": 0,
            "total_records": total_records,
            "valid_count": 0,
            "parse_error_count": parse_error_count,
            "valid_coverage": 0.0,
            "parse_error_rate": 1.0,
            "tp": 0,
            "tn": 0,
            "fp": 0,
            "fn": 0,
            "pos_total": 0,
            "neg_total": 0,
            "tpr": None,
            "tpr_ci": (None, None),
            "tnr": None,
            "tnr_ci": (None, None),
            "acc": None,
            "kappa": None,
            "kappa_undefined": True,
        }

    tp = sum(1 for h, j in valid_pairs if h == 1 and j == 1)
    tn = sum(1 for h, j in valid_pairs if h == 0 and j == 0)
    fp = sum(1 for h, j in valid_pairs if h == 0 and j == 1)
    fn = sum(1 for h, j in valid_pairs if h == 1 and j == 0)

    n = len(valid_pairs)
    pos_total = tp + fn
    neg_total = tn + fp
    if pos_total:
        tpr, tpr_lo, tpr_hi = wilson_ci(tp, pos_total, z=z)
    else:
        tpr, tpr_lo, tpr_hi = None, None, None
    if neg_total:
        tnr, tnr_lo, tnr_hi = wilson_ci(tn, neg_total, z=z)
    else:
        tnr, tnr_lo, tnr_hi = None, None, None

    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (tn + fn) * (tn + fp)) / (n * n)
    kappa_undefined = abs(1.0 - pe) <= 1e-9
    kappa = None if kappa_undefined else (po - pe) / (1.0 - pe)

    return {
        "n": n,
        "total_records": total_records,
        "valid_count": n,
        "parse_error_count": parse_error_count,
        "valid_coverage": valid_coverage,
        "parse_error_rate": parse_error_rate,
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
        "kappa_undefined": kappa_undefined,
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
    alpha: float = 0.05,
) -> list[dict[str, Any]]:
    """Compute per-slice pass rates, deltas, business threshold alerts, and statistical significance."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(slice_key, "default"))].append(row)

    threshold_exact = Fraction(str(regression_alert_pp))
    report: list[dict[str, Any]] = []
    for name, items in grouped.items():
        sa = [int(x[a_key]) for x in items]
        sb = [int(x[b_key]) for x in items]
        n = len(items)
        sum_a = sum(sa)
        sum_b = sum(sb)
        pa, _, _ = wilson_ci(sum_a, n)
        pb, _, _ = wilson_ci(sum_b, n)
        delta_exact = Fraction(sum_b - sum_a, n)
        delta = float(delta_exact)
        p_mc = mcnemar_exact_pvalue(sa, sb)
        business_alert = delta_exact <= threshold_exact
        stat_significant_regression = p_mc < alpha and (sum_b < sum_a)
        if stat_significant_regression:
            alert_level = "STAT_SIGNIFICANT_REGRESSION"
        elif business_alert:
            alert_level = "BUSINESS_THRESHOLD_ALERT"
        else:
            alert_level = "OK"
        report.append(
            {
                "slice": name,
                "n": n,
                "rate_a": pa,
                "rate_b": pb,
                "delta": delta,
                "p_mcnemar": p_mc,
                "business_alert": business_alert,
                "stat_significant_regression": stat_significant_regression,
                "alert_level": alert_level,
                "regression_alert": business_alert,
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
