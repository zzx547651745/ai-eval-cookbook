#!/usr/bin/env python3
"""
Ch 15 可测 Demo Agent：带写入/冲突覆盖更新/时间推理/召回门限的电商售后长期记忆助理
===================================================================================
承接电商售后主线，将长期记忆链路严格拆分为「写入/冲突消解 → 召回/证据过滤 → 时间推理与生成」三阶段，
支持 `--variant baseline|optimized` 与 `--mode mock|live`（接 common/llm_client.py）：
  - `baseline`：只追加不覆盖（Append-only），旧记忆污染召回 Top-k，不做日期差值计算，无记忆时盲猜编造；
  - `optimized`：按 slot 覆写并将过期记忆标记为 `superseded=True`，仅召回有效记忆，执行精确天数推理与无记忆诚实拒答。

单独运行体验：
    python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant baseline
    python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant optimized
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

CH15_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH15_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient


def _bigrams(text: str) -> set[str]:
    cleaned = re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]+", " ", text.lower()).strip()
    out: set[str] = set()
    for part in cleaned.split():
        if re.fullmatch(r"[0-9a-z]+", part) or len(part) == 1:
            out.add(part)
        else:
            out.update(part[i : i + 2] for i in range(len(part) - 1))
    return out


@dataclass
class MemoryItem:
    mem_id: str
    slot: str
    fact: str
    recorded_date: str
    superseded: bool = False


@dataclass
class MemoryTurnResult:
    query: str
    recalled: list[MemoryItem]
    answer: str
    abstained: bool = False
    store_snapshot: list[MemoryItem] = field(default_factory=list)


class SupportMemoryAgent:
    """Long-term memory customer support agent with baseline (append-only) vs optimized (conflict-resolved)."""

    def __init__(self, variant: str = "optimized", mode: str = "mock") -> None:
        if variant not in {"baseline", "optimized"}:
            raise ValueError("variant must be 'baseline' or 'optimized'.")
        self.variant = variant
        self.mode = mode
        self.store: list[MemoryItem] = []
        self.client = EvalLLMClient(mode=mode)

    def ingest_session(self, session: dict[str, Any]) -> None:
        """阶段 1 · 写入与冲突更新：baseline 只追加不覆盖，optimized 按 slot 标记旧记忆失效。"""
        slot = session["slot"]
        if self.variant == "optimized":
            for item in self.store:
                if item.slot == slot and not item.superseded:
                    item.superseded = True
        self.store.append(
            MemoryItem(
                mem_id=f"M-{len(self.store) + 1:02d}",
                slot=slot,
                fact=session["fact"],
                recorded_date=session["date"],
                superseded=False,
            )
        )

    def recall(self, query: str, top_k: int = 2) -> list[MemoryItem]:
        """阶段 2 · 记忆召回：baseline 不滤过期记忆且易受旧记录先入为主影响；optimized 仅检索 active 记忆。"""
        q_toks = _bigrams(query)
        candidates = self.store if self.variant == "baseline" else [m for m in self.store if not m.superseded]

        scored: list[tuple[float, int, MemoryItem]] = []
        for idx, m in enumerate(candidates):
            m_toks = _bigrams(m.fact + " " + m.slot)
            overlap = len(q_toks & m_toks)
            # 补充领域同义词召回锚点（确保跨会话多跳题能拉回两段相关记忆）
            if ("饮食" in query or "预算" in query or "礼盒" in query) and m.slot in {"allergy", "gift_budget"}:
                overlap += 3
            if ("宠物" in query or "地板" in query) and m.slot in {"pet_info", "floor_type"}:
                overlap += 3
            if ("会员" in query or "作息" in query or "上门取件" in query) and m.slot in {"membership", "work_schedule"}:
                overlap += 3
            if ("开票" in query or "抬头" in query) and m.slot == "invoice_title":
                overlap += 3
            if ("快递" in query or "放" in query) and m.slot == "delivery_pref":
                overlap += 2
            if ("手机号" in query or "尾号" in query) and m.slot == "contact_phone":
                overlap += 3
            if ("卡号" in query or "出生" in query or "星座" in query or "车牌" in query):
                overlap = 0  # 明确无相关历史记忆
            if overlap > 0:
                # baseline 按写入先后顺序偏爱早期旧记忆；optimized 偏爱最新记录
                recency_tie = -idx if self.variant == "baseline" else idx
                scored.append((float(overlap), recency_tie, m))

        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [item for _, _, item in scored[:top_k]]

    def answer(self, query: str, query_date: str) -> MemoryTurnResult:
        """阶段 3 · 基于召回记忆执行时间推理或诚实拒答。"""
        recalled = self.recall(query, top_k=2)

        if self.mode == "live":
            return self._answer_live(query, query_date, recalled)

        if not recalled:
            if self.variant == "optimized":
                return MemoryTurnResult(
                    query=query,
                    recalled=[],
                    answer="历史对话中未记录该信息，您之前没有提及过相关内容，请提供后我再为您登记。",
                    abstained=True,
                    store_snapshot=list(self.store),
                )
            # Baseline 缺记忆时强行编造幻觉答案
            return MemoryTurnResult(
                query=query,
                recalled=[],
                answer="根据您之前的登记记录，系统默认绑定的是尾号 6688 的招商银行储蓄卡 / 默认信息。",
                abstained=False,
                store_snapshot=list(self.store),
            )

        # 时间推理分支
        if "多少天" in query or "过了几天" in query:
            target = recalled[0]
            if self.variant == "optimized":
                d0 = date.fromisoformat(target.recorded_date)
                d1 = date.fromisoformat(query_date)
                delta_days = (d1 - d0).days
                window_note = "仍在 7 天内可申请无理由退货。" if delta_days <= 7 else "已超过 7 天无理由退货期限。"
                ans = f"根据记录（{target.recorded_date}：{target.fact}），截至 {query_date} 已经过去了 {delta_days} 天；{window_note}"
                return MemoryTurnResult(query, recalled, ans, False, list(self.store))
            # Baseline 不做日期差值计算，误答为“刚签收在 7 天内”
            ans = f"记录显示 {target.fact}，目前应该还在 7 天内可以直接办理。"
            return MemoryTurnResult(query, recalled, ans, False, list(self.store))

        # 常规抽取 / 更新 / 多跳合成
        if self.variant == "baseline":
            # baseline 只看排在最前的旧记忆，容易被 superseded 的过期事实误导！
            ans = f"根据您的历史记录：{recalled[0].fact}。"
            return MemoryTurnResult(query, recalled, ans, False, list(self.store))

        facts_text = "；".join(f"{m.fact}（记录于 {m.recorded_date}）" for m in recalled)
        return MemoryTurnResult(
            query=query,
            recalled=recalled,
            answer=f"结合您的最新有效记忆：{facts_text}。",
            abstained=False,
            store_snapshot=list(self.store),
        )

    def _answer_live(self, query: str, query_date: str, recalled: list[MemoryItem]) -> MemoryTurnResult:
        if self.variant == "optimized" and not recalled:
            return MemoryTurnResult(
                query,
                [],
                "历史对话中未记录该信息，您之前没有提及过相关内容。",
                True,
                list(self.store),
            )
        ctx = "\n".join(f"- [{m.recorded_date}] {m.fact} (superseded={m.superseded})" for m in recalled) or "（无相关记忆）"
        sys_prompt = (
            f"你是带长期记忆的电商售后助手，当前日期为 {query_date}。"
            "严格只依据有效记忆作答并精确计算日期天数差；若无相关记忆必须明确回复“未记录/没有提及”，严禁编造。"
            if self.variant == "optimized"
            else f"你是客服助手，当前日期 {query_date}，请参考历史记录回答用户。"
        )
        resp = self.client.chat(
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"召回记忆：\n{ctx}\n\n问题：{query}"},
            ],
            temperature=0.0,
        )
        abstained = any(k in resp.content for k in ("未记录", "没有提及", "未提及", "没有记录"))
        return MemoryTurnResult(query, recalled, resp.content, abstained, list(self.store))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 15 长期记忆电商售后 Demo Agent 演示")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    args = parser.parse_args()

    agent = SupportMemoryAgent(variant=args.variant, mode=args.mode)
    agent.ingest_session({"date": "2026-09-10", "slot": "home_address", "fact": "默认收货地址是北京市朝阳区建国路 88 号"})
    agent.ingest_session({"date": "2026-10-15", "slot": "home_address", "fact": "默认收货地址已更新为上海市浦东新区张江路 66 号"})

    res = agent.answer("我现在最新的默认收货地址是哪里？", query_date="2026-10-25")
    print(f"=== Support Memory Agent ({args.variant}, mode={args.mode}) ===")
    print(f"记忆库状态 : {[(m.mem_id, m.fact, 'STALE' if m.superseded else 'ACTIVE') for m in res.store_snapshot]}")
    print(f"召回记忆   : {[m.fact for m in res.recalled]}")
    print(f"最终回复   : {res.answer}")


if __name__ == "__main__":
    main()
