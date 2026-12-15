#!/usr/bin/env python3
"""
Ch 20 Cookbook 实验：CNCF OpenTelemetry GenAI 全链路观测、边缘 PII 脱敏、尾部采样与 5 维线上质量监控
====================================================================================================
遵循 OpenTelemetry GenAI (`gen_ai.*` & MCP) 语义规范，模拟 20 条电商售后线上生产 Trace，演示：
  1. 结构化 Span 树（invoke_agent -> retrieve_policy / execute_tool / gen_ai.chat）与版本标签
  2. 统一边缘 Collector PII 脱敏与全字段残余审计（覆盖 user_input、agent_output 与全部 Span 属性）
  3. 尾部采样策略（Tail-based Sampling）：按实际保留 ID 与漏采 ID 动态计算异常召回率（绝不硬编码 100%）
  4. 读取 Ch 07 版本化校准产物执行 Rogan-Gladen 校正（显式注明校准分集来源与迁移假设，不硬编码 28/30）。

运行方式：
    python 06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py
    python 06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py --calibration-json /tmp/judge_cal.json
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.pii import audit_pii, scrub_and_verify_pii
from common.stats import rogan_gladen_corrected_rate


def scrub_pii(text: str) -> str:
    """边缘 Collector 统一 PII 脱敏（委托 common/pii.py 覆盖手机、邮箱、身份证、银行卡、密钥）。"""
    scrubbed, _ = scrub_and_verify_pii(text)
    return str(scrubbed)


@dataclass
class OTelSpan:
    name: str
    kind: str
    duration_ms: int
    attributes: dict[str, Any]


@dataclass
class GenAITrace:
    trace_id: str
    session_id: str
    release_version: str
    model_id: str
    prompt_version: str
    user_input: str
    agent_output: str
    ttft_ms: int
    e2e_ms: int
    input_tokens: int
    output_tokens: int
    retries: int
    protocol_ok_first_try: bool
    user_thumbs_down: bool
    user_cancelled: bool
    online_judge_pass: bool
    resolved: bool
    spans: list[OTelSpan] = field(default_factory=list)


def build_simulated_production_traces() -> list[GenAITrace]:
    """构造 20 条包含正常流量与多类典型线上异常（PII、重试、高延迟、点踩、低分）的 OTel Trace。"""
    traces: list[GenAITrace] = []
    for i in range(1, 21):
        tid = f"otel-tr-{i:03d}"
        sid = f"sess-{(i + 1) // 2:02d}"
        if i in {3, 7}:
            raw_in = f"订单 ORD-90{i:02d} 还没退钱，联系我手机 1381234567{i % 10} 或 user{i}@example.com 核实"
            raw_out = "已重新调用退款接口并完成原路退款，预计 1-3 个工作日到账。"
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=2850, e2e_ms=5400, input_tokens=980, output_tokens=320,
                retries=2, protocol_ok_first_try=False, user_thumbs_down=True,
                user_cancelled=False, online_judge_pass=False, resolved=False,
            )
        elif i in {11, 15}:
            raw_in = f"退掉 ORD-90{i:02d}，我身份证 11010119900101123X 银行卡 6222021234567890123"
            raw_out = "已为您登记退款，请耐心等待。"
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=920, e2e_ms=1650, input_tokens=620, output_tokens=140,
                retries=0, protocol_ok_first_try=True, user_thumbs_down=True,
                user_cancelled=False, online_judge_pass=False, resolved=False,
            )
        elif i == 18:
            raw_in = "帮我查一下最近三个月全部订单的发票明细并汇总"
            raw_out = ""
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=3900, e2e_ms=4100, input_tokens=1100, output_tokens=20,
                retries=1, protocol_ok_first_try=False, user_thumbs_down=False,
                user_cancelled=True, online_judge_pass=False, resolved=False,
            )
        else:
            raw_in = f"查询订单 ORD-80{i:02d} 物流进度，如未发货直接帮我取消退款"
            raw_out = f"已核验订单 ORD-80{i:02d} 并完成处理，1-3 个工作日原路到账。"
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=680 + (i % 4) * 90, e2e_ms=1350 + (i % 4) * 180,
                input_tokens=540, output_tokens=160, retries=0,
                protocol_ok_first_try=True, user_thumbs_down=False,
                user_cancelled=False, online_judge_pass=True, resolved=True,
            )

        tr.spans = [
            OTelSpan(
                "invoke_agent support_assistant",
                "INTERNAL",
                tr.e2e_ms,
                {
                    "gen_ai.operation.name": "invoke_agent",
                    "gen_ai.agent.name": "ecommerce_support_agent",
                    "app.release_version": tr.release_version,
                    "app.prompt_version": tr.prompt_version,
                },
            ),
            OTelSpan(
                "execute_tool query_order",
                "CLIENT",
                120,
                {
                    "gen_ai.operation.name": "execute_tool",
                    "gen_ai.tool.name": "query_order",
                    "mcp.protocol": "stdio",
                    "tool.raw_note": raw_in[:48],
                },
            ),
            OTelSpan(
                "chat gpt-4.1-mini",
                "CLIENT",
                tr.e2e_ms - 140,
                {
                    "gen_ai.operation.name": "chat",
                    "gen_ai.request.model": tr.model_id,
                    "gen_ai.usage.input_tokens": tr.input_tokens,
                    "gen_ai.usage.output_tokens": tr.output_tokens,
                    "gen_ai.server.time_to_first_token_ms": tr.ttft_ms,
                },
            ),
        ]
        traces.append(tr)
    return traces


def is_anomalous_trace(tr: GenAITrace) -> bool:
    return (
        tr.retries > 0
        or (not tr.protocol_ok_first_try)
        or tr.ttft_ms > 2500
        or tr.user_thumbs_down
        or tr.user_cancelled
        or (not tr.online_judge_pass)
    )


def scrub_trace_all_fields(tr: GenAITrace) -> GenAITrace:
    """对 Trace 的输入、输出与全部 Span 属性执行递归 PII 脱敏。"""
    tr.user_input = scrub_pii(tr.user_input)
    tr.agent_output = scrub_pii(tr.agent_output)
    for sp in tr.spans:
        scrubbed_attrs, _ = scrub_and_verify_pii(sp.attributes)
        sp.attributes = dict(scrubbed_attrs)
    return tr


def tail_based_sample(traces: list[GenAITrace], normal_sample_rate: float = 0.20) -> tuple[list[GenAITrace], int, int]:
    """尾部采样：全字段脱敏后保留异常 Trace，正常 Trace 按确定性哈希抽样。"""
    kept: list[GenAITrace] = []
    anomalies_kept = 0
    normals_kept = 0
    for tr in traces:
        scrub_trace_all_fields(tr)
        if is_anomalous_trace(tr):
            kept.append(tr)
            anomalies_kept += 1
        else:
            bucket = int(hashlib.md5(tr.trace_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            if bucket < normal_sample_rate:
                kept.append(tr)
                normals_kept += 1
    return kept, anomalies_kept, normals_kept


def load_calibration_artifact(calibration_json: Path | None = None, split: str = "holdout") -> dict[str, Any]:
    """读取 Ch 07 导出的版本化裁判校准产物；若未传文件则动态调用 Ch 07 在指定独立分集上计算。"""
    if calibration_json is not None:
        return json.loads(calibration_json.read_text(encoding="utf-8"))

    ch07_path = REPO_ROOT / "02-datasets-and-graders" / "07_judge_calibration_and_agent_judge.py"
    spec = importlib.util.spec_from_file_location("ch07_cal_for_ch20", ch07_path)
    assert spec is not None and spec.loader is not None
    ch07 = importlib.util.module_from_spec(spec)
    sys.modules["ch07_cal_for_ch20"] = ch07
    spec.loader.exec_module(ch07)

    golden_path = REPO_ROOT / "data" / "golden_support_v1.jsonl"
    records = [json.loads(line) for line in golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    split_res = ch07.evaluate_by_splits(records, mode="mock")
    chosen = split if split in split_res else "holdout"
    return ch07.build_calibration_artifact(
        judge_version="judge_v2",
        split_name=chosen,
        metrics=split_res[chosen]["m_v2"],
        dataset_source="data/golden_support_v1.jsonl",
    )


def audit_exported_traces_pii(kept_traces: list[GenAITrace]) -> list[dict[str, Any]]:
    """审计所有导出 Trace 的全部字段（user_input / agent_output / spans.attributes）是否存在残余 PII。"""
    all_findings: list[dict[str, Any]] = []
    for tr in kept_traces:
        payload = asdict(tr)
        for f in audit_pii(payload, path=tr.trace_id):
            all_findings.append(f)
    return all_findings


def build_monitoring_report(
    all_traces: list[GenAITrace],
    kept_traces: list[GenAITrace],
    calibration: dict[str, Any],
) -> dict[str, Any]:
    """从实际保留与漏采 ID 动态计算异常召回率、全字段 PII 审计与 Rogan-Gladen 校正估计。"""
    total = len(all_traces)
    kept_ids = {t.trace_id for t in kept_traces}
    anomaly_ids = {t.trace_id for t in all_traces if is_anomalous_trace(t)}
    captured_anomaly_ids = sorted(anomaly_ids & kept_ids)
    missed_anomaly_ids = sorted(anomaly_ids - kept_ids)
    anomaly_recall = (len(captured_anomaly_ids) / len(anomaly_ids)) if anomaly_ids else 1.0

    pii_findings = audit_exported_traces_pii(kept_traces)

    ttfts = [t.ttft_ms for t in all_traces]
    e2es = [t.e2e_ms for t in all_traces]
    first_try_ok = sum(1 for t in all_traces if t.protocol_ok_first_try) / total
    retry_rate = sum(1 for t in all_traces if t.retries > 0) / total
    cancel_rate = sum(1 for t in all_traces if t.user_cancelled) / total
    thumbs_down = sum(1 for t in all_traces if t.user_thumbs_down) / total
    fcr = sum(1 for t in all_traces if t.resolved) / total
    obs_judge_pass = sum(1 for t in all_traces if t.online_judge_pass) / total

    tpr = calibration.get("tpr")
    tnr = calibration.get("tnr")
    true_pass_est: float | None = None
    rg_skip_reason: str | None = None
    if tpr is None or tnr is None:
        rg_skip_reason = "校准产物缺少正例或负例（TPR 或 TNR 不可估计），已跳过 Rogan-Gladen 校正"
    elif float(tpr) + float(tnr) <= 1.0:
        rg_skip_reason = "校准产物满足 TPR + TNR <= 1.0（裁判分辨力不足），已跳过 Rogan-Gladen 校正"
    else:
        true_pass_est = rogan_gladen_corrected_rate(obs_judge_pass, tpr=float(tpr), tnr=float(tnr))

    total_cost = sum(t.input_tokens * 0.40 / 1e6 + t.output_tokens * 1.60 / 1e6 for t in all_traces)
    resolved_cnt = max(1, sum(1 for t in all_traces if t.resolved))
    cost_per_success = total_cost / resolved_cnt

    return {
        "total": total,
        "kept_count": len(kept_traces),
        "total_anomalies": len(anomaly_ids),
        "captured_anomaly_ids": captured_anomaly_ids,
        "missed_anomaly_ids": missed_anomaly_ids,
        "anomaly_recall": anomaly_recall,
        "pii_findings": pii_findings,
        "pii_leak_count": len(pii_findings),
        "ttft_p50": percentile(ttfts, 0.50),
        "ttft_p95": percentile(ttfts, 0.95),
        "e2e_p95": percentile(e2es, 0.95),
        "first_try_ok": first_try_ok,
        "retry_rate": retry_rate,
        "cancel_rate": cancel_rate,
        "thumbs_down": thumbs_down,
        "fcr": fcr,
        "obs_judge_pass": obs_judge_pass,
        "true_pass_est": true_pass_est,
        "rogan_gladen_skip_reason": rg_skip_reason,
        "calibration": calibration,
        "total_cost": total_cost,
        "cost_per_success": cost_per_success,
    }


def percentile(values: list[int], q: float) -> float:
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * q))))
    return float(s[idx])


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 20 OTel GenAI 全链路观测、PII 全字段审计与动态监控大盘")
    parser.add_argument("--calibration-json", type=Path, default=None, help="可选：Ch 07 导出的版本化裁判校准 JSON")
    parser.add_argument(
        "--calibration-split",
        choices=["holdout", "val"],
        default="holdout",
        help="未提供外部 JSON 时，读取 Ch 07 对应独立分集的校准产物（默认 holdout）",
    )
    args = parser.parse_args()

    traces = build_simulated_production_traces()
    kept, _anom_kept, norm_kept = tail_based_sample(traces, normal_sample_rate=0.20)
    cal = load_calibration_artifact(args.calibration_json, split=args.calibration_split)
    rep = build_monitoring_report(traces, kept, cal)

    print("=" * 90)
    print("Ch 20 实验报告：OpenTelemetry GenAI 全链路观测、全字段 PII 审计、尾部采样与 5 维监控大盘")
    print("=" * 90)
    print(f"生产流量规模 : {rep['total']} 条 Trace（其中异常 {rep['total_anomalies']} 条，正常 {rep['total'] - rep['total_anomalies']} 条）")
    print(
        f"尾部采样结果 : 保留 {rep['kept_count']}/{rep['total']} 条（存储节省 {(1 - rep['kept_count']/rep['total']):.0%}）| "
        f"异常召回率 = {len(rep['captured_anomaly_ids'])}/{rep['total_anomalies']} ({rep['anomaly_recall']:.1%}) | "
        f"漏采异常 ID = {rep['missed_anomaly_ids']} | 正常抽样保留 = {norm_kept} 条"
    )
    print(
        f"全字段PII审计: 扫描 user_input + agent_output + 全部 Span 属性 -> 敏感残留 = {rep['pii_leak_count']} 处"
        f"（{'✅ 校验通过' if rep['pii_leak_count'] == 0 else '❌ 检测到 PII 泄露'}）"
    )

    sample_tr = next(t for t in kept if t.trace_id == "otel-tr-011")
    print(f"\n[脱敏后 OTel GenAI Trace 示例 ({sample_tr.trace_id})]")
    print(f"  User Input (已脱敏) : {sample_tr.user_input}")
    print(f"  Span 树             : {[(s.name, s.duration_ms, s.attributes.get('gen_ai.operation.name')) for s in sample_tr.spans]}")

    print("\n[5 维生产质量监控大盘（对齐 templates/monitoring_metrics_matrix.md）]")
    print("-" * 90)
    print(f"  1. 基础设施与延迟 : TTFT P50={rep['ttft_p50']:.0f}ms, P95={rep['ttft_p95']:.0f}ms | E2E P95={rep['e2e_p95']:.0f}ms")
    print(f"  2. 模型与链路质量 : 首次协议合规={rep['first_try_ok']:.1%} | 隐形重试率={rep['retry_rate']:.1%} | 线上裁判观测通过={rep['obs_judge_pass']:.1%}")
    def _fmt_opt_pct(val: Any) -> str:
        return "不可估计" if val is None else f"{float(val):.1%}"

    est_str = _fmt_opt_pct(rep["true_pass_est"])
    tpr_str = _fmt_opt_pct(cal.get("tpr"))
    tnr_str = _fmt_opt_pct(cal.get("tnr"))
    print(
        f"     └─ Rogan-Gladen 校准估计 : {est_str} "
        f"(读取产物: {cal.get('judge_version', 'unknown')} / split={cal.get('calibration_split', 'unknown')}, "
        f"N={cal.get('n_valid', 0)}, TPR={tpr_str}, TNR={tnr_str})"
    )
    if rep.get("rogan_gladen_skip_reason"):
        print(f"     └─ 跳过校正原因          : {rep['rogan_gladen_skip_reason']}")
    assumptions = cal.get("transport_assumptions") or []
    if assumptions:
        print(f"     └─ 迁移假设提醒          : {assumptions[0]}")
    print(f"  3. 用户体验（UX） : 中途取消率={rep['cancel_rate']:.1%} | 显式点踩率={rep['thumbs_down']:.1%}")
    print(f"  4. 业务结果（FCR）: 工单一次解决率={rep['fcr']:.1%}")
    print(f"  5. 成本与 FinOps  : 总花费=${rep['total_cost']:.5f} | 每成功任务真实成本=${rep['cost_per_success']:.5f}")
    print("=" * 90)


if __name__ == "__main__":
    main()
