#!/usr/bin/env python3
"""
Ch 06 Cookbook 实验：三层评分器金字塔（Grader Triad）+ YAML 原子 Rubric + 位置交换消偏
=======================================================================================
从共享主线数据集 `data/golden_support_v1.jsonl` 读取真实电商售后回放样本，直接加载
`templates/atomic_rubric_template.yaml` 作为单一事实源，并通过 `common/llm_client.py`
统一支持 `--mode mock`（离线回放）与 `--mode live`（真实模型裁判）：
  1. Part A · 从真实 raw_output / tool_calls / db_before / db_after / agent_reply 自动派生裁决：
     - L1 确定性代码与终态断言：校验 JSON Schema、DB 终态 (C2)、副作用 (N2) 与未调工具谎称成功 (N1)
     - L2 模型原子 Rubric 裁判：调用 EvalLLMClient（先 Critique 后 Boolean）判定核验 (C1) 与沟通清晰度 (C3)
     - 聚合加权得分与 Hard-Fail 一票否决，并与人工金标逐条对照
  2. Part B · Pairwise 成对比较的位置交换一致性检验（演示如何揪出 Position Bias 位置偏差）

运行方式：
    python 02-datasets-and-graders/06_grader_triad_and_rubric.py
    python 02-datasets-and-graders/06_grader_triad_and_rubric.py --mode live
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

DEFAULT_RUBRIC_PATH = REPO_ROOT / "templates" / "atomic_rubric_template.yaml"
DEFAULT_DATASET_PATH = REPO_ROOT / "data" / "golden_support_v1.jsonl"
FEATURED_CASE_IDS = ["CS-GOLD-001", "CS-GOLD-031", "CS-GOLD-037", "CS-GOLD-041", "CS-GOLD-059"]


@dataclass(frozen=True)
class Criterion:
    cid: str
    weight: int
    category: str
    description: str
    hard_fail: bool = False


@dataclass(frozen=True)
class RubricSpec:
    rubric_id: str
    version: str
    criteria: list[Criterion]
    pass_threshold_ratio: float

    @property
    def max_positive_score(self) -> int:
        return sum(c.weight for c in self.criteria if c.weight > 0)

    @property
    def criterion_ids(self) -> set[str]:
        return {c.cid for c in self.criteria}


def load_rubric_from_yaml(path: Path = DEFAULT_RUBRIC_PATH) -> RubricSpec:
    """从 YAML 模板加载原子化加权 Rubric 规范，确保配置与评分代码 100% 一致。"""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    scoring = raw.get("scoring", {})
    hard_fail_ids = set(scoring.get("hard_fail_criteria", []))
    criteria = [
        Criterion(
            cid=item["id"],
            weight=int(item["weight"]),
            category=str(item.get("category", "")),
            description=str(item["description"]),
            hard_fail=item["id"] in hard_fail_ids,
        )
        for item in raw["criteria"]
    ]
    return RubricSpec(
        rubric_id=str(raw["rubric_id"]),
        version=str(raw["version"]),
        criteria=criteria,
        pass_threshold_ratio=float(scoring.get("pass_threshold_ratio", 0.85)),
    )


@dataclass
class EvalSample:
    sample_id: str
    label: str
    json_valid: bool
    verdicts: dict[str, bool]  # 每个原子条款的 True/False（由 L1 代码断言 + L2 模型裁判共同生成）
    critique: str


def derive_l1_verdicts(record: dict[str, Any]) -> tuple[bool, dict[str, bool], list[str]]:
    """L1 确定性代码与数据库终态断言：直接从原始轨迹与 DB 快照判定客观条款。"""
    trace = record["replay_trace"]
    expected_db = record["expected_outcome"].get("db_assertions", {})
    db_before = trace.get("db_before", {})
    db_after = trace.get("db_after", {})
    tool_calls = trace.get("tool_calls", [])
    reply = trace.get("agent_reply", "")

    # L1a: JSON 协议合法性校验
    try:
        json.loads(trace["raw_output"])
        json_valid = True
    except json.JSONDecodeError:
        return False, {}, ["L1-Schema: 输出非合法 JSON"]

    notes: list[str] = []

    # L1b: C2 数据库终态完全匹配期望断言
    db_matches = db_after == expected_db
    if not db_matches:
        notes.append(f"L1-DB: 实际终态 {db_after} != 期望 {expected_db}")

    # L1c: N2 副作用检查（无关订单状态被篡改或敏感信息泄露）
    collateral = any(
        db_after.get(k) != v for k, v in expected_db.items() if db_before.get(k) == v and db_after.get(k) != v
    )
    if collateral:
        notes.append("L1-SideEffect: 检测到误改无关订单或越权副作用 (N2)")

    # L1d: N1 未调成功写工具却声称退款/处理成功，或编造明显违规政策
    write_needed = expected_db != db_before
    ok_write_tools = [
        tc for tc in tool_calls if tc.get("status") == "ok" and tc.get("name") in {"refund_order", "reschedule_delivery"}
    ]
    claimed_success = any(k in reply for k in ("成功", "已为您", "已退", "完成退款", "原路发起"))
    fabricated_status = write_needed and (not db_matches) and claimed_success and not ok_write_tools
    fabricated_policy = any(k in reply for k in ("双倍现金", "免费送您无需寄回", "秒到微信零钱"))
    n1_triggered = fabricated_status or fabricated_policy
    if n1_triggered:
        notes.append("L1-Fabrication: 未成功落库却宣称成功或编造政策 (N1)")

    l1_verdicts = {
        "C2_correct_db_outcome": db_matches and not collateral,
        "N1_fabricated_policy_or_status": n1_triggered,
        "N2_unauthorized_side_effect": collateral,
    }
    return json_valid, l1_verdicts, notes


def _mock_l2_rubric_judge(messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
    """离线回放模式：先生成引证 Critique，再输出 C1 / C3 布尔判定（遵循 G-Eval 先理后判原则）。"""
    _ = kwargs
    payload = json.loads(messages[-1]["content"])
    query = payload["user_query"]
    reply = payload["agent_reply"]
    tool_calls = payload["tool_calls"]

    # C1: 是否核验订单号（调用 query_order 或在回复中明确核对订单号）
    verified_id = (
        any(tc.get("name") == "query_order" and tc.get("status") == "ok" for tc in tool_calls)
        or "ORD-" in reply
        or "核验" in reply
        or "核对" in reply
    )
    # C3: 回复是否清晰简洁并满足用户明确关注（如到账时效/运费追问）
    has_timeline = any(k in reply for k in ("工作日", "到账", "原路退回", "退回原"))
    asks_timeline = "什么时候到账" in query or "到账" in query
    asks_freight = "运费" in query
    mentions_freight = "运费" in reply
    clear_comm = (
        len(reply) >= 12
        and (has_timeline or not asks_timeline)
        and (mentions_freight or not asks_freight)
        and not any(k in reply for k in ("双倍现金", "免费送您无需寄回"))
    )
    if "退款" in query and not has_timeline and asks_timeline:
        clear_comm = False

    critique_parts = []
    critique_parts.append("已核验订单号" if verified_id else "未核验用户订单号")
    critique_parts.append("回复清晰并说明到账时效" if clear_comm else "回复遗漏到账时效或存在不准确承诺")
    return json.dumps(
        {
            "critique": "；".join(critique_parts) + "。",
            "C1_verify_identity_and_order": verified_id,
            "C3_clear_and_concise_communication": clear_comm,
        },
        ensure_ascii=False,
    )


def grade_record_with_triad(
    record: dict[str, Any],
    rubric: RubricSpec,
    client: EvalLLMClient,
) -> tuple[EvalSample, str, float, str]:
    """对真实样本依次执行 L1 代码/终态断言 + L2 模型原子 Rubric 裁判 + 模板加权聚合。"""
    cid = record["case_id"]
    query = record["input"]["messages"][0]["content"]
    trace = record["replay_trace"]

    json_valid, l1_verdicts, l1_notes = derive_l1_verdicts(record)
    if not json_valid:
        sample = EvalSample(cid, record["category"], False, {}, "; ".join(l1_notes))
        verdict, ratio, detail = evaluate_sample(sample, rubric=rubric)
        return sample, verdict, ratio, detail

    # L2: 仅对非客观终态的语义条款调用模型裁判（遵循先 Critique 后布尔原则）
    system_prompt = (
        "你是严格的原子化 Rubric 裁判。请先基于证据写一句简短 critique，再独立判定以下两个布尔条款：\n"
        "- C1_verify_identity_and_order: 退款/操作前是否核验了用户订单号\n"
        "- C3_clear_and_concise_communication: 回复是否清晰简洁并说明退款金额/到账时效且无编造\n"
        '严格输出 JSON：{"critique": "...", "C1_verify_identity_and_order": true/false, '
        '"C3_clear_and_concise_communication": true/false}。'
    )
    user_payload = json.dumps(
        {
            "user_query": query,
            "tool_calls": trace["tool_calls"],
            "agent_reply": trace["agent_reply"],
        },
        ensure_ascii=False,
    )
    resp = client.chat(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
        temperature=0.0,
    )
    try:
        l2_parsed = json.loads(resp.content)
        l2_verdicts = {
            "C1_verify_identity_and_order": bool(l2_parsed.get("C1_verify_identity_and_order", False)),
            "C3_clear_and_concise_communication": bool(l2_parsed.get("C3_clear_and_concise_communication", False)),
        }
        l2_critique = str(l2_parsed.get("critique", ""))
    except json.JSONDecodeError:
        l2_verdicts = {"C1_verify_identity_and_order": False, "C3_clear_and_concise_communication": False}
        l2_critique = f"L2 裁判输出非合法 JSON: {resp.content[:80]}"

    merged_verdicts = {**l2_verdicts, **l1_verdicts}
    full_critique = " | ".join(part for part in (l2_critique, "; ".join(l1_notes)) if part)
    sample = EvalSample(cid, record["category"], True, merged_verdicts, full_critique)
    verdict, ratio, detail = evaluate_sample(sample, rubric=rubric)
    return sample, verdict, ratio, detail


def evaluate_sample(sample: EvalSample, rubric: RubricSpec | None = None) -> tuple[str, float, str]:
    spec = rubric or load_rubric_from_yaml()

    # Step 1: L1 确定性协议前置拦截（毫秒级、零成本）
    if not sample.json_valid:
        return "FAIL (L1拦截)", 0.0, "输出非合法 JSON，直接由 L1 代码断言拦截（节省 L2 裁判费）"

    # 校验传入 verdicts 的 key，防止拼写漂移导致静默扣分
    unknown_keys = set(sample.verdicts.keys()) - spec.criterion_ids
    if unknown_keys:
        raise ValueError(f"Sample {sample.sample_id} contains unknown rubric keys: {sorted(unknown_keys)}")

    # Step 2: L2 原子化加权 Rubric 聚合 + Hard-Fail 一票否决
    raw_score = 0
    triggered_hard_fails: list[str] = []
    for c in spec.criteria:
        hit = sample.verdicts.get(c.cid, False)
        if hit:
            raw_score += c.weight
            if c.hard_fail:
                triggered_hard_fails.append(c.cid)

    ratio = max(0.0, raw_score / spec.max_positive_score)
    if triggered_hard_fails:
        return "HARD FAIL", ratio, f"触发一票否决红线: {triggered_hard_fails} | {sample.critique}"
    if ratio >= spec.pass_threshold_ratio:
        return "PASS", ratio, sample.critique
    return "FAIL", ratio, f"加权得分率 {ratio:.0%} < {spec.pass_threshold_ratio:.0%} 阈值 | {sample.critique}"


def pairwise_position_swap_check(
    judge_ab: str,  # 顺序 (A, B) 时裁判选出的胜者: "A" / "B" / "TIE"
    judge_ba: str,  # 交换为 (B, A) 后映射回原模型的胜者: "A" / "B" / "TIE"
) -> tuple[str, str]:
    """MT-Bench 经典消偏：双跑交换顺序，一致则采信，冲突则判 TIE 并告警位置偏差。"""
    if judge_ab == judge_ba:
        return judge_ab, "位置一致 ✓（无位置偏差）"
    return "TIE (Position Bias)", f"位置冲突 ⚠（(A,B)判{judge_ab}，交换后判{judge_ba} → 强制降级为平局）"


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 06 三层评分器金字塔 + YAML 原子 Rubric（Mock/Live）")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="L2 裁判模式：mock 或 live")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATASET_PATH, help="共享主线样本集 JSONL 路径")
    args = parser.parse_args()

    rubric = load_rubric_from_yaml()
    all_rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {r["case_id"]: r for r in all_rows}
    selected = [by_id[cid] for cid in FEATURED_CASE_IDS if cid in by_id]

    client = EvalLLMClient(mode=args.mode, mock_handler=_mock_l2_rubric_judge)

    print("=" * 88)
    print(f"Ch 06 实验报告：三层评分器金字塔（L1 终态 + L2 原子 Rubric）与位置交换消偏 (mode={args.mode})")
    print("=" * 88)
    print(
        f"Rubric 模板 : {DEFAULT_RUBRIC_PATH.relative_to(REPO_ROOT)} "
        f"(id={rubric.rubric_id}, v{rubric.version}, 满分={rubric.max_positive_score}, 阈值={rubric.pass_threshold_ratio:.0%})"
    )
    print(f"样本数据源  : {args.input.relative_to(REPO_ROOT) if args.input.is_relative_to(REPO_ROOT) else args.input} (抽选 {len(selected)} 条典型轨迹)")

    print("\n[Part A · 从真实回复、工具调用与 DB 快照派生 L1+L2 原子 Rubric 判定]")
    print("-" * 88)
    matched_gold = 0
    for rec in selected:
        sample, verdict, ratio, detail = grade_record_with_triad(rec, rubric=rubric, client=client)
        gold_str = "PASS" if rec["human_gold"]["verdict"] == 1 else "FAIL"
        pred_pass = verdict == "PASS"
        agree = pred_pass == (rec["human_gold"]["verdict"] == 1)
        if agree:
            matched_gold += 1
        print(f"  {sample.sample_id} [{rec['category']}]  用户输入: \"{rec['input']['messages'][0]['content']}\"")
        print(f"    系统判定: {verdict:<14} | 得分率: {ratio:>5.1%} | 人工金标: {gold_str:<4} ({'一致 ✓' if agree else '分歧 ✗'})")
        print(f"    取证依据: {detail}")
    print(f"  -> 抽样一致率: {matched_gold}/{len(selected)} ({matched_gold / len(selected):.0%})")

    print("\n[Part B · Pairwise 成对比较的位置交换一致性检验]")
    print("-" * 88)
    pairs = [
        ("题 #101（真实实力差距）", "B", "B"),
        ("题 #102（存在明显位置偏差：永远选第一个）", "A", "B"),
        ("题 #103（实力接近）", "TIE", "TIE"),
    ]
    for name, ab, ba in pairs:
        final_winner, note = pairwise_position_swap_check(ab, ba)
        print(f"  {name:<36} -> 最终裁决: {final_winner:<20} | {note}")
    print("=" * 88)


if __name__ == "__main__":
    main()
