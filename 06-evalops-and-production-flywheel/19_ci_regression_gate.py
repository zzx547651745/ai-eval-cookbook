#!/usr/bin/env python3
"""
Ch 19 Cookbook 实验：Artifact Bundle 不可变发布单元 + 统计与切片 CI/CD 回归门禁
===============================================================================
真实复用 Ch 10 电商售后 SQLite 沙箱评测引擎与 `common/stats.py`，演示企业级 CI 门禁：
  1. Artifact Bundle 对真实数据集、评分器、Agent 源码与提示词内容计算 SHA-256 摘要（非仅字符串哈希）；
  2. 基线结果严格读取冻结的稳定版本产物（严禁基线与候选使用同一份结果自我比较），候选结果来自当前代码；
  3. 严格按 `(task_id, trial_index)` 对齐基线与候选结果，缺失、重复或切片不一致立即报错阻断，
     彻底杜绝“候选任务错序隐藏真实回归”；
  4. 综合四重硬门禁判定是否允许合并 PR，并在 `--enforce` 模式下返回标准退出码（0=通过，1=阻断）。

运行方式：
    python 06-evalops-and-production-flywheel/19_ci_regression_gate.py
    python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --candidate optimized_pr --enforce
    python 06-evalops-and-production-flywheel/19_ci_regression_gate.py --candidate broken_pr --enforce
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from common.stats import (
    classify_paired_comparison,
    cluster_paired_comparison,
    regression_diff,
    slice_evaluation,
)

DEFAULT_BASELINE_ARTIFACT = Path(__file__).resolve().parent / "baseline_ch10_snapshot.json"


@dataclass
class GateOutcomeRecord:
    task_id: str
    slice_name: str
    passed: bool
    collateral_damage: bool = False
    trial_index: int | None = None


def _load_ch10_eval():
    ch10_dir = REPO_ROOT / "04-agent-evals-playbook" / "ch10"
    if str(ch10_dir) not in sys.path:
        sys.path.insert(0, str(ch10_dir))
    spec = importlib.util.spec_from_file_location("ch10_run_eval_for_ci", ch10_dir / "run_eval.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ch10_run_eval_for_ci"] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256_file_if_exists(path: Path) -> str:
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    return "missing"


def build_artifact_bundle(
    name: str,
    prompt_version: str,
    model: str,
    tools_version: str,
    *,
    dataset_path: Path | None = None,
    grader_path: Path | None = None,
    code_path: Path | None = None,
) -> dict[str, str]:
    """构建不可变 Artifact Bundle 指纹：对真实数据集、评分器、工具/Agent 代码与提示词内容取摘要。"""
    ds_file = dataset_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "tasks_support_tool.jsonl")
    gr_file = grader_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "run_eval.py")
    cd_file = code_path or (REPO_ROOT / "04-agent-evals-playbook" / "ch10" / "demo_support_agent.py")

    ds_hash = _sha256_file_if_exists(ds_file)
    gr_hash = _sha256_file_if_exists(gr_file)
    cd_hash = _sha256_file_if_exists(cd_file)

    raw = f"{name}|{prompt_version}|{model}|{tools_version}|{ds_hash}|{gr_hash}|{cd_hash}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()[:12]
    return {
        "bundle_id": f"{name}-{digest}",
        "prompt_version": prompt_version,
        "model": model,
        "temperature": "0.2",
        "tools_version": tools_version,
        "dataset_sha256": f"sha256:{ds_hash}",
        "grader_sha256": f"sha256:{gr_hash}",
        "code_sha256": f"sha256:{cd_hash}",
    }


def _require_strict_bool(value: Any, field_name: str, context: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(
            f"{context}: field '{field_name}' must be a strict JSON boolean, got {type(value).__name__} ({value!r})"
        )
    return value


def _require_valid_trial_index(value: Any, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(
            f"{context}: field 'trial_index' must be a positive integer (>= 1), got {type(value).__name__} ({value!r})"
        )
    return value


def _index_outcomes_strict(outcomes: list[Any], label: str) -> dict[tuple[str, int], Any]:
    """按 (task_id, trial_index) 严格建立索引；检测重复键、非布尔结果与无效轮次。"""
    per_task_counter: dict[str, int] = defaultdict(int)
    indexed: dict[tuple[str, int], Any] = {}
    for item in outcomes:
        task_id = getattr(item, "task_id", None)
        slice_name = getattr(item, "slice_name", None)
        if not task_id or not isinstance(task_id, str):
            raise ValueError(f"{label} contains outcome missing valid task_id.")
        if not slice_name or not isinstance(slice_name, str):
            raise ValueError(f"{label} outcome {task_id} missing valid slice_name.")

        _require_strict_bool(getattr(item, "passed", None), "passed", f"{label}[{task_id}]")
        _require_strict_bool(getattr(item, "collateral_damage", None), "collateral_damage", f"{label}[{task_id}]")

        explicit_trial = getattr(item, "trial_index", None)
        if explicit_trial is not None:
            t_idx = _require_valid_trial_index(explicit_trial, f"{label}[{task_id}]")
        else:
            per_task_counter[task_id] += 1
            t_idx = per_task_counter[task_id]

        key = (task_id, t_idx)
        if key in indexed:
            raise ValueError(f"{label} contains duplicate outcome key: task_id={task_id}, trial_index={t_idx}")
        indexed[key] = item
    return indexed


def align_outcomes(
    baseline_outcomes: list[Any],
    candidate_outcomes: list[Any],
) -> list[tuple[tuple[str, int], Any, Any]]:
    """按 (task_id, trial_index) 严格对齐基线与候选结果，并对缺失、多余或切片不一致报错。"""
    if not baseline_outcomes or not candidate_outcomes:
        raise ValueError("Baseline and candidate outcomes must both be non-empty.")

    base_map = _index_outcomes_strict(baseline_outcomes, "baseline")
    cand_map = _index_outcomes_strict(candidate_outcomes, "candidate")

    missing_in_cand = sorted(set(base_map.keys()) - set(cand_map.keys()))
    extra_in_cand = sorted(set(cand_map.keys()) - set(base_map.keys()))
    if missing_in_cand or extra_in_cand:
        raise ValueError(
            f"Outcome alignment mismatch! missing_in_candidate={missing_in_cand[:5]}, "
            f"extra_in_candidate={extra_in_cand[:5]}"
        )

    aligned: list[tuple[tuple[str, int], Any, Any]] = []
    for key in sorted(base_map.keys()):
        b_item = base_map[key]
        c_item = cand_map[key]
        if b_item.slice_name != c_item.slice_name:
            raise ValueError(
                f"Slice mismatch for {key}: baseline={b_item.slice_name!r} != candidate={c_item.slice_name!r}"
            )
        aligned.append((key, b_item, c_item))
    return aligned


def serialize_outcomes(outcomes: list[Any]) -> list[dict[str, Any]]:
    per_task: dict[str, int] = defaultdict(int)
    rows: list[dict[str, Any]] = []
    for o in outcomes:
        explicit = getattr(o, "trial_index", None)
        if explicit is not None:
            t_idx = int(explicit)
        else:
            per_task[o.task_id] += 1
            t_idx = per_task[o.task_id]
        rows.append(
            {
                "task_id": o.task_id,
                "trial_index": t_idx,
                "slice_name": o.slice_name,
                "passed": bool(o.passed),
                "collateral_damage": bool(o.collateral_damage),
            }
        )
    return rows


def load_frozen_baseline_artifact(
    artifact_path: Path,
    trials: int,
) -> tuple[dict[str, str], list[GateOutcomeRecord]]:
    """严格加载冻结的稳定版本基线产物：拒绝非布尔结果与无效试次编号。"""
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError(f"trials must be a positive integer (>= 1), got {trials!r}")
    payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or "bundle" not in payload or "outcomes" not in payload:
        raise ValueError(f"Invalid baseline artifact schema in {artifact_path}")
    bundle = dict(payload["bundle"])
    records: list[GateOutcomeRecord] = []
    for idx, r in enumerate(payload["outcomes"]):
        ctx = f"{artifact_path.name}#outcomes[{idx}]"
        if not isinstance(r, dict):
            raise ValueError(f"{ctx}: outcome entry must be a JSON object.")
        t_idx = _require_valid_trial_index(r.get("trial_index"), ctx)
        passed = _require_strict_bool(r.get("passed"), "passed", ctx)
        collateral = _require_strict_bool(r.get("collateral_damage"), "collateral_damage", ctx)
        if t_idx <= trials:
            task_id = r.get("task_id")
            slice_name = r.get("slice_name")
            if not isinstance(task_id, str) or not task_id:
                raise ValueError(f"{ctx}: invalid task_id {task_id!r}")
            if not isinstance(slice_name, str) or not slice_name:
                raise ValueError(f"{ctx}: invalid slice_name {slice_name!r}")
            records.append(
                GateOutcomeRecord(
                    task_id=task_id,
                    trial_index=t_idx,
                    slice_name=slice_name,
                    passed=passed,
                    collateral_damage=collateral,
                )
            )
    if not records:
        raise ValueError(f"No valid baseline outcomes found for trials <= {trials} in {artifact_path}")
    return bundle, records


def save_baseline_artifact(
    artifact_path: Path,
    bundle: dict[str, str],
    outcomes: list[Any],
) -> None:
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.2.0",
        "bundle": bundle,
        "outcomes": serialize_outcomes(outcomes),
    }
    artifact_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_bundle_comparability(
    baseline_bundle: dict[str, str],
    candidate_bundle: dict[str, str],
    *,
    allow_eval_drift: bool = False,
) -> list[str]:
    """校验基线与候选的数据集摘要及评分器摘要一致，不一致时拒绝直接对比（除非显式确认）。"""
    mismatches: list[str] = []
    for key in ("dataset_sha256", "grader_sha256"):
        b_val = baseline_bundle.get(key)
        c_val = candidate_bundle.get(key)
        if (b_val is not None or c_val is not None) and b_val != c_val:
            mismatches.append(f"{key}: baseline={b_val!r} != candidate={c_val!r}")
    if mismatches and not allow_eval_drift:
        raise ValueError(
            "Baseline and candidate evaluation contracts are NOT comparable ("
            + "; ".join(mismatches)
            + "). Re-evaluate the baseline with `--save-baseline` or explicitly acknowledge with `--allow-eval-drift`."
        )
    return mismatches


def evaluate_gate(
    baseline_outcomes: list[Any],
    candidate_outcomes: list[Any],
    baseline_bundle: dict[str, str],
    candidate_bundle: dict[str, str],
    max_slice_drop_pp: float = -0.05,
    max_regressed: int = 0,
    gate_mode: str = "pr_quick",
    non_inferiority_margin: float = 0.03,
    min_pr_tasks: int = 5,
    allow_eval_drift: bool = False,
) -> dict[str, Any]:
    """以独立任务为单位执行统计推断，保留逐轮回归明细，并严格区分 pr_quick 与 release 门禁。

    - ``gate_mode='pr_quick'``: PR 分钟级快检；当覆盖足够独立任务且零副作用、零回归、零切片退化时
      报告 ``NO_REGRESSION_OBSERVED``（不冒充已证明非劣效）。
    - ``gate_mode='release'``: 正式发布审批门禁；必须同时在独立任务粒度证明非劣效
      (``non_inferior=True`` 且 ``non_inferior_status='PASS'``) 方可放行，严禁通过增加同题试次凑样本。
    """
    if gate_mode not in {"pr_quick", "release"}:
        raise ValueError(f"Unsupported gate_mode={gate_mode!r}; expected 'pr_quick' or 'release'.")

    comparability_warnings = verify_bundle_comparability(
        baseline_bundle, candidate_bundle, allow_eval_drift=allow_eval_drift
    )
    aligned = align_outcomes(baseline_outcomes, candidate_outcomes)

    # 1. 保留逐轮（trial-level）回归清单与零副作用检查
    trial_sa = [1 if b.passed else 0 for _, b, _ in aligned]
    trial_sb = [1 if c.passed else 0 for _, _, c in aligned]
    trial_ids = [f"{tid}#T{tidx}" for (tid, tidx), _, _ in aligned]
    reg = regression_diff(trial_sa, trial_sb, case_ids=trial_ids)
    cand_collateral = sum(1 for _, _, c in aligned if c.collateral_damage)

    # 2. 聚合到独立任务单位（严禁把 N_tasks × trials 当作独立样本放大统计功效）
    task_trials_a: dict[str, list[int]] = defaultdict(list)
    task_trials_b: dict[str, list[int]] = defaultdict(list)
    task_slice: dict[str, str] = {}
    for (tid, _tidx), b, c in aligned:
        task_trials_a[tid].append(1 if b.passed else 0)
        task_trials_b[tid].append(1 if c.passed else 0)
        task_slice[tid] = b.slice_name

    sorted_task_ids = sorted(task_trials_a.keys())
    n_tasks = len(sorted_task_ids)
    # 任务级严格全轮通过（单题任一试次失败即判该任务不稳定/未通过）
    task_sa = [1 if all(x == 1 for x in task_trials_a[tid]) else 0 for tid in sorted_task_ids]
    task_sb = [1 if all(x == 1 for x in task_trials_b[tid]) else 0 for tid in sorted_task_ids]

    paired = classify_paired_comparison(
        task_sa,
        task_sb,
        alpha=0.05,
        non_inferiority_margin=non_inferiority_margin,
    )
    cluster_paired = cluster_paired_comparison(task_trials_a, task_trials_b, alpha=0.05)

    # 切片评测同样按独立任务粒度汇总（每任务 1 条记录），避免同题多试次扭曲切片样本量
    slice_rows = [
        {"slice": task_slice[tid], "a": a_val, "b": b_val}
        for tid, a_val, b_val in zip(sorted_task_ids, task_sa, task_sb)
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=max_slice_drop_pp)
    alert_slices = [s["slice"] for s in slices if s["regression_alert"]]

    reasons: list[str] = []
    if paired["status"] == "SIGNIFICANT_REGRESSION" or cluster_paired["status"] == "SIGNIFICANT_REGRESSION":
        reasons.append(f"任务级通过率统计显著退化 ({paired['diff']:+.1%}, p={paired['p_mcnemar']:.4f}, N_tasks={n_tasks})")
    if paired.get("non_inferior_status") == "FAIL":
        reasons.append(
            f"未通过非劣效检验 (N_tasks={n_tasks}, 保守下界 {paired['conservative_diff_lo']:+.1%} < -{non_inferiority_margin:.1%})"
        )
    if cand_collateral > 0:
        reasons.append(f"触发零副作用红线：检测到 {cand_collateral} 次 Collateral Damage")
    if alert_slices:
        reasons.append(f"业务切片退化告警：{alert_slices}")
    if len(reg["regressed"]) > max_regressed:
        reasons.append(f"回归集新增退化试次 {len(reg['regressed'])} 条 > 允许上限 {max_regressed}: {reg['regressed'][:5]}")

    if gate_mode == "release":
        if not paired.get("non_inferior"):
            reasons.append(
                f"发布审批门禁要求任务级非劣效证据充分且通过 "
                f"(status={paired.get('non_inferior_status')}, N_tasks={n_tasks}, "
                f"保守下界 {paired['conservative_diff_lo']:+.1%} < -{non_inferiority_margin:.1%}；"
                "请扩充独立任务集，不可靠增加同题试次凑样本)"
            )
    else:
        if n_tasks < min_pr_tasks:
            reasons.append(
                f"PR 快检独立任务覆盖不足 (N_tasks={n_tasks} < 最低要求 {min_pr_tasks})，拒绝自动放行"
            )

    passed_gate = len(reasons) == 0
    if not passed_gate:
        decision_status = "BLOCKED"
    elif gate_mode == "release":
        decision_status = "RELEASE_NON_INFERIOR_APPROVED"
    elif paired.get("non_inferior"):
        decision_status = "PR_PASS_NON_INFERIOR"
    else:
        decision_status = "NO_REGRESSION_OBSERVED"

    return {
        "passed": passed_gate,
        "gate_mode": gate_mode,
        "decision_status": decision_status,
        "non_inferior_proven": bool(paired.get("non_inferior")),
        "n_tasks": n_tasks,
        "n_trials_total": len(aligned),
        "comparability_warnings": comparability_warnings,
        "reasons": reasons,
        "baseline_bundle": baseline_bundle,
        "candidate_bundle": candidate_bundle,
        "paired": paired,
        "cluster_paired": cluster_paired,
        "regression": reg,
        "collateral_count": cand_collateral,
        "slices": slices,
    }


def format_pr_comment(title: str, gate: dict[str, Any]) -> str:
    p = gate["paired"]
    reg = gate["regression"]
    mode = gate.get("gate_mode", "pr_quick")
    status = gate.get("decision_status", "BLOCKED")
    if gate["passed"]:
        if status == "NO_REGRESSION_OBSERVED":
            badge = "✅ PASS (PR 快检：未观察到回归；尚不足以证明非劣效)"
        else:
            badge = "✅ PASS · 批准发布（非劣效与回归门禁均通过）"
    else:
        badge = f"❌ BLOCK · CI 自动阻断 ({mode})"

    b_base = gate["baseline_bundle"]
    b_cand = gate["candidate_bundle"]
    lines = [
        f"### {title} — {badge}",
        f"- **门禁级别**: `{mode}` | **结论状态**: `{status}` | **独立任务数**: `N_tasks={gate['n_tasks']}` (总试次 `{gate['n_trials_total']}`)",
        f"- **Baseline Bundle**: `{b_base.get('bundle_id', 'n/a')}` (`{b_base.get('prompt_version', 'n/a')}`, ds=`{b_base.get('dataset_sha256', 'n/a')}`, grader=`{b_base.get('grader_sha256', 'n/a')}`)",
        f"- **Candidate Bundle**: `{b_cand.get('bundle_id', 'n/a')}` (`{b_cand.get('prompt_version', 'n/a')}`, code=`{b_cand.get('code_sha256', 'n/a')}`)",
        (
            f"- **任务级通过率**: `{p['rate_a']:.1%}` → `{p['rate_b']:.1%}` "
            f"(`{p['diff']:+.1%}`, 保守下界 `{p['conservative_diff_lo']:+.1%}`, "
            f"Exact McNemar `p={p['p_mcnemar']:.4f}`, 非劣效 `{p.get('non_inferior_status')}`)"
        ),
        f"- **逐轮回归明细**: Fixed=`{len(reg['fixed'])}` | Regressed=`{len(reg['regressed'])}` | Collateral Damage=`{gate['collateral_count']}`",
        "| 业务切片 | N_tasks | Baseline | Candidate | 变化 | 状态 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in gate["slices"]:
        st = "🔴 退化阻断" if s["regression_alert"] else "✅ 正常"
        lines.append(f"| `{s['slice']}` | {s['n']} | {s['rate_a']:.1%} | {s['rate_b']:.1%} | {s['delta']:+.1%} | {st} |")
    if gate["reasons"]:
        lines.append("- **阻断原因**:")
        for r in gate["reasons"]:
            lines.append(f"  - {r}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 19 CI/CD 回归门禁与 PR 阻断演示")
    parser.add_argument(
        "--candidate",
        choices=["demo_both", "optimized_pr", "broken_pr"],
        default="demo_both",
        help="demo_both 同时演练通过与阻断两个 PR；也可指定单个候选 PR",
    )
    parser.add_argument(
        "--gate-mode",
        choices=["pr_quick", "release"],
        default="pr_quick",
        help="门禁模式：pr_quick（PR 快检：报告未观察到回归）或 release（正式发版：强制任务级非劣效证据充分且通过）",
    )
    parser.add_argument(
        "--baseline-artifact",
        type=Path,
        default=DEFAULT_BASELINE_ARTIFACT,
        help="冻结基线版本评测产物 JSON（默认读取仓库内基线快照，禁止自我比较）",
    )
    parser.add_argument("--save-baseline", action="store_true", help="刷新并保存冻结基线快照后退出")
    parser.add_argument("--allow-eval-drift", action="store_true", help="显式确认允许数据集/评分器摘要与冻结基线不一致")
    parser.add_argument("--enforce", action="store_true", help="开启严格退出码：门禁失败时以 exit code 1 阻断 CI")
    parser.add_argument("--trials", type=int, default=3)
    args = parser.parse_args()

    ch10 = _load_ch10_eval()
    tasks = ch10.load_tasks()

    b_prod = build_artifact_bundle("prod", "support-v2.0", "gpt-4.1-mini", "tools-v2")
    if args.save_baseline:
        stable_run = ch10.evaluate_variant(tasks, variant="optimized", mode="mock", trials=max(args.trials, 5), k=3)
        save_baseline_artifact(args.baseline_artifact, b_prod, stable_run["all_outcomes"])
        print(f"已刷新冻结基线产物: {args.baseline_artifact}")
        return

    if not args.baseline_artifact.is_file():
        raise FileNotFoundError(
            f"冻结基线产物不存在: {args.baseline_artifact}。请先运行 --save-baseline 生成固定版本基线产物。"
        )
    frozen_bundle, frozen_outcomes = load_frozen_baseline_artifact(args.baseline_artifact, trials=args.trials)

    b_good = build_artifact_bundle("pr-418", "support-v2.1-candidate", "gpt-4.1-mini", "tools-v2")
    b_bad = build_artifact_bundle("pr-419", "support-v2.1-broken-policy", "gpt-4.1-mini", "tools-v1-legacy")

    print("=" * 90)
    print(f"Ch 19 实验报告：不可变 Artifact Bundle 与分级 CI 回归门禁 (gate_mode={args.gate_mode})")
    print("=" * 90)
    print(f"冻结基线产物 : {args.baseline_artifact.relative_to(REPO_ROOT) if args.baseline_artifact.is_relative_to(REPO_ROOT) else args.baseline_artifact}")

    exit_code = 0
    if args.candidate in {"demo_both", "optimized_pr"}:
        # 候选结果来自本次代码真实运行，与冻结基线产物按 (task_id, trial_index) 严格对齐比较
        cand_good_run = ch10.evaluate_variant(tasks, variant="optimized", mode="mock", trials=args.trials, k=min(3, args.trials))
        gate_good = evaluate_gate(
            frozen_outcomes,
            cand_good_run["all_outcomes"],
            frozen_bundle,
            b_good,
            gate_mode=args.gate_mode,
            allow_eval_drift=args.allow_eval_drift,
        )
        print("\n[演练 1 · 当前 PR 候选代码 vs 冻结基线产物]")
        print(format_pr_comment("PR #418 评测门禁报告", gate_good))
        if args.enforce and not gate_good["passed"]:
            exit_code = 1

    if args.candidate in {"demo_both", "broken_pr"}:
        cand_bad_run = ch10.evaluate_variant(tasks, variant="baseline", mode="mock", trials=args.trials, k=min(3, args.trials))
        gate_bad = evaluate_gate(
            frozen_outcomes,
            cand_bad_run["all_outcomes"],
            frozen_bundle,
            b_bad,
            gate_mode=args.gate_mode,
            allow_eval_drift=args.allow_eval_drift,
        )
        print("\n[演练 2 · 故障 PR #419（模拟误删政策守卫与多单隔离逻辑）]")
        print(format_pr_comment("PR #419 评测门禁报告", gate_bad))
        if args.enforce and not gate_bad["passed"]:
            exit_code = 1

    print("\n" + "=" * 90)
    print(f"CI 门禁脚本执行完毕（gate_mode={args.gate_mode}, enforce={args.enforce}, exit_code={exit_code}）。")
    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
