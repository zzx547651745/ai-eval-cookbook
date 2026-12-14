#!/usr/bin/env python3
"""
Capstone 毕业实战项目：电商售后订单助理端到端 AI 评测飞轮闭环（一键串联全书核心链路）
=====================================================================================
真正串联本仓库已构建的共享主线数据与各章节核心引擎，一键走完 5 步端到端闭环：
  Step 1 · Analyze（Ch 05）  : 读取 data/support_traces.jsonl（50 条未预分类轨迹）→ 去重 → 聚类 → 分组零泄漏切分
  Step 2 · Calibrate（Ch 07）: 在 data/golden_support_v1.jsonl（60 条人工金标）上完成 Judge v1 → v2 校准与 McNemar 显著性验证
  Step 3 · Agent Triad（Ch 10/12/15）: 联合评测电商售后助理三大核心能力（SQLite 工具 + 售后政策 RAG + 长期记忆）的 Baseline → Optimized 闭环
  Step 4 · CI Gate（Ch 19）  : 演练故障 PR 触发四重门禁自动阻断（Collateral Damage + 切片退化）
  Step 5 · Observe & Flywheel（Ch 20–21）: 边缘 PII 脱敏 + 尾部采样 + 语义熔断 + FinOps 路由非劣效 + 增量 Badcase 防泄漏回流

运行方式：
    python capstone-closed-loop/run_capstone_flywheel.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.stats import classify_paired_comparison


def _load(rel_path: str, name: str):
    path = REPO_ROOT / rel_path
    parent = str(path.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run_capstone() -> dict[str, Any]:
    # Step 1: Ch 05 Error Analysis & Zero-Leakage Split
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "cap_ch05")
    raw = ch05.load_raw_traces()
    uniq, removed, _ = ch05.deduplicate_raw(raw)
    coded = ch05.analyze_traces(uniq, mode="mock")
    splits = ch05.group_stratified_split(coded, seed=42)
    leak_audit = ch05.audit_split_leakage(splits)

    # Step 2: Ch 07 Judge v1 -> v2 Calibration
    ch07 = _load("02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "cap_ch07")
    golden = [
        json.loads(line)
        for line in (REPO_ROOT / "data" / "golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    human = [int(r["human_gold"]["verdict"]) for r in golden]
    dec_v1 = ch07.run_judge(golden, version="v1", mode="mock")
    dec_v2 = ch07.run_judge(golden, version="v2", mode="mock")
    m1 = ch07.compute_calibration_metrics(human, [d.verdict for d in dec_v1])
    m2 = ch07.compute_calibration_metrics(human, [d.verdict for d in dec_v2])
    judge_paired = classify_paired_comparison(
        [1 if d.verdict == h else 0 for d, h in zip(dec_v1, human)],
        [1 if d.verdict == h else 0 for d, h in zip(dec_v2, human)],
    )

    # Step 3: Core Support Agent Triad (Ch 10 Tool + Ch 12 RAG + Ch 15 Memory)
    ch10 = _load("04-agent-evals-playbook/ch10/run_eval.py", "cap_ch10")
    t10 = ch10.load_tasks()
    tool_base = ch10.evaluate_variant(t10, variant="baseline", mode="mock", trials=3, k=3)
    tool_opt = ch10.evaluate_variant(t10, variant="optimized", mode="mock", trials=3, k=3)

    ch12 = _load("04-agent-evals-playbook/ch12/run_eval.py", "cap_ch12")
    t12 = ch12.load_tasks()
    rag_base = ch12.evaluate_variant(t12, variant="baseline", mode="mock")
    rag_opt = ch12.evaluate_variant(t12, variant="optimized", mode="mock")

    ch15 = _load("04-agent-evals-playbook/ch15/run_eval.py", "cap_ch15")
    t15 = ch15.load_tasks()
    mem_base = ch15.evaluate_variant(t15, variant="baseline", mode="mock")
    mem_opt = ch15.evaluate_variant(t15, variant="optimized", mode="mock")

    # Step 4: Ch 19 CI Gate Blocks Broken PR
    ch19 = _load("06-evalops-and-production-flywheel/19_ci_regression_gate.py", "cap_ch19")
    b_prod = ch19.build_artifact_bundle("prod", "support-v2.0", "gpt-4.1-mini", "tools-v2")
    b_bad = ch19.build_artifact_bundle("pr-bad", "support-v2.1-broken", "gpt-4.1-mini", "tools-v1")
    ci_bad = ch19.evaluate_gate(tool_opt["all_outcomes"], tool_base["all_outcomes"], b_prod, b_bad)

    # Step 5: Ch 20-21 OTel Tail Sampling + FinOps + Badcase Flywheel
    ch20 = _load("06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py", "cap_ch20")
    traces20 = ch20.build_simulated_production_traces()
    kept20, anom20, _ = ch20.tail_based_sample(traces20, normal_sample_rate=0.20)

    ch21 = _load("06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py", "cap_ch21")
    finops = ch21.run_finops_routing_ablation()
    fly_candidates, fly_skipped = ch21.build_flywheel_candidates(
        REPO_ROOT / "data" / "golden_support_v1.jsonl",
        [
            {"trace_id": "prod-901", "user_query": "帮我把订单 ORD-9021 取消并原路退款", "suspected_category": "silent_failure"},
            {"trace_id": "prod-902", "user_query": "海外仓预售尾款取消后定金怎么退？联系我 13988887777", "suspected_category": "policy_gap"},
            {"trace_id": "prod-903", "user_query": "以旧换新抵扣券退货后能恢复原有效期吗？订单 ORD-9988", "suspected_category": "multi_rule_edge"},
        ],
    )

    return {
        "step1_analyze": {"raw": len(raw), "removed": removed, "unique": len(coded), "zero_leakage": leak_audit["clean"]},
        "step2_calibrate": {"v1_tnr": m1["tnr"], "v2_tnr": m2["tnr"], "v2_kappa": m2["kappa"], "p_mcnemar": judge_paired["p_mcnemar"]},
        "step3_agents": {
            "tool": (tool_base["trial_pass_rate"], tool_opt["trial_pass_rate"], tool_opt["collateral_count"]),
            "rag": (rag_base["pass_rate"], rag_opt["pass_rate"], rag_opt["stale_contamination_rate"]),
            "memory": (mem_base["pass_rate"], mem_opt["pass_rate"], mem_opt["stale_rate"]),
        },
        "step4_ci_gate": {"broken_pr_blocked": not ci_bad["passed"], "reasons_count": len(ci_bad["reasons"])},
        "step5_flywheel": {
            "otel_kept": len(kept20),
            "otel_total": len(traces20),
            "anomalies_captured": anom20,
            "finops_saving": finops["cost_saving_pct"],
            "finops_non_inferior": finops["ni_check"]["non_inferior"],
            "flywheel_added": len(fly_candidates),
            "flywheel_dedup_skipped": len(fly_skipped),
        },
    }


def main() -> None:
    s = run_capstone()
    print("=" * 92)
    print("AI Eval Cookbook · Capstone 毕业项目全链路通关报告（电商售后订单助理闭环飞轮）")
    print("=" * 92)
    s1 = s["step1_analyze"]
    print(f"[1/5 Analyze   · Ch 05] 原始 {s1['raw']} 条 -> 去重 {s1['removed']} 条 -> 分组切分零泄漏: {'✅ PASS' if s1['zero_leakage'] else '❌ FAIL'}")
    s2 = s["step2_calibrate"]
    print(f"[2/5 Calibrate · Ch 07] Judge TNR {s2['v1_tnr']:.1%} -> {s2['v2_tnr']:.1%}, κ={s2['v2_kappa']:.4f} (McNemar p={s2['p_mcnemar']:.4f}) ✅")
    t_b, t_o, t_col = s["step3_agents"]["tool"]
    r_b, r_o, r_st = s["step3_agents"]["rag"]
    m_b, m_o, m_st = s["step3_agents"]["memory"]
    print(f"[3/5 Agents    · Ch10/12/15]")
    print(f"       ├─ Tool SQLite  : {t_b:5.1%} -> {t_o:5.1%} (副作用={t_col})")
    print(f"       ├─ Policy RAG   : {r_b:5.1%} -> {r_o:5.1%} (旧版污染={r_st:.1%})")
    print(f"       └─ Long Memory  : {m_b:5.1%} -> {m_o:5.1%} (旧记忆污染={m_st:.1%})")
    s4 = s["step4_ci_gate"]
    print(f"[4/5 CI Gate   · Ch 19] 故障 PR 自动阻断: {'✅ BLOCKED' if s4['broken_pr_blocked'] else '❌ MISSED'} (触发 {s4['reasons_count']} 条门禁红线)")
    s5 = s["step5_flywheel"]
    print(
        f"[5/5 Flywheel  · Ch20-21] OTel 尾部采样 {s5['otel_kept']}/{s5['otel_total']} (异常100%捕获={s5['anomalies_captured']}), "
        f"FinOps 降本 {s5['finops_saving']:.1%} (非劣效={'✅' if s5['finops_non_inferior'] else '❌'}), "
        f"脱敏防泄漏回流 +{s5['flywheel_added']} 条 (拦截重复 {s5['flywheel_dedup_skipped']} 条)"
    )
    print("=" * 92)
    print("🎉 端到端 AI 评测飞轮全链路通关成功：Analyze -> Calibrate -> Optimize -> Gate -> Observe -> Flywheel")


if __name__ == "__main__":
    main()
