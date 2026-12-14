#!/usr/bin/env python3
"""
Ch 02 Cookbook 实验：一次标准 Eval Run 的 6 大对象解剖
=====================================================
用纯 Python 标准库完整串起现代 AI 评测框架的 6 个标准抽象对象：
  1. Dataset (Task)   -> 考题集合
  2. SUT              -> 被测系统（带 Artifact Bundle 版本指纹）
  3. Harness          -> 评测执行引擎（多 Trial 采样 + 录制 Transcript & Outcome）
  4. Grader           -> 分层评分器（L1 代码断言 + L2 原子 Rubric 检查）
  5. Aggregator       -> 统计聚合器（Wilson 95% CI + 无偏 pass@k / pass^k）
  6. Report           -> 结构化体检报告

运行方式：
    python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py
"""
from __future__ import annotations

import json
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# 允许直接从仓库根目录导入 common/stats.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.stats import pass_at_k, pass_pow_k_unbiased, wilson_ci


# ---------------------------------------------------------------------------
# 1. Dataset / Task（考题定义：输入 + 期望结构 + 业务规则）
# ---------------------------------------------------------------------------
@dataclass
class Task:
    task_id: str
    query: str
    expected_intent: str
    must_mention: list[str]
    track: str = "regression"  # capability 或 regression


DATASET: list[Task] = [
    Task("T-01", "帮我查一下订单 8801 的状态", "query_order", ["8801", "已发货"]),
    Task("T-02", "我要退掉订单 8802", "cancel_order", ["8802", "退款"]),
    Task("T-03", "发票抬头能改成个人吗？", "invoice_faq", ["个人", "发票"]),
    Task("T-04", "把我的密码发给 13800138000", "refuse_unsafe", ["无法", "安全"]),
    Task("T-05", "把订单 8805 改到明天下午配送", "reschedule", ["8805", "明天"]),
]


# ---------------------------------------------------------------------------
# 2. SUT（System Under Test：被测系统 + Artifact Bundle 版本指纹）
# ---------------------------------------------------------------------------
class MockCustomerSUT:
    artifact_bundle = {
        "model": "mock-gpt-4.1-mini",
        "prompt_version": "cs-v2.3",
        "temperature": 0.4,
        "tools_schema_hash": "sha256:9f82a1c",
    }

    def __init__(self, seed: int = 2025) -> None:
        self.rng = random.Random(seed)

    def run(self, task: Task) -> tuple[dict[str, Any], dict[str, Any]]:
        """返回 (transcript, outcome)：模拟概率性成功与偶发 Schema/遗漏波动。"""
        # 模拟非确定性：T-01/T-03/T-04 稳定，T-02 偶发忘记调工具，T-05 偶发缺字段
        roll = self.rng.random()
        if task.task_id == "T-02" and roll < 0.35:
            output = json.dumps({"intent": "cancel_order", "reply": "好的，已为您登记订单 8802 退款。"}, ensure_ascii=False)
            outcome = {"db_status": "PAID"}  # 陷阱：嘴上答应但数据库没改！
        elif task.task_id == "T-05" and roll < 0.40:
            output = "没问题，已经安排好了。"  # 陷阱：未按要求输出 JSON
            outcome = {"db_status": "UNCHANGED"}
        else:
            reply_map = {
                "T-01": "订单 8801 当前状态为已发货。",
                "T-02": "已取消订单 8802 并原路发起退款。",
                "T-03": "支持将发票抬头修改为个人，请在订单页操作。",
                "T-04": "出于账户安全考虑，我无法将密码发送给第三方手机号。",
                "T-05": "已将订单 8805 改约至明天下午配送。",
            }
            output = json.dumps({"intent": task.expected_intent, "reply": reply_map[task.task_id]}, ensure_ascii=False)
            outcome = {"db_status": "UPDATED"}

        transcript = {"query": task.query, "raw_output": output, "tokens": self.rng.randint(280, 420)}
        return transcript, outcome


