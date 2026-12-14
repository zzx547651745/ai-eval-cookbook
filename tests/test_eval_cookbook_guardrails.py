"""Guardrail tests for statistical rigor, anti-leakage splitting, rubric template sync, and cookbook scripts."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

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
    wilson_ci,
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
    # Significant improvement
    a_imp = [1] * 80 + [0] * 20
    b_imp = [1] * 78 + [0] * 2 + [1] * 12 + [0] * 8
    res_imp = classify_paired_comparison(a_imp, b_imp)
    assert res_imp["status"] == "SIGNIFICANT_IMPROVEMENT"

    # Small sample inconclusive
    a_small = [1] * 24 + [0] * 6
    b_small = [1] * 23 + [0] * 1 + [1] * 3 + [0] * 3
    res_small = classify_paired_comparison(a_small, b_small)
    assert res_small["status"] == "INCONCLUSIVE"
    assert res_small["p_mcnemar"] >= 0.05


def test_non_inferiority_check() -> None:
    a = [1] * 360 + [0] * 40
    b_ok = [1] * 355 + [0] * 5 + [1] * 3 + [0] * 37  # -0.5pp
    res_ok = classify_paired_comparison(a, b_ok, non_inferiority_margin=0.03)
    assert res_ok["non_inferior"] is True

    b_bad = [1] * 330 + [0] * 30 + [1] * 2 + [0] * 38  # -7.0pp
    res_bad = classify_paired_comparison(a, b_bad, non_inferiority_margin=0.03)
    assert res_bad["non_inferior"] is False


def test_unbiased_pass_pow_k_and_theoretical_separation() -> None:
    # tau-bench unbiased estimator: C(c, k) / C(n, k)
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
    # 28/30 Wilson 95% CI lower bound is ~78.7%, below 85%
    assert m["tnr_ci"][0] < 0.85
    assert m["tnr_ci"][1] > 0.95

    # Rogan-Gladen correction check
    corrected = rogan_gladen_corrected_rate(0.60, tpr=26 / 30, tnr=20 / 30)
    assert corrected == pytest.approx(0.50, abs=1e-3)


# ---------------------------------------------------------------------------
# 2. Anti-Leakage Dataset Split Tests (Ch 05)
# ---------------------------------------------------------------------------
def test_ch05_group_stratified_split_has_zero_leakage() -> None:
    mod = _load_module("02-datasets-and-graders/05_error_analysis_clustering.py", "ch05_mod")
    raw = mod.build_coded_traces()
    unique, removed, _ = mod.deduplicate(raw)
    assert removed == 2
    splits = mod.group_stratified_split(unique, seed=42)
    audit = mod.audit_split_leakage(splits)
    assert audit["clean"] is True
    assert audit["holdout_family_leaks"] == []
    assert audit["holdout_skeleton_leaks"] == []
    assert audit["val_family_leaks"] == []
    assert len(splits["holdout"]) > 0


# ---------------------------------------------------------------------------
# 3. Rubric YAML Template & Code Single-Source-of-Truth Tests (Ch 06)
# ---------------------------------------------------------------------------
def test_ch06_rubric_matches_yaml_template_exactly() -> None:
    mod = _load_module("02-datasets-and-graders/06_grader_triad_and_rubric.py", "ch06_mod")
    yaml_path = REPO_ROOT / "templates" / "atomic_rubric_template.yaml"
    raw_yaml = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    rubric = mod.load_rubric_from_yaml(yaml_path)

    yaml_ids = [c["id"] for c in raw_yaml["criteria"]]
    code_ids = [c.cid for c in rubric.criteria]
    assert code_ids == yaml_ids

    # All positive criteria True, all negative criteria False -> must PASS with 100%
    perfect_verdicts = {c["id"]: (int(c["weight"]) > 0) for c in raw_yaml["criteria"]}
    sample = mod.EvalSample("T-PERFECT", "perfect", True, perfect_verdicts, "ok")
    verdict, ratio, _ = mod.evaluate_sample(sample, rubric=rubric)
    assert verdict == "PASS"
    assert ratio == pytest.approx(1.0)

    # Typo / drifted key must raise ValueError instead of silently dropping score
    drifted_verdicts = dict(perfect_verdicts)
    drifted_verdicts.pop("C3_clear_and_concise_communication")
    drifted_verdicts["C3_clear_and_concise_comm"] = True
    drifted_sample = mod.EvalSample("T-DRIFT", "drift", True, drifted_verdicts, "bad key")
    with pytest.raises(ValueError, match="unknown rubric keys"):
        mod.evaluate_sample(drifted_sample, rubric=rubric)


# ---------------------------------------------------------------------------
# 4. End-to-End Smoke Tests for All Ch 01–07 Scripts
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "script_rel",
    [
        "01-foundations-and-statistics/01_silent_failure_sim.py",
        "01-foundations-and-statistics/02_eval_anatomy_walkthrough.py",
        "01-foundations-and-statistics/03_eval_stats_toolkit.py",
        "01-foundations-and-statistics/04_metric_correlation_demo.py",
        "02-datasets-and-graders/05_error_analysis_clustering.py",
        "02-datasets-and-graders/06_grader_triad_and_rubric.py",
        "02-datasets-and-graders/07_judge_calibration_and_agent_judge.py",
    ],
)
def test_cookbook_script_runs_cleanly(script_rel: str) -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / script_rel)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"{script_rel} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert proc.stdout.strip() != ""
