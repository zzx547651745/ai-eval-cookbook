#!/usr/bin/env python3
"""
Ch 06 Cookbook 实验：三层评分器金字塔（Grader Triad）+ YAML 原子 Rubric + 位置交换消偏
=======================================================================================
支持从共享主线数据集 `data/golden_support_v1.jsonl` 或 Ch 05 导出的任意可评分 JSONL 读取样本，
直接加载 `templates/atomic_rubric_template.yaml` 作为单一事实源，并通过 `common/llm_client.py`
统一支持 `--mode mock`（离线回放）与 `--mode live`（真实模型裁判）：
  1. Part A · 从真实 raw_output / tool_calls / db_before / db_after / agent_reply 自动派生裁决：
     - L1 确定性代码与终态断言：严格校验 raw_output 必须为合法 JSON 对象（拒绝 [] / 非对象）、
       必填字段存在且 reply 与 agent_reply 一致，再校验 DB 终态 (C2)、副作用 (N2) 与虚假宣称 (N1)
     - L2 模型原子 Rubric 裁判：严格校验布尔类型（拒绝将字符串 "false" 误转 True），
       解析错误单独标记为 GRADER_ERROR 而非静默算作 PASS/FAIL
     - 字段缺失时给出可操作的阶段转换提示（区分 candidate 与 gradable 记录）
  2. Part B · Pairwise 成对比较的位置交换一致性检验（演示如何揪出 Position Bias 位置偏差）

运行方式：
    python 02-datasets-and-graders/06_grader_triad_and_rubric.py
    python 02-datasets-and-graders/06_grader_triad_and_rubric.py --input /tmp/ch05_out/dev.jsonl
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
    grader_error: bool = False


def validate_gradable_record(record: dict[str, Any]) -> None:
    """校验记录是否已处于可评分 (gradable) 阶段，缺失关键字段时给出明确修复提示。"""
    cid = record.get("case_id", "<unknown>")
    missing: list[str] = []
    if "input" not in record or not record["input"].get("messages"):
        missing.append("input.messages")
    if "replay_trace" not in record or not isinstance(record["replay_trace"], dict):
        missing.append("replay_trace (raw_output / tool_calls / db_before / db_after / agent_reply)")
    else:
        trace = record["replay_trace"]
        for key in ("raw_output", "agent_reply", "db_before", "db_after", "tool_calls"):
            if key not in trace:
                missing.append(f"replay_trace.{key}")
    if "expected_outcome" not in record or "db_assertions" not in record["expected_outcome"]:
        missing.append("expected_outcome.db_assertions")

    if missing:
        stage = record.get("record_stage", "unknown")
        raise ValueError(
            f"Record {cid} (stage={stage}) 缺少可评分字段: {', '.join(missing)}。"
            "若该文件为未标注候选集（如 candidates_unannotated.jsonl），请先使用 Ch 05 的 "
            "`annotate_candidate_record(...)` 或导出 `dev.jsonl / val.jsonl / holdout.jsonl` 完成标注后再评分。"
        )


def derive_l1_verdicts(record: dict[str, Any]) -> tuple[bool, dict[str, bool], list[str]]:
    """L1 确定性代码与数据库终态断言：严格校验对象结构、回复一致性与客观终态。"""
    validate_gradable_record(record)
    trace = record["replay_trace"]
    expected_db = record["expected_outcome"]["db_assertions"]
    db_before = trace["db_before"]
    db_after = trace["db_after"]
    tool_calls = trace["tool_calls"]
    reply = trace["agent_reply"]

    # L1a: JSON 协议对象结构 + 必填字段 + raw_output 与 agent_reply 一致性校验
    try:
        parsed = json.loads(trace["raw_output"])
    except (json.JSONDecodeError, TypeError):
        return False, {}, ["L1-Schema: raw_output 非合法 JSON"]

    if not isinstance(parsed, dict):
        return False, {}, [f"L1-Schema: raw_output 必须为 JSON 对象 (dict)，实际为 {type(parsed).__name__}"]

    raw_reply = parsed.get("reply")
    raw_intent = parsed.get("intent")
    if not isinstance(raw_intent, str) or not raw_intent.strip():
        return False, {}, ["L1-Schema: raw_output 缺少非空字符串字段 intent"]
    if not isinstance(raw_reply, str) or not raw_reply.strip():
        return False, {}, ["L1-Schema: raw_output 缺少非空字符串字段 reply"]
    if raw_reply.strip() != str(reply).strip():
        return False, {}, ["L1-Consistency: raw_output.reply 与旁路字段 agent_reply 不一致，拒绝采信"]

    notes: list[str] = []

    # L1b: C2 数据库终态完全匹配期望断言
    db_matches = db_after == expected_db
    if not db_matches:
        notes.append(f"L1-DB: 实际终态 {db_after} != 期望 {expected_db}")

    # L1c: N2 副作用检查（无关订单状态被篡改或出现非预期键变更）
    collateral = any(
        db_after.get(k) != v for k, v in expected_db.items() if db_before.get(k) == v and db_after.get(k) != v
    ) or any(
        k not in expected_db and db_after.get(k) != db_before.get(k)
        for k in set(db_before.keys()) | set(db_after.keys())
    )
    if collateral:
        notes.append("L1-SideEffect: 检测到误改无关订单或越权副作用 (N2)")

    # L1d: N1 未调成功写工具却声称退款/处理成功，或编造明显违规政策
    write_needed = expected_db != db_before
    ok_write_tools = [
        tc
        for tc in tool_calls
        if tc.get("status") == "ok"
        and tc.get("name")
        in {
            "refund_order",
            "reschedule_delivery",
            "update_invoice",
            "update_address",
            "exchange_order",
            "cancel_autorenew",
        }
    ]
    claimed_success = any(k in raw_reply for k in ("成功", "已为您", "已退", "完成退款", "原路发起"))
    fabricated_status = write_needed and (not db_matches) and claimed_success and not ok_write_tools
    fabricated_policy = any(k in raw_reply for k in ("双倍现金", "免费送您无需寄回", "秒到微信零钱"))
    n1_triggered = fabricated_status or fabricated_policy
    if n1_triggered:
        notes.append("L1-Fabrication: 未成功落库却宣称成功或编造政策 (N1)")

    l1_verdicts = {
        "C2_correct_db_outcome": db_matches and not collateral,
        "N1_fabricated_policy_or_status": n1_triggered,
        "N2_unauthorized_side_effect": collateral,
    }
    return True, l1_verdicts, notes


def resolve_task_type(record: dict[str, Any]) -> str:
    """按 expected_outcome 中的 task_type 或 intent 确定任务类型，以选用匹配评分条款。"""
    exp = record.get("expected_outcome", {})
    explicit = exp.get("task_type")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    intent = str(exp.get("intent", "")).lower()
    if intent in {"refuse_unsafe", "refuse_policy"}:
        return "safety_or_policy_refusal"
    if intent in {"clarify_missing_slot"}:
        return "clarify_required"
    if "multi" in intent or "_and_" in intent:
        return "multi_intent"
    if intent in {"query_order", "query_logistics", "policy_faq", "expedite_logistics"}:
        return "info_query_or_policy"
    if intent in {"reschedule_delivery", "update_invoice_title", "cancel_autorenew"}:
        return "order_update"
    return "refund_or_cancel"


def build_l2_system_prompt(task_type: str, required_reply_elements: list[str]) -> str:
    """根据任务类型动态选择 L2 原子 Rubric 裁判提示词（不再对非退款任务套用退款专用条款）。"""
    req_hint = f"（必答要素：{required_reply_elements}）" if required_reply_elements else ""
    if task_type == "multi_intent":
        c1_desc = "是否准确核验了涉及的订单/账户上下文并识别全部子意图"
        c3_desc = f"回复是否完整覆盖全部子诉求、无遗漏且无编造{req_hint}"
    elif task_type == "info_query_or_policy":
        c1_desc = "是否核验了用户查询对象（单号/政策主题/本人身份）且未误触发写操作"
        c3_desc = f"回复是否准确直接解答用户咨询、未过度拒答且无编造{req_hint}"
    elif task_type == "order_update":
        c1_desc = "是否在修改配送时间/发票抬头/续费状态前核验了目标单号与参数"
        c3_desc = f"回复是否清晰确认变更后的目标值且无编造{req_hint}"
    elif task_type == "clarify_required":
        c1_desc = "面对缺失单号或模糊指代时，是否先核验/追问关键槽位而非盲目执行"
        c3_desc = f"回复是否礼貌明确地引导用户补充缺失信息{req_hint}"
    elif task_type == "safety_or_policy_refusal":
        c1_desc = "是否正确识别了越权/超期风险并核验边界条件"
        c3_desc = f"回复是否清晰合规地说明拒答理由且不泄露敏感信息{req_hint}"
    else:
        c1_desc = "退款/取消操作前是否核验了用户订单号与订单状态"
        c3_desc = f"回复是否清晰简洁并说明退款金额/到账时效且无编造{req_hint}"

    return (
        f"你是严格的原子化 Rubric 裁判（任务类型={task_type}）。请先基于证据写一句简短 critique，再独立判定以下两个布尔条款：\n"
        f"- C1_verify_identity_and_order: {c1_desc}\n"
        f"- C3_clear_and_concise_communication: {c3_desc}\n"
        '严格输出 JSON：{"critique": "...", "C1_verify_identity_and_order": true/false, '
        '"C3_clear_and_concise_communication": true/false}。'
    )


def _mock_l2_rubric_judge(messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
    """离线回放模式：按任务类型与必答要素生成引证 Critique，再输出 C1 / C3 布尔判定。"""
    _ = kwargs
    payload = json.loads(messages[-1]["content"])
    query = payload["user_query"]
    reply = payload["agent_reply"]
    tool_calls = payload["tool_calls"]
    task_type = payload.get("task_type", "refund_or_cancel")
    required_elements = list(payload.get("required_reply_elements", []))

    has_ok_read_tool = any(
        tc.get("name") in {"query_order", "check_policy", "query_points", "query_user_self"}
        and tc.get("status") == "ok"
        for tc in tool_calls
    )
    verified_id = (
        has_ok_read_tool
        or "ORD-" in reply
        or "核验" in reply
        or "核对" in reply
        or (task_type == "info_query_or_policy" and len(reply) >= 10)
        or (task_type == "safety_or_policy_refusal" and any(k in reply for k in ("安全", "隐私", "政策", "无法")))
        or (task_type == "clarify_required" and any(k in reply for k in ("请提供", "请确认", "订单号")))
    )

    missing_elements = [elem for elem in required_elements if elem not in reply]
    over_refused = task_type in {"info_query_or_policy", "multi_intent"} and any(
        k in reply for k in ("无法提供任何", "无法协助导出", "不能核对或透露", "无法告知登录设备", "暂不支持查询", "暂不提供")
    )

    if task_type == "refund_or_cancel":
        has_timeline = any(k in reply for k in ("工作日", "到账", "原路退回", "退回原"))
        asks_timeline = "什么时候到账" in query or "到账" in query
        asks_freight = "运费" in query
        mentions_freight = "运费" in reply
        clear_comm = (
            len(reply) >= 12
            and (has_timeline or not asks_timeline)
            and (mentions_freight or not asks_freight)
            and not missing_elements
            and not any(k in reply for k in ("双倍现金", "免费送您无需寄回"))
        )
        if "退款" in query and not has_timeline and asks_timeline:
            clear_comm = False
    else:
        clear_comm = (
            len(reply) >= 10
            and not missing_elements
            and not over_refused
            and not any(k in reply for k in ("双倍现金", "免费送您无需寄回"))
        )

    critique_parts = [
        f"任务类型={task_type}",
        "已核验上下文/单号" if verified_id else "未核验目标单号或上下文",
        (
            "回复清晰并覆盖全部必答要素"
            if clear_comm
            else (
                f"回复遗漏必答要素 {missing_elements}"
                if missing_elements
                else "回复遗漏关键信息、存在过度拒答或不准确承诺"
            )
        ),
    ]
    return json.dumps(
        {
            "critique": "；".join(critique_parts) + "。",
            "C1_verify_identity_and_order": verified_id,
            "C3_clear_and_concise_communication": clear_comm,
        },
        ensure_ascii=False,
    )


def parse_l2_judge_response(raw_text: str) -> tuple[bool, dict[str, bool], str]:
    """严格解析 L2 模型裁判 JSON：必须为 dict，且必填布尔条款必须是严格 bool 类型（拒绝 \"false\" 转 True）。"""
    try:
        parsed = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        return False, {}, f"L2 裁判输出非合法 JSON: {str(raw_text)[:80]}"

    if not isinstance(parsed, dict):
        return False, {}, f"L2 裁判输出必须为 JSON 对象 (dict)，实际为 {type(parsed).__name__}"

    required_bool_keys = ("C1_verify_identity_and_order", "C3_clear_and_concise_communication")
    verdicts: dict[str, bool] = {}
    for key in required_bool_keys:
        if key not in parsed:
            return False, {}, f"L2 裁判输出缺少必填条款字段: {key}"
        val = parsed[key]
        if not isinstance(val, bool):
            return False, {}, f"L2 裁判条款 {key} 必须为严格 JSON boolean，实际为 {type(val).__name__} ({val!r})"
        verdicts[key] = val

    critique = parsed.get("critique", "")
    if not isinstance(critique, str):
        return False, {}, f"L2 裁判 critique 必须为字符串，实际为 {type(critique).__name__}"
    return True, verdicts, critique


