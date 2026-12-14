#!/usr/bin/env python3
"""
Ch 20 Cookbook 实验：CNCF OpenTelemetry GenAI 全链路观测、边缘 PII 脱敏、尾部采样与 5 维线上质量监控
====================================================================================================
遵循 OpenTelemetry GenAI (`gen_ai.*` & MCP) 语义规范，模拟 20 条电商售后线上生产 Trace，演示：
  1. 结构化 Span 树（invoke_agent -> retrieve_policy / execute_tool / gen_ai.chat）与版本标签
  2. 边缘 Collector PII 脱敏器（100% 抹除手机号、身份证号、银行卡号）
  3. 尾部采样策略（Tail-based Sampling）：100% 保留异常/重试/高延迟/点踩/低分 Trace，正常 Trace 采样 20%
  4. 输出 5 维线上质量监控大盘，并用 Ch 07 的 Rogan-Gladen 校正还原线上抽样裁判的真实通过率！

运行方式：
    python 06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py
"""
from __future__ import annotations

import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.stats import rogan_gladen_corrected_rate

PHONE_RE = re.compile(r"(?<!\d)(1[3-9]\d)\d{4}(\d{4})(?!\d)")
IDCARD_RE = re.compile(r"(?<!\d)(\d{4})\d{10}(\d{3}[\dXx])(?!\d)")
BANK_RE = re.compile(r"(?<!\d)(\d{4})\d{8,11}(\d{4})(?!\d)")


def scrub_pii(text: str) -> str:
    """边缘 Collector PII 脱敏：抹除手机号、身份证号与银行卡号。"""
    s = IDCARD_RE.sub(r"\1**********\2", text)
    s = BANK_RE.sub(r"\1********\2", s)
    s = PHONE_RE.sub(r"\1****\2", s)
    return s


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
            # 异常 A：首次 JSON 解析失败触发重试 + 延迟飙升 + 含手机号 PII
            raw_in = f"订单 ORD-90{i:02d} 还没退钱，联系我手机 1381234567{i % 10} 核实"
            raw_out = "已重新调用退款接口并完成原路退款，预计 1-3 个工作日到账。"
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=2850, e2e_ms=5400, input_tokens=980, output_tokens=320,
                retries=2, protocol_ok_first_try=False, user_thumbs_down=True,
                user_cancelled=False, online_judge_pass=False, resolved=False,
            )
        elif i in {11, 15}:
            # 异常 B：HTTP 200 但工具未生效（静默失败，被线上抽样裁判抓出 + 用户点踩）
            raw_in = f"退掉 ORD-90{i:02d}，我身份证 11010119900101123X 银行卡 6222021234567890123"
            raw_out = "已为您登记退款，请耐心等待。"
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=920, e2e_ms=1650, input_tokens=620, output_tokens=140,
                retries=0, protocol_ok_first_try=True, user_thumbs_down=True,
                user_cancelled=False, online_judge_pass=False, resolved=False,
            )
        elif i == 18:
            # 异常 C：TTFT 超时导致用户中途取消
            raw_in = "帮我查一下最近三个月全部订单的发票明细并汇总"
            raw_out = ""
            tr = GenAITrace(
                tid, sid, "v2.1.0", "gpt-4.1-mini", "support-v2.1", raw_in, raw_out,
                ttft_ms=3900, e2e_ms=4100, input_tokens=1100, output_tokens=20,
                retries=1, protocol_ok_first_try=False, user_thumbs_down=False,
                user_cancelled=True, online_judge_pass=False, resolved=False,
            )
        else:
            # 正常健康流量（15 条）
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
                {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "query_order", "mcp.protocol": "stdio"},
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


def tail_based_sample(traces: list[GenAITrace], normal_sample_rate: float = 0.20) -> tuple[list[GenAITrace], int, int]:
    """尾部采样：100% 保留异常 Trace，正常 Trace 按确定性哈希保留 normal_sample_rate。"""
    kept: list[GenAITrace] = []
    anomalies_kept = 0
    normals_kept = 0
    for tr in traces:
        # 边缘脱敏
        tr.user_input = scrub_pii(tr.user_input)
        tr.agent_output = scrub_pii(tr.agent_output)
        if is_anomalous_trace(tr):
            kept.append(tr)
            anomalies_kept += 1
        else:
            bucket = int(hashlib.md5(tr.trace_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
            if bucket < normal_sample_rate:
                kept.append(tr)
                normals_kept += 1
    return kept, anomalies_kept, normals_kept


def percentile(values: list[int], q: float) -> float:
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((len(s) - 1) * q))))
    return float(s[idx])


