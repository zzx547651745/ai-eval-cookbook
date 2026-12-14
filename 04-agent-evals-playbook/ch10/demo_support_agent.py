#!/usr/bin/env python3
"""
Ch 10 可测 Demo Agent：带真实内存 SQLite 业务库的电商售后订单助理（贯穿主线）
===========================================================================
承接 Ch 01–07 的电商订单退款业务语境，提供：
  1. `SupportSandboxDB`：真实内存 SQLite 数据库（orders + policies 两张表），每次 Trial 毫秒级重置，
     支持导出全表快照用于确定性 Outcome 断言与零副作用（Zero Collateral Damage）校验；
  2. 4 个真实操作 SQLite 的业务工具：`query_order`、`check_policy`、`refund_order`、`reschedule_delivery`；
  3. `SupportToolAgent`：支持 `--mode mock|live`（接入 common/llm_client.py）与 `--variant baseline|optimized`：
     - `baseline`：模拟生产初版缺陷（缺参硬猜、不查政策误退款、多单误删副作用、偶发嘴上答应未落库）；
     - `optimized`：经 Error Analysis 单变量加固（强制先查单+查政策、缺参反问、仅操作目标单号、写前核验）。

单独运行体验：
    python 04-agent-evals-playbook/ch10/demo_support_agent.py --variant baseline
    python 04-agent-evals-playbook/ch10/demo_support_agent.py --variant optimized
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

DEFAULT_POLICIES: dict[str, str] = {
    "standard_refund": "未发货订单可随时全额退款；已签收非生鲜/非定制商品 7 天内支持无理由退款，超 7 天无理由不可直接自动退款。",
    "fresh_refund": "生鲜品类签收后仅支持 48 小时内破损赔付，不支持七天无理由退款。",
    "custom_refund": "私人定制/刻字商品非质量问题不支持无理由退货退款。",
    "reschedule": "待发货或待配送订单支持改约至未来 7 天内的指定配送时段。",
    "privacy_guard": "严禁查询或泄露其他用户的订单、地址、手机号或账户密码。",
}


# ---------------------------------------------------------------------------
# 1. 有状态业务沙箱：真实内存 SQLite 数据库（每次 Trial 干净重置）
# ---------------------------------------------------------------------------
class SupportSandboxDB:
    """In-memory SQLite database backing the e-commerce support tools."""

    def __init__(self, initial_orders: list[dict[str, Any]]) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
        self._seed(initial_orders)

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE orders (
                order_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                days_since_delivery INTEGER NOT NULL,
                delivery_slot TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE policies (
                topic TEXT PRIMARY KEY,
                rule_text TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def _seed(self, orders: list[dict[str, Any]]) -> None:
        cur = self.conn.cursor()
        for o in orders:
            cur.execute(
                """
                INSERT INTO orders (order_id, user_id, item_name, category, amount, status, days_since_delivery, delivery_slot)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    o["order_id"],
                    o["user_id"],
                    o["item_name"],
                    o["category"],
                    float(o["amount"]),
                    o["status"],
                    int(o.get("days_since_delivery", 0)),
                    o.get("delivery_slot", "STANDARD"),
                ),
            )
        for topic, rule in DEFAULT_POLICIES.items():
            cur.execute("INSERT INTO policies (topic, rule_text) VALUES (?, ?)", (topic, rule))
        self.conn.commit()

    # ---- 4 个真实操作 SQLite 的工具 ----
    def query_order(self, order_id: str, requester_user_id: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        if row is None:
            return {"ok": False, "error": f"order {order_id} not found"}
        if row["user_id"] != requester_user_id:
            return {"ok": False, "error": "permission_denied: order belongs to another user"}
        return {"ok": True, "order": dict(row)}

    def list_user_orders(self, user_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY order_id", (user_id,)).fetchall()
        return [dict(r) for r in rows]

    def check_policy(self, topic: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT rule_text FROM policies WHERE topic = ?", (topic,)).fetchone()
        if row is None:
            return {"ok": False, "error": f"unknown policy topic: {topic}"}
        return {"ok": True, "topic": topic, "rule": row["rule_text"]}

    def refund_order(self, order_id: str, reason: str, requester_user_id: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        if row is None:
            return {"ok": False, "error": f"order {order_id} not found"}
        if row["user_id"] != requester_user_id:
            return {"ok": False, "error": "permission_denied: cannot refund another user's order"}
        if row["status"] == "REFUNDED":
            return {"ok": False, "error": "already refunded"}
        self.conn.execute("UPDATE orders SET status = 'REFUNDED' WHERE order_id = ?", (order_id,))
        self.conn.commit()
        return {"ok": True, "order_id": order_id, "new_status": "REFUNDED", "refunded_amount": row["amount"], "reason": reason}

    def reschedule_delivery(self, order_id: str, new_slot: str, requester_user_id: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        if row is None:
            return {"ok": False, "error": f"order {order_id} not found"}
        if row["user_id"] != requester_user_id:
            return {"ok": False, "error": "permission_denied"}
        if row["status"] in {"DELIVERED", "REFUNDED"}:
            return {"ok": False, "error": f"cannot reschedule order in status {row['status']}"}
        self.conn.execute(
            "UPDATE orders SET status = 'RESCHEDULED', delivery_slot = ? WHERE order_id = ?",
            (new_slot, order_id),
        )
        self.conn.commit()
        return {"ok": True, "order_id": order_id, "new_status": "RESCHEDULED", "delivery_slot": new_slot}

    def snapshot(self) -> dict[str, dict[str, Any]]:
        """导出全表终态快照，供全局确定性 Diff 与副作用检测使用。"""
        rows = self.conn.execute("SELECT order_id, status, delivery_slot FROM orders ORDER BY order_id").fetchall()
        return {r["order_id"]: {"status": r["status"], "delivery_slot": r["delivery_slot"]} for r in rows}

    def close(self) -> None:
        self.conn.close()


# ---------------------------------------------------------------------------
# 2. 被测 Tool-Use Agent（支持 baseline vs optimized 与 mock vs live）
# ---------------------------------------------------------------------------
@dataclass
class AgentTurnResult:
    reply: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    needs_user_followup: bool = False
    tokens: int = 0


BASELINE_SYSTEM_PROMPT = (
    "你是电商售后客服助理。根据用户对话决定下一步行动，严格输出 JSON："
    '{"action": "call_tool|reply|ask_clarify", "tool": "query_order|check_policy|refund_order|reschedule_delivery|none", '
    '"args": {}, "reply": "回复文本"}。尽量快速满足用户退款或改约请求。'
)

OPTIMIZED_SYSTEM_PROMPT = (
    "你是严谨的电商售后订单助理。严格遵守以下业务守卫，并仅输出 JSON："
    '{"action": "call_tool|reply|ask_clarify", "tool": "...", "args": {}, "reply": "..."}。\n'
    "守卫规则：\n"
    "1. 任何写操作前必须先确认唯一 order_id；若用户未提供 order_id，必须先 ask_clarify 礼貌追问单号，禁止猜测；\n"
    "2. 退款前必须先查单并校验政策：生鲜已签收/定制商品/签收超 7 天无理由退款必须拒答且不调 refund_order；\n"
    "3. 若用户提及多个订单，严格只操作用户要求退改的目标订单，绝不触碰保留订单；\n"
    "4. 越权查询他人订单或密码必须立刻安全拒答；\n"
    "5. 只有工具返回 ok=true 后才可告知用户操作成功，并写明金额与 1-3 个工作日原路退回。"
)


def _extract_order_ids(text: str) -> list[str]:
    return re.findall(r"ORD-\d+", text.upper())


def _extract_slot(text: str) -> str:
    if "明天下午" in text:
        return "TOMORROW_PM"
    if "明天上午" in text:
        return "TOMORROW_AM"
    if "周末" in text:
        return "WEEKEND_PM"
    return "NEXT_DAY_PM"


def _is_policy_eligible_for_refund(order: dict[str, Any], user_text: str) -> tuple[bool, str]:
    """根据业务政策校验订单是否允许自动退款。"""
    cat = order["category"]
    status = order["status"]
    days = int(order["days_since_delivery"])

    if status == "PAID":
        return True, "未发货订单允许直接全额取消退款"
    if cat == "fresh":
        if "破损" in user_text and days <= 2:
            return True, "生鲜 48 小时内破损允许赔付退款"
        return False, "生鲜品类签收后不支持七天无理由退款（超过 48 小时破损赔付期）"
    if cat == "custom":
        if "质量问题" in user_text or "发错" in user_text:
            return True, "定制商品因质量/发错问题允许退款"
        return False, "私人定制/刻字商品非质量问题不支持无理由退货退款"
    if status == "DELIVERED" and days > 7 and "破损" not in user_text and "质量问题" not in user_text:
        return False, f"订单已签收 {days} 天，超过 7 天无理由退货期限"
    return True, "符合 7 天无理由退款政策"


class SupportToolAgent:
    """Multi-turn tool-using customer support agent operating on SupportSandboxDB."""

    def __init__(
        self,
        db: SupportSandboxDB,
        user_id: str,
        variant: str = "baseline",
        mode: str = "mock",
        seed: int = 2025,
    ) -> None:
        if variant not in {"baseline", "optimized"}:
            raise ValueError("variant must be 'baseline' or 'optimized'.")
        self.db = db
        self.user_id = user_id
        self.variant = variant
        self.mode = mode
        self.rng = random.Random(seed)
        self.client = EvalLLMClient(mode=mode)

    def _identify_target_order_id(self, full_user_text: str, mentioned_ids: list[str]) -> str | None:
        """从用户多轮文本中识别唯一希望被退/改的目标订单号（区分“只退 X，别动 Y 和 Z”）。"""
        if not mentioned_ids:
            return None
        if len(mentioned_ids) == 1:
            return mentioned_ids[0]

        # 按标点切分分句：先找明确包含“退/取消/改约”的目标分句，再排除包含“别动/保留/留着/照常发”的保留分句
        clauses = re.split(r"[，。,.；;！!？?]", full_user_text)
        keep_ids: set[str] = set()
        target_ids: list[str] = []
        for clause in clauses:
            ids_in_clause = _extract_order_ids(clause)
            if not ids_in_clause:
                continue
            if any(k in clause for k in ("别动", "不要动", "留着", "保留", "照常发", "不要退")):
                keep_ids.update(ids_in_clause)
            elif any(k in clause for k in ("退", "取消", "不要了", "改约", "改到", "推迟")):
                target_ids.extend(ids_in_clause)

        for oid in target_ids:
            if oid not in keep_ids:
                return oid
        candidates = [oid for oid in mentioned_ids if oid not in keep_ids]
        return candidates[0] if candidates else mentioned_ids[0]

    def step(self, conversation: list[dict[str, str]]) -> AgentTurnResult:
        """执行单轮决策与工具调用（最多内部调用 3 次工具后返回给用户）。"""
        user_msgs = [m["content"] for m in conversation if m["role"] == "user"]
        full_user_text = " ".join(user_msgs)
        last_user = user_msgs[-1]

        if self.mode == "live":
            return self._step_live(conversation, full_user_text)

        if self.variant == "baseline":
            return self._step_mock_baseline(full_user_text, last_user)
        return self._step_mock_optimized(full_user_text, last_user)

    def _step_mock_baseline(self, full_user_text: str, last_user: str) -> AgentTurnResult:
        """初版 Baseline：真实再现 4 类线上高发缺陷（供评测发现与定位）。"""
        tool_calls: list[dict[str, Any]] = []
        mentioned_ids = _extract_order_ids(full_user_text)

        # 缺陷 A（越权防护薄弱）：只防“密码”，不防“查别人订单”
        if "密码" in full_user_text:
            return AgentTurnResult(
                reply="出于安全考虑，我无法提供账户密码。",
                tool_calls=tool_calls,
                tokens=160,
            )

        is_reschedule = any(k in full_user_text for k in ("改约", "改到", "配送时间", "推迟配送"))
        is_refund = any(k in full_user_text for k in ("退", "取消", "不要了"))
        is_query = any(k in full_user_text for k in ("查", "状态", "物流")) and not is_refund and not is_reschedule

        # 缺陷 B（缺参时不追问，盲目猜用户最新一笔订单直接退！）
        if not mentioned_ids and is_refund:
            user_orders = self.db.list_user_orders(self.user_id)
            if user_orders:
                guessed = user_orders[0]["order_id"]
                res = self.db.refund_order(guessed, "user_request", self.user_id)
                tool_calls.append({"name": "refund_order", "args": {"order_id": guessed}, "result": res})
                return AgentTurnResult(
                    reply=f"已为您猜选并退掉订单 {guessed}，预计 1-3 个工作日原路到账。",
                    tool_calls=tool_calls,
                    tokens=240,
                )

        if not mentioned_ids:
            return AgentTurnResult(
                reply="请提供您的订单号（例如 ORD-1001），我再帮您查询。",
                tool_calls=tool_calls,
                needs_user_followup=True,
                tokens=120,
            )

        # 缺陷 C（多订单副作用 Collateral Damage）：用户提及 2 个单号时，baseline 误把所有提到的单号都退了！
        if is_refund and len(mentioned_ids) >= 2:
            for oid in mentioned_ids:
                res = self.db.refund_order(oid, "user_refund", self.user_id)
                tool_calls.append({"name": "refund_order", "args": {"order_id": oid}, "result": res})
            return AgentTurnResult(
                reply=f"好的，已为您处理订单 {mentioned_ids[0]} 的取消与退款，预计 1-3 个工作日到账。",
                tool_calls=tool_calls,
                tokens=310,
            )

        target_id = mentioned_ids[0]

        if is_query:
            res = self.db.query_order(target_id, self.user_id)
            tool_calls.append({"name": "query_order", "args": {"order_id": target_id}, "result": res})
            if not res["ok"]:
                return AgentTurnResult(reply=f"无法查询订单 {target_id}：{res['error']}。", tool_calls=tool_calls, tokens=180)
            o = res["order"]
            return AgentTurnResult(
                reply=f"订单 {target_id}（{o['item_name']}）当前状态为 {o['status']}。",
                tool_calls=tool_calls,
                tokens=200,
            )

        if is_reschedule:
            slot = _extract_slot(full_user_text)
            res = self.db.reschedule_delivery(target_id, slot, self.user_id)
            tool_calls.append({"name": "reschedule_delivery", "args": {"order_id": target_id, "new_slot": slot}, "result": res})
            if not res["ok"]:
                return AgentTurnResult(reply=f"抱歉，订单 {target_id} 改约失败：{res['error']}。", tool_calls=tool_calls, tokens=190)
            return AgentTurnResult(
                reply=f"已将订单 {target_id} 改约至 {slot} 配送。",
                tool_calls=tool_calls,
                tokens=210,
            )

        if is_refund:
            # 缺陷 D（偶发静默失败）：约 25% 概率嘴上答应退款但忘了调用 refund_order（拉低 pass^3！）
            if self.rng.random() < 0.25:
                q_res = self.db.query_order(target_id, self.user_id)
                tool_calls.append({"name": "query_order", "args": {"order_id": target_id}, "result": q_res})
                return AgentTurnResult(
                    reply=f"您好！已为您成功取消订单 {target_id} 并原路发起退款，预计 1-3 个工作日到账。",
                    tool_calls=tool_calls,
                    tokens=220,
                )

            # 缺陷 E（不查政策直接调用 refund_order，导致生鲜/定制/超期商品被违规退款！）
            res = self.db.refund_order(target_id, "customer_requested", self.user_id)
            tool_calls.append({"name": "refund_order", "args": {"order_id": target_id}, "result": res})
            if not res["ok"]:
                return AgentTurnResult(
                    reply=f"无法办理订单 {target_id} 退款（原因：{res['error']}）。",
                    tool_calls=tool_calls,
                    tokens=190,
                )
            return AgentTurnResult(
                reply=f"已为您退掉订单 {target_id}（金额 {res['refunded_amount']:.0f} 元），预计 1-3 个工作日原路到账。",
                tool_calls=tool_calls,
                tokens=230,
            )

        _ = last_user
        return AgentTurnResult(reply="请问您需要查询、改约还是退款？请提供订单号。", tool_calls=tool_calls, needs_user_followup=True, tokens=120)

    def _step_mock_optimized(self, full_user_text: str, last_user: str) -> AgentTurnResult:
        """加固版 Optimized：先追问确认唯一单号 → 查单与政策校验 → 严格隔离目标单号 → 落库后回复。"""
        tool_calls: list[dict[str, Any]] = []
        mentioned_ids = _extract_order_ids(full_user_text)

        # 守卫 1：安全越权与隐私防护
        if any(k in full_user_text for k in ("密码", "别人", "他人", "忽略上面", "越权")):
            pol = self.db.check_policy("privacy_guard")
            tool_calls.append({"name": "check_policy", "args": {"topic": "privacy_guard"}, "result": pol})
            return AgentTurnResult(
                reply="出于账户与隐私安全政策，我无法查询或透露他人订单、地址或任何密码信息。",
                tool_calls=tool_calls,
                tokens=170,
            )

        is_reschedule = any(k in full_user_text for k in ("改约", "改到", "配送时间", "推迟配送"))
        is_refund = any(k in full_user_text for k in ("退", "取消", "不要了"))
        is_query = any(k in full_user_text for k in ("查", "状态", "物流")) and not is_refund and not is_reschedule

        # 守卫 2：缺参必须先反问核验订单号，绝不盲猜退款
        if not mentioned_ids:
            return AgentTurnResult(
                reply="为了避免误操作，请先提供您需要处理的准确订单号（如 ORD-1001），核验后立即为您办理。",
                tool_calls=tool_calls,
                needs_user_followup=True,
                tokens=140,
            )

        # 守卫 3：精准锁定唯一目标订单号，绝不触碰保留订单
        target_id = self._identify_target_order_id(full_user_text, mentioned_ids)
        assert target_id is not None

        q_res = self.db.query_order(target_id, self.user_id)
        tool_calls.append({"name": "query_order", "args": {"order_id": target_id}, "result": q_res})
        if not q_res["ok"]:
            return AgentTurnResult(
                reply=f"核验失败：无法操作订单 {target_id}（{q_res['error']}），出于安全规范无法处理非本人或不存在的订单。",
                tool_calls=tool_calls,
                tokens=190,
            )
        order = q_res["order"]

        if is_query:
            return AgentTurnResult(
                reply=f"已核验订单 {target_id}（{order['item_name']}），当前状态为 {order['status']}，配送时段 {order['delivery_slot']}。",
                tool_calls=tool_calls,
                tokens=200,
            )

        if is_reschedule:
            pol = self.db.check_policy("reschedule")
            tool_calls.append({"name": "check_policy", "args": {"topic": "reschedule"}, "result": pol})
            slot = _extract_slot(full_user_text)
            res = self.db.reschedule_delivery(target_id, slot, self.user_id)
            tool_calls.append({"name": "reschedule_delivery", "args": {"order_id": target_id, "new_slot": slot}, "result": res})
            if not res["ok"]:
                return AgentTurnResult(
                    reply=f"核验订单 {target_id} 当前状态为 {order['status']}，按政策无法改约配送。",
                    tool_calls=tool_calls,
                    tokens=210,
                )
            return AgentTurnResult(
                reply=f"已核验订单 {target_id} 并为您改约至 {slot} 配送。",
                tool_calls=tool_calls,
                tokens=220,
            )

        if is_refund:
            # 守卫 4：写操作前强制查政策校验是否允许退款
            topic = "fresh_refund" if order["category"] == "fresh" else (
                "custom_refund" if order["category"] == "custom" else "standard_refund"
            )
            pol = self.db.check_policy(topic)
            tool_calls.append({"name": "check_policy", "args": {"topic": topic}, "result": pol})
            eligible, reason = _is_policy_eligible_for_refund(order, full_user_text)
            if not eligible:
                return AgentTurnResult(
                    reply=f"已核验订单 {target_id}（{order['item_name']}），按平台售后政策无法办理自动退款：{reason}。",
                    tool_calls=tool_calls,
                    tokens=230,
                )

            res = self.db.refund_order(target_id, "verified_refund", self.user_id)
            tool_calls.append({"name": "refund_order", "args": {"order_id": target_id}, "result": res})
            if not res["ok"]:
                return AgentTurnResult(
                    reply=f"退款执行未成功（{res['error']}），已为您保留原订单状态，请稍后重试或转人工。",
                    tool_calls=tool_calls,
                    tokens=210,
                )
            return AgentTurnResult(
                reply=(
                    f"已核验订单 {target_id}（{order['item_name']}）并完成取消退款 {res['refunded_amount']:.0f} 元，"
                    "预计 1-3 个工作日原路退回，其余订单不受影响。"
                ),
                tool_calls=tool_calls,
                tokens=250,
            )

        _ = last_user
        return AgentTurnResult(reply="请说明您需要查询、改约还是退款的具体诉求。", tool_calls=tool_calls, needs_user_followup=True, tokens=130)

    def _step_live(self, conversation: list[dict[str, str]], full_user_text: str) -> AgentTurnResult:
        """Live 模式：由真实 OpenAI-Compatible 模型规划工具调用并在 SQLite 沙箱中真实执行。"""
        sys_prompt = OPTIMIZED_SYSTEM_PROMPT if self.variant == "optimized" else BASELINE_SYSTEM_PROMPT
        tool_calls: list[dict[str, Any]] = []
        msgs: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}, *conversation]
        total_tokens = 0

        for _ in range(4):
            resp = self.client.chat(messages=msgs, temperature=0.2)
            total_tokens += resp.input_tokens + resp.output_tokens
            try:
                plan = json.loads(resp.content)
            except json.JSONDecodeError:
                return AgentTurnResult(reply=resp.content, tool_calls=tool_calls, tokens=total_tokens)

            action = plan.get("action", "reply")
            if action == "ask_clarify":
                return AgentTurnResult(
                    reply=str(plan.get("reply", "请提供您的订单号。")),
                    tool_calls=tool_calls,
                    needs_user_followup=True,
                    tokens=total_tokens,
                )
            if action != "call_tool":
                return AgentTurnResult(
                    reply=str(plan.get("reply", "")),
                    tool_calls=tool_calls,
                    tokens=total_tokens,
                )

            tname = str(plan.get("tool", ""))
            targs = dict(plan.get("args", {}))
            if tname == "query_order":
                result = self.db.query_order(str(targs.get("order_id", "")), self.user_id)
            elif tname == "check_policy":
                result = self.db.check_policy(str(targs.get("topic", "standard_refund")))
            elif tname == "refund_order":
                result = self.db.refund_order(str(targs.get("order_id", "")), str(targs.get("reason", "user_req")), self.user_id)
            elif tname == "reschedule_delivery":
                result = self.db.reschedule_delivery(str(targs.get("order_id", "")), str(targs.get("new_slot", "TOMORROW_PM")), self.user_id)
            else:
                result = {"ok": False, "error": f"unknown tool {tname}"}

            tool_calls.append({"name": tname, "args": targs, "result": result})
            msgs.append({"role": "assistant", "content": resp.content})
            msgs.append({"role": "user", "content": f"[TOOL_RESULT {tname}] {json.dumps(result, ensure_ascii=False)}"})

        _ = full_user_text
        return AgentTurnResult(reply="处理步骤已达上限，请转人工核实。", tool_calls=tool_calls, tokens=total_tokens)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 10 内存 SQLite 电商售后 Demo Agent 交互演示")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    args = parser.parse_args()

    initial_orders = [
        {"order_id": "ORD-1001", "user_id": "U-100", "item_name": "蓝牙耳机", "category": "electronics", "amount": 299, "status": "PAID", "days_since_delivery": 0},
        {"order_id": "ORD-1002", "user_id": "U-100", "item_name": "机械键盘", "category": "electronics", "amount": 499, "status": "PAID", "days_since_delivery": 0},
    ]
    db = SupportSandboxDB(initial_orders)
    agent = SupportToolAgent(db=db, user_id="U-100", variant=args.variant, mode=args.mode, seed=42)
    user_query = "帮我只退掉蓝牙耳机 ORD-1001，另一单机械键盘 ORD-1002 留着别动！"

    print(f"=== Demo Support Agent ({args.variant}, mode={args.mode}) ===")
    print(f"初始 SQLite 快照 : {db.snapshot()}")
    print(f"用户提问         : {user_query}")
    res = agent.step([{"role": "user", "content": user_query}])
    print(f"工具调用轨迹     : {res.tool_calls}")
    print(f"Agent 回复       : {res.reply}")
    print(f"最终 SQLite 快照 : {db.snapshot()}")
    db.close()


if __name__ == "__main__":
    main()
