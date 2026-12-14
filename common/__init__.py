"""Shared lightweight utilities for AI Eval Cookbook."""

from .llm_client import EvalLLMClient, LLMResponse
from .stats import (
    calibration_summary,
    classify_paired_comparison,
    estimate_min_sample_size,
    mcnemar_exact_pvalue,
    paired_bootstrap_pvalue,
    paired_diff_bootstrap_ci,
    pass_at_k,
    pass_at_k_theoretical,
    pass_pow_k,
    pass_pow_k_unbiased,
    regression_diff,
    rogan_gladen_corrected_rate,
    slice_evaluation,
    wilson_ci,
)

__all__ = [
    "EvalLLMClient",
    "LLMResponse",
    "wilson_ci",
    "paired_bootstrap_pvalue",
    "paired_diff_bootstrap_ci",
    "mcnemar_exact_pvalue",
    "classify_paired_comparison",
    "estimate_min_sample_size",
    "pass_at_k",
    "pass_at_k_theoretical",
    "pass_pow_k",
    "pass_pow_k_unbiased",
    "calibration_summary",
    "rogan_gladen_corrected_rate",
    "regression_diff",
    "slice_evaluation",
]
