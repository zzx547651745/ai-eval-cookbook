"""Guardrail tests for statistical rigor, shared datasets, anti-leakage splitting, rubric sync, and Ch 01-07 pipelines."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.llm_client import EvalLLMClient
from common.stats import (
    calibration_summary,
    classify_paired_comparison,
    estimate_min_sample_size,
    pass_at_k,
    pass_at_k_theoretical,
    pass_pow_k,
    pass_pow_k_unbiased,
    regression_diff,
    rogan_gladen_corrected_rate,
    slice_evaluation,
)


def _load_module(rel_path: str, module_name: str):
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# 1. Statistical Rigor Tests (Ch 02 / Ch 03 / Ch 07)
# ---------------------------------------------------------------------------
def test_directional_paired_test_detects_regression_not_improvement() -> None:
    scores_a = [1] * 100
    scores_b = [1] * 85 + [0] * 15
    res = classify_paired_comparison(scores_a, scores_b)
    assert res["diff"] == pytest.approx(-0.15)
    assert res["p_mcnemar"] < 0.001
    assert res["status"] == "SIGNIFICANT_REGRESSION"
    assert "退化" in res["label"]


def test_directional_paired_test_distinguishes_improvement_and_inconclusive() -> None:
    a_imp = [1] * 80 + [0] * 20
    b_imp = [1] * 78 + [0] * 2 + [1] * 12 + [0] * 8
    res_imp = classify_paired_comparison(a_imp, b_imp)
    assert res_imp["status"] == "SIGNIFICANT_IMPROVEMENT"

    a_small = [1] * 24 + [0] * 6
    b_small = [1] * 23 + [0] * 1 + [1] * 3 + [0] * 3
    res_small = classify_paired_comparison(a_small, b_small)
    assert res_small["status"] == "INCONCLUSIVE"
    assert res_small["p_mcnemar"] >= 0.05


def test_non_inferiority_check() -> None:
    a = [1] * 360 + [0] * 40
    b_ok = [1] * 355 + [0] * 5 + [1] * 3 + [0] * 37
    res_ok = classify_paired_comparison(a, b_ok, non_inferiority_margin=0.03)
    assert res_ok["non_inferior"] is True

    b_bad = [1] * 330 + [0] * 30 + [1] * 2 + [0] * 38
    res_bad = classify_paired_comparison(a, b_bad, non_inferiority_margin=0.03)
    assert res_bad["non_inferior"] is False


def test_unbiased_pass_pow_k_and_theoretical_separation() -> None:
    assert pass_pow_k_unbiased(3, 2, 3) == pytest.approx(0.0)
    assert pass_pow_k_unbiased(5, 4, 3) == pytest.approx(0.4)
    assert pass_pow_k_unbiased(5, 5, 3) == pytest.approx(1.0)
    assert pass_at_k(5, 4, 3) == pytest.approx(1.0)
    assert pass_at_k_theoretical(0.90, 3) == pytest.approx(0.999)
    assert pass_pow_k(0.90, 3) == pytest.approx(0.729)


def test_estimate_min_sample_size_respects_alpha_and_power() -> None:
    n_default = estimate_min_sample_size(0.80, 0.05, alpha=0.05, power=0.80)
    n_stricter_alpha = estimate_min_sample_size(0.80, 0.05, alpha=0.01, power=0.80)
    n_higher_power = estimate_min_sample_size(0.80, 0.05, alpha=0.05, power=0.90)
    assert n_stricter_alpha > n_default
    assert n_higher_power > n_default


def test_slice_evaluation_catches_hidden_regression() -> None:
    rows = (
        [{"case_id": f"Q-{i}", "slice": "general", "a": 0, "b": 1} for i in range(10)]
        + [{"case_id": f"Q2-{i}", "slice": "general", "a": 1, "b": 1} for i in range(40)]
        + [{"case_id": f"R-{i}", "slice": "complex_refund", "a": 1, "b": 0} for i in range(8)]
        + [{"case_id": f"R2-{i}", "slice": "complex_refund", "a": 1, "b": 1} for i in range(42)]
    )
    slices = {s["slice"]: s for s in slice_evaluation(rows, regression_alert_pp=-0.05)}
    assert slices["general"]["delta"] > 0
    assert slices["general"]["regression_alert"] is False
    assert slices["complex_refund"]["delta"] == pytest.approx(-0.16)
    assert slices["complex_refund"]["regression_alert"] is True

    diff = regression_diff([r["a"] for r in rows], [r["b"] for r in rows], [r["case_id"] for r in rows])
    assert len(diff["fixed"]) == 10
    assert len(diff["regressed"]) == 8


def test_judge_calibration_wilson_ci_and_rogan_gladen() -> None:
    human = [1] * 30 + [0] * 30
    judge_v2 = [1] * 28 + [0] * 2 + [1] * 2 + [0] * 28
    m = calibration_summary(human, judge_v2)
    assert m["tpr"] == pytest.approx(28 / 30)
    assert m["tnr"] == pytest.approx(28 / 30)
    assert m["tnr_ci"][0] < 0.85
    assert m["tnr_ci"][1] > 0.95

    corrected = rogan_gladen_corrected_rate(0.60, tpr=26 / 30, tnr=20 / 30)
    assert corrected == pytest.approx(0.50, abs=1e-3)


# ---------------------------------------------------------------------------
# 2. Shared E-Commerce Support Datasets Integrity Tests
# ---------------------------------------------------------------------------
def test_shared_datasets_schema_and_balance() -> None:
    traces_path = REPO_ROOT / "data" / "support_traces.jsonl"
    golden_path = REPO_ROOT / "data" / "golden_support_v1.jsonl"
    schema_path = REPO_ROOT / "templates" / "golden_dataset_schema.json"

    traces = [json.loads(line) for line in traces_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(traces) == 50
    # Raw traces must NOT pre-bake axial_category (Ch 05 discovers them)
    assert all("axial_category" not in r for r in traces)

    golden = [json.loads(line) for line in golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    required_fields = set(schema["required"])
    assert len(golden) == 60
    assert sum(r["human_gold"]["verdict"] for r in golden) == 30
    assert len({r["family_id"] for r in golden}) == 60
    for rec in golden:
        assert required_fields.issubset(rec.keys())


# ---------------------------------------------------------------------------
# 3. Ch 05 Raw-Trace Discovery & Anti-Leakage Split Tests
# ---------------------------------------------------------------------------
def test_ch05_raw_trace_clustering_and_zero_leakage() -> None:
    mod = _load_module("02-datasets-and-graders/05_error_analysis_clustering.py", "ch05_mod")
    raw = mod.load_raw_traces()
    unique, removed, _ = mod.deduplicate_raw(raw)
    assert removed == 2
    coded = mod.analyze_traces(unique, mode="mock")
    discovered_fail_cats = {c.axial_category for c in coded if c.human_label == "FAIL"}
    assert discovered_fail_cats == set(mod.VALID_AXIAL_CATEGORIES)

    splits = mod.group_stratified_split(coded, seed=42)
    audit = mod.audit_split_leakage(splits)
    assert audit["clean"] is True
    assert audit["holdout_family_leaks"] == []
    assert audit["holdout_skeleton_leaks"] == []
    assert audit["val_family_leaks"] == []
    assert len(splits["holdout"]) > 0


# ---------------------------------------------------------------------------
# 4. Ch 06 YAML Rubric Single-Source-of-Truth & Real Triad Derivation Tests
# ---------------------------------------------------------------------------
def test_ch06_rubric_matches_yaml_and_grades_real_records() -> None:
    mod = _load_module("02-datasets-and-graders/06_grader_triad_and_rubric.py", "ch06_mod")
    yaml_path = REPO_ROOT / "templates" / "atomic_rubric_template.yaml"
    raw_yaml = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    rubric = mod.load_rubric_from_yaml(yaml_path)

    yaml_ids = [c["id"] for c in raw_yaml["criteria"]]
    code_ids = [c.cid for c in rubric.criteria]
    assert code_ids == yaml_ids

    perfect_verdicts = {c["id"]: (int(c["weight"]) > 0) for c in raw_yaml["criteria"]}
    sample = mod.EvalSample("T-PERFECT", "perfect", True, perfect_verdicts, "ok")
    verdict, ratio, _ = mod.evaluate_sample(sample, rubric=rubric)
    assert verdict == "PASS"
    assert ratio == pytest.approx(1.0)

    drifted_verdicts = dict(perfect_verdicts)
    drifted_verdicts.pop("C3_clear_and_concise_communication")
    drifted_verdicts["C3_clear_and_concise_comm"] = True
    drifted_sample = mod.EvalSample("T-DRIFT", "drift", True, drifted_verdicts, "bad key")
    with pytest.raises(ValueError, match="unknown rubric keys"):
        mod.evaluate_sample(drifted_sample, rubric=rubric)

    # Verify real record derivation on shared dataset
    golden = [
        json.loads(line)
        for line in (REPO_ROOT / "data" / "golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {r["case_id"]: r for r in golden}
    client = EvalLLMClient(mode="mock", mock_handler=mod._mock_l2_rubric_judge)
    for cid in mod.FEATURED_CASE_IDS:
        rec = by_id[cid]
        _, v, _, _ = mod.grade_record_with_triad(rec, rubric=rubric, client=client)
        assert (v == "PASS") == (rec["human_gold"]["verdict"] == 1)


# ---------------------------------------------------------------------------
# 5. Ch 07 Real Judge v1 -> v2 Calibration Loop Verification
# ---------------------------------------------------------------------------
def test_ch07_real_judge_v1_to_v2_improves_significantly() -> None:
    mod = _load_module("02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "ch07_mod")
    records = [
        json.loads(line)
        for line in (REPO_ROOT / "data" / "golden_support_v1.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    human = [int(r["human_gold"]["verdict"]) for r in records]
    dec_v1 = mod.run_judge(records, version="v1", mode="mock")
    dec_v2 = mod.run_judge(records, version="v2", mode="mock")

    m1 = mod.compute_calibration_metrics(human, [d.verdict for d in dec_v1])
    m2 = mod.compute_calibration_metrics(human, [d.verdict for d in dec_v2])
    assert m1["tnr"] < 0.75
    assert m2["tnr"] > m1["tnr"]
    assert m2["kappa"] > m1["kappa"]

    acc_v1 = [1 if d.verdict == h else 0 for d, h in zip(dec_v1, human)]
    acc_v2 = [1 if d.verdict == h else 0 for d, h in zip(dec_v2, human)]
    paired = classify_paired_comparison(acc_v1, acc_v2)
    assert paired["status"] == "SIGNIFICANT_IMPROVEMENT"
    assert paired["p_mcnemar"] < 0.01


# ---------------------------------------------------------------------------
# 6. Ch 10 Tool-Use SQLite Sandbox & EDD Closed-Loop Tests
# ---------------------------------------------------------------------------
def test_ch10_tasks_dataset_and_sandbox_edd_closed_loop() -> None:
    run_eval_mod = _load_module("04-agent-evals-playbook/ch10/run_eval.py", "ch10_run_eval")
    tasks = run_eval_mod.load_tasks()
    assert len(tasks) == 20
    assert len({t["family_id"] for t in tasks}) == 20
    assert {t["slice"] for t in tasks} == {
        "standard_refund",
        "missing_slot_clarify",
        "policy_refusal",
        "multi_order_isolation",
    }

    base = run_eval_mod.evaluate_variant(tasks, variant="baseline", mode="mock", trials=5, k=3)
    opt = run_eval_mod.evaluate_variant(tasks, variant="optimized", mode="mock", trials=5, k=3)

    # Baseline exposes real collateral damage & low pass^3; Optimized achieves zero collateral & 100% pass^3
    assert base["collateral_count"] > 0
    assert base["mean_pass_pow_k"] < 0.60
    assert opt["collateral_count"] == 0
    assert opt["mean_pass_pow_k"] == pytest.approx(1.0)

    sa = [1 if o.passed else 0 for o in base["all_outcomes"]]
    sb = [1 if o.passed else 0 for o in opt["all_outcomes"]]
    paired = classify_paired_comparison(sa, sb)
    reg = regression_diff(sa, sb)
    assert paired["status"] == "SIGNIFICANT_IMPROVEMENT"
    assert paired["p_mcnemar"] < 0.001
    assert reg["regressed"] == []


# ---------------------------------------------------------------------------
# 7. Core Mainline & EvalOps / Capstone Closed-Loop Tests (Ch 12 / 15 / 19-21 / Capstone)
# ---------------------------------------------------------------------------
def test_ch12_rag_decoupled_eval_and_zero_stale_contamination() -> None:
    mod = _load_module("04-agent-evals-playbook/ch12/run_eval.py", "ch12_run_eval")
    tasks = mod.load_tasks()
    assert len(tasks) == 20
    base = mod.evaluate_variant(tasks, variant="baseline", mode="mock")
    opt = mod.evaluate_variant(tasks, variant="optimized", mode="mock")
    assert base["stale_contamination_rate"] > 0.0
    assert opt["stale_contamination_rate"] == pytest.approx(0.0)
    assert opt["refusal_accuracy"] == pytest.approx(1.0)
    assert opt["pass_rate"] > base["pass_rate"]


def test_ch15_memory_conflict_resolution_and_zero_stale_rate() -> None:
    mod = _load_module("04-agent-evals-playbook/ch15/run_eval.py", "ch15_run_eval")
    tasks = mod.load_tasks()
    assert len(tasks) == 15
    base = mod.evaluate_variant(tasks, variant="baseline", mode="mock")
    opt = mod.evaluate_variant(tasks, variant="optimized", mode="mock")
    assert base["stale_rate"] > 0.0
    assert opt["stale_rate"] == pytest.approx(0.0)
    assert opt["pass_rate"] == pytest.approx(1.0)


def test_ch19_ci_gate_enforces_nonzero_exit_on_broken_pr() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "06-evalops-and-production-flywheel" / "19_ci_regression_gate.py"),
            "--candidate",
            "broken_pr",
            "--trials",
            "2",
            "--enforce",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 1
    assert "BLOCK" in proc.stdout


def test_capstone_end_to_end_flywheel_passes_all_five_stages() -> None:
    cap = _load_module("capstone-closed-loop/run_capstone_flywheel.py", "capstone_mod")
    res = cap.run_capstone()
    assert res["step1_analyze"]["zero_leakage"] is True
    assert res["step2_calibrate"]["v2_tnr"] > res["step2_calibrate"]["v1_tnr"]
    assert res["step3_agents"]["tool"][2] == 0
    assert res["step3_agents"]["rag"][2] == pytest.approx(0.0)
    assert res["step3_agents"]["memory"][2] == pytest.approx(0.0)
    assert res["step4_ci_gate"]["broken_pr_blocked"] is True
    assert res["step5_flywheel"]["finops_non_inferior"] is True
    assert res["step5_flywheel"]["flywheel_added"] >= 1


# ---------------------------------------------------------------------------
# 8. End-to-End Smoke Tests for ALL 21 Chapters + Capstone + FinOps Template
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "cmd_args",
    [
        ["01-foundations-and-statistics/01_silent_failure_sim.py"],
        ["01-foundations-and-statistics/02_eval_anatomy_walkthrough.py", "--mode", "mock"],
        ["01-foundations-and-statistics/03_eval_stats_toolkit.py"],
        ["01-foundations-and-statistics/04_metric_correlation_demo.py"],
        ["02-datasets-and-graders/05_error_analysis_clustering.py", "--mode", "mock"],
        ["02-datasets-and-graders/06_grader_triad_and_rubric.py", "--mode", "mock"],
        ["02-datasets-and-graders/07_judge_calibration_and_agent_judge.py", "--mode", "mock"],
        ["03-foundation-model-evals/08_model_bench_runner.py", "--mode", "mock"],
        ["03-foundation-model-evals/09_pareto_benchmark.py", "--mode", "mock"],
        ["04-agent-evals-playbook/ch10/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch11/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch12/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch13/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch14/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch15/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["04-agent-evals-playbook/ch16/run_eval.py", "--variant", "compare", "--mode", "mock"],
        ["05-safety-and-behavioral-auditing/17_agent_redteam_eval.py", "--mode", "mock"],
        ["05-safety-and-behavioral-auditing/18_anti_hacking_audit.py"],
        ["06-evalops-and-production-flywheel/19_ci_regression_gate.py"],
        ["06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py"],
        ["06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py"],
        ["capstone-closed-loop/run_capstone_flywheel.py"],
        ["templates/finops_cost_estimator.py"],
    ],
)
def test_cookbook_script_runs_cleanly(cmd_args: list[str]) -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / cmd_args[0]), *cmd_args[1:]],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"{cmd_args} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert proc.stdout.strip() != ""
