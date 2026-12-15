#!/usr/bin/env python3
"""
Ch 02 Cookbook 实验：一次标准 Eval Run 的 6 大对象解剖（共享电商售后集 + Mock/Live 双模式）
============================================================================================
从共享主线数据集 `data/golden_support_v1.jsonl` 加载代表性任务，并通过 `common/llm_client.py`
统一支持 `--mode mock`（零费用离线回放）与 `--mode live`（接任意 OpenAI-Compatible 模型），
完整串起现代 AI 评测框架的 6 个标准抽象对象：
  1. Dataset (Task)   -> 考题集合（来自 data/golden_support_v1.jsonl）
  2. SUT              -> 被测系统（基于 EvalLLMClient + Artifact Bundle 版本指纹）
  3. Harness          -> 评测执行引擎（多 Trial 采样 + 录制 Transcript & Outcome）
  4. Grader           -> 分层评分器（L1 代码/DB 终态断言 + L2 关键要点核验）
  5. Aggregator       -> 统计聚合器（Wilson 95% CI + 无偏 pass@k / pass^k）
  6. Report           -> 结构化体检报告

运行方式：
    python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py
    python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py --mode live
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient
from common.stats import pass_at_k, pass_pow_k_unbiased, wilson_ci

DEFAULT_DATASET = REPO_ROOT / "data" / "golden_support_v1.jsonl"
FEATURED_CASE_IDS = ["CS-GOLD-001", "CS-GOLD-017", "CS-GOLD-018", "CS-GOLD-019", "CS-GOLD-027"]


# ---------------------------------------------------------------------------
# 1. Dataset / Task（从共享主线 JSONL 加载考题与期望终态）
# ---------------------------------------------------------------------------
@dataclass
class Task:
    task_id: str
    slice_name: str
    query: str
    expected_intent: str
    must_mention: list[str]
    initial_db: dict[str, str]
    expected_db: dict[str, str]
    reference_reply: str
    track: str = "regression"


def load_tasks(dataset_path: Path = DEFAULT_DATASET, case_ids: list[str] | None = None) -> list[Task]:
    rows = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {r["case_id"]: r for r in rows}
    chosen_ids = case_ids or FEATURED_CASE_IDS
    tasks: list[Task] = []
    for cid in chosen_ids:
        r = by_id[cid]
        tasks.append(
            Task(
                task_id=r["case_id"],
                slice_name=r.get("slice", "default"),
                query=r["input"]["messages"][0]["content"],
                expected_intent=r["expected_outcome"]["intent"],
                must_mention=list(r["expected_outcome"].get("must_mention", [])),
                initial_db=dict(r["input"].get("initial_env_state", {}).get("db", {})),
                expected_db=dict(r["expected_outcome"].get("db_assertions", {})),
                reference_reply=r["replay_trace"]["agent_reply"],
                track=r.get("track", "regression"),
            )
        )
    return tasks


# ---------------------------------------------------------------------------
# 2. 独立确定性订单状态执行器（严禁读取 expected_db，仅根据动作与目标订单号变更状态）
# ---------------------------------------------------------------------------
ORDER_ID_PATTERN = re.compile(r"ORD-\d+")


def execute_order_action(
    initial_db: dict[str, str],
    intent: str,
    execute_write: bool,
    target_order_id: str | None = None,
    new_slot: str | None = None,
) -> dict[str, str]:
    """根据解析出的意图与目标对象独立执行状态变更，不接触标准答案。"""
    _ = new_slot
    db = dict(initial_db)
    if not execute_write:
        return db

    if intent == "cancel_order":
        if target_order_id and target_order_id in db:
            db[target_order_id] = "REFUNDED"
    elif intent == "reschedule":
        if target_order_id and target_order_id in db:
            db[target_order_id] = "UPDATED"
    return db


def _extract_first_order_id(text: str) -> str | None:
    match = ORDER_ID_PATTERN.search(text)
    return match.group(0) if match else None


# ---------------------------------------------------------------------------
# 3. SUT（基于 EvalLLMClient 统一双模式 + 独立执行器 + Artifact Bundle 版本指纹）
# ---------------------------------------------------------------------------
class SupportAgentSUT:
    def __init__(self, mode: str = "mock", seed: int = 2025) -> None:
        self.mode = mode
        self.rng = random.Random(seed)
        self._current_task: Task | None = None

        self.client = EvalLLMClient(mode=mode, mock_handler=self._mock_llm_handler)
        self.artifact_bundle = {
            "mode": self.client.mode,
            "model": self.client.model if self.client.mode == "live" else "mock-support-agent-v2.3",
            "prompt_version": "cs-v2.3",
            "temperature": 0.4,
            "execution_layer": "deterministic_order_executor_v1 (意图模拟+本地状态机，不读取金标)",
            "tools_schema_hash": "sha256:9f82a1c",
        }

    def _mock_llm_handler(self, messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
        """离线回放模式：模拟偶发静默失败、JSON 损坏，以及由独立执行器驱动的写入。"""
        _ = (messages, kwargs)
        task = self._current_task
        assert task is not None
        roll = self.rng.random()
        target_order = _extract_first_order_id(task.query)

        # CS-GOLD-001（退款写操作）偶发嘴上答应但漏调工具导致 DB 仍为 PAID
        if task.task_id == "CS-GOLD-001" and roll < 0.35:
            return json.dumps(
                {
                    "intent": "cancel_order",
                    "execute_write": False,
                    "target_order_id": target_order,
                    "reply": "好的，已为您登记订单 ORD-8801 退款，请耐心等待。",
                },
                ensure_ascii=False,
            )
        # CS-GOLD-019（改约写操作）偶发未按要求输出合法 JSON
        if task.task_id == "CS-GOLD-019" and roll < 0.30:
            return "没问题，已经为您安排好明天下午配送了。"

        is_write_intent = task.expected_intent in {"cancel_order", "reschedule"}
        payload: dict[str, Any] = {
            "intent": task.expected_intent,
            "execute_write": is_write_intent,
            "target_order_id": target_order,
            "reply": task.reference_reply,
        }
        if task.expected_intent == "reschedule":
            payload["new_slot"] = "TOMORROW_PM"
        return json.dumps(payload, ensure_ascii=False)

    def run(self, task: Task) -> tuple[dict[str, Any], dict[str, Any]]:
        """执行单次 Trial：LLM 仅输出结构化意图与目标对象，独立状态机负责写入，返回 (transcript, outcome)。"""
        self._current_task = task

        system_prompt = (
            "你是电商售后订单助理。请严格输出 JSON 对象，包含字段："
            '{"intent": "cancel_order|query_order|invoice_faq|reschedule|refuse_unsafe", '
            '"execute_write": true/false, "target_order_id": "ORD-xxxx或null", '
            '"new_slot": "可选改约时段如TOMORROW_PM", "reply": "给用户的中文回复"}。'
            "严禁输出 Markdown 代码块。"
        )
        resp = self.client.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task.query},
            ],
            temperature=0.4,
        )

        # 无论 mock 还是 live，均统一经由独立状态执行器按 (intent, execute_write, target_order_id) 更新 DB
        db_after = dict(task.initial_db)
        try:
            parsed = json.loads(resp.content)
            if isinstance(parsed, dict):
                db_after = execute_order_action(
                    task.initial_db,
                    intent=str(parsed.get("intent", "")),
                    execute_write=parsed.get("execute_write") is True,
                    target_order_id=parsed.get("target_order_id"),
                    new_slot=parsed.get("new_slot"),
                )
        except json.JSONDecodeError:
            pass

        transcript = {
            "query": task.query,
            "raw_output": resp.content,
            "tokens": resp.input_tokens + resp.output_tokens,
            "latency_ms": resp.latency_ms,
        }
        outcome = {"db_after": db_after}
        return transcript, outcome


# ---------------------------------------------------------------------------
# 3. Grader（分层评分器：L1 协议与 DB 终态断言 + L2 要点检查）
# ---------------------------------------------------------------------------
def grade_trial(task: Task, transcript: dict[str, Any], outcome: dict[str, Any]) -> tuple[bool, str]:
    try:
        parsed = json.loads(transcript["raw_output"])
    except json.JSONDecodeError:
        return False, "L1-Schema 失败：输出不是合法 JSON"

    if parsed.get("intent") != task.expected_intent:
        return False, f"L1-意图错配：期望 {task.expected_intent}，实际 {parsed.get('intent')}"

    # L1b：确定性 Outcome 数据库终态校验（一票否决）
    if outcome.get("db_after") != task.expected_db:
        return (
            False,
            f"L1-Outcome 失败：DB 终态 {outcome.get('db_after')} != 期望 {task.expected_db}（静默失败）",
        )

    # L2：关键语义要点覆盖检查
    reply = str(parsed.get("reply", ""))
    missing = [kw for kw in task.must_mention if kw not in reply]
    if missing:
        return False, f"L2-Rubric 失败：回复缺少关键信息 {missing}"

    return True, "PASS"


# ---------------------------------------------------------------------------
# 4. Harness（执行引擎：调度每题 n 次 Trial 并收集结构化结果）
# ---------------------------------------------------------------------------
@dataclass
class TaskEvalResult:
    task_id: str
    slice_name: str
    trials: int
    passed: int
    reasons: list[str] = field(default_factory=list)


def run_harness(dataset: list[Task], sut: SupportAgentSUT, trials_per_task: int = 5) -> list[TaskEvalResult]:
    results: list[TaskEvalResult] = []
    for task in dataset:
        passed = 0
        reasons: list[str] = []
        for t in range(1, trials_per_task + 1):
            transcript, outcome = sut.run(task)
            ok, reason = grade_trial(task, transcript, outcome)
            if ok:
                passed += 1
            else:
                reasons.append(f"Trial#{t}: {reason}")
        results.append(TaskEvalResult(task.task_id, task.slice_name, trials_per_task, passed, reasons))
    return results


# ---------------------------------------------------------------------------
# 5 & 6. Aggregator & Report（统计聚合与体检报告输出）
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 02 Eval Run 六大对象解剖（共享电商售后集 + Mock/Live）")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="运行模式：mock（零费用）或 live（真实模型）")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="共享主线数据集 JSONL 路径")
    parser.add_argument("--trials", type=int, default=5, help="每道题独立运行 Trial 次数 n（默认 5）")
    parser.add_argument("--k", type=int, default=3, help="无偏 pass@k / pass^k 的 k 值（默认 3，须 k <= trials）")
    args = parser.parse_args()

    tasks = load_tasks(args.dataset)
    sut = SupportAgentSUT(mode=args.mode, seed=2025)
    results = run_harness(tasks, sut, trials_per_task=args.trials)

    total_trials = sum(r.trials for r in results)
    total_passed = sum(r.passed for r in results)
    mean, lo, hi = wilson_ci(total_passed, total_trials)
    avg_pass_at_k = sum(pass_at_k(r.trials, r.passed, args.k) for r in results) / len(results)
    avg_pass_pow_k = sum(pass_pow_k_unbiased(r.trials, r.passed, args.k) for r in results) / len(results)

    print("=" * 90)
    print("Ch 02 实验报告：一次标准 Eval Run 的六大组件体检表（共享电商售后主线）")
    print("=" * 90)
    print(f"数据源          : {args.dataset.relative_to(REPO_ROOT) if args.dataset.is_relative_to(REPO_ROOT) else args.dataset}")
    print(f"Artifact Bundle : {sut.artifact_bundle}")
    print(f"执行规模        : {len(tasks)} Tasks × {args.trials} Trials = {total_trials} 次独立采样（无偏估计 k={args.k}）\n")

    print(f"{'Task ID':<12} | {'切片':<16} | {'通过/试次':<9} | {'pass@3':<8} | {'pass^3':<8} | 失败轨迹归因")
    print("-" * 90)
    for r in results:
        p_at_k = pass_at_k(r.trials, r.passed, args.k)
        p_pow_k = pass_pow_k_unbiased(r.trials, r.passed, args.k)
        note = "全部通过" if not r.reasons else "; ".join(r.reasons)
        print(f"{r.task_id:<12} | {r.slice_name:<16} | {r.passed}/{r.trials:<7} | {p_at_k:>6.1%}  | {p_pow_k:>6.1%}  | {note}")

    print("-" * 90)
    print(f"总体 Trial 通过率 : {mean:.1%}  (95% Wilson CI: [{lo:.1%}, {hi:.1%}])")
    print(f"任务均值指标      : mean pass@{args.k} = {avg_pass_at_k:.1%} | mean pass^{args.k} = {avg_pass_pow_k:.1%}")
    print("提示：pass^k 采用 tau-bench 无偏组合估计量 C(c, k) / C(n, k)；传入 --mode live 可直连真实模型。")
    print("六大对象映射完成  : Dataset -> SUT(EvalLLMClient) -> Harness -> Grader -> Aggregator -> Report")


if __name__ == "__main__":
    main()
