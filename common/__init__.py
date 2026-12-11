"""Shared lightweight utilities for AI Eval Cookbook."""

from .llm_client import EvalLLMClient, LLMResponse
from .stats import (
    mcnemar_exact_pvalue,
    paired_bootstrap_pvalue,
    pass_at_k,
    pass_pow_k,
    wilson_ci,
)

__all__ = [
    "EvalLLMClient",
    "LLMResponse",
    "wilson_ci",
    "paired_bootstrap_pvalue",
    "mcnemar_exact_pvalue",
    "pass_at_k",
    "pass_pow_k",
]
