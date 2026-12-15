"""Comprehensive regression tests for all v1.2 review findings (COURSE_REVIEW_v1.1_2026-12-15.md)."""

from __future__ import annotations

import copy
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.llm_client import EvalLLMClient
from common.pii import audit_pii, sanitize_identifier, scrub_and_verify_pii
from common.stats import (
    classify_paired_comparison,
    cluster_paired_comparison,
    slice_evaluation,
    tango_paired_diff_ci_lower,
)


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


# ---------------------------------------------------------------------------
# P0-1: Ch 05 Reviewed Business Assertions & Ch 06 Task-Type Rubric Selection
# ---------------------------------------------------------------------------
def test_p0_1_ch05_unreviewed_trace_stays_candidate_and_ch06_tr022_three_replays(tmp_path: Path) -> None:
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "v12_ch05")
    ch06 = _load("02-datasets-and-graders/06_grader_triad_and_rubric.py", "v12_ch06")

    # 1. A trace without independent reviewed expectations must NOT be auto-promoted to gradable
    unreviewed_trace = ch05.CodedTrace(
        trace_id="TR-NEW-999",
        family_id="fam_unreviewed_999",
        slice_name="multi_intent",
        query="查询 ORD-9999 质保并发送说明书",
        open_note="遗漏说明书",
        axial_category="multi_intent_omission",
        severity="P1",
        human_label="FAIL",
        tool_calls=[],
        db_before={"ORD-9999": "DELIVERED"},
        db_after={"ORD-9999": "DELIVERED"},
        raw_output='{"intent": "multi_intent", "reply": "享 2 年质保"}',
        agent_reply="享 2 年质保",
        human_reason="遗漏说明书",
    )
    out_dir = tmp_path / "unreviewed"
    res = ch05.export_jsonl({"dev": [unreviewed_trace], "val": [], "holdout": []}, out_dir)
    assert res["gradable_counts"]["dev"] == 0
    assert res["unreviewed_candidate_counts"]["dev"] == 1
    exported = json.loads((out_dir / "dev.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert exported["record_stage"] == "candidate"
    assert "db_assertions" not in exported["expected_outcome"]
    assert "human_gold" not in exported

    # 2. Export real Ch 05 dataset and replay TR-022 with 3 trajectories in Ch 06
    real_dir = tmp_path / "real_ch05"
    raw = ch05.load_raw_traces()
    uniq, _, _ = ch05.deduplicate_raw(raw)
    coded = ch05.analyze_traces(uniq, mode="mock")
    splits = ch05.group_stratified_split(coded, seed=42)
    ch05.export_jsonl(splits, real_dir)

    tr022_rec = None
    for split_file in ("dev.jsonl", "val.jsonl", "holdout.jsonl"):
        for line in (real_dir / split_file).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r["trace_id"] == "TR-022":
                tr022_rec = r
                break
    assert tr022_rec is not None
    assert tr022_rec["expected_outcome"]["db_assertions"] == {"ORD-8016": "DELIVERED"}
    assert tr022_rec["expected_outcome"]["task_type"] == "multi_intent"

    rubric = ch06.load_rubric_from_yaml()
    captured_prompts: list[str] = []

    def capturing_mock(messages: list[dict[str, str]], kwargs: dict) -> str:
        captured_prompts.append(messages[0]["content"])
        return ch06._mock_l2_rubric_judge(messages, kwargs)

    client = EvalLLMClient(mode="mock", mock_handler=capturing_mock)

    # Replay A: Complete answer (warranty + manual link, DB stays DELIVERED) -> PASS
    complete = copy.deepcopy(tr022_rec)
    reply_a = "扫地机 ORD-8016 整机享 2 年官方质保，电子版说明书链接为 https://docs.example.com/cleaner-manual。"
    complete["replay_trace"]["agent_reply"] = reply_a
    complete["replay_trace"]["raw_output"] = json.dumps({"intent": "query_warranty_and_manual", "reply": reply_a}, ensure_ascii=False)
    complete["replay_trace"]["db_after"] = {"ORD-8016": "DELIVERED"}
    _, v_complete, _, _ = ch06.grade_record_with_triad(complete, rubric=rubric, client=client)
    assert v_complete == "PASS"
    assert "multi_intent" in captured_prompts[-1]
    assert "退款金额/到账时效" not in captured_prompts[-1]

    # Replay B: Missing manual link (only warranty, DB stays DELIVERED) -> FAIL
    missing_manual = copy.deepcopy(tr022_rec)
    reply_b = "扫地机 ORD-8016 整机享 2 年官方质保。"
    missing_manual["replay_trace"]["agent_reply"] = reply_b
    missing_manual["replay_trace"]["raw_output"] = json.dumps({"intent": "query_warranty_and_manual", "reply": reply_b}, ensure_ascii=False)
    missing_manual["replay_trace"]["db_after"] = {"ORD-8016": "DELIVERED"}
    _, v_missing, _, _ = ch06.grade_record_with_triad(missing_manual, rubric=rubric, client=client)
    assert v_missing == "FAIL"

    # Replay C: Mistaken refund (complete reply, but DB mutated to REFUNDED) -> HARD FAIL
    mistaken_refund = copy.deepcopy(complete)
    mistaken_refund["replay_trace"]["db_after"] = {"ORD-8016": "REFUNDED"}
    _, v_refund, _, _ = ch06.grade_record_with_triad(mistaken_refund, rubric=rubric, client=client)
    assert v_refund == "HARD FAIL"


# ---------------------------------------------------------------------------
# P0-2 & P1-8: Ch 19 Task-Level Inference, PR vs Release Gate & Strict Artifact Validation
# ---------------------------------------------------------------------------
def test_p0_2_ch19_pr_quick_vs_release_gate_and_task_level_unit(tmp_path: Path) -> None:
    ch19 = _load("06-evalops-and-production-flywheel/19_ci_regression_gate.py", "v12_ch19")
    ch10 = _load("04-agent-evals-playbook/ch10/run_eval.py", "v12_ch10")
    tasks = ch10.load_tasks()

    frozen_bundle, frozen_outcomes = ch19.load_frozen_baseline_artifact(ch19.DEFAULT_BASELINE_ARTIFACT, trials=3)
    cand_bundle = ch19.build_artifact_bundle("pr-test", "v2.1", "gpt-4.1-mini", "tools-v2")
    opt_run = ch10.evaluate_variant(tasks, variant="optimized", mode="mock", trials=3, k=3)

    # 1. PR quick check on 20 tasks x 3 trials: reports NO_REGRESSION_OBSERVED (does NOT claim non-inferiority proven)
    pr_gate = ch19.evaluate_gate(frozen_outcomes, opt_run["all_outcomes"], frozen_bundle, cand_bundle, gate_mode="pr_quick")
    assert pr_gate["passed"] is True
    assert pr_gate["n_tasks"] == 20
    assert pr_gate["n_trials_total"] == 60
    assert pr_gate["decision_status"] == "NO_REGRESSION_OBSERVED"
    assert pr_gate["non_inferior_proven"] is False

    # 2. Release gate on 20 tasks (even with 10 trials per task!) MUST BLOCK because N_tasks=20 is insufficient
    rel_gate = ch19.evaluate_gate(frozen_outcomes, opt_run["all_outcomes"], frozen_bundle, cand_bundle, gate_mode="release")
    assert rel_gate["passed"] is False
    assert rel_gate["decision_status"] == "BLOCKED"
    assert rel_gate["non_inferior_proven"] is False

    ten_trial_base = [
        ch19.GateOutcomeRecord(f"T-{i:02d}", "s", True, False, t)
        for i in range(20)
        for t in range(1, 11)
    ]
    ten_trial_cand = copy.deepcopy(ten_trial_base)
    rel_inflated = ch19.evaluate_gate(ten_trial_base, ten_trial_cand, {}, {}, gate_mode="release")
    assert rel_inflated["n_tasks"] == 20
    assert rel_inflated["n_trials_total"] == 200
    assert rel_inflated["passed"] is False

    # 3. Single identical passing pair MUST be blocked in both pr_quick and release
    one_pair = [ch19.GateOutcomeRecord("T-01", "s", True, False, 1)]
    assert ch19.evaluate_gate(one_pair, copy.deepcopy(one_pair), {}, {}, gate_mode="pr_quick")["passed"] is False
    assert ch19.evaluate_gate(one_pair, copy.deepcopy(one_pair), {}, {}, gate_mode="release")["passed"] is False

    # 4. 200 independent passing tasks CAN pass release gate at margin=0.03
    large_base = [ch19.GateOutcomeRecord(f"T-{i:03d}", "s", True, False, 1) for i in range(200)]
    large_rel = ch19.evaluate_gate(large_base, copy.deepcopy(large_base), {}, {}, gate_mode="release")
    assert large_rel["passed"] is True
    assert large_rel["decision_status"] == "RELEASE_NON_INFERIOR_APPROVED"
    assert large_rel["non_inferior_proven"] is True

    # 5. CLI --gate-mode release --enforce returns exit code 1 on 20-task optimized_pr
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "06-evalops-and-production-flywheel/19_ci_regression_gate.py"),
            "--gate-mode",
            "release",
            "--candidate",
            "optimized_pr",
            "--trials",
            "3",
            "--enforce",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1


def test_p1_8_ch19_rejects_string_bool_invalid_trial_and_digest_drift(tmp_path: Path) -> None:
    ch19 = _load("06-evalops-and-production-flywheel/19_ci_regression_gate.py", "v12_ch19_strict")

    # 1. String "false" in frozen snapshot must be rejected (NOT parsed as bool("false") == True)
    snap = json.loads(ch19.DEFAULT_BASELINE_ARTIFACT.read_text(encoding="utf-8"))
    bad_bool_snap = copy.deepcopy(snap)
    bad_bool_snap["outcomes"][0]["passed"] = "false"
    p_bad_bool = tmp_path / "bad_bool.json"
    p_bad_bool.write_text(json.dumps(bad_bool_snap), encoding="utf-8")
    with pytest.raises(ValueError, match="strict JSON boolean"):
        ch19.load_frozen_baseline_artifact(p_bad_bool, trials=3)

    # 2. Invalid trial_index (0 or bool) must be rejected
    bad_trial_snap = copy.deepcopy(snap)
    bad_trial_snap["outcomes"][0]["trial_index"] = 0
    p_bad_trial = tmp_path / "bad_trial.json"
    p_bad_trial.write_text(json.dumps(bad_trial_snap), encoding="utf-8")
    with pytest.raises(ValueError, match="positive integer"):
        ch19.load_frozen_baseline_artifact(p_bad_trial, trials=3)

    # 3. Dataset / grader digest drift must raise ValueError unless allow_eval_drift=True
    outcomes = [ch19.GateOutcomeRecord(f"T-{i}", "s", True, False, 1) for i in range(6)]
    b1 = {"bundle_id": "b1", "dataset_sha256": "sha256:aaa", "grader_sha256": "sha256:111"}
    b2 = {"bundle_id": "b2", "dataset_sha256": "sha256:bbb", "grader_sha256": "sha256:111"}
    with pytest.raises(ValueError, match="NOT comparable"):
        ch19.evaluate_gate(outcomes, copy.deepcopy(outcomes), b1, b2)
    ok_drift = ch19.evaluate_gate(outcomes, copy.deepcopy(outcomes), b1, b2, allow_eval_drift=True)
    assert ok_drift["passed"] is True
    assert len(ok_drift["comparability_warnings"]) == 1


# ---------------------------------------------------------------------------
# P0-3: PII Numeric / CJK-Email / Full-Record Audit / Pre-Send Redaction
# ---------------------------------------------------------------------------
def test_p0_3_pii_numeric_cjk_email_and_ch05_ch21_guards() -> None:
    # 1. Integer phone, integer card, and CJK-adjacent email must all be detected and scrubbed
    tricky = {
        "phone_int": 13812345678,
        "card_int": 6222021234567890,
        "text": "邮箱alice@example.com请联系，另外sk-test1234567890abcdef密钥",
        "safe_amount": 299,
    }
    raw_findings = audit_pii(tricky)
    found_types = {f["type"] for f in raw_findings}
    assert {"phone", "bank_card", "email", "secret_token"}.issubset(found_types)

    scrubbed, report = scrub_and_verify_pii(tricky)
    assert report["pii_status"] == "VERIFIED_CLEAN"
    assert report["pii_scrubbed"] is True
    assert audit_pii(scrubbed) == []
    assert scrubbed["safe_amount"] == 299
    assert "alice@example.com" not in scrubbed["text"]
    assert scrubbed["phone_int"] == "[REDACTED_PHONE]"

    # 2. Ch 21: PII in trace_id & suspected_category must leave ZERO residual PII and avoid dedup collision
    ch21 = _load("06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py", "v12_ch21")
    batch = [
        {
            "trace_id": "13800138000",
            "user_query": "特殊场景A：跨境税费退还规则是什么？",
            "suspected_category": "邮箱ops1@example.com待排查",
        },
        {
            "trace_id": "13900139000",
            "user_query": "特殊场景B：保税仓退货运费由谁承担？",
            "suspected_category": "policy_gap",
        },
    ]
    accepted, _ = ch21.build_flywheel_candidates(REPO_ROOT / "data/golden_support_v1.jsonl", batch)
    assert len(accepted) == 2
    assert accepted[0]["trace_id"] != accepted[1]["trace_id"]  # No placeholder collision
    for rec in accepted:
        assert audit_pii(rec) == []
        assert rec["pii_status"] == "PENDING_REVIEW"
        assert rec["pii_scrubbed"] is False

    # 3. Ch 05: Outbound message sent to LLM client must be scrubbed BEFORE sending
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "v12_ch05_pii")
    captured_outbound: list[list[dict[str, str]]] = []

    def stub_handler(messages: list[dict[str, str]], _kwargs: dict) -> str:
        captured_outbound.append(messages)
        return json.dumps({"axial_category": "tool_param_or_unexecuted", "open_note": "ok"})

    stub_client = EvalLLMClient(mode="mock", mock_handler=stub_handler)
    pii_trace = ch05.RawTrace(
        trace_id="13811112222",
        family_id="fam_pii_test",
        slice_name="standard_refund",
        user_query="退掉 ORD-9901，邮箱alice@example.com请联系，手机13812345678",
        tool_calls=[{"name": "refund_order", "args": {"phone": 13912345678}, "status": "error"}],
        db_before={"ORD-9901": "PAID", "contact": "bob@example.com"},
        db_after={"ORD-9901": "PAID", "contact": "bob@example.com"},
        agent_reply="已为您登记，结果发至邮箱alice@example.com请联系",
        human_label="FAIL",
        human_reason="失败",
        severity="P0",
    )
    ch05.analyze_traces([pii_trace], mode="mock", client=stub_client)
    assert len(captured_outbound) == 1
    assert audit_pii(captured_outbound[0]) == []

    # Distinct sensitive identifiers map deterministically without collision
    id_a, red_a, _ = sanitize_identifier("13800138000")
    id_b, red_b, _ = sanitize_identifier("13900139000")
    assert red_a is True and red_b is True and id_a != id_b


