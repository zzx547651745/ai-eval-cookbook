#!/usr/bin/env python3
"""
开箱即用工程模板：AI FinOps 单位任务成本估算器（Cost per Successful Task + 路由/缓存收益）
========================================================================================
配套章节：Ch 09 / Ch 21
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    name: str
    input_per_1m_usd: float
    output_per_1m_usd: float
    cache_discount: float = 0.25  # 命中前缀缓存后的输入折扣系数


def estimate_cost_per_successful_task(
    pricing: ModelPricing,
    avg_input_tokens: int,
    avg_output_tokens: int,
    first_try_success_rate: float,
    avg_retries_on_fail: float = 1.5,
    cached_prefix_ratio: float = 0.0,
) -> dict[str, float]:
    """计算包含重试损耗与缓存收益在内的单次成功任务真实成本（USD）。"""
    effective_in_factor = cached_prefix_ratio * pricing.cache_discount + (1.0 - cached_prefix_ratio)
    single_call_usd = (
        avg_input_tokens * effective_in_factor * pricing.input_per_1m_usd / 1e6
        + avg_output_tokens * pricing.output_per_1m_usd / 1e6
    )
    expected_calls = 1.0 + (1.0 - first_try_success_rate) * avg_retries_on_fail
    raw_per_request = single_call_usd * expected_calls
    cost_per_success = raw_per_request / max(0.01, first_try_success_rate)
    return {
        "single_call_usd": single_call_usd,
        "expected_calls": expected_calls,
        "cost_per_successful_task_usd": cost_per_success,
        "monthly_100k_tasks_usd": cost_per_success * 100_000,
    }


if __name__ == "__main__":
    models = [
        (ModelPricing("Flagship-Pro", 5.0, 15.0), 0.94, 0.0),
        (ModelPricing("Mid-Balanced (+Cache)", 1.2, 4.8), 0.92, 0.65),
        (ModelPricing("Cheap-Mini (High Retry)", 0.3, 1.2), 0.68, 0.0),
    ]
    for m, sr, cache in models:
        r = estimate_cost_per_successful_task(m, 1200, 250, sr, cached_prefix_ratio=cache)
        print(
            f"{m.name:<24} | 成功率={sr:.0%} | 单次成功成本=${r['cost_per_successful_task_usd']:.5f} "
            f"| 10万成功任务月费=${r['monthly_100k_tasks_usd']:,.1f}"
        )
