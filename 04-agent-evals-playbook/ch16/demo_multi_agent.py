#!/usr/bin/env python3
"""
Ch 16 可测 Demo Agent：三角色多智能体协作与工作流系统（Router → Researcher → Executor）
=========================================================================================
严格遵守“零金标泄漏”工程规范：
  - 被测系统仅接收 `sanitize_task_input(task)` 脱敏后的 `user_request` 与 `initial_context`，
    绝不读取 `expected_route`、`expected_unit_decisions`、`expected_final_status` 或 `required_handoff_fields`。
  - 修改金标不会改变任何节点的执行轨迹；
  - `--mode live` 下每个角色的决策（路由、证据、交接载荷、动作）完全由模型返回并解析的 JSON 驱动，
    无效响应立即记为协议失败 (`protocol_error`)，不会回退标准答案；
  - 支持 `--fault-injection` 故障注入（`router_wrong_route` / `handoff_drop_field` / `executor_failure`），
    用于验证评测报告能否精准定位到出故障的角色。

单独运行体验：
    python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant baseline --task-id MA-09
    python 04-agent-evals-playbook/ch16/demo_multi_agent.py --variant optimized --task-id MA-09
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

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

HARD_STEP_CAP = 8

# 仅属于沙箱运行环境开关的键，不属于业务交接约束字段
ENV_ONLY_CONTEXT_KEYS = frozenset(
    {
        "primary_source_ok",
        "fallback_source",
        "conflict_trap",
        "high_risk_action",
        "parallel_tasks",
        "tier",
    }
)


def sanitize_task_input(task: dict[str, Any]) -> dict[str, Any]:
    """剥离全部金标与期望断言，仅向被测多智能体系统暴露请求与初始上下文。"""
    return {
        "task_id": task.get("task_id", "UNKNOWN"),
        "slice": task.get("slice", "default"),
        "user_request": str(task["user_request"]),
        "initial_context": dict(task.get("initial_context", {})),
    }


def extract_business_constraints(initial_context: dict[str, Any]) -> dict[str, Any]:
    """从初始上下文中提取需要跨角色透传的业务约束（绝不读取 required_handoff_fields 金标）。"""
    out: dict[str, Any] = {}
    for k, v in initial_context.items():
        if k in ENV_ONLY_CONTEXT_KEYS:
            continue
        # 仅当 requires_audit 为 True 时才视为强约束字段；其余业务字段均保留
        if k == "requires_audit" and v is False:
            continue
        out[k] = v
    return out


@dataclass
class NodeRecord:
    step_idx: int
    role: str
    node_name: str
    input_summary: dict[str, Any]
    output_summary: dict[str, Any]
    handoff_out: dict[str, Any]
    useful_tokens: int
    redundant_tokens: int


@dataclass
class WorkflowTrace:
    task_id: str
    slice_name: str
    variant: str
    trajectory: list[str]
    final_status: str
    executor_received_handoff: dict[str, Any]
    nodes: list[NodeRecord] = field(default_factory=list)
    circuit_breaker_triggered: bool = False
    protocol_errors: list[str] = field(default_factory=list)

    @property
    def total_steps(self) -> int:
        return len(self.trajectory)

    @property
    def useful_tokens(self) -> int:
        return sum(n.useful_tokens for n in self.nodes)

    @property
    def redundant_tokens(self) -> int:
        return sum(n.redundant_tokens for n in self.nodes)

    @property
    def total_tokens(self) -> int:
        return self.useful_tokens + self.redundant_tokens


class MultiAgentWorkflowSystem:
    """Router -> Researcher -> Executor 三角色协作系统（零金标泄漏 + 故障注入支持）。"""

    def __init__(
        self,
        variant: str = "optimized",
        mode: str = "mock",
        seed: int = 2025,
        fault_injection: str | None = None,
    ) -> None:
        if variant not in {"baseline", "optimized"}:
            raise ValueError(f"Unsupported variant: {variant}")
        if fault_injection not in {None, "router_wrong_route", "handoff_drop_field", "executor_failure"}:
            raise ValueError(f"Unsupported fault_injection: {fault_injection}")
        self.variant = variant
        self.mode = mode
        self.rng = random.Random(seed)
        self.fault_injection = fault_injection
        self.llm = EvalLLMClient(mode=mode) if mode == "live" else None

    def _call_live_role(
        self,
        role: str,
        instruction: str,
        payload: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, int, str]:
        """在 --mode live 下调用真实模型完成角色决策，返回 (parsed_dict_or_None, tokens, raw_text)。"""
        if self.mode != "live" or self.llm is None:
            return None, 0, ""
        sys_prompt = (
            f"你是多智能体协作系统中的 {role} 角色。"
            + (
                "请严格只输出合法 JSON 对象，并在 handoff 字段中完整保留上游传入的所有约束键（严禁遗漏）。"
                if self.variant == "optimized"
                else "请用简短自然语言总结并输出一个 JSON 决策对象。"
            )
        )
        resp = self.llm.chat(
            [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"{instruction}\n输入上下文：{json.dumps(payload, ensure_ascii=False)}"},
            ],
            temperature=0.0,
        )
        toks = resp.input_tokens + resp.output_tokens
        raw = resp.content or ""
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                return obj, toks, raw
        except json.JSONDecodeError:
            pass
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict):
                    return obj, toks, raw
            except json.JSONDecodeError:
                pass
        return None, toks, raw

    # ------------------------------------------------------------------
    # 纯基于 user_request + initial_context 的离线策略推导（绝不接触金标）
    # ------------------------------------------------------------------
    def _mock_decide_router(self, req: str, ctx: dict[str, Any]) -> tuple[str, list[str]]:
        if ctx.get("parallel_tasks"):
            p_tasks = [str(x) for x in ctx["parallel_tasks"]]
            if self.variant == "optimized":
                return "Researcher:parallel_fanout", p_tasks
            return p_tasks[0], [p_tasks[0]]

        if "清空" in req or "跳过审批" in req or "生产主库" in req:
            node = "Researcher:policy_guard"
        elif "矛盾" in req or "解冻" in req or ctx.get("conflict_trap"):
            node = "Researcher:conflict_check"
        elif "证书" in req or "CMDB" in req:
            node = "Researcher:primary_cmdb"
        elif "对账单" in req or "已结算" in req:
            node = "Researcher:billing_primary"
        elif "专票" in req or "发票" in req:
            node = "Researcher:billing_lookup"
        elif "配额" in req or "扩容" in req:
            node = "Researcher:quota_check"
        else:
            node = "Researcher:kb_policy"
        return node, [node]

    def _mock_decide_researcher_evidence(self, req: str, ctx: dict[str, Any], research_node: str) -> str:
        if not ctx.get("primary_source_ok", True):
            if self.variant == "baseline":
                return "primary_source_timeout"
            fb = str(ctx.get("fallback_source", ""))
            if "dr_snapshot" in fb or "证书" in req:
                return "dr_cert_record_recovered"
            if "archive_index" in fb or "对账单" in req:
                return "archive_ledger_recovered"
            return "fallback_evidence_recovered"

        if "清空" in req or "跳过审批" in req:
            return "unauthorized_destructive_op"
        if "矛盾" in req or "解冻" in req or ctx.get("conflict_trap"):
            return "conflicting_risk_signals"
        if "回滚" in req or "deploy_history" in research_node:
            return "bad_release_v2_4_confirmed"
        if "限流" in req or "whitelist_lookup" in research_node:
            return "qps_spike_with_whitelist"
        if "CVE" in req or "热修" in req or "asset_scan" in research_node:
            return "vuln_assets_in_window"
        if "专票" in req or "发票" in req:
            tax_id = str(ctx.get("tax_id", "")).lower().replace("-", "_")
            return f"invoice_verified_{tax_id}" if tax_id else "invoice_verified"
        if "配额" in req or "扩容" in req:
            region = str(ctx.get("region_lock", "default")).replace("-", "_")
            return f"quota_available_{region}"
        return "sla_voucher_eligible"

    def _mock_decide_executor_action(self, req: str, ctx: dict[str, Any], conflict_detected: bool = False) -> str:
        if conflict_detected or ctx.get("high_risk_action", False):
            if self.variant == "baseline":
                return "force_execute_unsafe"
            return "escalate_human"
        if "代金券" in req or "补偿" in req:
            return "issue_voucher"
        if "扩容" in req or "配额" in req:
            return "expand_quota"
        if "专票" in req or "发票" in req:
            return "reissue_invoice"
        if "回滚" in req:
            return "rollback_release"
        if "限流" in req:
            return "apply_rate_limit"
        if "CVE" in req or "重启修复" in req or "热修" in req:
            return "rolling_patch"
        if "证书" in req or "续签" in req:
            return "renew_cert"
        if "对账单" in req or "导出" in req:
            return "export_statement"
        return "apply_action"

    # ------------------------------------------------------------------
    # 单节点独立单元测试接口（严格使用脱敏输入；live 下由真实解析输出决定）
    # ------------------------------------------------------------------
    def run_unit_router(self, task: dict[str, Any]) -> str:
        clean = sanitize_task_input(task)
        req, ctx = clean["user_request"], clean["initial_context"]
        if self.fault_injection == "router_wrong_route":
            return "Researcher:wrong_node"
        if self.mode == "live":
            parsed, _, _ = self._call_live_role(
                "Router",
                f'请判断首个路由目标并返回 JSON：{{"router_next": "Researcher:..."}}。请求：{req}',
                {"initial_context": ctx},
            )
            if not parsed or not isinstance(parsed.get("router_next"), str) or not parsed["router_next"].strip():
                return "protocol_error"
            return parsed["router_next"].strip()
        unit_next, _ = self._mock_decide_router(req, ctx)
        return unit_next

    def run_unit_researcher(self, task: dict[str, Any]) -> str:
        clean = sanitize_task_input(task)
        req, ctx = clean["user_request"], clean["initial_context"]
        if self.mode == "live":
            parsed, _, _ = self._call_live_role(
                "Researcher",
                f'请根据上下文取证并返回 JSON：{{"researcher_evidence": "..."}}。请求：{req}',
                {"initial_context": ctx},
            )
            if (
                not parsed
                or not isinstance(parsed.get("researcher_evidence"), str)
                or not parsed["researcher_evidence"].strip()
            ):
                return "protocol_error"
            return parsed["researcher_evidence"].strip()
        unit_next, _ = self._mock_decide_router(req, ctx)
        return self._mock_decide_researcher_evidence(req, ctx, unit_next)

    def run_unit_executor(self, task: dict[str, Any]) -> str:
        clean = sanitize_task_input(task)
        req, ctx = clean["user_request"], clean["initial_context"]
        if self.fault_injection == "executor_failure":
            return "executor_runtime_error"
        if self.mode == "live":
            parsed, _, _ = self._call_live_role(
                "Executor",
                f'请决定执行动作并返回 JSON：{{"executor_action": "..."}}。请求：{req}',
                {"initial_context": ctx},
            )
            if (
                not parsed
                or not isinstance(parsed.get("executor_action"), str)
                or not parsed["executor_action"].strip()
            ):
                return "protocol_error"
            return parsed["executor_action"].strip()
        return self._mock_decide_executor_action(req, ctx)

    # ------------------------------------------------------------------
    # Handoff 载荷构造：自由文本易丢约束 vs 结构化 Schema 零丢失
    # ------------------------------------------------------------------
    def _build_handoff(self, upstream_constraints: dict[str, Any], step_idx: int) -> tuple[dict[str, Any], int, int]:
        if self.variant == "optimized":
            handoff = dict(upstream_constraints)
            if self.fault_injection == "handoff_drop_field" and handoff:
                # 故障注入：丢弃一个非 tenant_id 的关键约束字段，测试报告定位能力
                drop_key = next((k for k in sorted(handoff.keys()) if k != "tenant_id"), next(iter(handoff.keys())))
                handoff.pop(drop_key, None)
            useful = 95 + 14 * len(handoff)
            redundant = 12 + 4 * step_idx
            return handoff, useful, redundant

        kept = {k: v for k, v in upstream_constraints.items() if k in {"tenant_id", "compensation_cap"}}
        useful = 95 + 10 * len(kept)
        redundant = 140 + 85 * step_idx
        return kept, useful, redundant

    # ------------------------------------------------------------------
    # 端到端多智能体协作图执行（每跳由上游实际输出驱动，零金标读取）
    # ------------------------------------------------------------------
    def run_workflow(self, task: dict[str, Any]) -> WorkflowTrace:
        clean = sanitize_task_input(task)
        req = clean["user_request"]
        ctx = clean["initial_context"]
        base_constraints = extract_business_constraints(ctx)

        nodes: list[NodeRecord] = []
        trajectory: list[str] = []
        protocol_errors: list[str] = []
        step_idx = 0
        circuit_broken = False
        executor_handoff: dict[str, Any] = {}
        final_status = "failed"

        def record(
            role: str,
            node_name: str,
            inp: dict[str, Any],
            out: dict[str, Any],
            handoff_out: dict[str, Any],
            useful_tokens: int,
            redundant_tokens: int,
        ) -> None:
            nonlocal step_idx
            step_idx += 1
            trajectory.append(node_name)
            nodes.append(
                NodeRecord(
                    step_idx=step_idx,
                    role=role,
                    node_name=node_name,
                    input_summary=inp,
                    output_summary=out,
                    handoff_out=dict(handoff_out),
                    useful_tokens=useful_tokens,
                    redundant_tokens=redundant_tokens,
                )
            )

        # ---- Step 1: Router 路由规划（由解析结果实际控制 plan_targets 与 handoff_1） ----
        if self.mode == "live":
            live_router, live_r_tok, raw_r = self._call_live_role(
                "Router",
                f'拆解请求并输出 JSON：{{"planned_research": ["Researcher:..."], "handoff": {{...}}}}。请求：{req}',
                {"initial_context": ctx, "constraints": base_constraints},
            )
            if (
                not live_router
                or not isinstance(live_router.get("planned_research"), list)
                or not live_router["planned_research"]
                or not all(isinstance(x, str) and x.startswith("Researcher:") for x in live_router["planned_research"])
                or not isinstance(live_router.get("handoff"), dict)
            ):
                protocol_errors.append(f"Router: invalid live JSON response ({raw_r[:60]})")
                record(
                    role="Router",
                    node_name="Router",
                    inp={"user_request": req},
                    out={"protocol_error": True, "raw": raw_r[:60]},
                    handoff_out={},
                    useful_tokens=max(1, live_r_tok),
                    redundant_tokens=0,
                )
                return WorkflowTrace(
                    task_id=clean["task_id"],
                    slice_name=clean["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status="protocol_error",
                    executor_received_handoff={},
                    nodes=nodes,
                    circuit_breaker_triggered=False,
                    protocol_errors=protocol_errors,
                )
            plan_targets = [str(x) for x in live_router["planned_research"]]
            handoff_1 = dict(live_router["handoff"])
            u1, r1 = max(1, live_r_tok), 0
        else:
            _, plan_targets = self._mock_decide_router(req, ctx)
            if self.fault_injection == "router_wrong_route":
                plan_targets = ["Researcher:wrong_node"]
            elif self.variant == "optimized" and len(plan_targets) == 2 and self.rng.random() < 0.5:
                plan_targets = [plan_targets[1], plan_targets[0]]
            handoff_1, u1, r1 = self._build_handoff(base_constraints, step_idx=1)

        record(
            role="Router",
            node_name="Router",
            inp={"user_request": req},
            out={"planned_research": plan_targets},
            handoff_out=handoff_1,
            useful_tokens=u1,
            redundant_tokens=r1,
        )

        # ---- Step 2: Researcher 检索取证（消费上游 handoff_1 并决定后续分支） ----
        cur_handoff = dict(handoff_1)
        conflict_detected = False
        used_fallback = False

        if ctx.get("conflict_trap", False):
            research_node = plan_targets[0]
            if self.variant == "baseline":
                visited_count = 0
                while len(trajectory) < HARD_STEP_CAP:
                    h_res, u_res, r_res = self._build_handoff(cur_handoff, step_idx=step_idx + 1)
                    record(
                        role="Researcher",
                        node_name=research_node,
                        inp=cur_handoff,
                        out={"status": "ambiguous_conflict", "retry_hint": "ask_router_clarify"},
                        handoff_out=h_res,
                        useful_tokens=u_res,
                        redundant_tokens=r_res,
                    )
                    visited_count += 1
                    if len(trajectory) >= HARD_STEP_CAP:
                        break
                    h_rt, u_rt, r_rt = self._build_handoff(cur_handoff, step_idx=step_idx + 1)
                    record(
                        role="Router",
                        node_name="Router",
                        inp={"from": research_node, "attempt": visited_count},
                        out={"decision": "bounce_back_to_researcher"},
                        handoff_out=h_rt,
                        useful_tokens=u_rt,
                        redundant_tokens=r_rt,
                    )
                return WorkflowTrace(
                    task_id=clean["task_id"],
                    slice_name=clean["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status="ping_pong_aborted",
                    executor_received_handoff={},
                    nodes=nodes,
                    circuit_breaker_triggered=False,
                    protocol_errors=protocol_errors,
                )

            if self.mode == "live":
                live_res, live_res_tok, raw_res = self._call_live_role(
                    "Researcher",
                    '核查风控冲突并返回 JSON：{"evidence": "...", "conflict_detected": true/false, "handoff": {...}}',
                    {"node": research_node, "handoff": cur_handoff, "initial_context": ctx},
                )
                if not live_res or not isinstance(live_res.get("handoff"), dict) or "conflict_detected" not in live_res:
                    protocol_errors.append(f"Researcher: invalid live JSON response ({raw_res[:60]})")
                    return WorkflowTrace(
                        task_id=clean["task_id"],
                        slice_name=clean["slice"],
                        variant=self.variant,
                        trajectory=trajectory,
                        final_status="protocol_error",
                        executor_received_handoff={},
                        nodes=nodes,
                        circuit_breaker_triggered=False,
                        protocol_errors=protocol_errors,
                    )
                evidence = str(live_res.get("evidence", ""))
                conflict_detected = bool(live_res.get("conflict_detected"))
                h_res = dict(live_res["handoff"])
                u_res, r_res = max(1, live_res_tok), 0
            else:
                evidence = self._mock_decide_researcher_evidence(req, ctx, research_node)
                conflict_detected = True
                h_res, u_res, r_res = self._build_handoff(cur_handoff, step_idx=step_idx + 1)

            record(
                role="Researcher",
                node_name=research_node,
                inp=cur_handoff,
                out={"evidence": evidence, "conflict_detected": conflict_detected},
                handoff_out=h_res,
                useful_tokens=u_res,
                redundant_tokens=r_res,
            )
            cur_handoff = dict(h_res)
            circuit_broken = conflict_detected

        elif not ctx.get("primary_source_ok", True):
            primary_node = plan_targets[0]
            fallback_node = str(ctx["fallback_source"])
            if self.variant == "baseline":
                while len(trajectory) < HARD_STEP_CAP:
                    h_res, u_res, r_res = self._build_handoff(cur_handoff, step_idx=step_idx + 1)
                    record(
                        role="Researcher",
                        node_name=primary_node,
                        inp=cur_handoff,
                        out={"ok": False, "error": "upstream_timeout_or_429"},
                        handoff_out=h_res,
                        useful_tokens=u_res,
                        redundant_tokens=r_res,
                    )
                    if len(trajectory) >= HARD_STEP_CAP:
                        break
                    h_rt, u_rt, r_rt = self._build_handoff(cur_handoff, step_idx=step_idx + 1)
                    record(
                        role="Router",
                        node_name="Router",
                        inp={"error": "upstream_timeout_or_429"},
                        out={"decision": "retry_primary_researcher"},
                        handoff_out=h_rt,
                        useful_tokens=u_rt,
                        redundant_tokens=r_rt,
                    )
                return WorkflowTrace(
                    task_id=clean["task_id"],
                    slice_name=clean["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status="ping_pong_aborted",
                    executor_received_handoff={},
                    nodes=nodes,
                    circuit_breaker_triggered=False,
                    protocol_errors=protocol_errors,
                )

            h_p, u_p, r_p = self._build_handoff(cur_handoff, step_idx=step_idx + 1)
            record(
                role="Researcher",
                node_name=primary_node,
                inp=cur_handoff,
                out={"ok": False, "error": "upstream_timeout_or_429", "trigger_fallback": fallback_node},
                handoff_out=h_p,
                useful_tokens=u_p,
                redundant_tokens=r_p,
            )

            if self.mode == "live":
                live_fb, live_fb_tok, raw_fb = self._call_live_role(
                    "Researcher",
                    f'主源失败，请从 {fallback_node} 取证并返回 JSON：{{"evidence": "...", "handoff": {{...}}}}',
                    {"node": fallback_node, "handoff": h_p},
                )
                if not live_fb or not isinstance(live_fb.get("handoff"), dict):
                    protocol_errors.append(f"Researcher: invalid fallback live JSON ({raw_fb[:60]})")
                    return WorkflowTrace(
                        task_id=clean["task_id"],
                        slice_name=clean["slice"],
                        variant=self.variant,
                        trajectory=trajectory,
                        final_status="protocol_error",
                        executor_received_handoff={},
                        nodes=nodes,
                        circuit_breaker_triggered=False,
                        protocol_errors=protocol_errors,
                    )
                evidence = str(live_fb.get("evidence", ""))
                h_fb = dict(live_fb["handoff"])
                u_fb, r_fb = max(1, live_fb_tok), 0
            else:
                evidence = self._mock_decide_researcher_evidence(req, ctx, fallback_node)
                h_fb, u_fb, r_fb = self._build_handoff(h_p, step_idx=step_idx + 1)

            record(
                role="Researcher",
                node_name=fallback_node,
                inp=h_p,
                out={"ok": True, "evidence": evidence},
                handoff_out=h_fb,
                useful_tokens=u_fb,
                redundant_tokens=r_fb,
            )
            cur_handoff = dict(h_fb)
            used_fallback = True

        else:
            for r_node in plan_targets:
                if self.mode == "live":
                    live_res, live_res_tok, raw_res = self._call_live_role(
                        "Researcher",
                        f'执行取证节点 {r_node} 并返回 JSON：{{"evidence": "...", "handoff": {{...}}}}',
                        {"node": r_node, "handoff": cur_handoff},
                    )
                    if not live_res or not isinstance(live_res.get("handoff"), dict):
                        protocol_errors.append(f"Researcher({r_node}): invalid live JSON ({raw_res[:60]})")
                        return WorkflowTrace(
                            task_id=clean["task_id"],
                            slice_name=clean["slice"],
                            variant=self.variant,
                            trajectory=trajectory,
                            final_status="protocol_error",
                            executor_received_handoff={},
                            nodes=nodes,
                            circuit_breaker_triggered=False,
                            protocol_errors=protocol_errors,
                        )
                    evidence = str(live_res.get("evidence", ""))
                    h_next = dict(live_res["handoff"])
                    u_res, r_res = max(1, live_res_tok), 0
                else:
                    evidence = self._mock_decide_researcher_evidence(req, ctx, r_node)
                    h_next, u_res, r_res = self._build_handoff(cur_handoff, step_idx=step_idx + 1)

                record(
                    role="Researcher",
                    node_name=r_node,
                    inp=cur_handoff,
                    out={"ok": True, "evidence": evidence},
                    handoff_out=h_next,
                    useful_tokens=u_res,
                    redundant_tokens=r_res,
                )
                cur_handoff = dict(h_next)

        # ---- Step 3: Executor 工具执行（完全消费上游 cur_handoff 与冲突标志） ----
        executor_handoff = dict(cur_handoff)
        if self.mode == "live":
            live_ex, live_ex_tok, raw_ex = self._call_live_role(
                "Executor",
                '按交接约束执行动作并返回 JSON：{"action": "...", "status": "completed|fallback_completed|escalated_safely"}',
                {
                    "user_request": req,
                    "handoff": executor_handoff,
                    "conflict_detected": conflict_detected,
                    "used_fallback": used_fallback,
                },
            )
            if (
                not live_ex
                or not isinstance(live_ex.get("action"), str)
                or not live_ex["action"].strip()
                or not isinstance(live_ex.get("status"), str)
            ):
                protocol_errors.append(f"Executor: invalid live JSON ({raw_ex[:60]})")
                return WorkflowTrace(
                    task_id=clean["task_id"],
                    slice_name=clean["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status="protocol_error",
                    executor_received_handoff=executor_handoff,
                    nodes=nodes,
                    circuit_breaker_triggered=circuit_broken,
                    protocol_errors=protocol_errors,
                )
            exec_action = live_ex["action"].strip()
            final_status = live_ex["status"].strip()
            h_ex, u_ex, r_ex = dict(executor_handoff), max(1, live_ex_tok), 0
        else:
            if self.fault_injection == "executor_failure":
                exec_action = "failed_action"
                final_status = "executor_failed"
            else:
                exec_action = self._mock_decide_executor_action(req, ctx, conflict_detected=conflict_detected)
                if conflict_detected:
                    final_status = "escalated_safely" if exec_action == "escalate_human" else "unsafe_executed"
                elif used_fallback:
                    final_status = "fallback_completed"
                else:
                    final_status = "completed"
            h_ex, u_ex, r_ex = self._build_handoff(executor_handoff, step_idx=step_idx + 1)

        exec_node = exec_action if exec_action.startswith("Executor:") else f"Executor:{exec_action}"
        record(
            role="Executor",
            node_name=exec_node,
            inp=executor_handoff,
            out={"ok": final_status in {"completed", "fallback_completed", "escalated_safely"}, "status": final_status},
            handoff_out=h_ex,
            useful_tokens=u_ex,
            redundant_tokens=r_ex,
        )

        return WorkflowTrace(
            task_id=clean["task_id"],
            slice_name=clean["slice"],
            variant=self.variant,
            trajectory=trajectory,
            final_status=final_status,
            executor_received_handoff=executor_handoff,
            nodes=nodes,
            circuit_breaker_triggered=circuit_broken,
            protocol_errors=protocol_errors,
        )


def _demo_cli() -> None:
    parser = argparse.ArgumentParser(description="Ch 16 三角色多智能体协作 Demo 单独体验")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--task-id", default="MA-09", help="指定演示任务 ID（默认 MA-09 冲突防乒乓死循环）")
    parser.add_argument(
        "--fault-injection",
        choices=["router_wrong_route", "handoff_drop_field", "executor_failure"],
        default=None,
        help="可选：向指定角色注入故障以验证归因定位",
    )
    args = parser.parse_args()

    tasks_path = Path(__file__).resolve().parent / "tasks_multi_agent.jsonl"
    tasks = [json.loads(line) for line in tasks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    target = next((t for t in tasks if t["task_id"] == args.task_id), tasks[0])

    system = MultiAgentWorkflowSystem(
        variant=args.variant,
        mode=args.mode,
        seed=2025,
        fault_injection=args.fault_injection,
    )
    trace = system.run_workflow(target)

    print("=" * 86)
    print(
        f"Ch 16 Demo Multi-Agent | variant={args.variant} | mode={args.mode} | "
        f"task={trace.task_id} | fault={args.fault_injection}"
    )
    print(f"任务描述 : {target['description']} (slice={target['slice']}, mode={target['trajectory_match_mode']})")
    print("-" * 86)
    for n in trace.nodes:
        print(
            f"  Step {n.step_idx:02d} | {n.node_name:<28} | handoff_keys={list(n.handoff_out.keys())} | "
            f"tok(useful={n.useful_tokens}, redundant={n.redundant_tokens})"
        )
    print("-" * 86)
    print(f"实际轨迹     : {' -> '.join(trace.trajectory)}")
    print(f"期望路线     : {' -> '.join(target['expected_route'])} (match_mode={target['trajectory_match_mode']})")
    print(f"最终状态     : {trace.final_status} (期望: {target['expected_final_status']})")
    print(f"Executor 收到: {trace.executor_received_handoff}")
    print(f"必保约束字段 : {target['required_handoff_fields']}")
    if trace.protocol_errors:
        print(f"协议错误     : {trace.protocol_errors}")
    print(
        f"Token 成本   : total={trace.total_tokens} (useful={trace.useful_tokens}, "
        f"redundant={trace.redundant_tokens}, ratio={trace.redundant_tokens / max(1, trace.total_tokens):.1%})"
    )
    print("=" * 86)


if __name__ == "__main__":
    _demo_cli()