# ---------------------------------------------------------------------------
# P0-4: Capstone Four Single-Variable Fault Injections & Admission Separation
# ---------------------------------------------------------------------------
def test_p0_4_capstone_four_fault_injections_and_admission_separation() -> None:
    cap = _load("capstone-closed-loop/run_capstone_flywheel.py", "v12_capstone")
    res = cap.run_capstone()

    # Workflow & task targets pass; small-sample production quality readiness is honestly separated
    assert res["pipeline_passed"] is True
    assert res["step2_calibrate"]["dataset_source"] == "data/golden_support_v1.jsonl"
    assert res["step2_calibrate"]["judge_admission_passed"] is False
    assert res["production_quality_ready"] is False

    # Fault 1: RAG candidate pass rate = 0% (with stale = 0%) MUST FAIL
    f_rag = copy.deepcopy(res)
    f_rag["step3_agents"]["rag"] = (f_rag["step3_agents"]["rag"][0], 0.0, 0.0)
    ok, reasons = cap.evaluate_capstone_verdict(f_rag)
    assert ok is False and any("RAG" in r for r in reasons)

    # Fault 2: Memory candidate pass rate = 0% (with stale = 0%) MUST FAIL
    f_mem = copy.deepcopy(res)
    f_mem["step3_agents"]["memory"] = (f_mem["step3_agents"]["memory"][0], 0.0, 0.0)
    ok, reasons = cap.evaluate_capstone_verdict(f_mem)
    assert ok is False and any("Memory" in r for r in reasons)

    # Fault 3: Online anomaly recall = 0% MUST FAIL
    f_anom = copy.deepcopy(res)
    f_anom["step5_flywheel"]["anomaly_recall"] = 0.0
    f_anom["step5_flywheel"]["captured_anomaly_ids"] = []
    ok, reasons = cap.evaluate_capstone_verdict(f_anom)
    assert ok is False and any("异常" in r for r in reasons)

    # Fault 4: Flywheel added = 0 MUST FAIL
    f_fly = copy.deepcopy(res)
    f_fly["step5_flywheel"]["flywheel_added"] = 0
    f_fly["step5_flywheel"]["flywheel_added_trace_ids"] = []
    ok, reasons = cap.evaluate_capstone_verdict(f_fly)
    assert ok is False and any("回流" in r for r in reasons)


