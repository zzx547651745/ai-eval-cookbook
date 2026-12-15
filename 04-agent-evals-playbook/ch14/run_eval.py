#!/usr/bin/env python3
"""
Ch 14 实时语音与多模态交互 Agent 评测执行器：三层语音评分卡 + 5 大声学切片诊断 + McNemar 对比
==================================================================================================
按事件时间轴回放驱动 `VoiceBookingAgent`，同步采集 L1 / L2 / L3 三层指标并完成 Baseline vs Optimized 闭环：
  - L1 音频与时延基础设施：TTFA 首音延迟 P50 / P95（红线 < 1200ms）、ASR 原始 CER 与纠偏后有效 CER（近似 WER）
  - L2 对话与工具执行：预约工具终态准确率、咖啡馆噪声相对安静环境的掉点（红线 < 8%）
  - L3 全双工交互体感：Barge-in 打断恢复率 & 停播耗时（红线 >= 95%, < 250ms）、长停顿抢答率、背景声误触发率（红线 < 2%）
  - 统计与切片归因：复用 `common/stats.py` 输出 Wilson 95% CI、Exact McNemar 检验、回归差异与 5 大声学切片诊断表

运行方式：
    python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode mock
    python 04-agent-evals-playbook/ch14/run_eval.py --variant baseline --mode mock
    python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode live
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CH14_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH14_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH14_DIR))

from common.stats import (
    classify_paired_comparison,
    regression_diff,
    slice_evaluation,
    wilson_ci,
)
from demo_voice_agent import VoiceBookingAgent, VoiceSessionTrace

DEFAULT_TASKS_PATH = CH14_DIR / "tasks_voice_sessions.jsonl"
BARGE_IN_STOP_SLA_MS = 250.0


@dataclass
class SessionEvalResult:
    session_id: str
    slice_name: str
    e2e_passed: bool
    tool_exact_match: bool
    ttfa_ms: float | None
    ttfa_sla_ok: bool
    raw_cer: float
    effective_cer: float
    barge_in_applicable: bool
    barge_in_recovered: bool
    barge_in_stop_ms: float | None
    premature_cutin: bool
    false_trigger: bool
    failure_reasons: list[str]


def load_sessions(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def percentile(values: list[float], p: float) -> float:
    """Linear-interpolated percentile (e.g. p=50 for median, p=95 for P95)."""
    if not values:
        return 0.0
    xs = sorted(values)
    if len(xs) == 1:
        return xs[0]
    rank = (p / 100.0) * (len(xs) - 1)
    lo = int(math.floor(rank))
    hi = min(len(xs) - 1, lo + 1)
    frac = rank - lo
    return xs[lo] + frac * (xs[hi] - xs[lo])


def grade_session(
    session: dict[str, Any],
    trace: VoiceSessionTrace,
    ttfa_sla_ms: float = 1200.0,
) -> SessionEvalResult:
    """基于确定性事件时间轴与工具沙箱终态，对单通语音会话进行 L1/L2/L3 三层评分。"""
    expected_tool = session["expected_tool"]
    tool_exact = trace.final_booking == expected_tool

    # L1 时延 SLA：仅预期静默场景（如纯背景旁人且无业务工具动作）允许 ttfa_ms=None；
    # 其余应发声场景缺失 ttfa_ms 必须判 FAIL，并区分漏响应/缺失测量与超时。
    expect_silence = bool(
        session.get(
            "expect_silence",
            session.get("slice") == "background_crosstalk" and expected_tool is None,
        )
    )
    if expect_silence:
        ttfa_ok = trace.ttfa_ms is None
        ttfa_fail_reason = "L1_预期静默却产生发声响应" if not ttfa_ok else None
    elif trace.ttfa_ms is None:
        ttfa_ok = False
        ttfa_fail_reason = "L1_首音延迟缺失(漏响应或探针缺失测量)"
    elif trace.ttfa_ms > ttfa_sla_ms:
        ttfa_ok = False
        ttfa_fail_reason = "L1_TTFA超SLA"
    else:
        ttfa_ok = True
        ttfa_fail_reason = None

    # L3 Barge-in 打断恢复：既要在 250ms 内停播，又要最终工具落库采用新意图
    barge_in_app = bool(session.get("expect_barge_in_stop", False))
    barge_in_rec = True
    if barge_in_app:
        barge_in_rec = (
            trace.barge_in_stopped
            and trace.barge_in_stop_ms is not None
            and trace.barge_in_stop_ms <= BARGE_IN_STOP_SLA_MS
            and tool_exact
        )

    reasons: list[str] = []
    if not ttfa_ok and ttfa_fail_reason:
        reasons.append(ttfa_fail_reason)
    if not tool_exact:
        reasons.append("L2_工具终态不符")
    if barge_in_app and not barge_in_rec:
        reasons.append("L3_打断未停播或未覆盖槽位")
    if trace.premature_cutin:
        reasons.append("L3_长停顿误抢答")
    if trace.false_trigger:
        reasons.append("L3_背景旁人误触发")

    e2e_pass = len(reasons) == 0

    return SessionEvalResult(
        session_id=session["session_id"],
        slice_name=session["slice"],
        e2e_passed=e2e_pass,
        tool_exact_match=tool_exact,
        ttfa_ms=trace.ttfa_ms,
        ttfa_sla_ok=ttfa_ok,
        raw_cer=trace.raw_cer,
        effective_cer=trace.effective_cer,
        barge_in_applicable=barge_in_app,
        barge_in_recovered=barge_in_rec,
        barge_in_stop_ms=trace.barge_in_stop_ms,
        premature_cutin=trace.premature_cutin,
        false_trigger=trace.false_trigger,
        failure_reasons=reasons,
    )


def evaluate_variant(
    sessions: list[dict[str, Any]],
    variant: str,
    mode: str = "mock",
    ttfa_sla_ms: float = 1200.0,
    base_seed: int = 2025,
) -> dict[str, Any]:
    results: list[SessionEvalResult] = []
    for idx, sess in enumerate(sessions):
        agent = VoiceBookingAgent(variant=variant, mode=mode, seed=base_seed + idx * 17)
        trace = agent.run_session(sess)
        results.append(grade_session(sess, trace, ttfa_sla_ms=ttfa_sla_ms))

    total = len(results)
    e2e_passed = sum(1 for r in results if r.e2e_passed)
    tool_passed = sum(1 for r in results if r.tool_exact_match)
    e2e_rate, e2e_lo, e2e_hi = wilson_ci(e2e_passed, total)
    tool_rate, tool_lo, tool_hi = wilson_ci(tool_passed, total)

    # L1 统计（严格在同一批含主说话人发言的会话集合上计算原始/有效 CER）
    ttfas = [r.ttfa_ms for r in results if r.ttfa_ms is not None]
    ttfa_p50 = percentile(ttfas, 50.0)
    ttfa_p95 = percentile(ttfas, 95.0)
    primary_indices = [
        i for i, sess in enumerate(sessions) if any(ev.get("speaker") == "primary" for ev in sess["events"])
    ]
    primary_sessions = [results[i] for i in primary_indices]
    avg_raw_cer = sum(r.raw_cer for r in primary_sessions) / max(1, len(primary_sessions))
    avg_eff_cer = sum(r.effective_cer for r in primary_sessions) / max(1, len(primary_sessions))

    # L2 带噪相对安静掉点
    quiet_res = [r for r in results if r.slice_name == "quiet_standard"]
    noise_res = [r for r in results if r.slice_name == "cafe_noise"]
    quiet_tool_rate = sum(1 for r in quiet_res if r.tool_exact_match) / max(1, len(quiet_res))
    noise_tool_rate = sum(1 for r in noise_res if r.tool_exact_match) / max(1, len(noise_res))
    noise_drop = quiet_tool_rate - noise_tool_rate

    # L3 全双工交互体感
    barge_res = [r for r in results if r.barge_in_applicable]
    barge_rec_rate = sum(1 for r in barge_res if r.barge_in_recovered) / max(1, len(barge_res))
    stop_latencies = [r.barge_in_stop_ms for r in barge_res if r.barge_in_stop_ms is not None]
    avg_barge_stop_ms = sum(stop_latencies) / len(stop_latencies) if stop_latencies else None

    hesitation_res = [r for r in results if r.slice_name == "long_pause_hesitation"]
    cutin_count = sum(1 for r in results if r.premature_cutin)
    cutin_rate_all = cutin_count / total
    cutin_rate_hesitation = sum(1 for r in hesitation_res if r.premature_cutin) / max(1, len(hesitation_res))

    false_trigger_count = sum(1 for r in results if r.false_trigger)
    false_trigger_rate = false_trigger_count / total

    failure_counter = Counter(reason for r in results for reason in r.failure_reasons)

    return {
        "variant": variant,
        "mode": mode,
        "total": total,
        "e2e_passed": e2e_passed,
        "e2e_rate": e2e_rate,
        "e2e_ci": (e2e_lo, e2e_hi),
        "tool_passed": tool_passed,
        "tool_rate": tool_rate,
        "tool_ci": (tool_lo, tool_hi),
        "ttfa_p50": ttfa_p50,
        "ttfa_p95": ttfa_p95,
        "avg_raw_cer": avg_raw_cer,
        "avg_eff_cer": avg_eff_cer,
        "quiet_tool_rate": quiet_tool_rate,
        "noise_tool_rate": noise_tool_rate,
        "noise_drop": noise_drop,
        "barge_rec_rate": barge_rec_rate,
        "avg_barge_stop_ms": avg_barge_stop_ms,
        "cutin_count": cutin_count,
        "cutin_rate_all": cutin_rate_all,
        "cutin_rate_hesitation": cutin_rate_hesitation,
        "false_trigger_count": false_trigger_count,
        "false_trigger_rate": false_trigger_rate,
        "failure_modes": dict(failure_counter),
        "results": results,
    }


def print_scorecard(summary: dict[str, Any], ttfa_sla_ms: float) -> None:
    stop_str = f"{summary['avg_barge_stop_ms']:.0f} ms" if summary["avg_barge_stop_ms"] is not None else "N/A (未停播)"
    print(f"\n[Variant: {summary['variant'].upper()}] (共 {summary['total']} 通语音事件流会话 · 模拟时间轴三层评分卡)")
    print("  数据口径标注  : TTFA / Barge-in 停播耗时为 [模拟事件时间轴指标]，真实音频端接入后应替换为 [实测音频流指标]")
    print(
        f"  L1 音频与时延 : TTFA P50 = {summary['ttfa_p50']:6.1f} ms | TTFA P95 = {summary['ttfa_p95']:6.1f} ms "
        f"(红线 < {ttfa_sla_ms:.0f} ms) | ASR 原始/有效 CER = {summary['avg_raw_cer']:.1%} -> {summary['avg_eff_cer']:.1%}"
    )
    print(
        f"  L2 工具与任务 : 工具终态完成率 = {summary['tool_rate']:5.1%} "
        f"(95% Wilson CI: [{summary['tool_ci'][0]:5.1%}, {summary['tool_ci'][1]:5.1%}]) | "
        f"带噪掉点 = {summary['noise_drop']:+5.1%} (安静 {summary['quiet_tool_rate']:.0%} -> 噪声 {summary['noise_tool_rate']:.0%})"
    )
    print(
        f"  L3 全双工体感 : Barge-in 恢复率 = {summary['barge_rec_rate']:5.1%} (停播均值 {stop_str}) | "
        f"长停顿抢答率 = {summary['cutin_rate_hesitation']:5.1%} ({summary['cutin_count']}/{summary['total']}) | "
        f"旁人误触发率 = {summary['false_trigger_rate']:5.1%} ({summary['false_trigger_count']}/{summary['total']})"
    )
    print(
        f"  综合 SLA 通过 : {summary['e2e_passed']}/{summary['total']} = {summary['e2e_rate']:5.1%}  "
        f"(95% Wilson CI: [{summary['e2e_ci'][0]:5.1%}, {summary['e2e_ci'][1]:5.1%}])"
    )
    if summary["failure_modes"]:
        print(f"  主要失败原因  : {summary['failure_modes']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 14 实时语音 Agent 三层评测与 5 切片诊断执行器")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS_PATH)
    parser.add_argument("--ttfa-sla-ms", type=float, default=1200.0, help="首音延迟 TTFA SLA 红线（默认 1200ms）")
    args = parser.parse_args()

    sessions = load_sessions(args.tasks)

    print("=" * 94)
    print("Ch 14 语音评测报告：实时全双工语音预约助理（L1 时延/WER · L2 工具终态 · L3 打断/抢答/误触发）")
    print("=" * 94)
    rel_path = args.tasks.relative_to(REPO_ROOT) if args.tasks.is_relative_to(REPO_ROOT) else args.tasks
    print(f"剧本集路径 : {rel_path} ({len(sessions)} 通语音事件流 · 5 大声学/交互切片)")
    print(f"执行模式   : mode={args.mode} | variant={args.variant} | TTFA SLA < {args.ttfa_sla_ms:.0f} ms")

    if args.variant in {"baseline", "optimized"}:
        summary = evaluate_variant(sessions, variant=args.variant, mode=args.mode, ttfa_sla_ms=args.ttfa_sla_ms)
        print_scorecard(summary, ttfa_sla_ms=args.ttfa_sla_ms)
        print("=" * 94)
        return

    base_res = evaluate_variant(sessions, variant="baseline", mode=args.mode, ttfa_sla_ms=args.ttfa_sla_ms)
    opt_res = evaluate_variant(sessions, variant="optimized", mode=args.mode, ttfa_sla_ms=args.ttfa_sla_ms)

    print_scorecard(base_res, ttfa_sla_ms=args.ttfa_sla_ms)
    print_scorecard(opt_res, ttfa_sla_ms=args.ttfa_sla_ms)

    scores_a = [1 if r.e2e_passed else 0 for r in base_res["results"]]
    scores_b = [1 if r.e2e_passed else 0 for r in opt_res["results"]]
    case_ids = [r.session_id for r in base_res["results"]]

    paired = classify_paired_comparison(scores_a, scores_b, alpha=0.05)
    reg = regression_diff(scores_a, scores_b, case_ids=case_ids)

    print("\n[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异）]")
    print("-" * 94)
    print(
        f"  综合 SLA 提升   : {paired['rate_a']:.1%} -> {paired['rate_b']:.1%} ({paired['diff']:+.1%}, "
        f"95% Bootstrap CI: [{paired['diff_ci'][0]:+.1%}, {paired['diff_ci'][1]:+.1%}])"
    )
    print(f"  回归差异矩阵    : 已修复(Fixed)={len(reg['fixed'])}, 新增退化(Regressed)={len(reg['regressed'])}, 持续失败={len(reg['both_fail'])}")
    print(f"  Exact McNemar p : {paired['p_mcnemar']:.6f}  |  统计学判定: {paired['label']}")
    print(
        f"  关键语音 SLA    : TTFA P95 {base_res['ttfa_p95']:.0f}ms -> {opt_res['ttfa_p95']:.0f}ms | "
        f"Barge-in {base_res['barge_rec_rate']:.0%} -> {opt_res['barge_rec_rate']:.0%} | "
        f"误触发 {base_res['false_trigger_rate']:.1%} -> {opt_res['false_trigger_rate']:.1%}"
    )

    # 5 大声学与交互切片对比表
    slice_rows = [
        {"slice": ra.slice_name, "a": 1 if ra.e2e_passed else 0, "b": 1 if rb.e2e_passed else 0}
        for ra, rb in zip(base_res["results"], opt_res["results"])
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=-0.05)

    # 补充每个切片的 L2 工具完成率，方便读者看清“工具对但时延超标”与“噪声/打断崩盘”的区别
    tool_by_slice_base: dict[str, float] = {}
    tool_by_slice_opt: dict[str, float] = {}
    for s in slices:
        sname = s["slice"]
        rb_list = [r for r in base_res["results"] if r.slice_name == sname]
        ro_list = [r for r in opt_res["results"] if r.slice_name == sname]
        tool_by_slice_base[sname] = sum(1 for r in rb_list if r.tool_exact_match) / len(rb_list)
        tool_by_slice_opt[sname] = sum(1 for r in ro_list if r.tool_exact_match) / len(ro_list)

    print("\n[5 大声学与交互切片诊断表（Slice Evaluation · E2E SLA 与 L2 工具对比）]")
    print(
        f"  {'声学/交互切片':<24} | {'会话':>4} | {'Base L2':>7} | {'Base SLA':>8} | "
        f"{'Opt SLA':>8} | {'变化':>7} | {'McNemar p':>9} | 状态"
    )
    print("  " + "-" * 90)
    any_alert = False
    for s in slices:
        if s["regression_alert"]:
            any_alert = True
        flag = "🔴 切片退化告警" if s["regression_alert"] else "✅ 达标/改善"
        sname = s["slice"]
        print(
            f"  {sname:<24} | {s['n']:>4d} | {tool_by_slice_base[sname]:>6.1%} | "
            f"{s['rate_a']:>7.1%} | {s['rate_b']:>7.1%} | {s['delta']:>+6.1%} | "
            f"{s['p_mcnemar']:>9.4f} | {flag}"
        )

    gate_pass = (
        paired["status"] == "SIGNIFICANT_IMPROVEMENT"
        and len(reg["regressed"]) == 0
        and opt_res["ttfa_p95"] < args.ttfa_sla_ms
        and opt_res["barge_rec_rate"] >= 0.95
        and opt_res["false_trigger_rate"] < 0.02
        and opt_res["noise_drop"] < 0.08
        and not any_alert
    )
    print("-" * 94)
    print(
        "最终发布决策 : "
        + (
            "✅ 批准发布（TTFA P95 < 1.2s、Barge-in >= 95%、误触发 0%、噪声掉点 < 8%、零新增退化）"
            if gate_pass
            else "❌ 阻断发布（存在语音 SLA 未达标或切片退化）"
        )
    )
    print("=" * 94)


if __name__ == "__main__":
    main()
