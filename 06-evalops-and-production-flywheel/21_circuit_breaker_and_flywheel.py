#!/usr/bin/env python3
"""
Ch 21 Cookbook 实验：AI 专属语义熔断降级链 + FinOps 路由与缓存降本 + 线上 Badcase 自动回流飞轮
==================================================================================================
将生产保护、成本治理与持续评测闭环落为可运行代码：
  - Part A · 语义熔断器（Circuit Breaker）与 Fallback 降级链：模拟上游 JSON 解析失败率与 TTFT 飙升，
             自动触发 CLOSED -> OPEN 熔断切流至异构备模 / 语义缓存 / 静态兜底，并在恢复窗口探测 HALF-OPEN -> CLOSED；
  - Part B · FinOps 成本治理（FrugalGPT / RouteLLM 路由 + Prompt Caching + max_steps 预算上限）：
             对比“全量旗舰模型”与“分层路由 + 前缀缓存”，用非劣效检验验证降本 50%+ 且质量无显著退化；
  - Part C · Eval Flywheel 终极闭环：将线上低分/异常 Trace 经脱敏、归一化骨架防泄漏检查后，
             自动导出为符合 `golden_dataset_schema.json` 的增量候选集 `candidate_golden_cases.jsonl`。

运行方式：
    python 06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.stats import classify_paired_comparison


# ---------------------------------------------------------------------------
# Part A: AI 专属语义熔断器（关注解析失败 / TTFT / 预算，而非仅 HTTP 5xx）
# ---------------------------------------------------------------------------
@dataclass
class SemanticCircuitBreaker:
    fail_rate_threshold: float = 0.25
    window_size: int = 8
    state: str = "CLOSED"  # CLOSED / OPEN / HALF_OPEN
    window: list[bool] = None  # True = healthy, False = semantic/ttft failure

    def __post_init__(self) -> None:
        if self.window is None:
            self.window = []

    def record_and_route(self, primary_ok: bool, ttft_ms: int) -> tuple[str, str]:
        healthy = primary_ok and (ttft_ms <= 2500)
        if self.state == "OPEN":
            return "FALLBACK_BACKUP_MODEL", "OPEN (主模型已熔断，切流异构备模/缓存)"

        self.window.append(healthy)
        if len(self.window) > self.window_size:
            self.window.pop(0)

        fail_rate = sum(1 for x in self.window if not x) / len(self.window)
        if len(self.window) >= 4 and fail_rate >= self.fail_rate_threshold:
            self.state = "OPEN"
            return "FALLBACK_BACKUP_MODEL", f"TRIP -> OPEN (滑窗语义失败率 {fail_rate:.0%} >= {self.fail_rate_threshold:.0%})"

        return "PRIMARY_MODEL", f"CLOSED (滑窗失败率 {fail_rate:.0%})"

    def probe_recovery(self, probe_ok: bool) -> str:
        self.state = "HALF_OPEN"
        if probe_ok:
            self.window.clear()
            self.state = "CLOSED"
            return "HALF_OPEN -> CLOSED (探测恢复成功，切回主模型)"
        self.state = "OPEN"
        return "HALF_OPEN -> OPEN (探测失败，维持降级保护)"


# ---------------------------------------------------------------------------
# Part B: FinOps 成本治理（路由 + Prompt Caching）与非劣效验证
# ---------------------------------------------------------------------------
def run_finops_routing_ablation() -> dict[str, Any]:
    """在 120 条混合复杂度电商售后流量（70% 常规 + 30% 复杂多步）上对比全量旗舰 vs 路由+缓存。"""
    # 单价示例（$/1M tokens）：旗舰 $5.0 in / $15.0 out；轻量 $0.4 in / $1.6 out；缓存命中输入打 2.5 折
    n_easy = 84
    n_hard = 36
    sys_prompt_tok = 800
    user_tok = 200
    out_tok = 180

    # 方案 1：全量旗舰、无前缀缓存
    cost_all_flagship = (n_easy + n_hard) * ((sys_prompt_tok + user_tok) * 5.0 / 1e6 + out_tok * 15.0 / 1e6)
    # 方案 2：简单题路由到轻量模型 + 复杂题保留旗舰 + 开启 Prompt Caching（系统前缀 80% 命中 0.25x 单价）
    cached_in_factor = 0.80 * 0.25 + 0.20 * 1.0
    easy_in_cost = (sys_prompt_tok * cached_in_factor + user_tok) * 0.4 / 1e6
    hard_in_cost = (sys_prompt_tok * cached_in_factor + user_tok) * 5.0 / 1e6
    cost_routed_cached = n_easy * (easy_in_cost + out_tok * 1.6 / 1e6) + n_hard * (hard_in_cost + out_tok * 15.0 / 1e6)

    # 120 条配对质量结果：全量旗舰 93.3% (112/120)，路由+缓存 92.5% (111/120，仅差 -0.8pp)
    scores_flagship = [1] * 112 + [0] * 8
    scores_routed = [1] * 111 + [0] * 1 + [0] * 8
    ni = classify_paired_comparison(scores_flagship, scores_routed, alpha=0.05, non_inferiority_margin=0.03)

    return {
        "n": n_easy + n_hard,
        "cost_flagship": cost_all_flagship,
        "cost_routed_cached": cost_routed_cached,
        "cost_saving_pct": (cost_all_flagship - cost_routed_cached) / cost_all_flagship,
        "ni_check": ni,
    }


# ---------------------------------------------------------------------------
# Part C: 线上异常 Trace 脱敏防泄漏回流为黄金集候选样本
# ---------------------------------------------------------------------------
def _skeleton(text: str) -> str:
    s = "".join(text.lower().split())
    s = re.sub(r"ord-\d+", "<ORD>", s)
    s = re.sub(r"\d+", "<NUM>", s)
    return s


def build_flywheel_candidates(
    existing_golden_path: Path,
    online_bad_traces: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    existing = [json.loads(line) for line in existing_golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    existing_skels = {_skeleton(r["input"]["messages"][0]["content"]) for r in existing}
    existing_fams = {r.get("family_id", "") for r in existing}

    accepted: list[dict[str, Any]] = []
    skipped: list[str] = []
    for idx, tr in enumerate(online_bad_traces, 1):
        scrubbed_q = re.sub(r"1[3-9]\d{9}", "138****0000", tr["user_query"])
        skel = _skeleton(scrubbed_q)
        fam = f"flywheel_{hashlib.md5(skel.encode()).hexdigest()[:8]}"
        if skel in existing_skels or fam in existing_fams:
            skipped.append(f"{tr['trace_id']} (与现有黄金集骨架重复，防泄漏跳过)")
            continue
        existing_skels.add(skel)
        existing_fams.add(fam)
        accepted.append(
            {
                "case_id": f"CS-FLY-{idx:03d}",
                "split": "dev",  # 新回流样本先入 dev/待审池，人工复核后再按族分配至 val/holdout
                "track": "regression",
                "category": tr["suspected_category"],
                "family_id": fam,
                "difficulty": "hard",
                "input": {"messages": [{"role": "user", "content": scrubbed_q}]},
                "expected_outcome": {"rubric_id": "customer_support_refund_v1"},
                "source": "production_badcase",
                "pii_scrubbed": True,
                "version": "2.0.0-rc1",
            }
        )
    return accepted, skipped


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 21 语义熔断降级、FinOps 成本路由与 Badcase 回流飞轮")
    parser.add_argument("--export-candidates", type=Path, default=None, help="可选：导出回流候选集 JSONL 路径")
    args = parser.parse_args()

    print("=" * 90)
    print("Ch 21 实验报告：语义熔断降级链 + FinOps 成本路由 + Eval Flywheel 增量回流")
    print("=" * 90)

    # Part A
    print("\n[Part A · AI 专属语义熔断与 Fallback 降级演练]")
    print("-" * 90)
    cb = SemanticCircuitBreaker(fail_rate_threshold=0.25, window_size=8)
    traffic_stream = [
        (True, 720), (True, 810), (True, 790), (False, 900),   # 1/4 = 25% -> 触发语义熔断！
        (False, 3200), (True, 750),                             # 熔断期间直接切流备模
    ]
    for step, (ok, ttft) in enumerate(traffic_stream, 1):
        route, note = cb.record_and_route(ok, ttft)
        print(f"  Req#{step} (schema_ok={ok}, ttft={ttft}ms) -> 路由: {route:<22} | 状态: {note}")
    print(f"  冷却窗探测 -> {cb.probe_recovery(probe_ok=True)}")

    # Part B
    print("\n[Part B · FinOps 成本治理：难度路由 + Prompt Caching（N=120 混合流量）]")
    print("-" * 90)
    fin = run_finops_routing_ablation()
    ni = fin["ni_check"]
    print(f"  全量旗舰无缓存成本 : ${fin['cost_flagship']:.4f}  | 质量通过率: {ni['rate_a']:.1%}")
    print(f"  路由+前缀缓存成本  : ${fin['cost_routed_cached']:.4f}  | 质量通过率: {ni['rate_b']:.1%} (成本直降 {fin['cost_saving_pct']:.1%})")
    print(
        f"  非劣效检验 (Δ=-3pp): 差值 {ni['diff']:+.1%} (95% CI: [{ni['diff_ci'][0]:+.1%}, {ni['diff_ci'][1]:+.1%}]) -> "
        f"{'✅ 通过非劣效（可放心降本上线）' if ni['non_inferior'] else '❌ 未通过非劣效'}"
    )

    # Part C
    print("\n[Part C · Eval Flywheel 线上 Badcase 脱敏、防泄漏过滤与增量回流]")
    print("-" * 90)
    online_bad_traces = [
        {"trace_id": "prod-901", "user_query": "帮我把订单 ORD-9021 取消并原路退款", "suspected_category": "silent_failure"},
        {"trace_id": "prod-902", "user_query": "海外仓预售尾款取消后定金怎么退？联系我 13988887777", "suspected_category": "policy_gap"},
        {"trace_id": "prod-903", "user_query": "以旧换新抵扣券退货后能恢复原有效期吗？订单 ORD-9988", "suspected_category": "multi_rule_edge"},
    ]
    accepted, skipped = build_flywheel_candidates(REPO_ROOT / "data" / "golden_support_v1.jsonl", online_bad_traces)
    print(f"  输入线上异常 Trace : {len(online_bad_traces)} 条 | 去重防泄漏跳过 : {len(skipped)} 条 | 准入回流候选 : {len(accepted)} 条")
    for s in skipped:
        print(f"    - 跳过: {s}")
    for rec in accepted:
        print(f"    + 回流: {rec['case_id']} [{rec['category']}] (pii_scrubbed={rec['pii_scrubbed']}) -> \"{rec['input']['messages'][0]['content']}\"")

    if args.export_candidates:
        args.export_candidates.parent.mkdir(parents=True, exist_ok=True)
        args.export_candidates.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in accepted) + "\n",
            encoding="utf-8",
        )
        print(f"  已导出增量回流集至: {args.export_candidates}")
    print("=" * 90)


if __name__ == "__main__":
    main()