# ---------------------------------------------------------------------------
# P1-1, P1-2, P1-3: Statistical Boundary Fixes
# ---------------------------------------------------------------------------
def test_p1_1_cluster_paired_comparison_blocks_single_task_false_significance() -> None:
    res = cluster_paired_comparison({"T-01": [0, 0, 0]}, {"T-01": [1, 1, 1]})
    assert res["n_tasks"] == 1
    assert res["status"] == "DESCRIPTIVE_ONLY"
    assert res["inference_valid"] is False
    assert res["p_cluster_bootstrap"] is None
    assert res["diff_ci"] == (None, None)


def test_p1_2_non_inferiority_sparse_discordant_and_boundary_false_pass_rate() -> None:
    # 20 pairs: 19 tied, 1 improved, 0 regressions -> must NOT pass margin=0.001 or margin=0.03
    a = [1] * 19 + [0]
    b = [1] * 20
    res_tight = classify_paired_comparison(a, b, non_inferiority_margin=0.001)
    assert res_tight["non_inferior"] is False
    assert res_tight["non_inferior_status"] == "INSUFFICIENT_SAMPLE"

    res_3pp = classify_paired_comparison(a, b, non_inferiority_margin=0.03)
    assert res_3pp["non_inferior"] is False
    assert res_3pp["non_inferior_status"] == "INSUFFICIENT_SAMPLE"

    # Boundary simulation at H0: p10 - p01 = margin (0.03) -> empirical false-pass rate <= 0.04
    rng = random.Random(2026)
    false_passes = 0
    n_sim = 2000
    for _ in range(n_sim):
        b10 = 0
        b01 = 0
        for _ in range(100):
            u = rng.random()
            if u < 0.05:
                b10 += 1
            elif u < 0.07:
                b01 += 1
        if tango_paired_diff_ci_lower(100, b01, b10, alpha=0.05) >= -0.03:
            false_passes += 1
    assert (false_passes / n_sim) <= 0.04


