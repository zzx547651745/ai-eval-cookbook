"""Zero-dependency statistical utilities for AI evaluations (Error Bars, Paired Tests, pass@k / pass^k).

Reference:
- Evan Miller (Anthropic), "Adding Error Bars to Evals" (arXiv:2411.00640)
- Shunyu Yao et al., "tau-bench" (arXiv:2406.12045)
"""

from __future__ import annotations

import math
import random
from typing import Sequence


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float, float]:
    """Return (point_estimate, lower, upper) using the Wilson score interval."""
    if total <= 0:
        return (0.0, 0.0, 0.0)
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (p, max(0.0, center - margin), min(1.0, center + margin))


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased estimator of pass@k: probability at least 1 of k trials succeeds."""
    if k <= 0 or n <= 0 or c <= 0:
        return 0.0
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_pow_k(p: float, k: int) -> float:
    """Reliability metric pass^k: probability all k consecutive independent trials succeed."""
    return max(0.0, min(1.0, p)) ** k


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
        if abs(sample_mean) >= abs(obs):
            extreme += 1
    return (obs, (extreme + 1) / (n_resamples + 1))


def _demo() -> None:
    # Demo: Baseline vs Candidate on 50 paired eval cases
    baseline = [1] * 40 + [0] * 10  # 80.0%
    candidate = [1] * 39 + [0] * 1 + [1] * 6 + [0] * 4  # 90.0%
    p_a, lo_a, hi_a = wilson_ci(sum(baseline), len(baseline))
    p_b, lo_b, hi_b = wilson_ci(sum(candidate), len(candidate))
    p_mcnemar = mcnemar_exact_pvalue(baseline, candidate)
    diff, p_boot = paired_bootstrap_pvalue(baseline, candidate)

    print("=== AI Eval Cookbook · Statistical Quick Demo (N=50) ===")
    print(f"Baseline : {p_a:.1%} (95% Wilson CI: [{lo_a:.1%}, {hi_a:.1%}])")
    print(f"Candidate: {p_b:.1%} (95% Wilson CI: [{lo_b:.1%}, {hi_b:.1%}])")
    print(f"Paired Diff (B - A): {diff:+.1%}")
    print(f"Exact McNemar p-value    : {p_mcnemar:.4f}")
    print(f"Paired Bootstrap p-value : {p_boot:.4f}")
    print(f"Reliability Check @ p=90%, k=5 -> pass@5={pass_at_k(10, 9, 5):.2%} vs pass^5={pass_pow_k(0.90, 5):.1%}")


if __name__ == "__main__":
    _demo()
