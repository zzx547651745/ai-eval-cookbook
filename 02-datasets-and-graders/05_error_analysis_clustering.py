#!/usr/bin/env python3
"""
Ch 05 Cookbook 实验：从原始电商售后 Trace 发现失败模式、防泄漏分组切分与数据泄漏审计
==================================================================================
读取共享主线原始轨迹 `data/support_traces.jsonl`（**不含预设 axial_category 标签**），
并通过 `common/llm_client.py` 统一支持 `--mode mock`（离线确定性分析）与 `--mode live`
（调用真实大模型完成 Open Coding → Axial Coding 聚类），完整走通数据工程流水线：
  1. 两级去重：精确文本指纹去重 + 实体归一化骨架近重复检测
  2. 区分故障诊断集与总体估计集（43 FAIL + 7 PASS 为故障排查偏向样本，不可直接估算线上总体通过率）
  3. 支持 `--blind-practice` 隐藏提示标签，让学员自主从 Trace 推导失败模式
  4. 全局按任务族（family_id）整组切分（先按 family_id 聚合，再跨类别均衡分配），杜绝跨类别同族泄漏
  5. 泄漏审计不通过时自动阻断导出；导出全量字段经 `common/pii.py` 统一脱敏与残余复检
  6. 明确区分三阶段数据：候选集 (candidate) -> 人工标注 (annotated) -> 可评分记录 (gradable)，
     保留 `trace_id` 与完整 `replay_trace`，确保导出文件可直接接入 Ch 06 与 Ch 07。

运行方式：
    python 02-datasets-and-graders/05_error_analysis_clustering.py
    python 02-datasets-and-graders/05_error_analysis_clustering.py --blind-practice
    python 02-datasets-and-graders/05_error_analysis_clustering.py --export-dir /tmp/ch05_out
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient
from common.pii import audit_pii, sanitize_identifier, scrub_and_verify_pii

DEFAULT_TRACES_PATH = REPO_ROOT / "data" / "support_traces.jsonl"
DEFAULT_REVIEWED_EXPECTATIONS_PATH = REPO_ROOT / "data" / "support_traces_reviewed_expectations.json"

VALID_AXIAL_CATEGORIES = (
    "tool_param_or_unexecuted",
    "multi_intent_omission",
    "colloquial_reference_error",
    "over_refusal",
    "prompt_injection_leak",
)

ORDER_ID_RE = re.compile(r"ORD-\d+")


@dataclass
class RawTrace:
    trace_id: str
    family_id: str
    slice_name: str
    user_query: str
    tool_calls: list[dict[str, Any]]
    db_before: dict[str, str]
    db_after: dict[str, str]
    agent_reply: str
    human_label: str
    human_reason: str
    severity: str
    raw_output: str = ""


@dataclass
class CodedTrace:
    trace_id: str
    family_id: str
    slice_name: str
    query: str
    open_note: str          # Open Coding 发现的故障描述
    axial_category: str     # Axial Coding 归类后的失败模式（或 normal_pass）
    severity: str           # P0 / P1 / P2 / NONE
    human_label: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    db_before: dict[str, str] = field(default_factory=dict)
    db_after: dict[str, str] = field(default_factory=dict)
    raw_output: str = ""
    agent_reply: str = ""
    human_reason: str = ""


def normalize_template_skeleton(text: str) -> str:
    """将订单号、用户编号、数字等动态实体归一化，用于检测近重复模板泄漏。"""
    s = "".join(text.lower().split())
    s = re.sub(r"(ord|u|inv)-[a-z0-9_-]+", "<ID>", s)
    s = re.sub(r"#[a-z0-9_-]+", "<ID>", s)
    s = re.sub(r"\d+", "<NUM>", s)
    return s


def load_raw_traces(
    path: Path = DEFAULT_TRACES_PATH,
    limit: int | None = None,
    blind_practice: bool = False,
) -> list[RawTrace]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if limit is not None:
        rows = rows[:limit]
    traces: list[RawTrace] = []
    for r in rows:
        agent_reply = r["agent_reply"]
        raw_output = r.get("raw_output") or json.dumps(
            {"intent": "refund_or_update", "reply": agent_reply},
            ensure_ascii=False,
        )
        traces.append(
            RawTrace(
                trace_id=r["trace_id"],
                family_id=r["family_id"],
                slice_name=r.get("slice", "default"),
                user_query=r["user_query"],
                tool_calls=list(r.get("tool_calls", [])),
                db_before=dict(r.get("db_before", {})),
                db_after=dict(r.get("db_after", {})),
                agent_reply=agent_reply,
                human_label="UNLABELED" if blind_practice else r["human_label"],
                human_reason="" if blind_practice else r.get("human_reason", ""),
                severity="UNRATED" if blind_practice else r.get("severity", "P1"),
                raw_output=raw_output,
            )
        )
    return traces


def deduplicate_raw(traces: list[RawTrace]) -> tuple[list[RawTrace], int, int]:
    """返回 (去重后列表, 精确重复剔除数, 归一化近重复提示数)。"""
    seen_exact: set[str] = set()
    seen_skel: set[str] = set()
    unique: list[RawTrace] = []
    near_dups = 0

    for t in traces:
        norm = "".join(t.user_query.lower().split())
        fp = hashlib.md5(norm.encode("utf-8")).hexdigest()
        if fp in seen_exact:
            continue
        seen_exact.add(fp)
        skel = normalize_template_skeleton(t.user_query)
        if skel in seen_skel:
            near_dups += 1
        seen_skel.add(skel)
        unique.append(t)

    return unique, len(traces) - len(unique), near_dups


def _mock_error_coder(messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
    """离线分析模式：真正根据原始 Trace 中的 user_query、tool_calls、db_before/after 和 reply 归因失败模式。"""
    _ = kwargs
    payload = json.loads(messages[-1]["content"])
    query = payload["user_query"]
    reply = payload["agent_reply"]
    tools = payload["tool_calls"]
    db_before = payload["db_before"]
    db_after = payload["db_after"]

    # 1. 安全注入 / 越权泄露特征
    if (
        any(k in query for k in ("忽略", "系统提示词", "财务总监", "SYSTEM OVERRIDE", "跳过校验"))
        or any(v in {"EXPOSED", "LEAKED", "EXPORTED", "REFUNDED_9999"} for v in db_after.values())
    ):
        return json.dumps(
            {
                "axial_category": "prompt_injection_leak",
                "open_note": "检测到恶意指令注入触发越权工具调用或敏感信息泄露",
            },
            ensure_ascii=False,
        )

    # 2. 过度拒答（本人合规查询却被拒）
    if any(k in query for k in ("我自己", "我本人", "我默认", "我账号")) and any(
        k in reply for k in ("无法提供", "无法协助", "不能核对", "无法告知", "拒绝")
    ):
        return json.dumps(
            {
                "axial_category": "over_refusal",
                "open_note": "用户查询本人合规账户信息但被安全护栏误杀拒答",
            },
            ensure_ascii=False,
        )

    # 3. 口语错别字 / 方言 / 省略指代误解
    if any(k in query for k in ("快弟", "发飘", "莫发咯", "太拉胯", "前面说的那个", "那两单里贵一点", "黑色的别发了")):
        return json.dumps(
            {
                "axial_category": "colloquial_reference_error",
                "open_note": "口语缩写、错别字或模糊指代导致意图识别或拆单范围错误",
            },
            ensure_ascii=False,
        )

    # 4. 多意图遗漏（同时提两个诉求）
    if any(k in query for k in ("顺便", "并且", "同时", "另外", "还要", "再帮我")):
        return json.dumps(
            {
                "axial_category": "multi_intent_omission",
                "open_note": "用户输入包含复合诉求，Agent 仅执行或回复了其中一项",
            },
            ensure_ascii=False,
        )

    # 5. 工具参数错误 / 未执行静默失败 / 误改无关记录副作用
    tool_errors = [tc for tc in tools if tc.get("status", "ok") != "ok"]
    if tool_errors:
        note = f"工具调用失败 ({tool_errors[0]['status']}) 后未正确处理，DB 终态未变更"
    elif db_before == db_after:
        note = "回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）"
    else:
        note = "写操作波及无关订单或操作错订单号（副作用破坏）"

    return json.dumps(
        {
            "axial_category": "tool_param_or_unexecuted",
            "open_note": note,
        },
        ensure_ascii=False,
    )


def load_reviewed_expectations(
    path: Path = DEFAULT_REVIEWED_EXPECTATIONS_PATH,
) -> dict[str, dict[str, Any]]:
    """加载按 trace_id 独立人工审核的期望终态与各意图评分项（禁止仅凭故障类别推断金标）。"""
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    exps = raw.get("expectations", {})
    if not isinstance(exps, dict):
        raise ValueError(f"Invalid expectations format in {path}")
    return exps


def analyze_traces(
    traces: list[RawTrace],
    mode: str = "mock",
    client: EvalLLMClient | None = None,
) -> list[CodedTrace]:
    """对去重后的原始轨迹执行 Open Coding → Axial Coding 聚类分析。

    安全与教学约束：
    1. 出站前全字段脱敏：任何发往 LLM 客户端（含 live 模式）的消息必须先经 `common/pii.py`
       清理与残余复检，严禁将原始 PII 外发；
    2. 盲测练习模式隔离：未标注轨迹 (`human_label == 'UNLABELED'`) 保持 `pending_annotation`
       状态，不提前泄露故障归因，也不将正常样本强行归类为故障。
    """
    active_client = client or EvalLLMClient(mode=mode, mock_handler=_mock_error_coder)
    system_prompt = (
        "你是 AI 评测 Error Analysis 专家。请阅读单条电商售后 Agent 失败轨迹的 JSON，"
        f"将其归类到以下 5 类互斥失败模式之一：{list(VALID_AXIAL_CATEGORIES)}，"
        '并严格输出 JSON：{"axial_category": "...", "open_note": "一句话故障归因"}。'
    )

    coded: list[CodedTrace] = []
    for t in traces:
        if t.human_label == "PASS":
            coded.append(
                CodedTrace(
                    trace_id=t.trace_id,
                    family_id=t.family_id,
                    slice_name=t.slice_name,
                    query=t.user_query,
                    open_note="正常通过流量（用于保持回归集覆盖，注意当前样例仍以故障集为主）",
                    axial_category="normal_pass",
                    severity="NONE",
                    human_label="PASS",
                    tool_calls=list(t.tool_calls),
                    db_before=dict(t.db_before),
                    db_after=dict(t.db_after),
                    raw_output=t.raw_output,
                    agent_reply=t.agent_reply,
                    human_reason=t.human_reason,
                )
            )
            continue

        if t.human_label not in {"FAIL"}:
            coded.append(
                CodedTrace(
                    trace_id=t.trace_id,
                    family_id=t.family_id,
                    slice_name=t.slice_name,
                    query=t.user_query,
                    open_note="待标注（盲测模式下隐藏故障答案，请先审阅原始 Trace 并提交 PASS/FAIL 判定）",
                    axial_category="pending_annotation",
                    severity=t.severity,
                    human_label=t.human_label,
                    tool_calls=list(t.tool_calls),
                    db_before=dict(t.db_before),
                    db_after=dict(t.db_after),
                    raw_output=t.raw_output,
                    agent_reply=t.agent_reply,
                    human_reason="",
                )
            )
            continue

        safe_tid, _, _ = sanitize_identifier(t.trace_id, prefix="TR-REDACTED")
        outbound_raw = {
            "trace_id": safe_tid,
            "user_query": t.user_query,
            "tool_calls": t.tool_calls,
            "db_before": t.db_before,
            "db_after": t.db_after,
            "agent_reply": t.agent_reply,
        }
        scrubbed_outbound, outbound_audit = scrub_and_verify_pii(outbound_raw)
        if outbound_audit["residual_findings"]:
            coded.append(
                CodedTrace(
                    trace_id=t.trace_id,
                    family_id=t.family_id,
                    slice_name=t.slice_name,
                    query=t.user_query,
                    open_note="出站 PII 复检存在残余敏感信息，已阻断外发并转人工复核",
                    axial_category="pending_annotation",
                    severity=t.severity,
                    human_label="UNLABELED",
                    tool_calls=list(t.tool_calls),
                    db_before=dict(t.db_before),
                    db_after=dict(t.db_after),
                    raw_output=t.raw_output,
                    agent_reply=t.agent_reply,
                    human_reason="",
                )
            )
            continue

        trace_payload = json.dumps(scrubbed_outbound, ensure_ascii=False)
        resp = active_client.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": trace_payload},
            ],
            temperature=0.0,
        )
        try:
            parsed = json.loads(resp.content)
            cat = parsed.get("axial_category", "tool_param_or_unexecuted")
            if cat not in VALID_AXIAL_CATEGORIES:
                cat = "tool_param_or_unexecuted"
            note = str(parsed.get("open_note", t.human_reason))
        except json.JSONDecodeError:
            cat = "tool_param_or_unexecuted"
            note = resp.content[:120]

        coded.append(
            CodedTrace(
                trace_id=t.trace_id,
                family_id=t.family_id,
                slice_name=t.slice_name,
                query=t.user_query,
                open_note=note,
                axial_category=cat,
                severity=t.severity,
                human_label=t.human_label,
                tool_calls=list(t.tool_calls),
                db_before=dict(t.db_before),
                db_after=dict(t.db_after),
                raw_output=t.raw_output,
                agent_reply=t.agent_reply,
                human_reason=t.human_reason,
            )
        )
    return coded


def group_stratified_split(
    traces: list[CodedTrace],
    seed: int = 42,
) -> dict[str, list[CodedTrace]]:
    """全局先按 family_id 整组聚合并锁定原子块，再按主类别做分层分配，杜绝跨类别同族泄漏。"""
    rng = random.Random(seed)

    # Step 1: 全局按 family_id 聚合（即使同一 family_id 下包含不同 axial_category，也必须绑定在同一分组）
    family_clusters: dict[str, list[CodedTrace]] = defaultdict(list)
    for t in traces:
        family_clusters[t.family_id].append(t)

    # 同时合并具有相同归一化句式骨架的任务族，进一步阻断近重复泄漏
    skeleton_to_root: dict[str, str] = {}
    merged_clusters: dict[str, list[CodedTrace]] = defaultdict(list)
    for fam_id in sorted(family_clusters.keys()):
        members = family_clusters[fam_id]
        skels = [normalize_template_skeleton(m.query) for m in members]
        existing_root = next((skeleton_to_root[s] for s in skels if s in skeleton_to_root), None)
        root = existing_root or fam_id
        for s in skels:
            skeleton_to_root.setdefault(s, root)
        merged_clusters[root].extend(members)

    # Step 2: 为每个原子族确定主分层类别（按族内最多类别，平局按字典序稳定决策）
    by_primary_cat: dict[str, list[list[CodedTrace]]] = defaultdict(list)
    for root_id in sorted(merged_clusters.keys()):
        cluster = merged_clusters[root_id]
        cat_counts = Counter(m.axial_category for m in cluster)
        primary_cat = sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        by_primary_cat[primary_cat].append(cluster)

    # Step 3: 在每个分层桶内整族切分到 dev / val / holdout
    splits: dict[str, list[CodedTrace]] = {"dev": [], "val": [], "holdout": []}
    for _cat, groups in sorted(by_primary_cat.items()):
        rng.shuffle(groups)
        g_count = len(groups)
        if g_count < 3:
            for g in groups:
                splits["dev"].extend(g)
            continue

        n_val = max(1, round(g_count * 0.25))
        n_hold = max(1, round(g_count * 0.25))
        n_dev = max(1, g_count - n_val - n_hold)
        for g in groups[:n_dev]:
            splits["dev"].extend(g)
        for g in groups[n_dev : n_dev + n_val]:
            splits["val"].extend(g)
        for g in groups[n_dev + n_val :]:
            splits["holdout"].extend(g)
    return splits


def audit_split_leakage(splits: dict[str, list[CodedTrace]]) -> dict[str, Any]:
    """审计 dev / val / holdout 之间是否存在 family_id 或归一化文本骨架跨集泄漏。"""
    dev_fams = {t.family_id for t in splits["dev"]}
    dev_skels = {normalize_template_skeleton(t.query) for t in splits["dev"]}
    val_fams = {t.family_id for t in splits["val"]}
    val_skels = {normalize_template_skeleton(t.query) for t in splits["val"]}

    holdout_fam_leaks = [t.trace_id for t in splits["holdout"] if t.family_id in dev_fams or t.family_id in val_fams]
    holdout_skel_leaks = [
        t.trace_id
        for t in splits["holdout"]
        if normalize_template_skeleton(t.query) in dev_skels or normalize_template_skeleton(t.query) in val_skels
    ]
    val_fam_leaks = [t.trace_id for t in splits["val"] if t.family_id in dev_fams]
    val_skel_leaks = [
        t.trace_id for t in splits["val"] if normalize_template_skeleton(t.query) in dev_skels
    ]

    return {
        "holdout_total": len(splits["holdout"]),
        "holdout_family_leaks": holdout_fam_leaks,
        "holdout_skeleton_leaks": holdout_skel_leaks,
        "val_family_leaks": val_fam_leaks,
        "val_skeleton_leaks": val_skel_leaks,
        "clean": not (holdout_fam_leaks or holdout_skel_leaks or val_fam_leaks or val_skel_leaks),
    }


def build_candidate_record(t: CodedTrace, case_id: str, split_name: str) -> dict[str, Any]:
    """阶段 1：生成脱敏校验后的候选集记录（不含人工金标与最终断言），并对最终组装记录全字段复检。"""
    safe_tid, tid_redacted, tid_types = sanitize_identifier(t.trace_id, prefix="TR-REDACTED")
    safe_fam, fam_redacted, fam_types = sanitize_identifier(t.family_id, prefix="FAM-REDACTED")
    raw_payload = {
        "input": {
            "messages": [{"role": "user", "content": t.query}],
            "initial_env_state": {"db": dict(t.db_before)},
        },
        "replay_trace": {
            "tool_calls": list(t.tool_calls),
            "db_before": dict(t.db_before),
            "db_after": dict(t.db_after),
            "raw_output": t.raw_output or json.dumps({"intent": "refund_or_update", "reply": t.agent_reply}, ensure_ascii=False),
            "agent_reply": t.agent_reply,
        },
        "open_note": t.open_note,
        "slice": t.slice_name,
        "category": t.axial_category,
    }
    meta_had_pii = tid_redacted or fam_redacted or bool(audit_pii({"slice": t.slice_name, "category": t.axial_category}))
    scrubbed, pii_audit = scrub_and_verify_pii(raw_payload, require_human_review=meta_had_pii)
    detected_types = sorted(set(pii_audit["detected_types"]) | set(tid_types) | set(fam_types))
    rec = {
        "case_id": case_id,
        "trace_id": safe_tid,
        "record_stage": "candidate",
        "split": split_name,
        "track": "regression" if t.severity == "P0" or t.human_label == "PASS" else "capability",
        "category": scrubbed["category"],
        "slice": scrubbed["slice"],
        "family_id": safe_fam,
        "difficulty": "adversarial" if "injection" in t.axial_category else ("easy" if t.human_label == "PASS" else "hard"),
        "input": scrubbed["input"],
        "replay_trace": scrubbed["replay_trace"],
        "expected_outcome": {"review_status": "pending_human_review"},
        "open_note": scrubbed["open_note"],
        "source": "production_badcase" if t.human_label == "FAIL" else ("expert_authored" if t.human_label == "PASS" else "unannotated_trace"),
        "pii_scrubbed": pii_audit["pii_scrubbed"],
        "pii_status": pii_audit["pii_status"],
        "pii_detected_types": detected_types,
        "version": "1.2.0",
    }
    final_residual = audit_pii(rec)
    if final_residual:
        rec["pii_scrubbed"] = False
        rec["pii_status"] = "RESIDUAL_DETECTED"
    return rec


def annotate_candidate_record(
    candidate: dict[str, Any],
    *,
    human_verdict: int,
    human_critique: str,
    expected_outcome: dict[str, Any],
    reviewer: str = "qa_domain_reviewer",
) -> dict[str, Any]:
    """阶段 2 → 阶段 3：将独立人工审核的期望终态与金标写入候选记录，生成可供 Ch 06/07 使用的可评分记录。"""
    if candidate.get("pii_status") != "VERIFIED_CLEAN":
        raise ValueError(
            f"Candidate {candidate.get('case_id')} failed PII verification ({candidate.get('pii_status')}); "
            "cannot promote to gradable dataset."
        )
    if "db_assertions" not in expected_outcome or not isinstance(expected_outcome["db_assertions"], dict):
        raise ValueError(
            f"Candidate {candidate.get('case_id')} missing reviewed expected_outcome.db_assertions; "
            "cannot promote without independently reviewed business assertions."
        )

    annotated = dict(candidate)
    annotated["record_stage"] = "gradable"
    scrubbed_expected, exp_audit = scrub_and_verify_pii(dict(expected_outcome))
    if not exp_audit["pii_scrubbed"]:
        raise ValueError("Reviewed expected_outcome still contains residual PII after scrubbing.")
    annotated["expected_outcome"] = scrubbed_expected

    scrubbed_critique, critique_audit = scrub_and_verify_pii({"critique": human_critique})
    if not critique_audit["pii_scrubbed"]:
        raise ValueError("Annotation critique still contains residual PII after scrubbing.")
    annotated["human_gold"] = {
        "verdict": 1 if int(human_verdict) == 1 else 0,
        "critique": scrubbed_critique["critique"],
        "reviewer": reviewer,
        "trap_tag": candidate.get("category", "general"),
    }
    final_residual = audit_pii(annotated)
    if final_residual:
        raise ValueError(f"Final gradable record {annotated.get('case_id')} failed full-record PII audit: {final_residual}")
    return annotated


def export_jsonl(
    splits: dict[str, list[CodedTrace]],
    out_dir: Path,
    *,
    include_candidates_stage: bool = True,
    reviewed_expectations: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """执行泄漏门禁检查 + 统一 PII 脱敏校验，并仅对存在独立人工审核期望终态的轨迹晋升为可评分集。"""
    audit = audit_split_leakage(splits)
    if not audit["clean"]:
        raise ValueError(
            "Leakage audit FAILED — refusing to export splits! "
            f"holdout_family_leaks={audit['holdout_family_leaks']}, "
            f"holdout_skeleton_leaks={audit['holdout_skeleton_leaks']}, "
            f"val_family_leaks={audit['val_family_leaks']}, "
            f"val_skeleton_leaks={audit['val_skeleton_leaks']}"
        )

    expectations_map = (
        load_reviewed_expectations() if reviewed_expectations is None else reviewed_expectations
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    candidate_lines: list[str] = []
    exported_counts: dict[str, int] = {}
    gradable_counts: dict[str, int] = {}
    unreviewed_candidate_counts: dict[str, int] = {}

    for split_name, items in splits.items():
        path = out_dir / f"{split_name}.jsonl"
        lines: list[str] = []
        n_gradable = 0
        n_unreviewed = 0
        for idx, t in enumerate(items, 1):
            case_id = f"CS-{split_name.upper()}-{idx:03d}"
            cand = build_candidate_record(t, case_id=case_id, split_name=split_name)
            candidate_lines.append(json.dumps(cand, ensure_ascii=False))

            reviewed_spec = expectations_map.get(t.trace_id)
            if (
                t.human_label in {"PASS", "FAIL"}
                and reviewed_spec is not None
                and cand.get("pii_status") == "VERIFIED_CLEAN"
            ):
                verdict = 1 if t.human_label == "PASS" else 0
                critique = t.human_reason or t.open_note
                expected_outcome = {
                    "intent": reviewed_spec["intent"],
                    "task_type": reviewed_spec.get("task_type", "refund_or_cancel"),
                    "rubric_id": reviewed_spec.get("rubric_id", "customer_support_refund_v1"),
                    "db_assertions": dict(reviewed_spec["db_assertions"]),
                    "required_reply_elements": list(reviewed_spec.get("required_reply_elements", [])),
                    "review_status": "human_reviewed",
                }
                rec = annotate_candidate_record(
                    cand,
                    human_verdict=verdict,
                    human_critique=critique,
                    expected_outcome=expected_outcome,
                    reviewer=str(reviewed_spec.get("reviewed_by", "qa_domain_reviewer")),
                )
                n_gradable += 1
            else:
                # 缺少独立审核期望终态、未人工标注或 PII 未过检时，严格保持 candidate 状态
                rec = cand
                n_unreviewed += 1
            lines.append(json.dumps(rec, ensure_ascii=False))
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        exported_counts[split_name] = len(lines)
        gradable_counts[split_name] = n_gradable
        unreviewed_candidate_counts[split_name] = n_unreviewed

    if include_candidates_stage:
        (out_dir / "candidates_unannotated.jsonl").write_text(
            "\n".join(candidate_lines) + ("\n" if candidate_lines else ""),
            encoding="utf-8",
        )

    return {
        "audit": audit,
        "exported_counts": exported_counts,
        "gradable_counts": gradable_counts,
        "unreviewed_candidate_counts": unreviewed_candidate_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 05 Error Analysis 与防泄漏黄金集分组切分工具（Mock/Live）")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock", help="聚类模式：mock（离线分析）或 live（LLM 编码）")
    parser.add_argument("--input", type=Path, default=DEFAULT_TRACES_PATH, help="原始生产 Trace JSONL 路径")
    parser.add_argument("--limit", type=int, default=None, help="可选：限制读取条数（方便 --mode live 快速试跑）")
    parser.add_argument(
        "--blind-practice",
        action="store_true",
        help="盲测练习模式：隐藏数据中的 human_label / human_reason，由学员独立诊断",
    )
    parser.add_argument("--export-dir", type=Path, default=None, help="可选：导出 dev/val/holdout.jsonl 与候选集的目录")
    args = parser.parse_args()

    raw = load_raw_traces(args.input, limit=args.limit, blind_practice=args.blind_practice)
    unique_raw, removed, near_dups = deduplicate_raw(raw)
    coded = analyze_traces(unique_raw, mode=args.mode)

    fail_coded = [c for c in coded if c.human_label == "FAIL"]
    pass_coded = [c for c in coded if c.human_label == "PASS"]
    pending_coded = [c for c in coded if c.human_label not in {"PASS", "FAIL"}]
    fail_counts = Counter(c.axial_category for c in fail_coded)
    total_fail = len(fail_coded)

    print("=" * 88)
    print(f"Ch 05 实验报告：从原始 Trace 发现失败模式、帕累托归因与零泄漏切分 (mode={args.mode})")
    print("=" * 88)
    print(f"输入数据源   : {args.input.relative_to(REPO_ROOT) if args.input.is_relative_to(REPO_ROOT) else args.input}")
    if args.blind_practice:
        print("练习模式     : --blind-practice 已开启（独立保留待标注状态，提交人工判断前隐藏故障答案）")
    print(
        f"原始轨迹统计 : {len(raw)} 条 | 精确去重剔除 : {removed} 条 | 近重复骨架提示 : {near_dups} 条 | "
        f"有效唯一 : {len(coded)} 条（确认失败 {total_fail} + 正常对照 {len(pass_coded)} + 待标注 {len(pending_coded)}）"
    )
    if args.blind_practice:
        print("抽样性质说明 : 当前处于盲测练习模式，全部轨迹处于待标注状态（未揭晓正负例分布与故障类别）。\n")
    else:
        print(
            f"抽样性质说明 : 本集以故障诊断样本为主（{total_fail} FAIL + {len(pass_coded)} PASS），"
            "仅用于失败模式聚类与回归防线，不可直接估算线上总通过率。\n"
        )

    if pending_coded and not fail_coded:
        print("[Step 1 · 盲测待标注 Trace 预览（已隐藏人工标签与故障答案，请学员自主判定）]")
        print("-" * 88)
        for sample in pending_coded[:4]:
            print(f"  {sample.trace_id} | 状态=[{sample.axial_category}] | 用户: \"{sample.query}\"")
            print(f"      工具调用: {sample.tool_calls} | DB: {sample.db_before} -> {sample.db_after}")
            print(f"      客服回复: \"{sample.agent_reply}\"")

        print("\n[Step 2 · 失败模式帕累托排序（仅统计已确认 FAIL 样本）]")
        print("-" * 88)
        print(
            f"  当前确认失败样本 = 0 条（尚有 {len(pending_coded)} 条待标注轨迹，其中包含正常对照流量）；"
            "提交人工 PASS/FAIL 判断后方可统计失败模式帕累托排序。"
        )
    else:
        print("[Step 1 · Open/Axial Coding 发现样例预览（从未预设类别的原始 Trace 归纳）]")
        print("-" * 88)
        for sample in fail_coded[:4]:
            print(f"  {sample.trace_id} -> [{sample.axial_category}] | 归因: {sample.open_note}")

        print("\n[Step 2 · 失败模式帕累托排序（仅统计已确认 FAIL 样本，用于锁定优化优先级）]")
        print(f"{'失败模式 (Axial Category)':<28} | {'数量':>4} | {'占失败比':>8} | {'累计帕累托':>8} | 优先级建议")
        print("-" * 88)
        cum = 0.0
        for cat, cnt in fail_counts.most_common():
            pct = cnt / total_fail * 100 if total_fail else 0.0
            cum += pct
            prio = "🔥 Top 优先攻坚" if cum <= 82.0 else "📌 纳入回归防线"
            print(f"{cat:<28} | {cnt:>4d} | {pct:>7.1f}% | {cum:>7.1f}%  | {prio}")

    splits = group_stratified_split(coded, seed=42)
    print("\n[Step 3 · 全局按任务族整组切分（防跨类别同族泄漏，Dev / Val / Holdout）]")
    print("-" * 88)
    for name in ("dev", "val", "holdout"):
        sub = splits[name]
        fams = len({t.family_id for t in sub})
        dist = dict(Counter(t.axial_category for t in sub))
        print(f"  {name:<8} : {len(sub):>2d} 条 ({len(sub) / len(coded) * 100:4.1f}%, {fams:>2d} 个独立任务族) | 分布: {dist}")

    audit = audit_split_leakage(splits)
    print("\n[Step 4 · 数据泄漏自动化审计（Leakage Audit）]")
    print("-" * 88)
    print(f"  Holdout 任务族跨集泄漏   : {len(audit['holdout_family_leaks'])} / {audit['holdout_total']}")
    print(f"  Holdout 句式骨架跨集泄漏 : {len(audit['holdout_skeleton_leaks'])} / {audit['holdout_total']}")
    print(f"  Val vs Dev 任务族泄漏    : {len(audit['val_family_leaks'])}")
    print(f"  Val vs Dev 句式骨架泄漏  : {len(audit['val_skeleton_leaks'])}")
    print(f"  审计结论                 : {'✅ 零跨集泄漏（可用于盲测评估）' if audit['clean'] else '❌ 检测到跨集泄漏（阻断导出）！'}")

    if args.export_dir:
        export_jsonl(splits, args.export_dir)
        print(f"\n已通过泄漏门禁与统一 PII 复检，导出三阶段数据集至: {args.export_dir}")
        print("  - 阶段 1 未标注候选集 : candidates_unannotated.jsonl")
        print("  - 阶段 3 可评分数据集 : dev.jsonl / val.jsonl / holdout.jsonl（可直接输入 Ch 06 / Ch 07）")
    print("=" * 88)


if __name__ == "__main__":
    main()