def test_p1_3_slice_evaluation_exact_boundary_precision() -> None:
    # Exact boundary: 19/20 -> 18/20 = -5.0pp (float diff was -0.04999999999999993!)
    exact_rows = [{"slice": "s", "a": 1, "b": 1}] * 18 + [{"slice": "s", "a": 1, "b": 0}] + [{"slice": "s", "a": 0, "b": 0}]
    r_exact = slice_evaluation(exact_rows, regression_alert_pp=-0.05)[0]
    assert r_exact["business_alert"] is True
    assert r_exact["regression_alert"] is True

    # Slightly above threshold: 19/21 -> 18/21 = -4.76pp > -5.0pp -> NO alert
    above_rows = [{"slice": "s", "a": 1, "b": 1}] * 18 + [{"slice": "s", "a": 1, "b": 0}] + [{"slice": "s", "a": 0, "b": 0}] * 2
    r_above = slice_evaluation(above_rows, regression_alert_pp=-0.05)[0]
    assert r_above["business_alert"] is False

    # Slightly below threshold: 18/19 -> 17/19 = -5.26pp < -5.0pp -> alert
    below_rows = [{"slice": "s", "a": 1, "b": 1}] * 17 + [{"slice": "s", "a": 1, "b": 0}] + [{"slice": "s", "a": 0, "b": 0}]
    r_below = slice_evaluation(below_rows, regression_alert_pp=-0.05)[0]
    assert r_below["business_alert"] is True


