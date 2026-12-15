#!/usr/bin/env python3
"""
Ch 09 Cookbook 实验：Quality–Cost–Latency 帕累托选型 + 长上下文有效长度衰减 + 非劣效降本检验
============================================================================================
承接主线“电商售后订单助理”选型场景，对比 6 个候选模型配置的质量、重试率、TTFT、E2E P95 延迟
与 Token 单价，完整演练：
  1. 破除单价幻觉：自动计算每成功任务真实成本（Cost per Successful Task，含重试与失败损耗）；
  2. 三维帕累托支配分析：在（质量 ↑、真实成本 ↓、E2E P95 延迟 ↓）三维空间识别帕累托最优前沿
     （Pareto Frontier）与被支配（Dominated）模型，并指明支配者；
  3. 长上下文有效长度衰减评测（4K → 16K → 32K → 64K → 128K）：对比单针大海捞针（NIAH）与
     多文档多跳规则冲突推理，测定各模型真实“有效上下文长度（Effective Context Length）”；
  4. 降本切模统计学护栏：调用 `common/stats.py` 对“旗舰换主力 / 旗舰换轻量”执行配对非劣效检验；
  5. 支持 `--mode mock`（零费用离线秒跑）与 `--mode live`（实测真实 OpenAI-Compatible 端点
     流式 TTFT、TPOT、吞吐 tok/s 与 E2E 延迟）。

运行方式：
    python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock
    python 03-foundation-model-evals/09_pareto_benchmark.py --mode live --runs 3
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import load_repo_dotenv
from common.stats import classify_paired_comparison


# ---------------------------------------------------------------------------
# 1. 候选模型指标数据模型与 Cost per Successful Task 计算
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ModelCandidate:
    name: str
    archetype: str
    pass_rate: float  # 0.0 - 1.0，业务端到端通过率
    retry_rate: float  # 0.0 - 1.0，协议/格式/超时触发重试比例
    ttft_ms: float  # 首字延迟 P50 (ms)
    e2e_p95_ms: float  # 端到端延迟 P95 (ms)
    input_price_per_1m: float  # USD / 1M input tokens
    output_price_per_1m: float  # USD / 1M output tokens
    avg_input_tokens: int
    avg_output_tokens: int  # 含推理模型可见/计费输出 Token

    @property
    def cost_per_attempt(self) -> float:
        return (
            self.avg_input_tokens * self.input_price_per_1m
            + self.avg_output_tokens * self.output_price_per_1m
        ) / 1_000_000.0

    @property
    def expected_attempts_per_request(self) -> float:
        return 1.0 + self.retry_rate

    @property
    def cost_per_request(self) -> float:
        return self.cost_per_attempt * self.expected_attempts_per_request

    @property
    def cost_per_successful_task(self) -> float:
        if self.pass_rate <= 0:
            return float("inf")
        return self.cost_per_request / self.pass_rate

    @property
    def cost_per_1k_success_usd(self) -> float:
        return self.cost_per_successful_task * 1000.0


# 说明：以下 6 组为教学基准模拟数据（Mock Archetypes），用于复现选型常见现象：
# 单价幻觉（UltraCheap-Nano）、历史遗留慢模（Legacy-Heavy）、过度思考慢模（Overthink-Reasoner）
MOCK_CANDIDATES: list[ModelCandidate] = [
    ModelCandidate(
        name="Flagship-Max",
        archetype="旗舰高质量型",
        pass_rate=0.930,
        retry_rate=0.020,
        ttft_ms=1450.0,
        e2e_p95_ms=5200.0,
        input_price_per_1m=3.00,
        output_price_per_1m=15.00,
        avg_input_tokens=1800,
        avg_output_tokens=450,
    ),
    ModelCandidate(
        name="Balanced-Pro",
        archetype="均衡主力型",
        pass_rate=0.920,
        retry_rate=0.030,
        ttft_ms=580.0,
        e2e_p95_ms=1950.0,
        input_price_per_1m=0.80,
        output_price_per_1m=3.20,
        avg_input_tokens=1800,
        avg_output_tokens=450,
    ),
    ModelCandidate(
        name="Fast-Mini",
        archetype="高性价比轻量型",
        pass_rate=0.860,
        retry_rate=0.050,
        ttft_ms=260.0,
        e2e_p95_ms=920.0,
        input_price_per_1m=0.15,
        output_price_per_1m=0.60,
        avg_input_tokens=1800,
        avg_output_tokens=450,
    ),
    ModelCandidate(
        name="UltraCheap-Nano",
        archetype="超低单价陷阱型",
        pass_rate=0.560,
        retry_rate=0.420,
        ttft_ms=310.0,
        e2e_p95_ms=1650.0,
        input_price_per_1m=0.10,
        output_price_per_1m=0.40,
        avg_input_tokens=1800,
        avg_output_tokens=750,  # 易废话冗长且频繁格式错重试
    ),
    ModelCandidate(
        name="Legacy-Heavy",
        archetype="老代高价慢速型",
        pass_rate=0.840,
        retry_rate=0.080,
        ttft_ms=1180.0,
        e2e_p95_ms=4300.0,
        input_price_per_1m=2.50,
        output_price_per_1m=10.00,
        avg_input_tokens=1800,
        avg_output_tokens=450,
    ),
    ModelCandidate(
        name="Overthink-Reasoner",
        archetype="过度思考慢速型",
        pass_rate=0.900,
        retry_rate=0.040,
        ttft_ms=2850.0,
        e2e_p95_ms=8900.0,
        input_price_per_1m=1.50,
        output_price_per_1m=6.00,
        avg_input_tokens=1800,
        avg_output_tokens=1400,  # 大量 Thinking Token 拉高费用与尾延迟
    ),
]


# ---------------------------------------------------------------------------
# 2. 三维帕累托支配判定（Quality ↑, Cost/Success ↓, E2E P95 ↓）
# ---------------------------------------------------------------------------
def dominates(a: ModelCandidate, b: ModelCandidate) -> bool:
    """Return True if model A Pareto-dominates model B across (pass_rate ↑, cost/success ↓, e2e_p95 ↓)."""
    not_worse = (
        a.pass_rate >= b.pass_rate
        and a.cost_per_successful_task <= b.cost_per_successful_task
        and a.e2e_p95_ms <= b.e2e_p95_ms
    )
    strictly_better = (
        a.pass_rate > b.pass_rate
        or a.cost_per_successful_task < b.cost_per_successful_task
        or a.e2e_p95_ms < b.e2e_p95_ms
    )
    return not_worse and strictly_better


def analyze_pareto(candidates: list[ModelCandidate]) -> dict[str, list[str]]:
    """Return mapping of model_name -> list of dominating model names (empty => Pareto Optimal)."""
    dominators: dict[str, list[str]] = {}
    for cand in candidates:
        doms = [other.name for other in candidates if other.name != cand.name and dominates(other, cand)]
        dominators[cand.name] = doms
    return dominators


# ---------------------------------------------------------------------------
# 3. 长上下文有效长度衰减数据（4K → 16K → 32K → 64K → 128K）
# ---------------------------------------------------------------------------
CONTEXT_LENGTHS = ["4K", "16K", "32K", "64K", "128K"]

# 对比：单针大海捞针（NIAH） vs 多文档多跳规则冲突推理（如最新售后公告覆盖旧条款）
LONG_CONTEXT_DECAY: dict[str, dict[str, list[float]]] = {
    "Flagship-Max": {
        "niah": [0.99, 0.99, 0.98, 0.98, 0.96],
        "multi_hop": [0.93, 0.92, 0.90, 0.87, 0.81],
    },
    "Balanced-Pro": {
        "niah": [0.99, 0.98, 0.98, 0.96, 0.95],
        "multi_hop": [0.92, 0.90, 0.87, 0.79, 0.64],
    },
    "Fast-Mini": {
        "niah": [0.98, 0.97, 0.96, 0.94, 0.91],
        "multi_hop": [0.86, 0.82, 0.74, 0.58, 0.39],
    },
}


def compute_effective_context_length(
    scores: list[float],
    min_abs_acc: float = 0.85,
    max_drop_pp: float = 0.10,
) -> str:
    """Find max context length where multi-hop accuracy >= min_abs_acc and drop from 4K <= max_drop_pp."""
    base = scores[0]
    effective = "< 4K (基线未达标)"
    for label, val in zip(CONTEXT_LENGTHS, scores):
        if val >= min_abs_acc and (base - val) <= max_drop_pp + 1e-9:
            effective = label
        else:
            break
    return effective


# ---------------------------------------------------------------------------
# 4. 换更便宜模型时的配对非劣效检验（N=200，调用 common/stats.py）
# ---------------------------------------------------------------------------
def build_paired_eval_vectors() -> tuple[list[int], list[int], list[int]]:
    """Construct N=300 paired binary outcomes matching Flagship(93.0%), Balanced(92.0%), Fast-Mini(86.0%)."""
    # 高相关性配对结果（同一批 300 条电商售后题）：
    # - 255 题三者全对
    # - 21 题 Flagship & Balanced 对、Fast-Mini 错（复杂政策多单边界）
    # - 3 题仅 Flagship 对（极难长尾规则）
    # - 3 题仅 Fast-Mini 对（简短格式偶发波动）
    # - 18 题三者全错
    # 校验总数与通过率：
    #   Flagship-Max : 255 + 21 + 3 = 279 / 300 (93.0%)
    #   Balanced-Pro : 255 + 21     = 276 / 300 (92.0%)
    #   Fast-Mini    : 255 + 3      = 258 / 300 (86.0%)
    flagship = [1] * 255 + [1] * 21 + [1] * 3 + [0] * 3 + [0] * 18
    balanced = [1] * 255 + [1] * 21 + [0] * 3 + [0] * 3 + [0] * 18
    fast_mini = [1] * 255 + [0] * 21 + [0] * 3 + [1] * 3 + [0] * 18
    assert len(flagship) == len(balanced) == len(fast_mini) == 300
    return flagship, balanced, fast_mini


# ---------------------------------------------------------------------------
# 5. Live 模式流式 TTFT / TPOT / 吞吐实测探针
# ---------------------------------------------------------------------------
def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(pct * len(ordered)) - 1))
    return ordered[idx]


def probe_live_latency(runs: int = 3) -> dict[str, float | str]:
    """Stream real requests to configured OpenAI-Compatible endpoint to measure TTFT, TPOT, and E2E P95."""
    load_repo_dotenv()
    api_key = os.getenv("LLM_API_KEY", "")
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("LLM_MODEL", "")
    if not api_key or not model:
        raise ValueError("live 模式需在环境变量或 .env 中配置 LLM_API_KEY 与 LLM_MODEL。")

    from openai import OpenAI

    client = OpenAI(base_url=base_url, api_key=api_key)
    prompt = (
        "请用不超过 80 字说明电商平台“7天无理由退货”与“生鲜破损48小时理赔”的核心区别，"
        "条理清晰，不要输出多余寒暄。"
    )

    ttfts: list[float] = []
    e2es: list[float] = []
    tpots: list[float] = []
    out_tokens_list: list[int] = []
    token_source = "estimated_chars_div2"

    for _ in range(max(1, runs)):
        t0 = time.perf_counter()
        first_token_t: float | None = None
        chunks: list[str] = []
        actual_completion_tokens: int | None = None
        stream = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=160,
            stream=True,
        )
        for chunk in stream:
            if getattr(chunk, "usage", None) and getattr(chunk.usage, "completion_tokens", None):
                actual_completion_tokens = int(chunk.usage.completion_tokens)
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                if first_token_t is None:
                    first_token_t = time.perf_counter()
                chunks.append(delta)
        t_end = time.perf_counter()

        text = "".join(chunks)
        if actual_completion_tokens is not None:
            est_tokens = max(1, actual_completion_tokens)
            token_source = "provider_usage"
        else:
            est_tokens = max(1, len(text) // 2)
        ttft_ms = ((first_token_t or t_end) - t0) * 1000.0
        e2e_ms = (t_end - t0) * 1000.0
        decode_ms = max(1.0, e2e_ms - ttft_ms)
        tpot_ms = decode_ms / max(1, est_tokens - 1)

        ttfts.append(ttft_ms)
        e2es.append(e2e_ms)
        tpots.append(tpot_ms)
        out_tokens_list.append(est_tokens)

    avg_tpot = sum(tpots) / len(tpots)
    throughput = 1000.0 / avg_tpot if avg_tpot > 0 else 0.0
    return {
        "model": model,
        "base_url": base_url,
        "runs": float(runs),
        "ttft_p50_ms": _percentile(ttfts, 0.50),
        "ttft_p95_ms": _percentile(ttfts, 0.95),
        "e2e_p95_ms": _percentile(e2es, 0.95),
        "avg_tpot_ms": avg_tpot,
        "throughput_tps": throughput,
        "avg_out_tokens": sum(out_tokens_list) / len(out_tokens_list),
        "token_source": token_source,
    }


def decide_model_switch(
    ni_balanced: dict[str, object],
    ni_mini: dict[str, object],
    *,
    margin: float,
    cost_save_bal: float,
    lat_save_bal: float,
) -> dict[str, object]:
    """统一由非劣效统计结果生成最终切换建议、状态码与文案，严禁与检验结论自相矛盾。"""
    bal_ok = bool(ni_balanced["non_inferior"])
    bal_status = str(ni_balanced.get("non_inferior_status", "FAIL"))
    mini_ok = bool(ni_mini["non_inferior"])
    mini_status = str(ni_mini.get("non_inferior_status", "FAIL"))

    if bal_ok:
        decision = "APPROVE_BALANCED_CANARY"
        exit_code = 0
        lines = [
            f"  ✅ 批准灰度切换 Balanced-Pro（通过 Δ=-{margin:.1%} 非劣效检验；模拟口径降本 {cost_save_bal:.1%}、P95 降 {lat_save_bal:.1%}）",
            (
                "  ✅ Fast-Mini 亦通过非劣效检验，可纳入低风险切片灰度分流"
                if mini_ok
                else "  • 简单高频路由（查询/标准FAQ）: Fast-Mini 未通过全量非劣效检验，仅建议在低风险切片做级联分流验证"
            ),
            "  • 超长文档多跳（32K–64K 疑难）: 维持 Flagship-Max 级联兜底（模拟有效长度 64K vs Balanced-Pro 32K）",
        ]
    elif bal_status == "INSUFFICIENT_SAMPLE" or mini_status == "INSUFFICIENT_SAMPLE":
        decision = "HOLD_INSUFFICIENT_SAMPLE"
        exit_code = 1
        lines = [
            f"  ⚠️ 暂缓切换（样本量不足或配对差值区间退化，无法在 Δ=-{margin:.1%} 下批准全量换模）",
            "  • 建议动作：先在目标业务同一模型版本与负载下扩充配对评测样本量，再重跑非劣效检验。",
        ]
    else:
        decision = "REJECT_KEEP_FLAGSHIP"
        exit_code = 1
        lines = [
            f"  ❌ 拒绝全量切换（Balanced-Pro 与 Fast-Mini 均未通过 Δ=-{margin:.1%} 非劣效检验）",
            "  • 维持现状：主力流量继续由 Flagship-Max 承接，禁止在当前容忍度下全量切流。",
            "  • 下一步建议：若仍需降本，请先针对失败切片优化提示词/工具约束，或改为分层路由并对单个低风险切片单独做非劣效验证。",
        ]

    return {
        "decision": decision,
        "approved_for_full_switch": bal_ok,
        "exit_code": exit_code,
        "lines": lines,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 09 Pareto Selection, Long-Context Decay & Non-Inferiority Eval")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="运行模式：mock（默认零费用）或 live")
    parser.add_argument("--runs", type=int, default=3, help="live 模式流式测速请求次数（默认 3 次）")
    parser.add_argument(
        "--margin",
        type=float,
        default=0.03,
        help="降本切模非劣效容忍界限（默认 0.03，即允许最多降 3.0 个百分点）",
    )
    parser.add_argument(
        "--enforce",
        action="store_true",
        help="门禁模式：若无候选模型通过非劣效检验则返回非零退出码 1",
    )
    args = parser.parse_args()

    print("=" * 98)
    print("Ch 09 基础模型多维选型报告（Quality–Cost–Latency 帕累托前沿 + 长上下文衰减 + 非劣效检验）")
    print("=" * 98)
    print(f"运行模式 : mode={args.mode} | 任务背景：电商售后订单助理（均值输入 1800 tok，模拟基准情景）")

    if args.mode == "live":
        print("\n[Live 流式推理性能实测探针（仅实测当前端点的延迟/吞吐，不与下方模拟质量表直接混算推荐）]")
        print("-" * 98)
        live_stats = probe_live_latency(runs=args.runs)
        print(f"  实测端点 : {live_stats['base_url']} | 模型: {live_stats['model']} | 次数: {int(live_stats['runs'])}")
        print(
            f"  TTFT P50[实测] : {live_stats['ttft_p50_ms']:.1f} ms  |  TTFT P95[实测]: {live_stats['ttft_p95_ms']:.1f} ms  |  "
            f"E2E P95[实测]: {live_stats['e2e_p95_ms']:.1f} ms"
        )
        tok_tag = "实测" if live_stats["token_source"] == "provider_usage" else "按字符估算"
        print(
            f"  平均 TPOT[{tok_tag}]: {live_stats['avg_tpot_ms']:.2f} ms/tok  |  "
            f"吞吐[{tok_tag}]: {live_stats['throughput_tps']:.1f} tok/s  |  "
            f"输出 Token[{tok_tag}]: {live_stats['avg_out_tokens']:.0f} tok"
        )
        print("  ⚠️ 严谨提示：仅当质量评测与延迟压测在同一模型版本、同一任务集及相同并发负载下实测，才可合并做最终选型。")

    # 1. 帕累托前沿分析
    dominators = analyze_pareto(MOCK_CANDIDATES)
    pareto_set = [c for c in MOCK_CANDIDATES if not dominators[c.name]]
    dominated_set = [c for c in MOCK_CANDIDATES if dominators[c.name]]

    print("\n[1. 六模型四维对照与 Cost per Successful Task（数据来源标注：模拟教学基线 + 公式估算）]")
    print("  公式: Cost/Success[估算] = [单次成本 × (1 + 重试率)] / 业务通过率")
    print(
        "  模型名称           | 通过率[模拟] | 重试[模拟] | TTFT[模拟] | E2E[模拟] | 单价[配置]        | "
        "千次成功[估算] | 帕累托判定"
    )
    print("  " + "-" * 102)
    for c in MOCK_CANDIDATES:
        doms = dominators[c.name]
        status = "★ 帕累托最优" if not doms else f"✗ 被支配 (<- {', '.join(doms)})"
        price_str = f"${c.input_price_per_1m:.2f}/${c.output_price_per_1m:<5.2f}"
        cost_str = f"${c.cost_per_1k_success_usd:.2f}"
        print(
            f"  {c.name:<18s} | {c.pass_rate:10.1%} | {c.retry_rate:9.1%} | {c.ttft_ms:8.0f}ms | "
            f"{c.e2e_p95_ms:7.0f}ms | {price_str:<17s} | {cost_str:>14s} | {status}"
        )

    cheap = next(c for c in MOCK_CANDIDATES if c.name == "UltraCheap-Nano")
    mini = next(c for c in MOCK_CANDIDATES if c.name == "Fast-Mini")
    ratio = cheap.cost_per_successful_task / mini.cost_per_successful_task
    print(
        f"\n  [单价幻觉警示] {cheap.name} 标称 Token 单价虽比 {mini.name} 低 33%，"
        f"但因输出冗长 + 42.0% 高重试 + 56.0% 低通过率，\n"
        f"                 其每千次成功任务真实成本达 ${cheap.cost_per_1k_success_usd:.2f}，"
        f"反而是 {mini.name}(${mini.cost_per_1k_success_usd:.2f}) 的 {ratio:.2f} 倍！"
    )
    print(
        f"  [帕累托前沿集合] 共 {len(pareto_set)} 个最优候选: {[c.name for c in pareto_set]}  |  "
        f"应直接淘汰 {len(dominated_set)} 个被支配模型: {[c.name for c in dominated_set]}"
    )

    # 2. 长上下文有效长度衰减（4K -> 128K）
    print("\n[2. 长上下文有效长度衰减评测（4K → 128K：单针 NIAH vs 多文档多跳冲突推理）]")
    print("  有效上下文判定示例阈值：多跳准确率 >= 85.0% 且相对 4K 基线掉点 <= 10.0pp")
    print("  模型名称       | 评测类型        |    4K |   16K |   32K |   64K |  128K | 有效上下文长度")
    print("  " + "-" * 86)
    for model_name, metrics in LONG_CONTEXT_DECAY.items():
        niah = metrics["niah"]
        mhop = metrics["multi_hop"]
        eff_len = compute_effective_context_length(mhop, min_abs_acc=0.85, max_drop_pp=0.10)
        print(
            f"  {model_name:<14s} | 单针检索(NIAH)  | "
            + " | ".join(f"{v:5.1%}" for v in niah)
            + " | (表层检索易失真)"
        )
        print(
            f"  {model_name:<14s} | 多跳冲突推理    | "
            + " | ".join(f"{v:5.1%}" for v in mhop)
            + f" | {eff_len}"
        )

    # 3. 降本切模非劣效统计检验（common/stats.py）
    flagship_vec, balanced_vec, fast_mini_vec = build_paired_eval_vectors()
    ni_balanced = classify_paired_comparison(
        flagship_vec,
        balanced_vec,
        alpha=0.05,
        non_inferiority_margin=args.margin,
    )
    ni_mini = classify_paired_comparison(
        flagship_vec,
        fast_mini_vec,
        alpha=0.05,
        non_inferiority_margin=args.margin,
    )

    flagship_m = next(c for c in MOCK_CANDIDATES if c.name == "Flagship-Max")
    balanced_m = next(c for c in MOCK_CANDIDATES if c.name == "Balanced-Pro")
    cost_save_bal = 1.0 - balanced_m.cost_per_successful_task / flagship_m.cost_per_successful_task
    lat_save_bal = 1.0 - balanced_m.e2e_p95_ms / flagship_m.e2e_p95_ms

    print(f"\n[3. 换更便宜模型非劣效统计护栏（N=300 配对样本，容忍界限 Δ = -{args.margin:.1%}）]")
    print("-" * 98)
    for label, res, save_desc in [
        (
            "方案 A: Flagship-Max -> Balanced-Pro（全量替换评估）",
            ni_balanced,
            f"真实成本降 {cost_save_bal:.1%}，E2E P95 降 {lat_save_bal:.1%}",
        ),
        (
            "方案 B: Flagship-Max -> Fast-Mini（全量替换评估）",
            ni_mini,
            f"真实成本降 {1.0 - mini.cost_per_successful_task / flagship_m.cost_per_successful_task:.1%}，"
            f"E2E P95 降 {1.0 - mini.e2e_p95_ms / flagship_m.e2e_p95_ms:.1%}",
        ),
    ]:
        ni_status = res.get("non_inferior_status")
        if res["non_inferior"]:
            ni_verdict = "✅ 通过非劣效检验（95% CI 下界未跌破容忍红线，可推进灰度切流）"
        elif ni_status == "INSUFFICIENT_SAMPLE":
            ni_verdict = "⚠️ 样本量不足或区间退化（禁止自动准入，请先扩样复测）"
        else:
            ni_verdict = "❌ 未通过非劣效检验（禁止全量直切，建议改用分级路由/级联或保持基线）"
        print(f"  {label}")
        print(
            f"    通过率变化 : {res['rate_a']:.1%} -> {res['rate_b']:.1%} "
            f"(差值 {res['diff']:+.1%}, 95% Bootstrap CI: [{res['diff_ci'][0]:+.1%}, {res['diff_ci'][1]:+.1%}])"
        )
        print(f"    McNemar p  : {res['p_mcnemar']:.4f}  |  收益预期[模拟]: {save_desc}")
        print(f"    非劣效判定 : {ni_verdict}")

    final = decide_model_switch(
        ni_balanced,
        ni_mini,
        margin=args.margin,
        cost_save_bal=cost_save_bal,
        lat_save_bal=lat_save_bal,
    )
    print(f"\n[最终工程选型建议（统一读取非劣效判定: {final['decision']}）]")
    print("-" * 98)
    for line in final["lines"]:
        print(line)
    print("  （注：以上结论基于模拟基准质量向量与配置价格估算；生产上线前须在同一模型版本、任务集与负载下实测。）")
    print("=" * 98)
    if args.enforce and final["exit_code"] != 0:
        sys.exit(int(final["exit_code"]))


if __name__ == "__main__":
    main()
