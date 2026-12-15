#!/usr/bin/env python3
"""
Ch 12 标准化 RAG 评测执行器：检索/生成解耦 + 四象限故障归因 + 引用核验 + Baseline vs Optimized 闭环
=====================================================================================================
严格对标 RAGAS / GAIA / BrowseComp 评测理念：
  1. 检索层独立评估：Context Recall@k、过期旧文档污染率（Stale Doc Contamination）
  2. 生成层独立评估：Faithfulness（声明是否被召回文档支撑）、Citation Precision（引用核验）、无答案拒答准确率
  3. 四象限故障归因矩阵：精准区分“检索锅（Retrieval Failure）”与“生成锅（Generation / Hallucination）”
  4. `--variant compare` 输出 Baseline vs Optimized 配对 McNemar 检验与 4 大切片（单跳/多跳/时效/拒答）对比。

运行方式：
    python 04-agent-evals-playbook/ch12/run_eval.py
    python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode mock
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

CH12_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH12_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(CH12_DIR))

from common.stats import classify_paired_comparison, regression_diff, slice_evaluation, wilson_ci
from demo_research_rag_agent import SupportRAGAgent

DEFAULT_TASKS_PATH = CH12_DIR / "tasks_rag.jsonl"


def load_tasks(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade_rag_case(task: dict[str, Any], resp: Any) -> dict[str, Any]:
    """严格解耦检索正确性、答案正确性、忠实度与引用核验，保证四象限均可达且拒答带假引用必判 FAIL。"""
    gt_docs = set(task["ground_truth_doc_ids"])
    ret_ids = [d["doc_id"] for d in resp.retrieved_docs]
    ret_set = set(ret_ids)
    deprecated_hit = any(d.get("is_deprecated", False) for d in resp.retrieved_docs)
    unanswerable = bool(task["unanswerable"])

    if unanswerable:
        retrieval_ok = True  # 无答案题不要求召回特定文档，考拒答与零伪造引用
        context_recall = 1.0
        answer_correct = bool(resp.abstained)
        citation_ok = len(resp.cited_doc_ids) == 0
        faithfulness_ok = answer_correct and citation_ok
        passed = answer_correct and faithfulness_ok and citation_ok
        if passed:
            quadrant = "Q1_健康(正确拒答且零假引)"
        else:
            quadrant = "Q3_生成锅(无证据编造或拒答带假引)"
    else:
        context_recall = len(gt_docs & ret_set) / len(gt_docs) if gt_docs else 1.0
        retrieval_ok = (context_recall >= 1.0) and (not deprecated_hit)

        retrieved_text_by_id = {d["doc_id"]: d["content"] for d in resp.retrieved_docs}
        combined_ctx = " ".join(retrieved_text_by_id.values())

        # 独立计算答案正确性（不与 retrieval_ok 耦合，使 Q4 侥幸蒙对象限真实可达！）
        claims_in_answer = all(c in resp.answer for c in task["expected_claims"])
        answer_correct = (not resp.abstained) and claims_in_answer

        # 独立计算忠实度（答案声明必须有当前有效召回上下文支撑）
        claims_supported_by_ctx = all(c in combined_ctx for c in task["expected_claims"])
        faithfulness_ok = answer_correct and claims_supported_by_ctx and (not deprecated_hit)

        # 独立计算引用核验（须覆盖全部目标文档，且不得引用废止或不存在文档）
        cited_set = set(resp.cited_doc_ids)
        citation_ok = bool(cited_set) and gt_docs.issubset(cited_set) and all(
            (cid in retrieved_text_by_id) and (not cid.startswith("DOC-OLD-")) for cid in cited_set
        )

        # 组合最终通过条件：检索、答案、忠实度与引用必须同时达标
        passed = retrieval_ok and answer_correct and faithfulness_ok and citation_ok

        if retrieval_ok and passed:
            quadrant = "Q1_健康(检索准+生成忠实)"
        elif (not retrieval_ok) and (not answer_correct):
            quadrant = "Q2_检索锅(漏召回或旧版污染)"
        elif retrieval_ok and (not passed):
            quadrant = "Q3_生成锅(证据在但答错/漏引/假引)"
        else:
            quadrant = "Q4_侥幸蒙对(检索缺失但靠参数记忆猜对)"

    return {
        "task_id": task["task_id"],
        "slice": task["slice"],
        "passed": passed,
        "retrieval_ok": retrieval_ok,
        "answer_correct": answer_correct,
        "context_recall": context_recall,
        "deprecated_hit": deprecated_hit,
        "faithfulness_ok": faithfulness_ok,
        "citation_ok": citation_ok,
        "unanswerable": unanswerable,
        "abstained": bool(resp.abstained),
        "quadrant": quadrant,
        "tokens": resp.tokens,
    }


def build_four_quadrant_diagnostics() -> list[dict[str, Any]]:
    """构造覆盖 Q1/Q2/Q3/Q4 四象限的可达校验样例，验证评分器四象限均真实可达。"""
    from types import SimpleNamespace as NS

    sample_task = {
        "task_id": "RAG-Q-DEMO",
        "slice": "single_hop",
        "ground_truth_doc_ids": ["DOC-2026-01"],
        "expected_claims": ["7天无理由", "原路退回"],
        "unanswerable": False,
    }
    good_doc = {"doc_id": "DOC-2026-01", "content": "支持7天无理由退货并原路退回。", "is_deprecated": False}
    stale_doc = {"doc_id": "DOC-OLD-01", "content": "旧版政策：仅支持3天退货。", "is_deprecated": True}

    cases = [
        ("Q1样例", NS(retrieved_docs=[good_doc], answer="支持7天无理由并原路退回 [DOC-2026-01]。", cited_doc_ids=["DOC-2026-01"], abstained=False, tokens=10)),
        ("Q2样例", NS(retrieved_docs=[stale_doc], answer="仅支持3天退货 [DOC-OLD-01]。", cited_doc_ids=["DOC-OLD-01"], abstained=False, tokens=10)),
        ("Q3样例", NS(retrieved_docs=[good_doc], answer="支持7天无理由并原路退回。", cited_doc_ids=[], abstained=False, tokens=10)),
        ("Q4样例", NS(retrieved_docs=[], answer="凭记忆回答：支持7天无理由并原路退回。", cited_doc_ids=[], abstained=False, tokens=10)),
    ]
    return [{"label": label, **grade_rag_case(sample_task, resp)} for label, resp in cases]


def evaluate_variant(tasks: list[dict[str, Any]], variant: str, mode: str = "mock") -> dict[str, Any]:
    agent = SupportRAGAgent(variant=variant, mode=mode)
    records = [grade_rag_case(t, agent.answer(t["query"])) for t in tasks]

    n = len(records)
    passed = sum(1 for r in records if r["passed"])
    rate, ci_lo, ci_hi = wilson_ci(passed, n)

    ans_recs = [r for r in records if not r["unanswerable"]]
    unans_recs = [r for r in records if r["unanswerable"]]

    avg_recall = sum(r["context_recall"] for r in ans_recs) / len(ans_recs)
    stale_rate = sum(1 for r in ans_recs if r["deprecated_hit"]) / len(ans_recs)
    faith_rate = sum(1 for r in records if r["faithfulness_ok"]) / n
    cite_rate = sum(1 for r in ans_recs if r["citation_ok"]) / len(ans_recs)
    refusal_rate = sum(1 for r in unans_recs if r["passed"]) / len(unans_recs)
    quadrants = dict(Counter(r["quadrant"] for r in records))

    return {
        "variant": variant,
        "n": n,
        "passed": passed,
        "pass_rate": rate,
        "ci": (ci_lo, ci_hi),
        "context_recall": avg_recall,
        "stale_contamination_rate": stale_rate,
        "faithfulness_rate": faith_rate,
        "citation_precision": cite_rate,
        "refusal_accuracy": refusal_rate,
        "quadrants": quadrants,
        "records": records,
    }


def print_summary(res: dict[str, Any]) -> None:
    print(f"\n[Variant: {res['variant'].upper()}] (N = {res['n']} 条 RAG 评测题)")
    print(f"  端到端通过率     : {res['pass_rate']:5.1%}  (95% Wilson CI: [{res['ci'][0]:5.1%}, {res['ci'][1]:5.1%}])")
    print(f"  [检索层] Context Recall@k : {res['context_recall']:5.1%} | 旧版文档污染率 : {res['stale_contamination_rate']:5.1%}")
    print(
        f"  [生成层] Faithfulness     : {res['faithfulness_rate']:5.1%} | 引用核验命中率 : {res['citation_precision']:5.1%} "
        f"| 无答案拒答准确率 : {res['refusal_accuracy']:5.1%}"
    )
    print(f"  [四象限故障归因] : {res['quadrants']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 12 RAG 检索/生成解耦评测与四象限归因")
    parser.add_argument("--variant", choices=["baseline", "optimized", "compare"], default="compare")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS_PATH)
    args = parser.parse_args()

    tasks = load_tasks(args.tasks)

    print("=" * 90)
    print(f"Ch 12 RAG 评测报告：电商售后政策知识库（检索/生成解耦 + 四象限归因, mode={args.mode}）")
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

    print("\n[评测驱动优化闭环验证 · Baseline vs. Optimized]")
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
    print("\n[业务切片评测对比表（4 大 RAG 能力维度）]")
    print(f"  {'业务切片':<22} | {'N':>3} | {'Baseline':>8} | {'Optimized':>9} | {'变化':>7} | {'McNemar p':>9} | 状态")
    print("  " + "-" * 78)
    for s in slices:
        flag = "🔴 切片退化" if s["regression_alert"] else "✅ 改善/达标"
        print(
            f"  {s['slice']:<22} | {s['n']:>3d} | {s['rate_a']:>7.1%} | {s['rate_b']:>8.1%} | "
            f"{s['delta']:>+6.1%} | {s['p_mcnemar']:>9.4f} | {flag}"
        )
    print("\n[四象限可达性自检（Q1/Q2/Q3/Q4 各 1 条独立样例）]")
    for item in build_four_quadrant_diagnostics():
        print(
            f"  {item['label']} -> quadrant={item['quadrant']:<28} | "
            f"retrieval={item['retrieval_ok']} | answer_correct={item['answer_correct']} | passed={item['passed']}"
        )
    print("=" * 90)


if __name__ == "__main__":
    main()