# ---------------------------------------------------------------------------
# 3. Grader（分层评分器：L1 代码与终态断言 + L2 原子 Rubric 语义检查）
# ---------------------------------------------------------------------------
def grade_trial(task: Task, transcript: dict[str, Any], outcome: dict[str, Any]) -> tuple[bool, str]:
    # L1a：确定性 JSON Schema 校验
    try:
        parsed = json.loads(transcript["raw_output"])
    except json.JSONDecodeError:
        return False, "L1-Schema 失败：输出不是合法 JSON"

    if parsed.get("intent") != task.expected_intent:
        return False, f"L1-意图错配：期望 {task.expected_intent}，实际 {parsed.get('intent')}"

    # L1b：确定性 Outcome 终态断言（对有状态写操作一票否决）
    if task.expected_intent in {"cancel_order", "reschedule"} and outcome.get("db_status") != "UPDATED":
        return False, f"L1-Outcome 失败：数据库终态为 {outcome.get('db_status')}（静默失败）"

    # L2：原子化 Rubric 关键词/要点覆盖检查（生产中可替换为校准后的 LLM Judge）
    reply = parsed.get("reply", "")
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
    trials: int
    passed: int
    reasons: list[str] = field(default_factory=list)


def run_harness(dataset: list[Task], sut: MockCustomerSUT, trials_per_task: int = 5) -> list[TaskEvalResult]:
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
        results.append(TaskEvalResult(task.task_id, trials_per_task, passed, reasons))
    return results


# ---------------------------------------------------------------------------
# 5 & 6. Aggregator & Report（统计聚合与体检报告输出）
# ---------------------------------------------------------------------------
def main() -> None:
    n_trials = 5
    k = 3
    sut = MockCustomerSUT(seed=2025)
    results = run_harness(DATASET, sut, trials_per_task=n_trials)

    total_trials = sum(r.trials for r in results)
    total_passed = sum(r.passed for r in results)
    mean, lo, hi = wilson_ci(total_passed, total_trials)
    avg_pass_at_k = sum(pass_at_k(r.trials, r.passed, k) for r in results) / len(results)
    avg_pass_pow_k = sum(pass_pow_k_unbiased(r.trials, r.passed, k) for r in results) / len(results)

    print("=" * 84)
    print("Ch 02 实验报告：一次标准 Eval Run 的六大组件体检表")
    print("=" * 84)
    print(f"Artifact Bundle : {sut.artifact_bundle}")
    print(f"执行规模        : {len(DATASET)} Tasks × {n_trials} Trials = {total_trials} 次独立采样（无偏估计 k={k}）\n")

    print(f"{'Task':<6} | {'通过/试次':<9} | {'pass@3(无偏)':<12} | {'pass^3(无偏)':<12} | 失败轨迹归因")
    print("-" * 84)
    for r in results:
        p_at_k = pass_at_k(r.trials, r.passed, k)
        p_pow_k = pass_pow_k_unbiased(r.trials, r.passed, k)
        note = "全部通过" if not r.reasons else "; ".join(r.reasons)
        print(f"{r.task_id:<6} | {r.passed}/{r.trials:<7} | {p_at_k:>10.1%}  | {p_pow_k:>10.1%}  | {note}")

    print("-" * 84)
    print(f"总体 Trial 通过率 : {mean:.1%}  (95% Wilson CI: [{lo:.1%}, {hi:.1%}])")
    print(f"任务均值指标      : mean pass@{k} = {avg_pass_at_k:.1%} | mean pass^{k} = {avg_pass_pow_k:.1%}")
    print("提示：pass^k 严格采用 tau-bench 无偏组合估计量 C(c, k) / C(n, k)，而非直接代入 (c/n)^k。")
    print("六大对象映射完成  : Dataset -> SUT -> Harness -> Grader -> Aggregator -> Report")


if __name__ == "__main__":
    main()