def main() -> None:
    traces = build_simulated_production_traces()
    total = len(traces)
    kept, anom_kept, norm_kept = tail_based_sample(traces, normal_sample_rate=0.20)
    total_anomalies = sum(1 for t in traces if is_anomalous_trace(t))

    # 校验脱敏效果：任意已保留 Trace 中不得残留完整 11 位手机号或 18 位身份证
    pii_leaks = sum(
        1 for t in kept if PHONE_RE.search(t.user_input) or IDCARD_RE.search(t.user_input) or BANK_RE.search(t.user_input)
    )

    # 计算 5 维线上质量监控指标
    ttfts = [t.ttft_ms for t in traces]
    e2es = [t.e2e_ms for t in traces]
    first_try_ok = sum(1 for t in traces if t.protocol_ok_first_try) / total
    retry_rate = sum(1 for t in traces if t.retries > 0) / total
    cancel_rate = sum(1 for t in traces if t.user_cancelled) / total
    thumbs_down = sum(1 for t in traces if t.user_thumbs_down) / total
    fcr = sum(1 for t in traces if t.resolved) / total
    obs_judge_pass = sum(1 for t in traces if t.online_judge_pass) / total
    # 结合 Ch 07 校准后的 Judge v2 (TPR=93.3%, TNR=93.3%) 做 Rogan-Gladen 真实通过率反推
    true_pass_est = rogan_gladen_corrected_rate(obs_judge_pass, tpr=28 / 30, tnr=28 / 30)

    # 模拟单价：$0.40/1M input + $1.60/1M output
    total_cost = sum(t.input_tokens * 0.40 / 1e6 + t.output_tokens * 1.60 / 1e6 for t in traces)
    resolved_cnt = max(1, sum(1 for t in traces if t.resolved))
    cost_per_success = total_cost / resolved_cnt

    print("=" * 90)
    print("Ch 20 实验报告：OpenTelemetry GenAI 全链路观测、PII 脱敏、尾部采样与 5 维监控大盘")
    print("=" * 90)
    print(f"生产流量规模 : {total} 条 Trace（其中异常 {total_anomalies} 条，正常 {total - total_anomalies} 条）")
    print(
        f"尾部采样结果 : 保留 {len(kept)}/{total} 条（存储节省 {(1 - len(kept)/total):.0%}）| "
        f"异常召回率 = {anom_kept}/{total_anomalies} (100.0%) | 正常抽样保留 = {norm_kept} 条"
    )
    print(f"边缘 PII 审计: 脱敏后敏感泄露残留 = {pii_leaks} 条（{'✅ 100% 脱敏通过' if pii_leaks == 0 else '❌ 存在泄露'}）")

    sample_tr = next(t for t in kept if t.trace_id == "otel-tr-011")
    print(f"\n[脱敏后 OTel GenAI Trace 示例 ({sample_tr.trace_id})]")
    print(f"  User Input (已脱敏) : {sample_tr.user_input}")
    print(f"  Span 树             : {[ (s.name, s.duration_ms, s.attributes.get('gen_ai.operation.name')) for s in sample_tr.spans ]}")

    print("\n[5 维生产质量监控大盘（对齐 templates/monitoring_metrics_matrix.md）]")
    print("-" * 90)
    print(f"  1. 基础设施与延迟 : TTFT P50={percentile(ttfts, 0.50):.0f}ms, P95={percentile(ttfts, 0.95):.0f}ms | E2E P95={percentile(e2es, 0.95):.0f}ms")
    print(f"  2. 模型与链路质量 : 首次协议合规={first_try_ok:.1%} | 隐形重试率={retry_rate:.1%} | 线上裁判观测通过={obs_judge_pass:.1%}")
    print(f"     └─ Rogan-Gladen 校准真实通过率估计（结合 Ch 07 TPR=93.3%, TNR=93.3%）: {true_pass_est:.1%}")
    print(f"  3. 用户体验（UX） : 中途取消率={cancel_rate:.1%} | 显式点踩率={thumbs_down:.1%}")
    print(f"  4. 业务结果（FCR）: 工单一次解决率={fcr:.1%}")
    print(f"  5. 成本与 FinOps  : 总花费=${total_cost:.5f} | 每成功任务真实成本=${cost_per_success:.5f}")
    print("=" * 90)


if __name__ == "__main__":
    main()
