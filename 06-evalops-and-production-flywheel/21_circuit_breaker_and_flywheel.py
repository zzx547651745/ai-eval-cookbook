#!/usr/bin/env python3
"""
Ch 21 Cookbook 实验：AI 专属语义熔断降级链 + FinOps 路由与缓存分项消融 + 线上 Badcase 幂等脱敏回流飞轮
========================================================================================================
将生产保护、成本治理与持续评测闭环落为可运行代码：
  - Part A · 语义熔断器（Circuit Breaker）与 Fallback 降级链；
  - Part B · FinOps 成本治理情景估算（明确标注模拟情景估算，分别拆解“仅路由”与“仅缓存”分项降本贡献）；
  - Part C · Eval Flywheel 增量回流：使用 `common/pii.py` 对输入、输出、工具参数及嵌套属性全字段脱敏与复检，
             未验证或存在残留时绝不标记 `pii_scrubbed=true`；使用内容指纹生成确定性 `case_id`，
             保证多批导入无 ID 冲突且重跑幂等。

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
from common.pii import audit_pii, sanitize_identifier, scrub_and_verify_pii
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
# Part B: FinOps 成本治理情景估算（路由 vs 缓存分项消融 + 非劣效验证）
# ---------------------------------------------------------------------------
def run_finops_routing_ablation() -> dict[str, Any]:
    """在 240 条混合复杂度模拟情景流量（70% 常规 + 30% 复杂）上分别拆解路由与缓存的分项降本贡献。"""
    n_easy = 168
    n_hard = 72
    sys_prompt_tok = 800
    user_tok = 200
    out_tok = 180

    # 设定情景单价（$/1M tokens）：旗舰 $5.0 in / $15.0 out；轻量 $0.4 in / $1.6 out；缓存命中 80% 享受 0.25x 输入价
    cached_in_factor = 0.80 * 0.25 + 0.20 * 1.0

    # 1. 基线：全量旗舰、无路由、无缓存
    cost_all_flagship = (n_easy + n_hard) * ((sys_prompt_tok + user_tok) * 5.0 / 1e6 + out_tok * 15.0 / 1e6)

    # 2. 消融 A：仅开启难度路由（无缓存）
    cost_routing_only = (
        n_easy * ((sys_prompt_tok + user_tok) * 0.4 / 1e6 + out_tok * 1.6 / 1e6)
        + n_hard * ((sys_prompt_tok + user_tok) * 5.0 / 1e6 + out_tok * 15.0 / 1e6)
    )

    # 3. 消融 B：仅开启前缀缓存（全量旗舰、无路由）
    cost_cache_only = (n_easy + n_hard) * (
        (sys_prompt_tok * cached_in_factor + user_tok) * 5.0 / 1e6 + out_tok * 15.0 / 1e6
    )

    # 4. 组合方案：难度路由 + 前缀缓存
    easy_in_cost = (sys_prompt_tok * cached_in_factor + user_tok) * 0.4 / 1e6
    hard_in_cost = (sys_prompt_tok * cached_in_factor + user_tok) * 5.0 / 1e6
    cost_routed_cached = n_easy * (easy_in_cost + out_tok * 1.6 / 1e6) + n_hard * (hard_in_cost + out_tok * 15.0 / 1e6)

    # 设定情景配对质量结果（240 题模拟数据）：全量旗舰 93.3% (224/240)，路由+缓存 92.9% (223/240)
    scores_flagship = [1] * 224 + [0] * 16
    scores_routed = [1] * 223 + [0] * 1 + [0] * 16
    ni = classify_paired_comparison(scores_flagship, scores_routed, alpha=0.05, non_inferiority_margin=0.03)

    return {
        "n": n_easy + n_hard,
        "data_origin": "scenario_estimate (模拟单价/命中率与预设配对质量情景估算)",
        "cost_flagship": cost_all_flagship,
        "cost_routing_only": cost_routing_only,
        "cost_cache_only": cost_cache_only,
        "cost_routed_cached": cost_routed_cached,
        "routing_only_saving_pct": (cost_all_flagship - cost_routing_only) / cost_all_flagship,
        "cache_only_saving_pct": (cost_all_flagship - cost_cache_only) / cost_all_flagship,
        "cost_saving_pct": (cost_all_flagship - cost_routed_cached) / cost_all_flagship,
        "ni_check": ni,
    }


# ---------------------------------------------------------------------------
# Part C: 线上异常 Trace 统一脱敏复检、防泄漏过滤与幂等回流
# ---------------------------------------------------------------------------
def _skeleton(text: str) -> str:
    s = "".join(text.lower().split())
    s = re.sub(r"ord-\d+", "<ORD>", s)
    s = re.sub(r"\[redacted_[a-z]+\]", "<PII>", s)
    s = re.sub(r"\d+", "<NUM>", s)
    return s


def build_flywheel_candidates(
    existing_golden_path: Path,
    online_bad_traces: list[dict[str, Any]],
    *,
    existing_candidates: list[dict[str, Any]] | None = None,
    require_human_review: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """对线上异常 Trace 执行全字段 PII 脱敏校验 + 骨架/ID 幂等去重，返回 (准入候选, 跳过原因)。"""
    existing = [json.loads(line) for line in existing_golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if existing_candidates:
        existing.extend(existing_candidates)

    existing_skels = {_skeleton(r["input"]["messages"][0]["content"]) for r in existing}
    existing_fams = {r.get("family_id", "") for r in existing}
    existing_case_ids = {r.get("case_id", "") for r in existing}
    existing_trace_ids = {r.get("trace_id", "") for r in existing if r.get("trace_id")}

    accepted: list[dict[str, Any]] = []
    skipped: list[str] = []
    for tr in online_bad_traces:
        raw_trace_id = tr.get("trace_id", "")
        trace_id, id_had_pii, id_pii_types = sanitize_identifier(raw_trace_id, prefix="TR-REDACTED")
        if trace_id and trace_id in existing_trace_ids:
            skipped.append(f"{trace_id} (已入库 trace_id，幂等跳过)")
            continue

        # 对输入、输出、工具参数、分类标签及嵌套元数据整体执行统一 PII 脱敏与残余扫描
        raw_category = tr.get("suspected_category", "unknown")
        raw_payload = {
            "user_query": tr.get("user_query", ""),
            "agent_output": tr.get("agent_output", ""),
            "tool_args": tr.get("tool_args", {}),
            "metadata": tr.get("metadata", {}),
            "suspected_category": raw_category,
        }
        cat_pii_findings = audit_pii(raw_category)
        needs_meta_review = id_had_pii or bool(cat_pii_findings)
        scrubbed, pii_audit = scrub_and_verify_pii(
            raw_payload,
            require_human_review=require_human_review or needs_meta_review,
        )
        scrubbed_q = str(scrubbed["user_query"])
        scrubbed_cat = "needs_human_review" if cat_pii_findings else str(scrubbed["suspected_category"])

        if pii_audit["pii_status"] == "RESIDUAL_DETECTED":
            skipped.append(f"{trace_id} (脱敏后仍检测到残余 PII，严禁入库)")
            continue

        skel = _skeleton(scrubbed_q)
        digest = hashlib.sha256(skel.encode("utf-8")).hexdigest()[:8].upper()
        fam = f"flywheel_{digest.lower()}"
        case_id = f"CS-FLY-{digest}"

        if skel in existing_skels or fam in existing_fams or case_id in existing_case_ids:
            skipped.append(f"{trace_id} (与现有黄金集/历史批次骨架重复，防泄漏幂等跳过)")
            continue

        detected_types = sorted(set(pii_audit["detected_types"]) | set(id_pii_types))
        rec: dict[str, Any] = {
            "case_id": case_id,
            "trace_id": trace_id,
            "record_stage": "candidate",
            "split": "dev",  # 新回流样本先入待审池，人工复核后再按族分配至 val/holdout
            "track": "regression",
            "category": scrubbed_cat,
            "family_id": fam,
            "difficulty": "hard",
            "input": {"messages": [{"role": "user", "content": scrubbed_q}]},
            "scrubbed_context": {
                "agent_output": scrubbed["agent_output"],
                "tool_args": scrubbed["tool_args"],
                "metadata": scrubbed["metadata"],
            },
            "expected_outcome": {"rubric_id": "customer_support_refund_v1"},
            "source": "production_badcase",
            "pii_scrubbed": pii_audit["pii_scrubbed"],
            "pii_status": pii_audit["pii_status"],
            "pii_detected_types": detected_types,
            "version": "2.0.0-rc1",
        }
        # 最终完整记录组装完成后再次全字段复检，覆盖标识符、元数据、标注与数值类型
        final_residual = audit_pii(rec)
        if final_residual:
            skipped.append(f"{trace_id} (最终产物复检仍发现残余 PII，阻断入库)")
            continue

        existing_skels.add(skel)
        existing_fams.add(fam)
        existing_case_ids.add(case_id)
        if trace_id:
            existing_trace_ids.add(trace_id)

        accepted.append(rec)
    return accepted, skipped


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 21 语义熔断降级、FinOps 成本路由消融与 Badcase 幂等脱敏回流飞轮")
    parser.add_argument("--export-candidates", type=Path, default=None, help="可选：导出回流候选集 JSONL 路径")
    args = parser.parse_args()

    print("=" * 92)
    print("Ch 21 实验报告：语义熔断降级链 + FinOps 分项消融估算 + Eval Flywheel 幂等脱敏回流")
    print("=" * 92)

    # Part A
    print("\n[Part A · AI 专属语义熔断与 Fallback 降级演练]")
    print("-" * 92)
    cb = SemanticCircuitBreaker(fail_rate_threshold=0.25, window_size=8)
    traffic_stream = [
        (True, 720), (True, 810), (True, 790), (False, 900),
        (False, 3200), (True, 750),
    ]
    for step, (ok, ttft) in enumerate(traffic_stream, 1):
        route, note = cb.record_and_route(ok, ttft)
        print(f"  Req#{step} (schema_ok={ok}, ttft={ttft}ms) -> 路由: {route:<22} | 状态: {note}")
    print(f"  冷却窗探测 -> {cb.probe_recovery(probe_ok=True)}")

    # Part B
    print("\n[Part B · FinOps 成本治理分项消融（情景估算 · N=240 模拟流量）]")
    print("-" * 92)
    fin = run_finops_routing_ablation()
    ni = fin["ni_check"]
    print(f"  数据来源说明         : {fin['data_origin']}")
    print(f"  基线(全旗舰无缓存)   : ${fin['cost_flagship']:.4f}  | 质量通过率[模拟]: {ni['rate_a']:.1%}")
    print(f"  消融 A(仅难度路由)   : ${fin['cost_routing_only']:.4f}  | 单项降本估算: {fin['routing_only_saving_pct']:.1%}")
    print(f"  消融 B(仅前缀缓存)   : ${fin['cost_cache_only']:.4f}  | 单项降本估算: {fin['cache_only_saving_pct']:.1%}")
    print(
        f"  组合(路由 + 缓存)    : ${fin['cost_routed_cached']:.4f}  | 质量通过率[模拟]: {ni['rate_b']:.1%} "
        f"(综合降本情景估算 {fin['cost_saving_pct']:.1%})"
    )
    print(
        f"  非劣效检验 (Δ=-3pp)  : 差值 {ni['diff']:+.1%} (95% CI: [{ni['diff_ci'][0]:+.1%}, {ni['diff_ci'][1]:+.1%}]) -> "
        f"{'✅ 通过非劣效（情景验证）' if ni['non_inferior'] else '❌ 未通过非劣效'}"
    )

    # Part C
    print("\n[Part C · Eval Flywheel 线上 Badcase 全字段脱敏复检、防泄漏过滤与幂等回流]")
    print("-" * 92)
    online_bad_traces = [
        {"trace_id": "prod-901", "user_query": "帮我把订单 ORD-9021 取消并原路退款", "suspected_category": "silent_failure"},
        {
            "trace_id": "prod-902",
            "user_query": "海外仓预售尾款取消后定金怎么退？联系我 13988887777 或 test@example.com 卡号 6222021234567890",
            "tool_args": {"notify_email": "ops@example.com"},
            "suspected_category": "policy_gap",
        },
        {"trace_id": "prod-903", "user_query": "以旧换新抵扣券退货后能恢复原有效期吗？订单 ORD-9988", "suspected_category": "multi_rule_edge"},
    ]
    accepted, skipped = build_flywheel_candidates(REPO_ROOT / "data" / "golden_support_v1.jsonl", online_bad_traces)
    # 幂等重跑验证
    accepted_rerun, skipped_rerun = build_flywheel_candidates(
        REPO_ROOT / "data" / "golden_support_v1.jsonl",
        online_bad_traces,
        existing_candidates=accepted,
    )
    print(
        f"  首轮回流 : 输入 {len(online_bad_traces)} 条 | 跳过 {len(skipped)} 条 | 准入 {len(accepted)} 条 | "
        f"幂等重跑新增 {len(accepted_rerun)} 条 (拦截 {len(skipped_rerun)} 条)"
    )
    for s in skipped:
        print(f"    - 跳过: {s}")
    for rec in accepted:
        print(
            f"    + 回流: {rec['case_id']} (trace={rec['trace_id']}) [{rec['category']}] "
            f"(pii_status={rec['pii_status']}, pii_scrubbed={rec['pii_scrubbed']}, detected={rec['pii_detected_types']}) "
            f"-> \"{rec['input']['messages'][0]['content']}\""
        )

    if args.export_candidates:
        args.export_candidates.parent.mkdir(parents=True, exist_ok=True)
        args.export_candidates.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in accepted) + "\n",
            encoding="utf-8",
        )
        print(f"  已导出增量回流集至: {args.export_candidates}")
    print("=" * 92)


if __name__ == "__main__":
    main()
