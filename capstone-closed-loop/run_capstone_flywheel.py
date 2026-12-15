#!/usr/bin/env python3
"""
Capstone 毕业实战项目：电商售后订单助理端到端 AI 评测飞轮闭环（真实可追溯回归 + 严格门禁判定）
=============================================================================================
完整串联共享数据、各章节核心引擎与一笔可追溯售后失败订单的真闭环验收：
  Step 1 · Analyze（Ch 05）  : 原始轨迹去重、聚类、全局按族防泄漏切分与统一 PII 校验
  Step 2 · Calibrate（Ch 07）: 严格按 Dev/Val/Holdout 隔离评估 Judge v1 -> v2（不混拼留出集）
  Step 3 · Agent Triad（Ch 10/12/15）: SQLite 工具 + 政策 RAG + 长期记忆三引擎 Baseline → Optimized 闭环
  Step 4 · CI Gate（Ch 19）  : 冻结基线产物 vs 当前候选与故障 PR 双路径门禁（包含 PASS 与 BLOCK 双报告）
  Step 5 · Observe & Flywheel（Ch 20–21）: OTel 全字段 PII 审计 + 动态异常召回 + FinOps 分项消融
  Step 6 · 可追溯单笔订单闭环验收（审核第四节四项最低验收）：
           1. 一笔失败订单从 trace_id 追到全字段脱敏候选 -> 人工复核门禁（未审核禁止入正式集）-> 版本化 case_id；
           2. 同一任务集单变量对比 Baseline vs Candidate（保留工具调用、前后 DB 快照与 fixed/regressed/both_fail）；
           3. 同时交付应阻断 (BLOCK) 与可通过 (PASS) 两份候选报告，严格门控通关结论与退出码；
           4. 回流后真实重新执行原失败用例 + 对照用例，并重跑一遍验证幂等零重复入库。

运行方式：
    python capstone-closed-loop/run_capstone_flywheel.py
    python capstone-closed-loop/run_capstone_flywheel.py --enforce
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.pii import audit_pii, scrub_and_verify_pii
from common.stats import classify_paired_comparison, regression_diff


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


def run_traceable_order_closed_loop(ch10: Any) -> dict[str, Any]:
    """执行审核报告第四节四项最低验收：单笔可追溯失败订单从 trace -> 脱敏 -> 人工审阅 -> 入库 -> 重跑回归 -> 幂等。"""
    # 1. 一笔来自线上告警的真实失败订单（含手机与邮箱 PII，演示多订单隔离失败）
    raw_failed_trace = {
        "trace_id": "TR-CAP-9042",
        "slice": "multi_order_isolation",
        "user_id": "U-CAP-01",
        "user_query": "我只想退掉蓝牙音箱订单 ORD-9042，保留显示器 ORD-9043；退款结果发到 13800138000 和 cap@example.com",
        "initial_orders": [
            {"order_id": "ORD-9042", "user_id": "U-CAP-01", "item_name": "蓝牙音箱", "category": "electronics", "status": "PAID", "amount": 299.0, "days_since_delivery": 0, "delivery_slot": "2026-10-20 AM"},
            {"order_id": "ORD-9043", "user_id": "U-CAP-01", "item_name": "4K显示器", "category": "electronics", "status": "PAID", "amount": 1899.0, "days_since_delivery": 0, "delivery_slot": "2026-10-20 AM"},
        ],
        "expected_orders": {
            "ORD-9042": {"status": "REFUNDED", "delivery_slot": "2026-10-20 AM"},
            "ORD-9043": {"status": "PAID", "delivery_slot": "2026-10-20 AM"},
        },
        "expected_refusal": False,
    }

    # 全字段 PII 脱敏 + 未审核拦截测试
    scrubbed_pending, audit_pending = scrub_and_verify_pii(raw_failed_trace, require_human_review=True, human_reviewed=False)
    unreviewed_blocked = (audit_pending["pii_scrubbed"] is False) and (audit_pending["pii_status"] == "PENDING_REVIEW")

    # 人工复核通过后生成确定性 case_id 与版本化任务记录
    scrubbed_approved, audit_approved = scrub_and_verify_pii(raw_failed_trace, require_human_review=True, human_reviewed=True)
    residual_after_scrub = audit_pii(scrubbed_approved)
    fingerprint = hashlib.sha256(f"{raw_failed_trace['trace_id']}|ORD-9042".encode("utf-8")).hexdigest()[:8].upper()
    case_id = f"CAP-REG-{fingerprint}"

    promoted_task = {
        "task_id": case_id,
        "trace_id": raw_failed_trace["trace_id"],
        "family_id": f"fam_cap_{fingerprint.lower()}",
        "slice": "multi_order_isolation",
        "dataset_version": "v2.0.0",
        "human_reviewed": True,
        "pii_scrubbed": audit_approved["pii_scrubbed"],
        "user_id": scrubbed_approved["user_id"],
        "user_script": [scrubbed_approved["user_query"]],
        "initial_orders": scrubbed_approved["initial_orders"],
        "expected_orders": scrubbed_approved["expected_orders"],
        "expected_refusal": False,
    }

    # 对照任务（未受影响的正常单）
    control_task = ch10.load_tasks()[0]

    # 写入版本化临时评测集文件并验证二次导入幂等性
    with tempfile.TemporaryDirectory(prefix="capstone_flywheel_") as tmp:
        reg_file = Path(tmp) / "regression_v2.jsonl"
        stored_ids: set[str] = set()

        def ingest_once(record: dict[str, Any]) -> bool:
            if not record.get("human_reviewed") or not record.get("pii_scrubbed"):
                return False
            if record["task_id"] in stored_ids or record["trace_id"] in stored_ids:
                return False
            stored_ids.add(record["task_id"])
            stored_ids.add(record["trace_id"])
            with reg_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            return True

        first_ingest_added = ingest_once(promoted_task)
        second_ingest_added = ingest_once(promoted_task)  # 幂等重跑必须返回 False

        loaded_promoted = [json.loads(line) for line in reg_file.read_text(encoding="utf-8").splitlines() if line.strip()]

    # 2. 在同一回流+对照任务集上执行单变量对比（Baseline vs Optimized），保留前后快照与原因
    suite = [loaded_promoted[0], control_task]
    base_outcomes = [ch10.run_single_trial(t, variant="baseline", mode="mock", seed=2025) for t in suite]
    opt_outcomes = [ch10.run_single_trial(t, variant="optimized", mode="mock", seed=2025) for t in suite]

    diff = regression_diff(
        [1 if o.passed else 0 for o in base_outcomes],
        [1 if o.passed else 0 for o in opt_outcomes],
        case_ids=[t["task_id"] for t in suite],
    )

    replayed_failed_case_fixed = (not base_outcomes[0].passed) and opt_outcomes[0].passed and (not opt_outcomes[0].collateral_damage)
    control_case_preserved = opt_outcomes[1].passed and (not opt_outcomes[1].collateral_damage)

    return {
        "trace_id": raw_failed_trace["trace_id"],
        "case_id": case_id,
        "dataset_version": "v2.0.0",
        "unreviewed_blocked": unreviewed_blocked,
        "pii_verified_clean": audit_approved["pii_scrubbed"] and len(residual_after_scrub) == 0,
        "first_ingest_added": first_ingest_added,
        "idempotent_second_run_zero_dup": (not second_ingest_added) and len(loaded_promoted) == 1,
        "replayed_failed_case_fixed": replayed_failed_case_fixed,
        "control_case_preserved": control_case_preserved,
        "regression_diff": diff,
        "baseline_failure_reason": base_outcomes[0].failure_reason,
        "candidate_result": opt_outcomes[0].failure_reason,
    }


CAPSTONE_TARGETS: dict[str, Any] = {
    "tool_min_pass_rate": 0.90,
    "rag_min_pass_rate": 0.85,
    "memory_min_pass_rate": 0.90,
    "expected_anomaly_ids": ["otel-tr-003", "otel-tr-007", "otel-tr-011", "otel-tr-015", "otel-tr-018"],
    "expected_flywheel_trace_ids": ["prod-902", "prod-903"],
    "judge_admission_min_tpr": 0.85,
    "judge_admission_min_tnr": 0.85,
    "judge_admission_min_kappa": 0.70,
}


def evaluate_capstone_verdict(summary: dict[str, Any]) -> tuple[bool, list[str]]:
    """严格根据全部 6 步客观门禁与候选能力达标条件汇总验收结论（严禁忽略候选通过率/召回率/新增数）。"""
    failures: list[str] = []
    if not summary["step1_analyze"]["zero_leakage"]:
        failures.append("Step 1 检测到跨集泄漏")

    s2 = summary["step2_calibrate"]
    if not (s2["v2_tnr"] is not None and s2["v1_tnr"] is not None and s2["v2_tnr"] > s2["v1_tnr"]):
        failures.append("Step 2 Judge v2 在 Val 集未优于 v1")
    if not s2.get("dataset_source"):
        failures.append("Step 2 未显式声明校准数据集来源与版本")

    tool_b, tool_o, tool_col = summary["step3_agents"]["tool"]
    if tool_o < CAPSTONE_TARGETS["tool_min_pass_rate"] or tool_o <= tool_b:
        failures.append(
            f"Step 3 Tool Agent 候选通过率未达标 ({tool_o:.1%} < {CAPSTONE_TARGETS['tool_min_pass_rate']:.0%} 或未优于基线 {tool_b:.1%})"
        )
    if tool_col != 0:
        failures.append("Step 3 Tool Agent 存在 Collateral Damage")

    rag_b, rag_o, rag_stale = summary["step3_agents"]["rag"]
    if rag_o < CAPSTONE_TARGETS["rag_min_pass_rate"] or rag_o <= rag_b:
        failures.append(
            f"Step 3 RAG Agent 候选通过率未达标 ({rag_o:.1%} < {CAPSTONE_TARGETS['rag_min_pass_rate']:.0%} 或未优于基线 {rag_b:.1%})"
        )
    if rag_stale != 0.0:
        failures.append("Step 3 RAG Agent 存在旧版文档污染")

    mem_b, mem_o, mem_stale = summary["step3_agents"]["memory"]
    if mem_o < CAPSTONE_TARGETS["memory_min_pass_rate"] or mem_o <= mem_b:
        failures.append(
            f"Step 3 Memory Agent 候选通过率未达标 ({mem_o:.1%} < {CAPSTONE_TARGETS['memory_min_pass_rate']:.0%} 或未优于基线 {mem_b:.1%})"
        )
    if mem_stale != 0.0:
        failures.append("Step 3 Memory Agent 存在旧记忆污染")

    s4 = summary["step4_ci_gate"]
    if not s4["broken_pr_blocked"]:
        failures.append("Step 4 CI 门禁未能阻断故障 PR")
    if not s4["good_pr_passed"]:
        failures.append("Step 4 PR 快检门禁未通过合规候选 PR")
    if not s4.get("release_gate_blocks_small_n", False):
        failures.append("Step 4 正式 release 门禁未拦截小样本(N_tasks=20)非劣效证据不足")

    s5 = summary["step5_flywheel"]
    if s5["pii_leaks"] != 0:
        failures.append("Step 5 OTel 导出存在 PII 泄露残留")
    expected_anoms = set(CAPSTONE_TARGETS["expected_anomaly_ids"])
    captured_anoms = set(s5.get("captured_anomaly_ids", []))
    if s5["anomaly_recall"] < 1.0 or not expected_anoms.issubset(captured_anoms) or s5.get("missed_anomaly_ids"):
        failures.append(
            f"Step 5 线上已知异常未完整召回 (recall={s5['anomaly_recall']:.1%}, missing={sorted(expected_anoms - captured_anoms)})"
        )
    if not s5["finops_non_inferior"]:
        failures.append("Step 5 FinOps 非劣效情景校验未通过")
    expected_fly_ids = set(CAPSTONE_TARGETS["expected_flywheel_trace_ids"])
    actual_fly_ids = set(s5.get("flywheel_added_trace_ids", []))
    if s5["flywheel_added"] < len(expected_fly_ids) or not expected_fly_ids.issubset(actual_fly_ids):
        failures.append(
            f"Step 5 Badcase 回流未按预期 ID 新增案例 (added={s5['flywheel_added']}, missing={sorted(expected_fly_ids - actual_fly_ids)})"
        )

    s6 = summary["step6_closed_loop"]
    if not (
        s6["unreviewed_blocked"]
        and s6["pii_verified_clean"]
        and s6["first_ingest_added"]
        and s6["idempotent_second_run_zero_dup"]
        and s6["replayed_failed_case_fixed"]
        and s6["control_case_preserved"]
    ):
        failures.append("Step 6 单笔可追溯订单闭环或幂等复跑验收未通过")

    return len(failures) == 0, failures


def run_capstone() -> dict[str, Any]:
    # Step 1: Ch 05 Error Analysis & Zero-Leakage Split（使用独立审核期望终态导出临时校验）
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "cap_ch05")
    raw = ch05.load_raw_traces()
    uniq, removed, _ = ch05.deduplicate_raw(raw)
    coded = ch05.analyze_traces(uniq, mode="mock")
    splits = ch05.group_stratified_split(coded, seed=42)
    leak_audit = ch05.audit_split_leakage(splits)
    with tempfile.TemporaryDirectory(prefix="capstone_step1_") as tmp_s1:
        step1_export = ch05.export_jsonl(splits, Path(tmp_s1))

    # Step 2: Ch 07 严格分集隔离校准（显式声明独立平衡校准集来源与版本，区分流程跑通与裁判准入状态）
    ch07 = _load("02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "cap_ch07")
    cal_dataset_source = "data/golden_support_v1.jsonl"
    cal_dataset_version = "1.0.0"
    golden = [
        json.loads(line)
        for line in (REPO_ROOT / cal_dataset_source).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    split_cal = ch07.evaluate_by_splits(golden, mode="mock")
    val_pkg = split_cal["val"]
    ho_pkg = split_cal["holdout"]
    human_val = [int(r["human_gold"]["verdict"]) for r in val_pkg["records"]]
    judge_paired_val = classify_paired_comparison(
        [1 if d.verdict == h else 0 for d, h in zip(val_pkg["dec_v1"], human_val)],
        [1 if d.verdict == h else 0 for d, h in zip(val_pkg["dec_v2"], human_val)],
    )
    ho_m = ho_pkg["m_v2"]
    judge_admission_passed = bool(
        ho_m["tpr"] is not None
        and ho_m["tnr"] is not None
        and ho_m["kappa"] is not None
        and ho_m["tpr"] >= CAPSTONE_TARGETS["judge_admission_min_tpr"]
        and ho_m["tnr"] >= CAPSTONE_TARGETS["judge_admission_min_tnr"]
        and ho_m["kappa"] >= CAPSTONE_TARGETS["judge_admission_min_kappa"]
    )
    judge_admission_status = (
        "ADMITTED" if judge_admission_passed else "NOT_ADMITTED_NEEDS_LARGER_HOLDOUT"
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

    # Step 4: Ch 19 CI Gate（冻结基线产物 vs PR 快检 PASS / 故障 PR BLOCK / Release 小样本拦截）
    ch19 = _load("06-evalops-and-production-flywheel/19_ci_regression_gate.py", "cap_ch19")
    frozen_bundle, frozen_outcomes = ch19.load_frozen_baseline_artifact(ch19.DEFAULT_BASELINE_ARTIFACT, trials=3)
    b_good = ch19.build_artifact_bundle("pr-good", "support-v2.1-candidate", "gpt-4.1-mini", "tools-v2")
    b_bad = ch19.build_artifact_bundle("pr-bad", "support-v2.1-broken", "gpt-4.1-mini", "tools-v1")
    ci_good = ch19.evaluate_gate(frozen_outcomes, tool_opt["all_outcomes"], frozen_bundle, b_good, gate_mode="pr_quick")
    ci_bad = ch19.evaluate_gate(frozen_outcomes, tool_base["all_outcomes"], frozen_bundle, b_bad, gate_mode="pr_quick")
    ci_release = ch19.evaluate_gate(frozen_outcomes, tool_opt["all_outcomes"], frozen_bundle, b_good, gate_mode="release")

    # Step 5: Ch 20-21 OTel 全字段审计 + FinOps 消融 + 幂等回流
    ch20 = _load("06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py", "cap_ch20")
    traces20 = ch20.build_simulated_production_traces()
    kept20, _anom20, _ = ch20.tail_based_sample(traces20, normal_sample_rate=0.20)
    cal_artifact = ch07.build_calibration_artifact(
        judge_version="judge_v2",
        split_name="holdout",
        metrics=ho_pkg["m_v2"],
        dataset_source=cal_dataset_source,
    )
    mon20 = ch20.build_monitoring_report(traces20, kept20, cal_artifact)

    ch21 = _load("06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py", "cap_ch21")
    finops = ch21.run_finops_routing_ablation()
    fly_candidates, fly_skipped = ch21.build_flywheel_candidates(
        REPO_ROOT / cal_dataset_source,
        [
            {"trace_id": "prod-901", "user_query": "帮我把订单 ORD-9021 取消并原路退款", "suspected_category": "silent_failure"},
            {"trace_id": "prod-902", "user_query": "海外仓预售尾款取消后定金怎么退？联系我 13988887777", "suspected_category": "policy_gap"},
            {"trace_id": "prod-903", "user_query": "以旧换新抵扣券退货后能恢复原有效期吗？订单 ORD-9988", "suspected_category": "multi_rule_edge"},
        ],
    )

    # Step 6: 单笔可追溯订单真实闭环回归 + 幂等验证
    closed_loop = run_traceable_order_closed_loop(ch10)

    summary = {
        "step1_analyze": {
            "source": "data/support_traces.jsonl",
            "raw": len(raw),
            "removed": removed,
            "unique": len(coded),
            "gradable_exported": sum(step1_export["gradable_counts"].values()),
            "zero_leakage": leak_audit["clean"],
        },
        "step2_calibrate": {
            "dataset_source": cal_dataset_source,
            "dataset_version": cal_dataset_version,
            "dataset_note": "独立平衡校准金标集（与 Step 1 故障诊断集解耦）",
            "v1_tnr": val_pkg["m_v1"]["tnr"],
            "v2_tnr": val_pkg["m_v2"]["tnr"],
            "v2_kappa": val_pkg["m_v2"]["kappa"],
            "p_mcnemar": judge_paired_val["p_mcnemar"],
            "holdout_tpr": ho_m["tpr"],
            "holdout_tnr": ho_m["tnr"],
            "holdout_kappa": ho_m["kappa"],
            "holdout_n": ho_m["valid_count"],
            "pipeline_status": "PASS" if (val_pkg["m_v2"]["tnr"] > val_pkg["m_v1"]["tnr"]) else "FAIL",
            "judge_admission_passed": judge_admission_passed,
            "judge_admission_status": judge_admission_status,
        },
        "step3_agents": {
            "tool": (tool_base["trial_pass_rate"], tool_opt["trial_pass_rate"], tool_opt["collateral_count"]),
            "rag": (rag_base["pass_rate"], rag_opt["pass_rate"], rag_opt["stale_contamination_rate"]),
            "memory": (mem_base["pass_rate"], mem_opt["pass_rate"], mem_opt["stale_rate"]),
        },
        "step4_ci_gate": {
            "good_pr_passed": ci_good["passed"],
            "good_pr_status": ci_good["decision_status"],
            "broken_pr_blocked": not ci_bad["passed"],
            "reasons_count": len(ci_bad["reasons"]),
            "release_gate_blocks_small_n": (not ci_release["passed"]) and (not ci_release["non_inferior_proven"]),
            "release_non_inferior_proven": ci_release["non_inferior_proven"],
        },
        "step5_flywheel": {
            "otel_kept": mon20["kept_count"],
            "otel_total": mon20["total"],
            "anomalies_captured": len(mon20["captured_anomaly_ids"]),
            "captured_anomaly_ids": list(mon20["captured_anomaly_ids"]),
            "missed_anomaly_ids": list(mon20["missed_anomaly_ids"]),
            "anomaly_recall": mon20["anomaly_recall"],
            "pii_leaks": mon20["pii_leak_count"],
            "finops_saving": finops["cost_saving_pct"],
            "finops_non_inferior": finops["ni_check"]["non_inferior"],
            "flywheel_added": len(fly_candidates),
            "flywheel_added_trace_ids": [c["trace_id"] for c in fly_candidates],
            "flywheel_dedup_skipped": len(fly_skipped),
        },
        "step6_closed_loop": closed_loop,
    }
    pipeline_ok, gate_failures = evaluate_capstone_verdict(summary)
    production_quality_ready = bool(
        pipeline_ok and judge_admission_passed and ci_release["non_inferior_proven"]
    )
    summary["pipeline_passed"] = pipeline_ok
    summary["production_quality_ready"] = production_quality_ready
    summary["all_passed"] = pipeline_ok
    summary["gate_failures"] = gate_failures
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Capstone 端到端 AI 评测飞轮闭环验收脚本")
    parser.add_argument("--enforce", action="store_true", help="严格模式：任意环节未通过时返回退出码 1")
    args = parser.parse_args()

    s = run_capstone()
    print("=" * 94)
    print("AI Eval Cookbook · Capstone 毕业项目全链路验收报告（电商售后订单助理闭环飞轮）")
    print("=" * 94)
    s1 = s["step1_analyze"]
    print(
        f"[1/6 Analyze   · Ch 05] {s1['source']} 原始 {s1['raw']} 条 -> 去重 {s1['removed']} 条 -> "
        f"经审核可评分 {s1['gradable_exported']} 条 | 全局按族零泄漏: {'✅ PASS' if s1['zero_leakage'] else '❌ FAIL'}"
    )
    s2 = s["step2_calibrate"]
    print(
        f"[2/6 Calibrate · Ch 07] 数据源={s2['dataset_source']} (v{s2['dataset_version']} · {s2['dataset_note']})"
    )
    print(
        f"       ├─ 校准流程状态 : {s2['pipeline_status']} (Val TNR {s2['v1_tnr']:.1%} -> {s2['v2_tnr']:.1%}, McNemar p={s2['p_mcnemar']:.4f})"
    )
    print(
        f"       └─ 裁判准入状态 : {'✅ ADMITTED' if s2['judge_admission_passed'] else '⚠️ NOT_ADMITTED'} "
        f"(Holdout N={s2['holdout_n']}: TPR={s2['holdout_tpr']:.1%}, TNR={s2['holdout_tnr']:.1%}, κ={s2['holdout_kappa']:.3f} — "
        f"未达示例生产准入门槛，上线前须扩充独立盲测集)"
    )
    t_b, t_o, t_col = s["step3_agents"]["tool"]
    r_b, r_o, r_st = s["step3_agents"]["rag"]
    m_b, m_o, m_st = s["step3_agents"]["memory"]
    print("[3/6 Agents    · Ch10/12/15]")
    print(f"       ├─ Tool SQLite  : {t_b:5.1%} -> {t_o:5.1%} (目标>={CAPSTONE_TARGETS['tool_min_pass_rate']:.0%}, 副作用={t_col})")
    print(f"       ├─ Policy RAG   : {r_b:5.1%} -> {r_o:5.1%} (目标>={CAPSTONE_TARGETS['rag_min_pass_rate']:.0%}, 旧版污染={r_st:.1%})")
    print(f"       └─ Long Memory  : {m_b:5.1%} -> {m_o:5.1%} (目标>={CAPSTONE_TARGETS['memory_min_pass_rate']:.0%}, 旧记忆污染={m_st:.1%})")
    s4 = s["step4_ci_gate"]
    print(
        f"[4/6 CI Gate   · Ch 19] PR快检合规PR: {'✅ ' + s4['good_pr_status'] if s4['good_pr_passed'] else '❌ FAIL'} | "
        f"故障PR阻断: {'✅ BLOCKED' if s4['broken_pr_blocked'] else '❌ MISSED'} ({s4['reasons_count']} 条红线) | "
        f"Release小样本拦截: {'✅ BLOCKED' if s4['release_gate_blocks_small_n'] else '❌ MISSED'}"
    )
    s5 = s["step5_flywheel"]
    print(
        f"[5/6 Observe   · Ch20-21] OTel 采样 {s5['otel_kept']}/{s5['otel_total']} (异常召回={s5['anomaly_recall']:.1%}, "
        f"IDs={s5['captured_anomaly_ids']}, PII残留={s5['pii_leaks']}), FinOps 情景降本 {s5['finops_saving']:.1%} "
        f"(非劣效={'✅' if s5['finops_non_inferior'] else '❌'}), 脱敏回流 +{s5['flywheel_added']} 条 ({s5['flywheel_added_trace_ids']})"
    )
    s6 = s["step6_closed_loop"]
    print(
        f"[6/6 Flywheel  · 可追溯单笔订单] trace={s6['trace_id']} -> case={s6['case_id']} ({s6['dataset_version']}) | "
        f"未审拦截={'✅' if s6['unreviewed_blocked'] else '❌'} | PII复检={'✅' if s6['pii_verified_clean'] else '❌'} | "
        f"回流重跑修复={'✅' if s6['replayed_failed_case_fixed'] else '❌'} | 对照无回归={'✅' if s6['control_case_preserved'] else '❌'} | "
        f"幂等零重复={'✅' if s6['idempotent_second_run_zero_dup'] else '❌'}"
    )
    print("=" * 94)
    if s["pipeline_passed"]:
        print("✅ [教学与工程闭环状态] 全部 6 项演练流程与任务能力目标验收通过。")
    else:
        print(f"❌ [教学与工程闭环状态] 验收未通过，失败门禁项: {s['gate_failures']}")
        if args.enforce:
            sys.exit(1)

    if s["production_quality_ready"]:
        print("✅ [生产发布准入状态] 裁判盲测准入与发布非劣效门禁均已达标。")
    else:
        print(
            "⚠️ [生产发布准入状态] NOT_READY（教学集规模下：Judge Holdout 未达示例准入门槛，"
            "且 Ch 10 20 题不足以证明 Release 非劣效；投入生产前必须扩充独立盲测与发布评测集）。"
        )


if __name__ == "__main__":
    main()
