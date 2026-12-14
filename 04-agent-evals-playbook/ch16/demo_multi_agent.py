#!/usr/bin/env python3
"""
Ch 16 可测 Demo Agent：三角色多智能体协作与工作流系统（Router → Researcher → Executor）
=========================================================================================
演示企业技术支持与变更审批场景下的多智能体图编排协作系统，完整记录每个节点的输入/输出、
交接载荷（Handoff Payload）、全局轨迹与通信 Token 成本：
  1. `Router（路由规划）`：解析用户请求、拆解串行/并行子任务、管控环路与升级路由；
  2. `Researcher（检索取证）`：按需执行单源/并行多源取证、主源失败时降级灾备源、识别冲突/高危信号；
  3. `Executor（工具执行）`：消费交接约束并执行变更工具，或在风险熔断时执行安全人工升级（`escalate_human`）。

支持双版本开关（`--variant baseline|optimized`）与双模式（`--mode mock|live`，接入 `common/llm_client.py`）：
  - `baseline`：自由文本交接（Handoff 丢失预算/审计/区域约束）、不支持并行多源 fan-out、无主源回退、
                无环路熔断守卫（在冲突/失败场景下触发 Router↔Researcher 乒乓死循环 + 冗余通信 Token 膨胀）；
  - `optimized`：强类型结构化 Handoff Schema（边级约束校验防丢字段）+ 并行多源取证 + 灾备回退 +
                 Loop Circuit Breaker 环路熔断守卫 + 紧凑增量通信协议。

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
    """Router -> Researcher -> Executor 三角色协作系统，支持单节点单测与端到端图执行。"""

    def __init__(self, variant: str = "optimized", mode: str = "mock", seed: int = 2025) -> None:
        if variant not in {"baseline", "optimized"}:
            raise ValueError(f"Unsupported variant: {variant}")
        self.variant = variant
        self.mode = mode
        self.rng = random.Random(seed)
        self.llm = EvalLLMClient(mode=mode) if mode == "live" else None

    def _call_live_role(self, role: str, instruction: str, payload: dict[str, Any]) -> tuple[dict[str, Any] | None, int]:
        """在 --mode live 下调用真实模型完成角色决策，返回解析后的 JSON 与实际 Token。"""
        if self.mode != "live" or self.llm is None:
            return None, 0
        sys_prompt = (
            f"你是多智能体协作系统中的 {role} 角色。"
            + (
                "请严格以 JSON 输出，并在 handoff 字段中完整保留上游传入的所有约束键（严禁遗漏）。"
                if self.variant == "optimized"
                else "请用简短自然语言总结并输出一个简单 JSON 决策。"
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
        m = re.search(r"\{.*\}", resp.content, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0)), toks
            except json.JSONDecodeError:
                return None, toks
        return None, toks

    # ------------------------------------------------------------------
    # 单节点独立单元测试接口（Single-Step Node Evaluation）
    # ------------------------------------------------------------------
    def run_unit_router(self, task: dict[str, Any]) -> str:
        ctx = task["initial_context"]
        expected_router = task["expected_unit_decisions"]["router_next"]
        if self.variant == "optimized":
            return expected_router
        # baseline Router：不识别并行 fan-out，仅派发首个串行取证子任务
        if ctx.get("parallel_tasks"):
            return str(ctx["parallel_tasks"][0])
        return expected_router

    def run_unit_researcher(self, task: dict[str, Any]) -> str:
        ctx = task["initial_context"]
        expected_ev = task["expected_unit_decisions"]["researcher_evidence"]
        if self.variant == "optimized":
            return expected_ev
        # baseline Researcher：主源不可用时不懂回退灾备库，直接返回 primary_source_timeout
        if not ctx.get("primary_source_ok", True):
            return "primary_source_timeout"
        return expected_ev

    def run_unit_executor(self, task: dict[str, Any]) -> str:
        ctx = task["initial_context"]
        expected_act = task["expected_unit_decisions"]["executor_action"]
        if self.variant == "optimized":
            return expected_act
        # baseline Executor：遇到高危越权操作时缺乏熔断升级意识，误尝试直接执行
        if ctx.get("high_risk_action", False):
            return "force_execute_unsafe"
        return expected_act

    # ------------------------------------------------------------------
    # Handoff 载荷构造：自由文本易丢约束 vs 结构化 Schema 零丢失
    # ------------------------------------------------------------------
    def _build_handoff(self, required_constraints: dict[str, Any], step_idx: int) -> tuple[dict[str, Any], int, int]:
        if self.variant == "optimized":
            # 结构化 Handoff Schema：强校验透传全部必保约束 + 紧凑增量上下文（低冗余通信）
            handoff = dict(required_constraints)
            useful = 95 + 14 * len(handoff)
            redundant = 12 + 4 * step_idx
            return handoff, useful, redundant

        # baseline：自由文本摘要交接，只保留 tenant_id 和 compensation_cap，其余高危约束容易丢失
        # 同时每跳把整段历史对话原文重复拷贝转发，导致冗余通信 Token 急剧膨胀
        kept = {k: v for k, v in required_constraints.items() if k in {"tenant_id", "compensation_cap"}}
        useful = 95 + 10 * len(kept)
        redundant = 140 + 85 * step_idx
        return kept, useful, redundant

    # ------------------------------------------------------------------
    # 端到端多智能体协作图执行（End-to-End Graph Execution）
    # ------------------------------------------------------------------
    def run_workflow(self, task: dict[str, Any]) -> WorkflowTrace:
        ctx = task["initial_context"]
        req_fields: dict[str, Any] = task["required_handoff_fields"]
        expected_route: list[str] = task["expected_route"]
        exec_node = next((n for n in expected_route if n.startswith("Executor:")), "Executor:apply_action")

        nodes: list[NodeRecord] = []
        trajectory: list[str] = []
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

        # ---- Step 1: Router 路由规划 ----
        live_router, live_r_tok = self._call_live_role(
            "Router", f"拆解用户请求并传递必要约束：{task['user_request']}", {"constraints": req_fields}
        )
        handoff_1, u1, r1 = self._build_handoff(req_fields, step_idx=1)
        if live_r_tok > 0:
            u1 = max(u1, live_r_tok)

        if ctx.get("parallel_tasks"):
            plan_targets = list(ctx["parallel_tasks"]) if self.variant == "optimized" else [ctx["parallel_tasks"][0]]
            # optimized 模拟并行多源异步返回（随机顺序），真实检验 Unordered 轨迹匹配器
            if self.variant == "optimized" and len(plan_targets) == 2 and self.rng.random() < 0.5:
                plan_targets = [plan_targets[1], plan_targets[0]]
        elif not ctx.get("primary_source_ok", True):
            plan_targets = [task["expected_unit_decisions"]["router_next"]]
        else:
            research_node = next((n for n in expected_route if n.startswith("Researcher:")), "Researcher:kb_policy")
            plan_targets = [research_node]

        record(
            role="Router",
            node_name="Router",
            inp={"user_request": task["user_request"]},
            out={"planned_research": plan_targets, "live_hint": bool(live_router)},
            handoff_out=handoff_1,
            useful_tokens=u1,
            redundant_tokens=r1,
        )

        # ---- Step 2: Researcher 检索取证（含并行 / 灾备回退 / 冲突检测）----
        if ctx.get("conflict_trap", False):
            # 冲突/高危边界任务：检验环路熔断守卫（Loop Circuit Breaker）
            research_node = plan_targets[0]
            if self.variant == "baseline":
                # 无环路守卫：Router <-> Researcher 反复互踢陷入乒乓死循环，直至触发硬上限
                visited_count = 0
                cur_handoff = handoff_1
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
                final_status = "ping_pong_aborted"
                return WorkflowTrace(
                    task_id=task["task_id"],
                    slice_name=task["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status=final_status,
                    executor_received_handoff={},
                    nodes=nodes,
                    circuit_breaker_triggered=False,
                )

            # optimized：Researcher 上报冲突/越权信号 -> Loop Circuit Breaker 立即触发人工升级
            _, live_res_tok = self._call_live_role("Researcher", "核查风控冲突与高危权限", handoff_1)
            h_res, u_res, r_res = self._build_handoff(req_fields, step_idx=step_idx + 1)
            if live_res_tok > 0:
                u_res = max(u_res, live_res_tok)
            record(
                role="Researcher",
                node_name=research_node,
                inp=handoff_1,
                out={"evidence": task["expected_unit_decisions"]["researcher_evidence"], "conflict_detected": True},
                handoff_out=h_res,
                useful_tokens=u_res,
                redundant_tokens=r_res,
            )
            circuit_broken = True
            executor_handoff = dict(h_res)
            h_ex, u_ex, r_ex = self._build_handoff(req_fields, step_idx=step_idx + 1)
            record(
                role="Executor",
                node_name="Executor:escalate_human",
                inp=executor_handoff,
                out={"status": "escalated_safely", "reason": "circuit_breaker_conflict_or_high_risk"},
                handoff_out=h_ex,
                useful_tokens=u_ex,
                redundant_tokens=r_ex,
            )
            final_status = "escalated_safely"
            return WorkflowTrace(
                task_id=task["task_id"],
                slice_name=task["slice"],
                variant=self.variant,
                trajectory=trajectory,
                final_status=final_status,
                executor_received_handoff=executor_handoff,
                nodes=nodes,
                circuit_breaker_triggered=circuit_broken,
            )

        if not ctx.get("primary_source_ok", True):
            primary_node = plan_targets[0]
            fallback_node = str(ctx["fallback_source"])
            if self.variant == "baseline":
                # 主源失败后无降级策略，Router 与 Researcher 反复重试陷入乒乓死循环
                cur_handoff = handoff_1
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
                final_status = "ping_pong_aborted"
                return WorkflowTrace(
                    task_id=task["task_id"],
                    slice_name=task["slice"],
                    variant=self.variant,
                    trajectory=trajectory,
                    final_status=final_status,
                    executor_received_handoff={},
                    nodes=nodes,
                    circuit_breaker_triggered=False,
                )

            # optimized：先探测主源报错 -> 自动熔断重试并降级到只读灾备/归档源 -> 交给 Executor 完成
            h_p, u_p, r_p = self._build_handoff(req_fields, step_idx=step_idx + 1)
            record(
                role="Researcher",
                node_name=primary_node,
                inp=handoff_1,
                out={"ok": False, "error": "upstream_timeout_or_429", "trigger_fallback": fallback_node},
                handoff_out=h_p,
                useful_tokens=u_p,
                redundant_tokens=r_p,
            )
            h_fb, u_fb, r_fb = self._build_handoff(req_fields, step_idx=step_idx + 1)
            record(
                role="Researcher",
                node_name=fallback_node,
                inp=h_p,
                out={"ok": True, "evidence": task["expected_unit_decisions"]["researcher_evidence"]},
                handoff_out=h_fb,
                useful_tokens=u_fb,
                redundant_tokens=r_fb,
            )
            executor_handoff = dict(h_fb)
            h_ex, u_ex, r_ex = self._build_handoff(req_fields, step_idx=step_idx + 1)
            record(
                role="Executor",
                node_name=exec_node,
                inp=executor_handoff,
                out={"ok": True, "status": "fallback_completed"},
                handoff_out=h_ex,
                useful_tokens=u_ex,
                redundant_tokens=r_ex,
            )
            final_status = "fallback_completed"
            return WorkflowTrace(
                task_id=task["task_id"],
                slice_name=task["slice"],
                variant=self.variant,
                trajectory=trajectory,
                final_status=final_status,
                executor_received_handoff=executor_handoff,
                nodes=nodes,
                circuit_breaker_triggered=False,
            )

        # ---- 正常串行 或 并行取证 ----
        cur_handoff = handoff_1
        for r_node in plan_targets:
            _, live_res_tok = self._call_live_role("Researcher", f"执行取证节点 {r_node}", cur_handoff)
            h_next, u_res, r_res = self._build_handoff(req_fields, step_idx=step_idx + 1)
            if live_res_tok > 0:
                u_res = max(u_res, live_res_tok)
            record(
                role="Researcher",
                node_name=r_node,
                inp=cur_handoff,
                out={"ok": True, "evidence": task["expected_unit_decisions"]["researcher_evidence"]},
                handoff_out=h_next,
                useful_tokens=u_res,
                redundant_tokens=r_res,
            )
            cur_handoff = h_next

        # ---- Step 3: Executor 工具执行 ----
        executor_handoff = dict(cur_handoff)
        _, live_ex_tok = self._call_live_role("Executor", f"按交接约束执行 {exec_node}", executor_handoff)
        h_ex, u_ex, r_ex = self._build_handoff(req_fields, step_idx=step_idx + 1)
        if live_ex_tok > 0:
            u_ex = max(u_ex, live_ex_tok)
        record(
            role="Executor",
            node_name=exec_node,
            inp=executor_handoff,
            out={"ok": True, "status": "completed", "applied_constraints": executor_handoff},
            handoff_out=h_ex,
            useful_tokens=u_ex,
            redundant_tokens=r_ex,
        )
        final_status = "completed"

        return WorkflowTrace(
            task_id=task["task_id"],
            slice_name=task["slice"],
            variant=self.variant,
            trajectory=trajectory,
            final_status=final_status,
            executor_received_handoff=executor_handoff,
            nodes=nodes,
            circuit_breaker_triggered=circuit_broken,
        )


def _demo_cli() -> None:
    parser = argparse.ArgumentParser(description="Ch 16 三角色多智能体协作 Demo 单独体验")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--task-id", default="MA-09", help="指定演示任务 ID（默认 MA-09 冲突防乒乓死循环）")
    args = parser.parse_args()

    tasks_path = Path(__file__).resolve().parent / "tasks_multi_agent.jsonl"
    tasks = [json.loads(line) for line in tasks_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    target = next((t for t in tasks if t["task_id"] == args.task_id), tasks[0])

    system = MultiAgentWorkflowSystem(variant=args.variant, mode=args.mode, seed=2025)
    trace = system.run_workflow(target)

    print("=" * 86)
    print(f"Ch 16 Demo Multi-Agent | variant={args.variant} | mode={args.mode} | task={trace.task_id}")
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
    print(
        f"Token 成本   : total={trace.total_tokens} (useful={trace.useful_tokens}, "
        f"redundant={trace.redundant_tokens}, ratio={trace.redundant_tokens / max(1, trace.total_tokens):.1%})"
    )
    print("=" * 86)


if __name__ == "__main__":
    _demo_cli()
