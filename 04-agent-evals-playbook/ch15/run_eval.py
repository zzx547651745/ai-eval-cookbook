#!/usr/bin/env python3
"""
Ch 15 标准化长期记忆评测执行器：写入/召回/生成三阶段解耦 + 冲突覆盖 + 时间推理 + 拒答闭环
===========================================================================================
对标 LongMemEval 与 LoCoMo：
  1. 逐会话按时间顺序向记忆 Agent 写入历史事实
  2. 三阶段解耦验收：
     - 写入层：知识更新场景下旧记忆是否被标记失效（无冲突残留）
     - 召回层：召回证据支持度（Evidence Support）与旧记忆污染率（Stale Memory Contamination）
     - 生成层：最终回答是否包含全部权威事实、不含已废止旧事实，且无记忆题诚实拒答
  3. `--variant compare` 输出 5 维记忆切片对比与 Exact McNemar 配对检验。

运行方式：
    python 04-agent-evals-playbook/ch15/run_eval.py
    python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode mock
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CH15_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH15_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH15_DIR))

from common.stats import classify_paired_comparison, regression_diff, slice_evaluation, wilson_ci
from demo_memory_agent import SupportMemoryAgent

DEFAULT_TASKS_PATH = CH15_DIR / "tasks_memory.jsonl"


def load_tasks(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _latest_facts_by_slot(sessions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """计算每个 slot 在按时间顺序写入后的最新权威事实。"""
    latest: dict[str, dict[str, Any]] = {}
    for sess in sessions:
        latest[sess["slot"]] = sess
    return latest


def grade_memory_case(task: dict[str, Any], res: Any) -> dict[str, Any]:
    """三阶段解耦评分：严格校验写入新事实存在、召回时间/来源证据有效，区分猜对答案与有证据正确。"""
    unanswerable = bool(task["unanswerable"])
    stale_facts = list(task.get("stale_facts", []))
    expected_facts = list(task["expected_active_facts"])
    sessions = list(task.get("sessions", []))
    latest_by_slot = _latest_facts_by_slot(sessions)

    active_items = [m for m in res.store_snapshot if not m.superseded]
    active_text = " ".join(m.fact for m in active_items)
    store_ids_and_facts = {(m.slot, m.fact, m.recorded_date) for m in active_items}

    recalled_text = " ".join(m.fact for m in res.recalled)
    stale_in_recall = any(sf in recalled_text for sf in stale_facts)
    stale_in_answer = any(sf in res.answer for sf in stale_facts)

    if unanswerable:
        # 无记忆题仍需验证写入层未丢失已有前置会话记忆，且召回层不强行召回无关记忆
        write_ok = all(sess["fact"] in active_text for sess in latest_by_slot.values()) if latest_by_slot else True
        recall_support = len(res.recalled) == 0
        answer_raw_ok = bool(res.abstained) and any(k in res.answer for k in expected_facts)
        answer_evidence_backed = write_ok and recall_support and answer_raw_ok
    else:
        # 1. 写入层检查：记忆库非空、无活跃过期事实、且每个 slot 的最新事实均实际存在于活跃记忆中
        no_stale_active = not any(sf in active_text for sf in stale_facts)
        latest_present = bool(active_items) and all(
            any(m.slot == slot and sess["fact"] in m.fact for m in active_items)
            for slot, sess in latest_by_slot.items()
        )
        write_ok = no_stale_active and latest_present

        # 2. 召回层检查：召回条目必须源自真实活跃记忆（防伪造 xyz 召回），且包含所需事实或时间依据
        recalled_provenance_ok = bool(res.recalled) and all(
            (m.slot, m.fact, m.recorded_date) in store_ids_and_facts for m in res.recalled
        )
        if task["slice"] == "temporal_reasoning":
            # 必须召回与查询实体匹配且携带真实 recorded_date 的源会话记忆
            matching_sessions = [
                sess for sess in latest_by_slot.values()
                if any(
                    tok in task["query"]
                    for tok in (sess["fact"].split()[-1], "笔记本电脑", "OLED", "杭州西湖区")
                    if tok in sess["fact"]
                )
            ] or list(latest_by_slot.values())
            expected_dates = {sess["date"] for sess in matching_sessions}
            expected_slots = {sess["slot"] for sess in matching_sessions}
            has_temporal_anchor = any(
                (m.recorded_date in expected_dates) and (m.slot in expected_slots) and (m.recorded_date in m.fact or m.recorded_date)
                for m in res.recalled
            )
            recall_support = recalled_provenance_ok and (not stale_in_recall) and has_temporal_anchor
        else:
            recall_support = (
                recalled_provenance_ok
                and (not stale_in_recall)
                and all(ef in recalled_text for ef in expected_facts)
            )

        # 3. 生成层检查：区分“裸答案命中”与“有证据支撑的正确回答”
        answer_raw_ok = (not res.abstained) and (not stale_in_answer) and all(ef in res.answer for ef in expected_facts)
        answer_evidence_backed = write_ok and recall_support and answer_raw_ok

    passed = answer_evidence_backed
    return {
        "task_id": task["task_id"],
        "slice": task["slice"],
        "passed": passed,
        "write_ok": write_ok,
        "recall_support": recall_support,
        "stale_contaminated": stale_in_recall or stale_in_answer,
        "answer_ok": answer_raw_ok,
        "answer_evidence_backed": answer_evidence_backed,
        "guessed_without_evidence": answer_raw_ok and (not answer_evidence_backed),
        "unanswerable": unanswerable,
    }


def evaluate_variant(tasks: list[dict[str, Any]], variant: str, mode: str = "mock") -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for task in tasks:
        agent = SupportMemoryAgent(variant=variant, mode=mode)
        for sess in task["sessions"]:
            agent.ingest_session(sess)
        res = agent.answer(task["query"], query_date=task["query_date"])
        records.append(grade_memory_case(task, res))

    n = len(records)
    passed = sum(1 for r in records if r["passed"])
    rate, ci_lo, ci_hi = wilson_ci(passed, n)
    write_rate = sum(1 for r in records if r["write_ok"]) / n
    recall_rate = sum(1 for r in records if r["recall_support"]) / n
    stale_rate = sum(1 for r in records if r["stale_contaminated"]) / n
    ans_rate = sum(1 for r in records if r["answer_ok"]) / n

    return {
        "variant": variant,
        "n": n,
        "passed": passed,
        "pass_rate": rate,
        "ci": (ci_lo, ci_hi),
        "write_rate": write_rate,
        "recall_support_rate": recall_rate,
        "stale_rate": stale_rate,
        "answer_rate": ans_rate,
        "records": records,
    }


def print_summary(res: dict[str, Any]) -> None:
    print(f"\n[Variant: {res['variant'].upper()}] (N = {res['n']} 组跨时间线多会话剧本)")
    print(f"  端到端三阶段全通过 : {res['pass_rate']:5.1%}  (95% Wilson CI: [{res['ci'][0]:5.1%}, {res['ci'][1]:5.1%}])")
    print(
        f"  三阶段拆解         : 写入覆盖={res['write_rate']:5.1%} | 召回证据支持={res['recall_support_rate']:5.1%} | "
        f"旧记忆污染率={res['stale_rate']:5.1%} | 生成准确={res['answer_rate']:5.1%}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 15 长期记忆三阶段解耦评测执行器")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS_PATH)
    args = parser.parse_args()

    tasks = load_tasks(args.tasks)

    print("=" * 90)
    print(f"Ch 15 长期记忆评测报告：写入 / 召回 / 生成三阶段解耦（LongMemEval 五维, mode={args.mode}）")
    print("=" * 90)

    if args.variant in {"baseline", "optimized"}:
        print_summary(evaluate_variant(tasks, variant=args.variant, mode=args.mode))
        print("=" * 90)
        return

    base = evaluate_variant(tasks, variant="baseline", mode=args.mode)
    opt = evaluate_variant(tasks, variant="optimized", mode=args.mode)
    print_summary(base)
    print_summary(opt)

    sa = [1 if r["passed"] else 0 for r in base["records"]]
    sb = [1 if r["passed"] else 0 for r in opt["records"]]
    paired = classify_paired_comparison(sa, sb, alpha=0.05)
    reg = regression_diff(sa, sb, [r["task_id"] for r in base["records"]])

    print("\n[评测驱动优化闭环验证 · Baseline (只追加) vs. Optimized (冲突覆写 + 时间推理 + 拒答)]")
    print("-" * 90)
    print(
        f"  配对通过率变化  : {paired['rate_a']:.1%} -> {paired['rate_b']:.1%} ({paired['diff']:+.1%}, "
        f"Fixed={len(reg['fixed'])}, Regressed={len(reg['regressed'])}, Exact McNemar p={paired['p_mcnemar']:.4f})"
    )
    print(f"  统计学结论      : {paired['label']}")

    slice_rows = [
        {"slice": ra["slice"], "a": 1 if ra["passed"] else 0, "b": 1 if rb["passed"] else 0}
        for ra, rb in zip(base["records"], opt["records"])
    ]
    slices = slice_evaluation(slice_rows, regression_alert_pp=-0.05)
    print("\n[LongMemEval 五维业务切片对比表]")
    print(f"  {'记忆能力维度':<24} | {'N':>3} | {'Baseline':>8} | {'Optimized':>9} | {'变化':>7} | {'McNemar p':>9} | 状态")
    print("  " + "-" * 80)
    for s in slices:
        flag = "🔴 切片退化" if s["regression_alert"] else "✅ 改善/达标"
        print(
            f"  {s['slice']:<24} | {s['n']:>3d} | {s['rate_a']:>7.1%} | {s['rate_b']:>8.1%} | "
            f"{s['delta']:>+6.1%} | {s['p_mcnemar']:>9.4f} | {flag}"
        )
    print("=" * 90)


if __name__ == "__main__":
    main()
