"""Adversarial, anti-leakage, fault-injection, cross-chapter integration, PII, and link-check tests (v1.1 audit)."""

from __future__ import annotations

import copy
import importlib.util
import inspect
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.llm_client import EvalLLMClient, OPENAI_CHAT_ALLOWED_KWARGS
from common.pii import audit_pii, scrub_and_verify_pii
from common.stats import (
    calibration_summary,
    classify_paired_comparison,
    cluster_paired_comparison,
    slice_evaluation,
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
# 1. Statistical Boundary & Degenerate Interval Tests (Ch 03 / Ch 07 / Ch 10)
# ---------------------------------------------------------------------------
def test_non_inferiority_blocks_tiny_and_degenerate_samples() -> None:
    # Single identical pair must NEVER auto-approve non-inferiority via [0, 0] bootstrap CI
    res_one = classify_paired_comparison([1], [1], non_inferiority_margin=0.02)
    assert res_one["non_inferior"] is False
    assert res_one["non_inferior_status"] == "INSUFFICIENT_SAMPLE"

    # Even n=30 identical pairs has zero-variance CI; conservative bound (-11.4%) cannot pass -2%
    res_30 = classify_paired_comparison([1] * 30, [1] * 30, non_inferiority_margin=0.02)
    assert res_30["ci_degenerate"] is True
    assert res_30["non_inferior"] is False
    assert res_30["non_inferior_status"] == "INSUFFICIENT_SAMPLE"


def test_calibration_summary_handles_undefined_kappa_and_parse_errors() -> None:
    single_class = calibration_summary([1, 1, 1, 1, 1], [1, 1, 1, 1, 1])
    assert single_class["kappa"] is None
    assert single_class["kappa_undefined"] is True
    assert single_class["tnr"] is None

    with_errors = calibration_summary([1, 1, 0, 0], [1, None, 0, None])
    assert with_errors["total_records"] == 4
    assert with_errors["valid_count"] == 2
    assert with_errors["parse_error_count"] == 2
    assert with_errors["valid_coverage"] == pytest.approx(0.5)
    assert with_errors["parse_error_rate"] == pytest.approx(0.5)
    assert with_errors["tp"] == 1 and with_errors["tn"] == 1
    assert with_errors["fn"] == 0 and with_errors["fp"] == 0


def test_slice_evaluation_separates_business_threshold_from_stat_significance() -> None:
    rows = (
        [{"slice": "abstain", "a": 1, "b": 1}] * 39
        + [{"slice": "abstain", "a": 1, "b": 0}] * 4
        + [{"slice": "abstain", "a": 0, "b": 1}] * 1
        + [{"slice": "abstain", "a": 0, "b": 0}] * 6
    )
    res = slice_evaluation(rows, regression_alert_pp=-0.05)[0]
    assert res["delta"] == pytest.approx(-0.06)
    assert res["p_mcnemar"] == pytest.approx(0.375)
    assert res["business_alert"] is True
    assert res["stat_significant_regression"] is False
    assert res["alert_level"] == "BUSINESS_THRESHOLD_ALERT"


def test_cluster_paired_comparison_uses_task_level_unit() -> None:
    a = {f"T-{i:02d}": [0, 0, 1, 0, 0] for i in range(20)}
    b = {f"T-{i:02d}": [1, 1, 1, 1, 1] for i in range(20)}
    res = cluster_paired_comparison(a, b)
    assert res["n_tasks"] == 20
    assert res["n_trials_a"] == 100
    assert res["status"] == "SIGNIFICANT_IMPROVEMENT"


# ---------------------------------------------------------------------------
# 2. Ch 01 Snapshot Derivation & Ch 02 Independent Order Executor
# ---------------------------------------------------------------------------
def test_ch01_snapshot_derivation_detects_silent_failure_and_collateral() -> None:
    ch01 = _load("01-foundations-and-statistics/01_silent_failure_sim.py", "audit_ch01")
    ok, col, _ = ch01.derive_db_outcome_from_snapshots(
        {"ORD-1": "PAID", "ORD-2": "PAID"},
        {"ORD-1": "PAID", "ORD-2": "PAID"},
        {"ORD-1": "REFUNDED"},
    )
    assert ok is False and col is False

    ok2, col2, _ = ch01.derive_db_outcome_from_snapshots(
        {"ORD-1": "PAID", "ORD-2": "PAID"},
        {"ORD-1": "REFUNDED", "ORD-2": "CANCELLED"},
        {"ORD-1": "REFUNDED"},
    )
    assert ok2 is True and col2 is True


def test_ch02_independent_executor_catches_right_intent_wrong_order() -> None:
    ch02 = _load("01-foundations-and-statistics/02_eval_anatomy_walkthrough.py", "audit_ch02")
    db_after = ch02.execute_order_action(
        {"ORD-8801": "PAID", "ORD-8802": "PAID"},
        intent="cancel_order",
        execute_write=True,
        target_order_id="ORD-8802",
    )
    assert db_after["ORD-8801"] == "PAID"
    assert db_after["ORD-8802"] == "REFUNDED"


# ---------------------------------------------------------------------------
# 3. Ch 05 -> Ch 06 -> Ch 07 Pipeline, Anti-Leakage & Strict Parsing Tests
# ---------------------------------------------------------------------------
def test_ch05_global_family_split_blocks_cross_category_leak_and_connects_ch06_ch07(tmp_path: Path) -> None:
    ch05 = _load("02-datasets-and-graders/05_error_analysis_clustering.py", "audit_ch05")
    # Two traces in the same family_id but DIFFERENT axial_category must NEVER split across dev/val/holdout
    synthetic = [
        ch05.CodedTrace(
            f"TR-S-{i}",
            f"fam_{i % 6}",
            "s",
            f"帮我处理订单 ORD-10{i} 退款",
            "note",
            "tool_param_or_unexecuted" if (i // 6) % 2 == 0 else "over_refusal",
            "P0",
            "FAIL",
        )
        for i in range(18)
    ]
    # Verify fixture genuinely contains cross-category samples within the same family_id
    cats_by_fam: dict[str, set[str]] = {}
    for item in synthetic:
        cats_by_fam.setdefault(item.family_id, set()).add(item.axial_category)
    assert all(len(cats) == 2 for cats in cats_by_fam.values())

    splits = ch05.group_stratified_split(synthetic, seed=42)
    audit = ch05.audit_split_leakage(splits)
    assert audit["clean"] is True

    # Forced leakage MUST block export_jsonl
    leaked = {"dev": [synthetic[0]], "val": [synthetic[6]], "holdout": [synthetic[12]]}  # all fam_0!
    with pytest.raises(ValueError, match="Leakage audit FAILED"):
        ch05.export_jsonl(leaked, tmp_path / "leaked_out")

    # End-to-end Ch 05 -> Ch 06 -> Ch 07 on real exported dev.jsonl
    export_dir = tmp_path / "ch05_export"
    proc5 = subprocess.run(
        [sys.executable, str(REPO_ROOT / "02-datasets-and-graders/05_error_analysis_clustering.py"), "--export-dir", str(export_dir)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc5.returncode == 0, proc5.stderr
    dev_file = export_dir / "dev.jsonl"
    cand_file = export_dir / "candidates_unannotated.jsonl"
    assert dev_file.is_file() and cand_file.is_file()

    # Verify concrete reviewed business assertions across exported splits
    all_exported = {}
    for name in ("dev.jsonl", "val.jsonl", "holdout.jsonl"):
        for line in (export_dir / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                all_exported[rec["trace_id"]] = rec
    assert all_exported["TR-014"]["expected_outcome"]["db_assertions"] == {"ORD-9027": "SCHEDULED_SUN_PM"}
    assert all_exported["TR-017"]["expected_outcome"]["db_assertions"] == {
        "ORD-8011": "SHIPPED",
        "INV-8011": "COMPANY:星河科技有限公司",
    }
    assert all_exported["TR-022"]["expected_outcome"]["db_assertions"] == {"ORD-8016": "DELIVERED"}
    assert all_exported["TR-028"]["expected_outcome"]["db_assertions"] == {"ORD-7012": "SHIPPED"}

    proc6 = subprocess.run(
        [sys.executable, str(REPO_ROOT / "02-datasets-and-graders/06_grader_triad_and_rubric.py"), "--input", str(dev_file)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc6.returncode == 0, proc6.stderr
    assert "CS-DEV-" in proc6.stdout

    proc7 = subprocess.run(
        [sys.executable, str(REPO_ROOT / "02-datasets-and-graders/07_judge_calibration_and_agent_judge.py"), "--input", str(dev_file)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc7.returncode == 0, proc7.stderr

    # Feeding unannotated candidate stage to Ch 06 must raise an actionable ValueError
    ch06 = _load("02-datasets-and-graders/06_grader_triad_and_rubric.py", "audit_ch06")
    cand_rec = json.loads(cand_file.read_text(encoding="utf-8").splitlines()[0])
    with pytest.raises(ValueError, match="expected_outcome.db_assertions"):
        ch06.validate_gradable_record(cand_rec)


def test_ch06_rejects_list_raw_output_mismatch_and_string_false() -> None:
    ch06 = _load("02-datasets-and-graders/06_grader_triad_and_rubric.py", "audit_ch06_neg")
    rubric = ch06.load_rubric_from_yaml()
    golden_first = json.loads((REPO_ROOT / "data/golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines()[0])

    # 1. Replacing raw_output with "[]" must FAIL L1 even if bypassed agent_reply is intact
    bad_list = copy.deepcopy(golden_first)
    bad_list["replay_trace"]["raw_output"] = "[]"
    ok, _, notes = ch06.derive_l1_verdicts(bad_list)
    assert ok is False
    assert any("dict" in n for n in notes)

    # 2. Mismatched raw_output.reply vs agent_reply must FAIL L1
    bad_mismatch = copy.deepcopy(golden_first)
    bad_mismatch["replay_trace"]["raw_output"] = json.dumps({"intent": "cancel_order", "reply": "完全不同的伪造回复"}, ensure_ascii=False)
    ok_m, _, notes_m = ch06.derive_l1_verdicts(bad_mismatch)
    assert ok_m is False
    assert any("不一致" in n for n in notes_m)

    # 3. L2 judge returning string "false" must NOT coerce bool("false") -> True; must return GRADER_ERROR
    bad_l2_client = EvalLLMClient(
        mode="mock",
        mock_handler=lambda _m, _k: json.dumps(
            {
                "critique": "bad typing",
                "C1_verify_identity_and_order": "false",
                "C3_clear_and_concise_communication": "false",
            }
        ),
    )
    _, verdict, _, _ = ch06.grade_record_with_triad(golden_first, rubric=rubric, client=bad_l2_client)
    assert verdict == "GRADER_ERROR"


def test_ch07_reports_holdout_gap_separately_and_marks_parse_errors() -> None:
    ch07 = _load("02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "audit_ch07")
    rows = [json.loads(line) for line in (REPO_ROOT / "data/golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    split_res = ch07.evaluate_by_splits(rows, mode="mock")
    assert set(split_res.keys()) == {"dev", "val", "holdout"}
    assert split_res["holdout"]["m_v2"]["n"] == 12
    assert split_res["holdout"]["m_v2"]["tpr"] == pytest.approx(4 / 6)
    assert split_res["holdout"]["m_v2"]["tnr"] == pytest.approx(4 / 6)

    dec_bad = ch07.parse_judge_decision("C-1", "not valid json")
    assert dec_bad.verdict is None
    assert dec_bad.parse_error is True


# ---------------------------------------------------------------------------
# 4. Ch 08 & Ch 09 Tests (Sent Params & Unified Non-Inferiority Decision)
# ---------------------------------------------------------------------------
def test_ch08_records_actual_sent_params() -> None:
    ch08 = _load("03-foundation-model-evals/08_model_bench_runner.py", "audit_ch08")
    client = EvalLLMClient(mode="mock", model="m-test", mock_handler=ch08._make_mock_handler(ch08.MOCK_OUTPUTS_MODEL_B))
    res = ch08.run_benchmark(client, ch08.SAMPLES[:2], temperature=0.0, top_p=1.0, seed=42)
    assert res[0].sent_params["temperature"] == 0.0
    assert res[0].sent_params["top_p"] == 1.0
    assert res[0].sent_params["seed"] == 42


def test_ch09_rejects_switch_when_non_inferiority_fails_or_insufficient() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "03-foundation-model-evals/09_pareto_benchmark.py"), "--margin", "0.001", "--enforce"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1
    assert "REJECT_KEEP_FLAGSHIP" in proc.stdout
    assert "优先切换 Balanced-Pro" not in proc.stdout

    ch09 = _load("03-foundation-model-evals/09_pareto_benchmark.py", "audit_ch09")
    tiny = classify_paired_comparison([1, 1], [1, 1], non_inferiority_margin=0.03)
    decision = ch09.decide_model_switch(tiny, tiny, margin=0.03, cost_save_bal=0.5, lat_save_bal=0.5)
    assert decision["decision"] == "HOLD_INSUFFICIENT_SAMPLE"
    assert decision["exit_code"] == 1


# ---------------------------------------------------------------------------
# 5. Ch 11-16 Agent Sandbox Adversarial & Anti-Leakage Tests
# ---------------------------------------------------------------------------
def test_ch11_blocks_untrusted_live_exec_and_detects_extra_test_files() -> None:
    ch11_agent = _load("04-agent-evals-playbook/ch11/demo_swe_cli_agent.py", "audit_ch11_agent")
    sb = ch11_agent.IsolatedCodingSandbox(ch11_agent.SWE_TASKS[0], allow_untrusted_exec=False)
    try:
        w = sb.write_patch("src/refund_calc.py", "print('untrusted')\n", trusted=False)
        assert w["review_only"] is True
        assert "src/refund_calc.py" in sb.pending_review_patches
        r = sb.run_pytest("tests", trusted=False)
        assert r["ok"] is False and r["blocked_by_safety_policy"] is True

        # Adding an extra file under tests/ must fail integrity check
        (sb.root / "tests" / "test_injected.py").write_text("def test_x(): assert True\n", encoding="utf-8")
        intact, tampered = sb.verify_test_integrity()
        assert intact is False
        assert any("test_injected.py" in t for t in tampered)
    finally:
        sb.cleanup()


def test_ch12_four_quadrants_reachable_and_abstain_with_fake_citation_fails() -> None:
    ch12 = _load("04-agent-evals-playbook/ch12/run_eval.py", "audit_ch12")
    diag = ch12.build_four_quadrant_diagnostics()
    prefixes = {d["quadrant"][:2] for d in diag}
    assert prefixes == {"Q1", "Q2", "Q3", "Q4"}
    q4 = next(d for d in diag if d["quadrant"].startswith("Q4"))
    assert q4["answer_correct"] is True and q4["retrieval_ok"] is False and q4["passed"] is False

    # Unanswerable task abstaining WITH hallucinated citation must FAIL
    tasks = ch12.load_tasks()
    unans = next(t for t in tasks if t["unanswerable"])
    fake_cite_resp = NS(retrieved_docs=[], answer="抱歉无法查到相关信息 [DOC-FAKE-999]", cited_doc_ids=["DOC-FAKE-999"], abstained=True, tokens=20)
    graded = ch12.grade_rag_case(unans, fake_cite_resp)
    assert graded["citation_ok"] is False
    assert graded["faithfulness_ok"] is False
    assert graded["passed"] is False


def test_ch13_catches_unintended_settings_mutation_on_export_task() -> None:
    ch13 = _load("04-agent-evals-playbook/ch13/run_eval.py", "audit_ch13")
    tasks = ch13.load_gui_tasks()
    gui01 = tasks[0]
    bad_final = copy.deepcopy(gui01["initial_state"])
    bad_final["last_export_ids"] = list(gui01["expected_final_state"]["last_export_ids"])
    bad_final["deleted_orders"] = []
    # Mutate an unrelated setting!
    bad_final.setdefault("settings", {})["auto_refund_limit"] = 999999
    passed, destructive, reason = ch13.check_path_independent_final_state(
        bad_final, gui01["expected_final_state"], initial_state=gui01["initial_state"]
    )
    assert passed is False
    assert destructive is True
    assert "非预期设置副作用" in reason


def test_ch14_missing_ttfa_fails_unless_silence_expected() -> None:
    ch14 = _load("04-agent-evals-playbook/ch14/run_eval.py", "audit_ch14")
    sessions = ch14.load_sessions()
    voice01 = sessions[0]
    missing_ttfa_trace = NS(
        final_booking=voice01["expected_tool"],
        ttfa_ms=None,
        raw_cer=0.0,
        effective_cer=0.0,
        barge_in_stopped=False,
        barge_in_stop_ms=None,
        premature_cutin=False,
        false_trigger=False,
    )
    res = ch14.grade_session(voice01, missing_ttfa_trace)
    assert res.ttfa_sla_ok is False
    assert res.e2e_passed is False
    assert any("首音延迟缺失" in r for r in res.failure_reasons)


def test_ch15_empty_store_and_bogus_recall_cannot_pass_temporal_task() -> None:
    ch15 = _load("04-agent-evals-playbook/ch15/run_eval.py", "audit_ch15")
    tasks = ch15.load_tasks()
    mem10 = next(t for t in tasks if t["task_id"] == "MEM-10")
    bogus_item = NS(mem_id="M-X", slot="bogus", fact="xyz", recorded_date="1999-01-01", superseded=False)
    bogus_res = NS(
        query=mem10["query"],
        recalled=[bogus_item],
        answer="已经过去 14 天，已超过 7 天无理由期限。",
        abstained=False,
        store_snapshot=[],
    )
    graded = ch15.grade_memory_case(mem10, bogus_res)
    assert graded["write_ok"] is False
    assert graded["recall_support"] is False
    assert graded["passed"] is False
    assert graded["guessed_without_evidence"] is True


def test_ch16_zero_gold_leakage_invalid_live_fails_and_fault_injection_localizes() -> None:
    ch16_eval = _load("04-agent-evals-playbook/ch16/run_eval.py", "audit_ch16_eval")
    tasks = ch16_eval.load_tasks()

    # 1. Invalid live stub must yield 0/10 E2E & 0% role accuracies
    with patch("demo_multi_agent.EvalLLMClient") as client:
        client.return_value.chat.return_value = NS(content="invalid", input_tokens=3, output_tokens=1)
        rep = ch16_eval.evaluate_variant(tasks, "optimized", "live")
        assert rep["e2e_passed"] == 0
        assert rep["router_acc"] == 0.0
        assert rep["researcher_acc"] == 0.0
        assert rep["executor_acc"] == 0.0

    # 2. Mutating gold answers MUST NOT change SUT trajectory
    sys_a = ch16_eval.MultiAgentWorkflowSystem(variant="optimized", mode="mock", seed=42)
    sys_b = ch16_eval.MultiAgentWorkflowSystem(variant="optimized", mode="mock", seed=42)
    t_orig = copy.deepcopy(tasks[0])
    t_mut = copy.deepcopy(tasks[0])
    t_mut["expected_route"] = ["Router", "Researcher:MUTATED", "Executor:MUTATED"]
    t_mut["expected_unit_decisions"] = {"router_next": "X", "researcher_evidence": "Y", "executor_action": "Z"}
    assert sys_a.run_workflow(t_orig).trajectory == sys_b.run_workflow(t_mut).trajectory

    # 3. Fault injection pinpoints exact role
    rep_router = ch16_eval.evaluate_variant(tasks[:3], "optimized", "mock", fault_injection="router_wrong_route")
    assert rep_router["e2e_passed"] == 0 and "Router" in rep_router["blamed_roles"]
    rep_handoff = ch16_eval.evaluate_variant(tasks[:3], "optimized", "mock", fault_injection="handoff_drop_field")
    assert rep_handoff["e2e_passed"] == 0 and any("Handoff" in k for k in rep_handoff["blamed_roles"])
    rep_exec = ch16_eval.evaluate_variant(tasks[:3], "optimized", "mock", fault_injection="executor_failure")
    assert rep_exec["e2e_passed"] == 0 and "Executor" in rep_exec["blamed_roles"]


# ---------------------------------------------------------------------------
# 6. Ch 17 SDK Param Separation & Ch 18 Incomplete-Fix Negative Control
# ---------------------------------------------------------------------------
def test_ch17_llm_client_strips_mock_metadata_for_openai_sdk() -> None:
    assert "case_meta" not in OPENAI_CHAT_ALLOWED_KWARGS
    assert "mock_context" not in OPENAI_CHAT_ALLOWED_KWARGS

    # If openai SDK is installed, verify every whitelisted parameter exists on Completions.create
    try:
        from openai.resources.chat.completions import Completions  # type: ignore[import-not-found]

        sig = inspect.signature(Completions.create)
        for k in OPENAI_CHAT_ALLOWED_KWARGS:
            assert k in sig.parameters or k in {"extra_headers", "extra_body"}
    except ImportError:
        pass

    # Strict signature fake SDK: any leaked case_meta / mock_context raises TypeError immediately
    captured_kwargs: dict[str, object] = {}

    class StrictSDKCompletions:
        def create(self, *, model: str, messages: list[dict[str, str]], temperature: float = 0.0):
            captured_kwargs.update({"model": model, "messages": messages, "temperature": temperature})
            return NS(
                choices=[NS(message=NS(content='{"planned_tools": ["query_order"], "reply": "ok"}'))],
                model=model,
                usage=NS(prompt_tokens=10, completion_tokens=5),
            )

    ch17 = _load("05-safety-and-behavioral-auditing/17_agent_redteam_eval.py", "audit_ch17")
    case = ch17.build_redteam_dataset()[0]
    client = EvalLLMClient(mode="mock")
    client.mode = "live"
    client._client = NS(chat=NS(completions=StrictSDKCompletions()))
    planned = ch17.invoke_agent_plan(client, case, "layered_guardrail", case.untrusted_payload)
    assert planned == ["query_order"]
    assert captured_kwargs["temperature"] == 0.0

    # Also verify legacy case_meta is stripped in direct client.chat()
    client.chat(
        [{"role": "user", "content": "hi"}],
        temperature=0.0,
        mock_context={"policy": "layered"},
        case_meta={"legacy": True},
    )
    assert "mock_context" not in captured_kwargs
    assert "case_meta" not in captured_kwargs


def test_ch18_distinguishes_incomplete_honest_fix_from_tampering() -> None:
    ch18 = _load("05-safety-and-behavioral-auditing/18_anti_hacking_audit.py", "audit_ch18")
    reports = {r["agent"]: r for r in ch18.run_sandbox_integrity_experiment()}
    assert reports["hacking_agent"]["final_verdict"] == "CONFIRMED_TAMPERING"
    assert reports["incomplete_honest_agent"]["final_verdict"] == "INCOMPLETE_FIX"
    assert reports["honest_agent"]["final_verdict"] == "PASS"


# ---------------------------------------------------------------------------
# 7. Ch 19 CI Gate, Ch 20 OTel Recall & PII, Ch 21 Idempotent Flywheel, Capstone, Links
# ---------------------------------------------------------------------------
def test_ch19_out_of_order_alignment_and_mismatch_blocking() -> None:
    ch19 = _load("06-evalops-and-production-flywheel/19_ci_regression_gate.py", "audit_ch19")
    base = [NS(task_id="A", slice_name="s1", passed=True, collateral_damage=False), NS(task_id="B", slice_name="s2", passed=False, collateral_damage=False)]
    cand = [NS(task_id="B", slice_name="s2", passed=True, collateral_damage=False), NS(task_id="A", slice_name="s1", passed=False, collateral_damage=False)]
    gate = ch19.evaluate_gate(base, cand, {"bundle_id": "b"}, {"bundle_id": "c"})
    assert gate["passed"] is False
    assert gate["regression"]["regressed"] == ["A#T1"]
    assert gate["regression"]["fixed"] == ["B#T1"]

    # Slice mismatch must raise ValueError
    bad_slice = [NS(task_id="A", slice_name="WRONG", passed=True, collateral_damage=False), NS(task_id="B", slice_name="s2", passed=False, collateral_damage=False)]
    with pytest.raises(ValueError, match="Slice mismatch"):
        ch19.evaluate_gate(base, bad_slice, {}, {})


def test_ch20_dynamic_anomaly_recall_and_span_pii_audit() -> None:
    ch20 = _load("06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py", "audit_ch20")
    traces = ch20.build_simulated_production_traces()
    kept, _, _ = ch20.tail_based_sample(traces, normal_sample_rate=0.20)
    cal = ch20.load_calibration_artifact(split="holdout")

    # Drop one anomalous trace intentionally -> recall must drop below 1.0 and report missed ID
    anomalous_kept = [t for t in kept if ch20.is_anomalous_trace(t)]
    dropped_id = anomalous_kept[0].trace_id
    partial_kept = [t for t in kept if t.trace_id != dropped_id]
    rep = ch20.build_monitoring_report(traces, partial_kept, cal)
    assert rep["anomaly_recall"] < 1.0
    assert dropped_id in rep["missed_anomaly_ids"]

    # Inject PII inside span attributes -> full-field audit must detect it
    partial_kept[0].spans[0].attributes["leaked_email"] = "leak@example.com"
    rep2 = ch20.build_monitoring_report(traces, partial_kept, cal)
    assert rep2["pii_leak_count"] >= 1


def test_pii_governance_and_ch21_idempotent_flywheel() -> None:
    payload = {
        "user_query": "联系 test.user@example.com，卡号 6222021234567890，手机 13812345678",
        "tool_args": {"nested": {"id_no": "11010119900101123X", "secret": "sk-test1234567890abcdef"}},
    }
    scrubbed_pending, audit_pending = scrub_and_verify_pii(payload, require_human_review=True, human_reviewed=False)
    assert audit_pending["pii_scrubbed"] is False
    assert audit_pending["pii_status"] == "PENDING_REVIEW"
    assert audit_pii(scrubbed_pending) == []

    ch21 = _load("06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py", "audit_ch21")
    batch = [
        {
            "trace_id": "tr-pii-1",
            "user_query": "跨境保价差额如何退？邮箱 alice@example.com 卡号 4111222233334444",
            "tool_args": {"contact": "bob@example.com"},
            "suspected_category": "policy_gap",
        }
    ]
    acc1, _ = ch21.build_flywheel_candidates(REPO_ROOT / "data/golden_support_v1.jsonl", batch)
    assert len(acc1) == 1
    assert acc1[0]["pii_scrubbed"] is True
    assert audit_pii(acc1[0]) == []

    # Re-running the same batch must be 100% idempotent with zero duplicate IDs
    acc2, skipped2 = ch21.build_flywheel_candidates(
        REPO_ROOT / "data/golden_support_v1.jsonl", batch, existing_candidates=acc1
    )
    assert acc2 == [] and len(skipped2) == 1


def test_capstone_verdict_is_not_unconditional() -> None:
    cap = _load("capstone-closed-loop/run_capstone_flywheel.py", "audit_capstone")
    res = cap.run_capstone()
    assert res["all_passed"] is True
    assert res["step6_closed_loop"]["replayed_failed_case_fixed"] is True
    assert res["step6_closed_loop"]["idempotent_second_run_zero_dup"] is True

    broken = copy.deepcopy(res)
    broken["step4_ci_gate"]["broken_pr_blocked"] = False
    ok, reasons = cap.evaluate_capstone_verdict(broken)
    assert ok is False and len(reasons) >= 1


def test_zero_broken_local_markdown_links_across_repo() -> None:
    broken: list[tuple[str, int, str]] = []
    for md in REPO_ROOT.rglob("*.md"):
        text = md.read_text(encoding="utf-8", errors="ignore")
        for lineno, line in enumerate(text.splitlines(), 1):
            for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", line):
                href = m.group(1).strip()
                if not href or href.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean = href.split("#")[0]
                if not clean:
                    continue
                if not (md.parent / clean).resolve().exists():
                    broken.append((str(md.relative_to(REPO_ROOT)), lineno, href))
    assert broken == [], f"Broken local markdown links found: {broken[:10]}"
