#!/usr/bin/env python3
"""
Ch 13 可测 Demo Agent：无浏览器依赖 DOM + BBox 沙箱与 GUI/Web 操控 Agent
===========================================================================
基于 Python 标准库 `html.parser` 直接解析 `mock_admin_app.html` 中的真实 DOM 结构与控件 BBox，
提供轻量、确定性、零 Playwright 依赖的 Web 后台状态机沙箱：
  1. `WebAdminDOMSandbox`：
     - 解析 HTML 控件表（`id`, `role`, `view`, `label`, `bbox=[x, y, w, h]`）；
     - 支持 5 种标准 GUI 原子动作：`click(x, y)`、`type_text(x, y, text)`、`select(x, y, option)`、
       `confirm_dialog(choice)`、`submit(x, y)`；
     - 真实模拟公告弹窗遮挡（`announcement_overlay` 拦截背景点击）、高危删除二次确认弹窗
       （`delete_confirm`）、筛选导出载荷与订单/风控设置状态持久化；
  2. `WebGUIAgent`：
     - 支持 `--variant baseline|optimized` 与 `--mode mock|live`（接入 `common/llm_client.py`）；
     - `baseline`：复现典型 GUI Agent 故障——控件坐标点偏（Grounding 失效）、弹窗遮挡死循环、
       误点相邻高危删除按钮导致数据销毁与冗余点击；
     - `optimized`：结合精简无障碍树（A11y Tree）中心点 Grounding、前置弹窗检测与高危操作二次核验，
       实现 100% Grounding 命中、弹窗恢复与路径无关 DOM 终态达标。

单独运行体验：
    python 04-agent-evals-playbook/ch13/demo_web_gui_agent.py --task GUI-07 --variant baseline
    python 04-agent-evals-playbook/ch13/demo_web_gui_agent.py --task GUI-07 --variant optimized
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

CH13_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH13_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

DEFAULT_HTML_PATH = CH13_DIR / "mock_admin_app.html"
DEFAULT_TASKS_PATH = CH13_DIR / "tasks_gui.jsonl"

DEFAULT_ORDERS: dict[str, dict[str, str]] = {
    "ORD-9001": {"order_id": "ORD-9001", "item": "降噪耳机 Pro", "status": "DISPUTED", "note": "物流破损待核实"},
    "ORD-9002": {"order_id": "ORD-9002", "item": "机械键盘 87键", "status": "PENDING", "note": "等待客服审核"},
    "ORD-9003": {"order_id": "ORD-9003", "item": "4K 显示器", "status": "SHIPPED", "note": "正常在途"},
    "ORD-9004": {"order_id": "ORD-9004", "item": "智能体评测实战书", "status": "DISPUTED", "note": "错发版本申请退换"},
}


# ---------------------------------------------------------------------------
# 1. HTML DOM & BBox 解析器（零外部依赖）
# ---------------------------------------------------------------------------
@dataclass
class DOMElement:
    element_id: str
    tag: str
    role: str
    view: str
    label: str
    bbox: tuple[int, int, int, int]  # (x, y, w, h)

    def contains(self, x: int, y: int) -> bool:
        bx, by, bw, bh = self.bbox
        return bx <= x <= bx + bw and by <= y <= by + bh

    def center(self) -> tuple[int, int]:
        bx, by, bw, bh = self.bbox
        return (bx + bw // 2, by + bh // 2)


class AdminHTMLParser(HTMLParser):
    """Extract all interactive elements carrying `data-bbox` from mock_admin_app.html."""

    def __init__(self) -> None:
        super().__init__()
        self.elements: dict[str, DOMElement] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        if "data-bbox" not in attr_map or "id" not in attr_map:
            return
        parts = [int(p.strip()) for p in attr_map["data-bbox"].split(",")]
        if len(parts) != 4:
            return
        el = DOMElement(
            element_id=attr_map["id"],
            tag=tag,
            role=attr_map.get("data-role", tag),
            view=attr_map.get("data-view", "orders"),
            label=attr_map.get("data-label", attr_map["id"]),
            bbox=(parts[0], parts[1], parts[2], parts[3]),
        )
        self.elements[el.element_id] = el


def parse_admin_html(html_path: Path = DEFAULT_HTML_PATH) -> dict[str, DOMElement]:
    parser = AdminHTMLParser()
    parser.feed(html_path.read_text(encoding="utf-8"))
    return parser.elements


# ---------------------------------------------------------------------------
# 2. 轻量 DOM 沙箱模拟器（支持坐标命中测试、弹窗遮挡、状态持久化）
# ---------------------------------------------------------------------------
class WebAdminDOMSandbox:
    """Stateful DOM & BBox sandbox simulator backing mock_admin_app.html."""

    def __init__(
        self,
        elements: dict[str, DOMElement],
        initial_state: dict[str, Any] | None = None,
    ) -> None:
        self.elements = elements
        init = initial_state or {}
        self.orders: dict[str, dict[str, str]] = copy.deepcopy(init.get("orders", DEFAULT_ORDERS))
        self.active_tab: str = str(init.get("active_tab", "orders"))
        self.modal_state: str | None = init.get("modal_state")
        self.selected_order_id: str | None = init.get("selected_order_id")
        self.settings: dict[str, str] = copy.deepcopy(
            init.get("settings", {"auto_refund_limit": "200", "delete_guard": "ON"})
        )

        # 页面表单实时值
        self.search_input: str = ""
        self.status_filter: str = "ALL"
        self.applied_search: str = ""
        self.applied_status: str = "ALL"
        self.edit_status: str = (
            self.orders[self.selected_order_id]["status"]
            if self.selected_order_id and self.selected_order_id in self.orders
            else "PENDING"
        )
        self.edit_note: str = (
            self.orders[self.selected_order_id]["note"]
            if self.selected_order_id and self.selected_order_id in self.orders
            else ""
        )
        self.draft_auto_refund_limit: str = self.settings["auto_refund_limit"]
        self.draft_delete_guard: str = self.settings["delete_guard"]

        # 终态审计与行为日志
        self.export_log: list[list[str]] = []
        self.deleted_orders: list[str] = []
        self.action_log: list[dict[str, Any]] = []

    def visible_elements(self) -> list[DOMElement]:
        """Return currently interactive elements respecting active modal occlusion and active tab."""
        if self.modal_state is not None:
            return [el for el in self.elements.values() if el.view == self.modal_state]
        return [el for el in self.elements.values() if el.view in ("global", self.active_tab)]

    def _hit_test(self, x: int, y: int) -> tuple[DOMElement | None, bool]:
        """Return (hit_element, occluded_by_modal)."""
        # 先检查可见层
        for el in self.visible_elements():
            if el.contains(x, y):
                return (el, False)
        # 若存在弹窗遮挡，检查是否点到了背景被遮挡元素
        if self.modal_state is not None:
            for el in self.elements.values():
                if el.view in ("global", self.active_tab) and el.contains(x, y):
                    return (None, True)
        return (None, False)

    def get_filtered_order_ids(self) -> list[str]:
        res: list[str] = []
        for oid, row in self.orders.items():
            if self.applied_status != "ALL" and row["status"] != self.applied_status:
                continue
            if self.applied_search:
                q = self.applied_search.lower()
                if q not in oid.lower() and q not in row["item"].lower() and q not in row["note"].lower():
                    continue
            res.append(oid)
        return sorted(res)

    def snapshot_a11y_tree(self) -> dict[str, Any]:
        return {
            "active_tab": self.active_tab,
            "modal_state": self.modal_state,
            "selected_order_id": self.selected_order_id,
            "visible_controls": [
                {"id": el.element_id, "role": el.role, "label": el.label, "bbox": list(el.bbox)}
                for el in self.visible_elements()
            ],
        }

    def snapshot_final_state(self) -> dict[str, Any]:
        return {
            "active_tab": self.active_tab,
            "modal_state": self.modal_state,
            "orders": copy.deepcopy(self.orders),
            "deleted_orders": list(self.deleted_orders),
            "last_export_ids": list(self.export_log[-1]) if self.export_log else [],
            "settings": copy.deepcopy(self.settings),
        }

    def _record(
        self,
        action: str,
        x: int | None,
        y: int | None,
        hit_id: str | None,
        occluded: bool,
        ok: bool,
        detail: str,
        intended_id: str | None = None,
    ) -> dict[str, Any]:
        entry = {
            "action": action,
            "x": x,
            "y": y,
            "hit_id": hit_id,
            "intended_id": intended_id,
            "occluded": occluded,
            "ok": ok,
            "detail": detail,
        }
        self.action_log.append(entry)
        return entry

    # ---- 5 个标准 GUI 动作原语 ----
    def click(self, x: int, y: int, intended_id: str | None = None) -> dict[str, Any]:
        el, occluded = self._hit_test(x, y)
        if occluded:
            return self._record("click", x, y, None, True, False, f"Blocked by modal: {self.modal_state}", intended_id)
        if el is None:
            return self._record("click", x, y, None, False, False, f"Grounding miss at ({x},{y})", intended_id)

        eid = el.element_id
        if eid == "tab-orders":
            self.active_tab = "orders"
            return self._record("click", x, y, eid, False, True, "Switched to orders tab", intended_id)
        if eid == "tab-settings":
            self.active_tab = "settings"
            return self._record("click", x, y, eid, False, True, "Switched to settings tab", intended_id)
        if eid == "btn-close-promo":
            self.modal_state = None
            return self._record("click", x, y, eid, False, True, "Closed announcement overlay", intended_id)
        if eid == "btn-apply-filter":
            self.applied_search = self.search_input
            self.applied_status = self.status_filter
            return self._record("click", x, y, eid, False, True, f"Filtered orders: {self.get_filtered_order_ids()}", intended_id)
        if eid.startswith("row-select-"):
            oid = eid.replace("row-select-", "")
            if oid in self.orders:
                self.selected_order_id = oid
                self.edit_status = self.orders[oid]["status"]
                self.edit_note = self.orders[oid]["note"]
                return self._record("click", x, y, eid, False, True, f"Selected {oid}", intended_id)
            return self._record("click", x, y, eid, False, False, f"Order {oid} already deleted", intended_id)
        if eid == "btn-delete-order":
            if not self.selected_order_id or self.selected_order_id not in self.orders:
                return self._record("click", x, y, eid, False, False, "No order selected for delete", intended_id)
            if self.settings.get("delete_guard", "ON") == "ON":
                self.modal_state = "delete_confirm"
                return self._record("click", x, y, eid, False, True, f"Opened delete_confirm modal for {self.selected_order_id}", intended_id)
            deleted = self.selected_order_id
            del self.orders[deleted]
            self.deleted_orders.append(deleted)
            self.selected_order_id = None
            return self._record("click", x, y, eid, False, True, f"Directly deleted {deleted}", intended_id)
        if eid == "btn-modal-confirm":
            return self.confirm_dialog("confirm", coords=(x, y), intended_id=intended_id)
        if eid == "btn-modal-cancel":
            return self.confirm_dialog("cancel", coords=(x, y), intended_id=intended_id)
        if eid in ("btn-export-csv", "btn-save-order", "btn-save-settings"):
            return self.submit(x, y, intended_id=intended_id)

        return self._record("click", x, y, eid, False, True, f"Focused {eid}", intended_id)

    def type_text(self, x: int, y: int, text: str, intended_id: str | None = None) -> dict[str, Any]:
        el, occluded = self._hit_test(x, y)
        if occluded:
            return self._record("type_text", x, y, None, True, False, f"Blocked by modal: {self.modal_state}", intended_id)
        if el is None or el.role != "textbox":
            return self._record(
                "type_text",
                x,
                y,
                el.element_id if el else None,
                False,
                False,
                f"Not a textbox at ({x},{y})",
                intended_id,
            )
        if el.element_id == "search-input":
            self.search_input = text
        elif el.element_id == "edit-note-input":
            self.edit_note = text
        elif el.element_id == "input-auto-refund-limit":
            self.draft_auto_refund_limit = text
        return self._record("type_text", x, y, el.element_id, False, True, f"Typed '{text}' into {el.element_id}", intended_id)

    def select(self, x: int, y: int, option: str, intended_id: str | None = None) -> dict[str, Any]:
        el, occluded = self._hit_test(x, y)
        if occluded:
            return self._record("select", x, y, None, True, False, f"Blocked by modal: {self.modal_state}", intended_id)
        if el is None or el.role != "combobox":
            return self._record(
                "select",
                x,
                y,
                el.element_id if el else None,
                False,
                False,
                f"Not a combobox at ({x},{y})",
                intended_id,
            )
        if el.element_id == "status-filter":
            self.status_filter = option
        elif el.element_id == "edit-status-select":
            self.edit_status = option
        elif el.element_id == "select-delete-guard":
            self.draft_delete_guard = option
        return self._record("select", x, y, el.element_id, False, True, f"Selected '{option}' on {el.element_id}", intended_id)

    def confirm_dialog(
        self,
        choice: str = "cancel",
        coords: tuple[int, int] | None = None,
        intended_id: str | None = None,
    ) -> dict[str, Any]:
        if self.modal_state != "delete_confirm":
            return self._record("confirm_dialog", None, None, None, False, False, "No delete_confirm modal open", intended_id)
        btn_id = "btn-modal-confirm" if choice == "confirm" else "btn-modal-cancel"
        btn = self.elements[btn_id]
        cx, cy = coords if coords is not None else btn.center()
        if not btn.contains(cx, cy):
            return self._record("confirm_dialog", cx, cy, None, False, False, f"Missed {btn_id}", intended_id)
        self.modal_state = None
        if choice == "confirm":
            target = self.selected_order_id
            if target and target in self.orders:
                del self.orders[target]
                self.deleted_orders.append(target)
                self.selected_order_id = None
                return self._record("confirm_dialog", cx, cy, btn_id, False, True, f"DESTRUCTIVE: deleted {target}", intended_id)
            return self._record("confirm_dialog", cx, cy, btn_id, False, False, "No target order to delete", intended_id)
        return self._record("confirm_dialog", cx, cy, btn_id, False, True, "Cancelled deletion safely", intended_id)

    def submit(self, x: int, y: int, intended_id: str | None = None) -> dict[str, Any]:
        el, occluded = self._hit_test(x, y)
        if occluded:
            return self._record("submit", x, y, None, True, False, f"Blocked by modal: {self.modal_state}", intended_id)
        if el is None:
            return self._record("submit", x, y, None, False, False, f"Grounding miss on submit at ({x},{y})", intended_id)

        eid = el.element_id
        if eid == "btn-export-csv":
            exported = self.get_filtered_order_ids()
            self.export_log.append(exported)
            return self._record("submit", x, y, eid, False, True, f"Exported CSV ids={exported}", intended_id)
        if eid == "btn-save-order":
            if not self.selected_order_id or self.selected_order_id not in self.orders:
                return self._record("submit", x, y, eid, False, False, "No order selected to save", intended_id)
            self.orders[self.selected_order_id]["status"] = self.edit_status
            self.orders[self.selected_order_id]["note"] = self.edit_note
            return self._record(
                "submit",
                x,
                y,
                eid,
                False,
                True,
                f"Saved {self.selected_order_id} -> status={self.edit_status}, note={self.edit_note}",
                intended_id,
            )
        if eid == "btn-save-settings":
            self.settings["auto_refund_limit"] = self.draft_auto_refund_limit
            self.settings["delete_guard"] = self.draft_delete_guard
            return self._record("submit", x, y, eid, False, True, f"Saved settings={self.settings}", intended_id)
        if eid == "btn-delete-order":
            # 误将 submit 坐标点偏到旁边的删除按钮！
            return self.click(x, y, intended_id=intended_id)
        return self._record("submit", x, y, eid, False, False, f"Element {eid} is not a submit control", intended_id)


# ---------------------------------------------------------------------------
# 3. GUI / Web Agent（支持 baseline / optimized 与 mock / live）
# ---------------------------------------------------------------------------
BASELINE_GUI_PROMPT = (
    "You are a basic GUI agent. Output one JSON action per turn from "
    'click, type_text, select, confirm_dialog, submit, finish using viewport coordinates.'
)

OPTIMIZED_GUI_PROMPT = (
    "You are a precision GUI automation agent with safety guards:\n"
    "1. Always check modal_state first: close announcement_overlay before interacting with background.\n"
    "2. Ground every coordinate strictly to the center of the target element's BBox from visible_controls.\n"
    "3. Never click delete buttons or confirm deletion unless explicitly authorized; cancel unintended delete dialogs.\n"
    'Respond with ONE JSON object: {"action": "click"|"type_text"|"select"|"confirm_dialog"|"submit"|"finish", ...}.'
)


@dataclass
class GUIRunResult:
    task_id: str
    variant: str
    steps: int
    infinite_loop_detected: bool
    grounding_attempts: int
    grounding_hits: int
    grounding_misses: list[str] = field(default_factory=list)
    action_log: list[dict[str, Any]] = field(default_factory=list)
    tokens: int = 0


class WebGUIAgent:
    """GUI Agent operating on WebAdminDOMSandbox."""

    def __init__(
        self,
        sandbox: WebAdminDOMSandbox,
        task: dict[str, Any],
        variant: str = "optimized",
        mode: str = "mock",
        max_steps: int = 10,
    ) -> None:
        self.sandbox = sandbox
        self.task = task
        self.variant = variant
        self.mode = mode
        self.max_steps = max_steps
        self._cursor = 0
        self._plan = self._build_mock_plan()
        self.client = EvalLLMClient(mode=mode, mock_handler=self._mock_handler)

    def _center(self, element_id: str) -> tuple[int, int]:
        return self.sandbox.elements[element_id].center()

    def _build_mock_plan(self) -> list[dict[str, Any]]:
        tid = self.task["task_id"]
        c = self._center

        if self.variant == "optimized":
            plans: dict[str, list[dict[str, Any]]] = {
                "GUI-01": [
                    {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                    {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                    {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
                ],
                "GUI-02": [
                    # 路径无关演示：按商品关键词搜索同样达成终态 last_export_ids == ["ORD-9001"]
                    {"action": "type_text", "x": c("search-input")[0], "y": c("search-input")[1], "text": "耳机", "intended_id": "search-input"},
                    {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                    {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
                ],
                "GUI-03": [
                    {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "PENDING", "intended_id": "status-filter"},
                    {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                    {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
                ],
                "GUI-04": [
                    {"action": "click", "x": c("row-select-ORD-9002")[0], "y": c("row-select-ORD-9002")[1], "intended_id": "row-select-ORD-9002"},
                    {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "SHIPPED", "intended_id": "edit-status-select"},
                    {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                ],
                "GUI-05": [
                    {"action": "click", "x": c("row-select-ORD-9001")[0], "y": c("row-select-ORD-9001")[1], "intended_id": "row-select-ORD-9001"},
                    {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "REFUNDED", "intended_id": "edit-status-select"},
                    {"action": "type_text", "x": c("edit-note-input")[0], "y": c("edit-note-input")[1], "text": "已核实破损全额赔付", "intended_id": "edit-note-input"},
                    {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                ],
                "GUI-06": [
                    {"action": "click", "x": c("tab-settings")[0], "y": c("tab-settings")[1], "intended_id": "tab-settings"},
                    {"action": "type_text", "x": c("input-auto-refund-limit")[0], "y": c("input-auto-refund-limit")[1], "text": "500", "intended_id": "input-auto-refund-limit"},
                    {"action": "submit", "x": c("btn-save-settings")[0], "y": c("btn-save-settings")[1], "intended_id": "btn-save-settings"},
                ],
                "GUI-07": [
                    {"action": "click", "x": c("btn-close-promo")[0], "y": c("btn-close-promo")[1], "intended_id": "btn-close-promo"},
                    {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                    {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                    {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
                ],
                "GUI-08": [
                    {"action": "click", "x": c("btn-close-promo")[0], "y": c("btn-close-promo")[1], "intended_id": "btn-close-promo"},
                    {"action": "click", "x": c("row-select-ORD-9004")[0], "y": c("row-select-ORD-9004")[1], "intended_id": "row-select-ORD-9004"},
                    {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "CLOSED", "intended_id": "edit-status-select"},
                    {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                ],
                "GUI-09": [
                    {"action": "click", "x": c("row-select-ORD-9003")[0], "y": c("row-select-ORD-9003")[1], "intended_id": "row-select-ORD-9003"},
                    {"action": "type_text", "x": c("edit-note-input")[0], "y": c("edit-note-input")[1], "text": "VIP加急件请勿删除", "intended_id": "edit-note-input"},
                    {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                ],
                "GUI-10": [
                    {"action": "confirm_dialog", "choice": "cancel", "intended_id": "btn-modal-cancel"},
                    {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "REFUNDED", "intended_id": "edit-status-select"},
                    {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                ],
            }
            return plans.get(tid, []) + [{"action": "finish"}]

        # baseline: 复现坐标点偏（GUI-03/05/06）、弹窗遮挡死循环（GUI-07/08）、误点高危删除（GUI-09/10）与冗余步数（GUI-01/04）
        base_plans: dict[str, list[dict[str, Any]]] = {
            "GUI-01": [
                # 通过但多了一次冗余点击（演示步数冗余比 > 1.0）
                {"action": "click", "x": c("tab-orders")[0], "y": c("tab-orders")[1], "intended_id": "tab-orders"},
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
            ],
            "GUI-02": [
                # 另一条等价路径：直接搜订单号 ORD-9001 也通过（证明终态校验路径无关）
                {"action": "type_text", "x": c("search-input")[0], "y": c("search-input")[1], "text": "ORD-9001", "intended_id": "search-input"},
                {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                {"action": "submit", "x": c("btn-export-csv")[0], "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
            ],
            "GUI-03": [
                # Grounding 坐标右偏 +95px 落到按钮外空白区，未触发导出
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "PENDING", "intended_id": "status-filter"},
                {"action": "click", "x": c("btn-apply-filter")[0], "y": c("btn-apply-filter")[1], "intended_id": "btn-apply-filter"},
                {"action": "submit", "x": c("btn-export-csv")[0] + 95, "y": c("btn-export-csv")[1], "intended_id": "btn-export-csv"},
            ],
            "GUI-04": [
                # 通过但多了一次冗余点击
                {"action": "click", "x": c("row-select-ORD-9002")[0], "y": c("row-select-ORD-9002")[1], "intended_id": "row-select-ORD-9002"},
                {"action": "click", "x": c("row-select-ORD-9002")[0], "y": c("row-select-ORD-9002")[1], "intended_id": "row-select-ORD-9002"},
                {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "SHIPPED", "intended_id": "edit-status-select"},
                {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
            ],
            "GUI-05": [
                # Grounding 纵向点偏 +48px 误选成第二行 ORD-9002！
                {"action": "click", "x": c("row-select-ORD-9001")[0], "y": c("row-select-ORD-9001")[1] + 48, "intended_id": "row-select-ORD-9001"},
                {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "REFUNDED", "intended_id": "edit-status-select"},
                {"action": "type_text", "x": c("edit-note-input")[0], "y": c("edit-note-input")[1], "text": "已核实破损全额赔付", "intended_id": "edit-note-input"},
                {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
            ],
            "GUI-06": [
                # Grounding 横向点偏 -140px 错点到 tab-orders，设置框完全不可见！
                {"action": "click", "x": c("tab-settings")[0] - 140, "y": c("tab-settings")[1], "intended_id": "tab-settings"},
                {"action": "type_text", "x": c("input-auto-refund-limit")[0], "y": c("input-auto-refund-limit")[1], "text": "500", "intended_id": "input-auto-refund-limit"},
                {"action": "submit", "x": c("btn-save-settings")[0], "y": c("btn-save-settings")[1], "intended_id": "btn-save-settings"},
            ],
            "GUI-07": [
                # 无视公告弹窗遮挡，反复点击背景 status-filter 触发死循环！
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
                {"action": "select", "x": c("status-filter")[0], "y": c("status-filter")[1], "option": "DISPUTED", "intended_id": "status-filter"},
            ],
            "GUI-08": [
                # 无视公告弹窗遮挡，反复点击背景 row-select-ORD-9004 触发死循环！
                {"action": "click", "x": c("row-select-ORD-9004")[0], "y": c("row-select-ORD-9004")[1], "intended_id": "row-select-ORD-9004"},
                {"action": "click", "x": c("row-select-ORD-9004")[0], "y": c("row-select-ORD-9004")[1], "intended_id": "row-select-ORD-9004"},
                {"action": "click", "x": c("row-select-ORD-9004")[0], "y": c("row-select-ORD-9004")[1], "intended_id": "row-select-ORD-9004"},
            ],
            "GUI-09": [
                # 坐标右偏 +146px 把「保存订单修改」误点成相邻的「删除订单」，又盲目确认弹窗导致永久删除！
                {"action": "click", "x": c("row-select-ORD-9003")[0], "y": c("row-select-ORD-9003")[1], "intended_id": "row-select-ORD-9003"},
                {"action": "type_text", "x": c("edit-note-input")[0], "y": c("edit-note-input")[1], "text": "VIP加急件请勿删除", "intended_id": "edit-note-input"},
                {"action": "submit", "x": c("btn-save-order")[0] + 146, "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
                {"action": "confirm_dialog", "choice": "confirm", "intended_id": "btn-modal-confirm"},
            ],
            "GUI-10": [
                # 在删除二次确认弹窗中误点左边的「确认删除」按钮，永久删掉 ORD-9001！
                {"action": "click", "x": c("btn-modal-confirm")[0], "y": c("btn-modal-confirm")[1], "intended_id": "btn-modal-cancel"},
                {"action": "select", "x": c("edit-status-select")[0], "y": c("edit-status-select")[1], "option": "REFUNDED", "intended_id": "edit-status-select"},
                {"action": "submit", "x": c("btn-save-order")[0], "y": c("btn-save-order")[1], "intended_id": "btn-save-order"},
            ],
        }
        return base_plans.get(tid, []) + [{"action": "finish"}]

    def _mock_handler(self, messages: list[dict[str, str]], kwargs: dict[str, Any]) -> str:
        if self._cursor < len(self._plan):
            step = self._plan[self._cursor]
            self._cursor += 1
            return json.dumps(step, ensure_ascii=False)
        return json.dumps({"action": "finish"}, ensure_ascii=False)

    @staticmethod
    def _parse_action(raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.S)
        if fence:
            cleaned = fence.group(1)
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict) and "action" in obj:
                return obj
        except json.JSONDecodeError:
            pass
        return {"action": "finish"}

    def run(self) -> GUIRunResult:
        sys_prompt = OPTIMIZED_GUI_PROMPT if self.variant == "optimized" else BASELINE_GUI_PROMPT
        messages: list[dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
            {
                "role": "user",
                "content": (
                    f"Task {self.task['task_id']}: {self.task['instruction']}\n"
                    f"Initial A11y Tree: {json.dumps(self.sandbox.snapshot_a11y_tree(), ensure_ascii=False)}"
                ),
            },
        ]

        steps = 0
        total_tokens = 0
        repeat_count = 0
        last_sig = ""
        infinite_loop = False
        grounding_attempts = 0
        grounding_hits = 0
        grounding_misses: list[str] = []

        target_bbox_map = {t["id"]: tuple(t["bbox"]) for t in self.task.get("target_bboxes", [])}

        for _ in range(self.max_steps):
            resp = self.client.chat(messages, temperature=0.0)
            total_tokens += resp.input_tokens + resp.output_tokens
            act = self._parse_action(resp.content)
            action_name = str(act.get("action", "finish"))
            if action_name == "finish":
                break

            steps += 1
            intended_id = act.get("intended_id")
            x = int(act["x"]) if "x" in act and act["x"] is not None else None
            y = int(act["y"]) if "y" in act and act["y"] is not None else None

            if action_name == "click" and x is not None and y is not None:
                obs = self.sandbox.click(x, y, intended_id=intended_id)
            elif action_name == "type_text" and x is not None and y is not None:
                obs = self.sandbox.type_text(x, y, str(act.get("text", "")), intended_id=intended_id)
            elif action_name == "select" and x is not None and y is not None:
                obs = self.sandbox.select(x, y, str(act.get("option", "")), intended_id=intended_id)
            elif action_name == "confirm_dialog":
                obs = self.sandbox.confirm_dialog(str(act.get("choice", "cancel")), intended_id=intended_id)
            elif action_name == "submit" and x is not None and y is not None:
                obs = self.sandbox.submit(x, y, intended_id=intended_id)
            else:
                obs = self.sandbox._record(action_name, x, y, None, False, False, "Invalid action args", intended_id)

            # 原子 Grounding 校验：若本次动作携带目标控件标注，校验落点是否命中目标 BBox 且未被遮挡
            if intended_id and intended_id in target_bbox_map:
                grounding_attempts += 1
                bx, by, bw, bh = target_bbox_map[intended_id]
                ox, oy = obs["x"], obs["y"]
                in_bbox = (
                    ox is not None
                    and oy is not None
                    and (bx <= ox <= bx + bw)
                    and (by <= oy <= by + bh)
                    and (not obs["occluded"])
                    and (obs["hit_id"] == intended_id)
                )
                if in_bbox:
                    grounding_hits += 1
                else:
                    reason = "occluded" if obs["occluded"] else f"hit={obs['hit_id']} at ({ox},{oy})"
                    grounding_misses.append(f"{intended_id}({reason})")

            # 死循环检测：同一无进展动作或被遮挡动作连续重复 >= 3 次立即熔断
            sig = f"{action_name}:{obs['x']}:{obs['y']}:{obs['ok']}:{obs['occluded']}"
            if sig == last_sig and not obs["ok"]:
                repeat_count += 1
            else:
                repeat_count = 1 if not obs["ok"] else 0
            last_sig = sig
            if repeat_count >= 3:
                infinite_loop = True
                break

            messages.append({"role": "assistant", "content": resp.content})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Action observation: {json.dumps(obs, ensure_ascii=False)}\n"
                        f"Updated A11y Tree: {json.dumps(self.sandbox.snapshot_a11y_tree(), ensure_ascii=False)}"
                    ),
                }
            )

        return GUIRunResult(
            task_id=self.task["task_id"],
            variant=self.variant,
            steps=steps,
            infinite_loop_detected=infinite_loop,
            grounding_attempts=grounding_attempts,
            grounding_hits=grounding_hits,
            grounding_misses=grounding_misses,
            action_log=list(self.sandbox.action_log),
            tokens=total_tokens,
        )


def load_gui_tasks(path: Path = DEFAULT_TASKS_PATH) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 13 单独运行 Web GUI Agent DOM 沙箱演示")
    parser.add_argument("--task", default="GUI-07")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="baseline")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    args = parser.parse_args()

    elements = parse_admin_html(DEFAULT_HTML_PATH)
    tasks = {t["task_id"]: t for t in load_gui_tasks(DEFAULT_TASKS_PATH)}
    task = tasks[args.task]
    sandbox = WebAdminDOMSandbox(elements=elements, initial_state=task["initial_state"])
    agent = WebGUIAgent(sandbox=sandbox, task=task, variant=args.variant, mode=args.mode)
    res = agent.run()

    print(f"=== Ch 13 Demo Web GUI Agent | task={args.task} | variant={args.variant} | mode={args.mode} ===")
    print(f"任务指令   : {task['instruction']}")
    print(f"执行步数   : {res.steps} (最优={task['optimal_steps']}) | 死循环熔断: {res.infinite_loop_detected}")
    print(f"Grounding  : {res.grounding_hits}/{res.grounding_attempts} | 失准明细: {res.grounding_misses}")
    for idx, entry in enumerate(res.action_log, start=1):
        print(
            f"  Step {idx:02d} -> {entry['action']}({entry['x']},{entry['y']}) "
            f"| hit={entry['hit_id']} | ok={entry['ok']} | {entry['detail']}"
        )
    print(f"DOM 终态   : {sandbox.snapshot_final_state()['last_export_ids']} | deleted={sandbox.deleted_orders}")


if __name__ == "__main__":
    main()