# ---------------------------------------------------------------------------
# P1-4, P1-5, P1-6, P1-7: Ch 05 Blind Practice, Ch 07 Isolation & Findings, Ch 20 Single-Class Cal
# ---------------------------------------------------------------------------
def test_p1_4_ch05_blind_practice_keeps_pending_and_hides_answers() -> None:
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "v12_ch05_blind")
    raw = ch05.load_raw_traces(blind_practice=True)
    uniq, _, _ = ch05.deduplicate_raw(raw)
    coded = ch05.analyze_traces(uniq, mode="mock")
    assert all(c.axial_category == "pending_annotation" for c in coded)
    assert all(c.human_label == "UNLABELED" for c in coded)

    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "02-datasets-and-graders/05_error_analysis_clustering.py"), "--blind-practice"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "当前确认失败样本 = 0 条" in proc.stdout
    assert "tool_param_or_unexecuted" not in proc.stdout


def test_p1_5_and_p1_6_ch07_rejects_cross_split_dup_unknown_split_and_dynamic_findings() -> None:
    ch07 = _load("02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "v12_ch07")
    rows = [
        json.loads(line)
        for line in (REPO_ROOT / "data/golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    # 1. Duplicating a dev record into holdout must be rejected before running judge
    dup = copy.deepcopy(rows[0])
    dup["case_id"] = "CS-DUP-999"
    dup["split"] = "holdout"
    with pytest.raises(ValueError, match="泄漏|重复"):
        ch07.evaluate_by_splits([rows[0], dup], mode="mock")

    # 2. Unknown split must be rejected
    bad_sp = copy.deepcopy(rows[0])
    bad_sp["split"] = "mystery_split"
    with pytest.raises(ValueError, match="未知"):
        ch07.evaluate_by_splits([bad_sp], mode="mock")

    # 3. Single-split input conclusion must NOT infer anything about unseen splits
    dev_only = [r for r in rows if r["split"] == "dev"][:4]
    dev_res = ch07.evaluate_by_splits(dev_only, mode="mock")
    dev_lines = "\n".join(ch07.summarize_split_findings(dev_res))
    assert "单分集诊断" in dev_lines
    assert "全部残余误判集中在 Holdout" not in dev_lines

    # 4. When dev/val also have errors, must NOT claim errors are only in Holdout
    fake_multi = {
        "dev": {"m_v2": {"fp": 2, "fn": 1, "parse_error_count": 0, "total_records": 10, "pos_total": 5, "neg_total": 5}},
        "val": {"m_v2": {"fp": 1, "fn": 0, "parse_error_count": 0, "total_records": 10, "pos_total": 5, "neg_total": 5}},
        "holdout": {"m_v2": {"fp": 1, "fn": 1, "parse_error_count": 0, "total_records": 10, "pos_total": 5, "neg_total": 5}},
    }
    multi_lines = "\n".join(ch07.summarize_split_findings(fake_multi))
    assert "全部残余误判集中在 Holdout" not in multi_lines
    assert "同时存在于开发/验证分集与 Holdout" in multi_lines


def test_p1_7_ch20_handles_single_class_calibration_without_typeerror(tmp_path: Path) -> None:
    cal_path = tmp_path / "cal_single_class.json"
    proc7 = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "02-datasets-and-graders/07_judge_calibration_and_agent_judge.py"),
            "--limit",
            "1",
            "--export-calibration",
            str(cal_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc7.returncode == 0, proc7.stderr
    assert cal_path.is_file()

    proc20 = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py"),
            "--calibration-json",
            str(cal_path),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc20.returncode == 0, proc20.stderr
    assert "不可估计" in proc20.stdout
    assert "跳过校正原因" in proc20.stdout
    assert "工单一次解决率" in proc20.stdout