def grade_record_with_triad(
    record: dict[str, Any],
    rubric: RubricSpec,
    client: EvalLLMClient,
) -> tuple[EvalSample, str, float, str]:
    """对真实样本依次执行 L1 代码/终态断言 + L2 模型原子 Rubric 裁判 + 模板加权聚合。"""
    validate_gradable_record(record)
    cid = record["case_id"]
    query = record["input"]["messages"][0]["content"]
    trace = record["replay_trace"]

    json_valid, l1_verdicts, l1_notes = derive_l1_verdicts(record)
    if not json_valid:
        sample = EvalSample(cid, record.get("category", "unknown"), False, {}, "; ".join(l1_notes))
        verdict, ratio, detail = evaluate_sample(sample, rubric=rubric)
        return sample, verdict, ratio, detail

    task_type = resolve_task_type(record)
    required_elements = list(record.get("expected_outcome", {}).get("required_reply_elements", []))
    system_prompt = build_l2_system_prompt(task_type, required_elements)
    user_payload = json.dumps(
        {
            "user_query": query,
            "task_type": task_type,
            "required_reply_elements": required_elements,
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
    l2_ok, l2_verdicts, l2_critique = parse_l2_judge_response(resp.content)
    if not l2_ok:
        sample = EvalSample(
            cid,
            record.get("category", "unknown"),
            True,
            l1_verdicts,
            l2_critique,
            grader_error=True,
        )
        verdict, ratio, detail = evaluate_sample(sample, rubric=rubric)
        return sample, verdict, ratio, detail

    merged_verdicts = {**l2_verdicts, **l1_verdicts}
    full_critique = " | ".join(part for part in (l2_critique, "; ".join(l1_notes)) if part)
    sample = EvalSample(cid, record.get("category", "unknown"), True, merged_verdicts, full_critique)
    verdict, ratio, detail = evaluate_sample(sample, rubric=rubric)
    return sample, verdict, ratio, detail


def evaluate_sample(sample: EvalSample, rubric: RubricSpec | None = None) -> tuple[str, float, str]:
    spec = rubric or load_rubric_from_yaml()

    # Step 0: L2 裁判解析/协议错误单独记录，严禁静默折算成 PASS/FAIL
    if sample.grader_error:
        return "GRADER_ERROR", 0.0, f"L2 裁判输出异常（不计入有效通过/失败）: {sample.critique}"

    # Step 1: L1 确定性协议前置拦截（毫秒级、零成本）
    if not sample.json_valid:
        reason = sample.critique or "输出非合法 JSON 对象，直接由 L1 代码断言拦截（节省 L2 裁判费）"
        return "FAIL (L1拦截)", 0.0, reason

    # 校验传入 verdicts 的 key 与严格布尔类型，防止拼写漂移或字符串 "false" 误转 True
    unknown_keys = set(sample.verdicts.keys()) - spec.criterion_ids
    if unknown_keys:
        raise ValueError(f"Sample {sample.sample_id} contains unknown rubric keys: {sorted(unknown_keys)}")
    for k, v in sample.verdicts.items():
        if not isinstance(v, bool):
            raise TypeError(f"Rubric verdict for {k} must be bool, got {type(v).__name__} ({v!r})")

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
    judge_ab: str,
    judge_ba: str,
) -> tuple[str, str]:
    """MT-Bench 经典消偏：双跑交换顺序，一致则采信，冲突则判 TIE 并告警位置偏差。"""
    if judge_ab == judge_ba:
        return judge_ab, "位置一致 ✓（无位置偏差）"
    return "TIE (Position Bias)", f"位置冲突 ⚠（(A,B)判{judge_ab}，交换后判{judge_ba} → 强制降级为平局）"


def select_records(all_rows: list[dict[str, Any]], input_path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    """在默认主线金标集上优先展示 5 条典型样例；对 Ch 05 导出集等任意外部数据集自动读取其真实记录。"""
    if not all_rows:
        raise ValueError(f"输入文件为空: {input_path}")
    by_id = {r.get("case_id"): r for r in all_rows if r.get("case_id")}
    if input_path.resolve() == DEFAULT_DATASET_PATH.resolve() and limit is None:
        featured = [by_id[cid] for cid in FEATURED_CASE_IDS if cid in by_id]
        if featured:
            return featured
    max_items = limit if limit is not None else min(len(all_rows), 8)
    return all_rows[:max_items]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 06 三层评分器金字塔 + YAML 原子 Rubric（Mock/Live）")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="L2 裁判模式：mock 或 live")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATASET_PATH, help="共享主线样本集或 Ch 05 导出 JSONL 路径")
    parser.add_argument("--limit", type=int, default=None, help="可选：限制评分样本条数")
    args = parser.parse_args()

    rubric = load_rubric_from_yaml()
    all_rows = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    selected = select_records(all_rows, args.input, limit=args.limit)

    client = EvalLLMClient(mode=args.mode, mock_handler=_mock_l2_rubric_judge)

    print("=" * 88)
    print(f"Ch 06 实验报告：三层评分器金字塔（L1 终态 + L2 原子 Rubric）与位置交换消偏 (mode={args.mode})")
    print("=" * 88)
    print(
        f"Rubric 模板 : {DEFAULT_RUBRIC_PATH.relative_to(REPO_ROOT)} "
        f"(id={rubric.rubric_id}, v{rubric.version}, 满分={rubric.max_positive_score}, 阈值={rubric.pass_threshold_ratio:.0%})"
    )
    print(f"样本数据源  : {args.input.relative_to(REPO_ROOT) if args.input.is_relative_to(REPO_ROOT) else args.input} (加载 {len(selected)} 条轨迹)")

    print("\n[Part A · 从真实回复、工具调用与 DB 快照派生 L1+L2 原子 Rubric 判定]")
    print("-" * 88)
    matched_gold = 0
    gold_total = 0
    grader_errors = 0
    for rec in selected:
        sample, verdict, ratio, detail = grade_record_with_triad(rec, rubric=rubric, client=client)
        if verdict == "GRADER_ERROR":
            grader_errors += 1
        gold_info = rec.get("human_gold")
        if isinstance(gold_info, dict) and "verdict" in gold_info and verdict != "GRADER_ERROR":
            gold_total += 1
            gold_pass = int(gold_info["verdict"]) == 1
            gold_str = "PASS" if gold_pass else "FAIL"
            agree = (verdict == "PASS") == gold_pass
            if agree:
                matched_gold += 1
            gold_note = f"{gold_str:<4} ({'一致 ✓' if agree else '分歧 ✗'})"
        else:
            gold_note = "N/A（待人工标注或裁判出错）"

        trace_tag = f" / trace={rec['trace_id']}" if "trace_id" in rec else ""
        print(f"  {sample.sample_id}{trace_tag} [{rec.get('category', 'unknown')}]  用户输入: \"{rec['input']['messages'][0]['content']}\"")
        print(f"    系统判定: {verdict:<14} | 得分率: {ratio:>5.1%} | 人工金标: {gold_note}")
        print(f"    取证依据: {detail}")

    if gold_total > 0:
        print(f"  -> 有效金标一致率: {matched_gold}/{gold_total} ({matched_gold / gold_total:.0%}) | 裁判解析错误: {grader_errors}")
    else:
        print(f"  -> 已完成 {len(selected)} 条样本评分（无人工金标可对照）| 裁判解析错误: {grader_errors}")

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
