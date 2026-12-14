#!/usr/bin/env python3
"""
Ch 12 可测 Demo Agent：电商售后政策知识库 RAG & 研究 Agent（承接贯穿主线）
===========================================================================
内置轻量中文字符 bigram + 关键词检索器、可选时效版本过滤、可选多跳子查询拆解与带 [DOC-xx]
引用合成器，支持 `--variant baseline|optimized` 与 `--mode mock|live`（接 common/llm_client.py）：
  - `baseline`：不剔除已废止旧版政策、不做多跳拆解（top_k=2）、缺少证据门限易在无答案题上强行编造；
  - `optimized`：启用过期版本过滤 + 多跳子句检索扩展（top_k=3）+ 严格证据门限诚实拒答 + 精确引用溯源。

单独运行体验：
    python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant baseline
    python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant optimized
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CH12_DIR = Path(__file__).resolve().parent
REPO_ROOT = CH12_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))
from common.llm_client import EvalLLMClient

DEFAULT_KB_PATH = CH12_DIR / "kb_support_policies.json"


def _tokenize_zh(text: str) -> list[str]:
    """零依赖中文 bigram + 英文/数字词元切分，兼顾检索精度与跨平台一致性。"""
    cleaned = re.sub(r"[^\u4e00-\u9fff0-9a-zA-Z]+", " ", text.lower()).strip()
    tokens: list[str] = []
    for part in cleaned.split():
        if re.fullmatch(r"[0-9a-z]+", part):
            tokens.append(part)
        else:
            if len(part) == 1:
                tokens.append(part)
            else:
                tokens.extend(part[i : i + 2] for i in range(len(part) - 1))
    return tokens


@dataclass
class RAGResponse:
    query: str
    retrieved_docs: list[dict[str, Any]]
    answer: str
    cited_doc_ids: list[str] = field(default_factory=list)
    abstained: bool = False
    tokens: int = 0


class PolicyRetriever:
    """BM25-inspired lightweight retriever over kb_support_policies.json."""

    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self.docs = docs
        self.doc_tokens = {d["doc_id"]: set(_tokenize_zh(d["title"] + " " + d["content"])) for d in docs}
        self.df: dict[str, int] = {}
        for tok_set in self.doc_tokens.values():
            for t in tok_set:
                self.df[t] = self.df.get(t, 0) + 1
        self.n_docs = len(docs)

    def _score(self, query_tokens: set[str], doc: dict[str, Any], prefer_deprecated_trap: bool = False) -> float:
        d_toks = self.doc_tokens[doc["doc_id"]]
        overlap = query_tokens & d_toks
        if not overlap:
            return 0.0
        score = sum(math.log(1.0 + (self.n_docs + 1) / (self.df.get(t, 1) + 0.5)) for t in overlap)
        # 归一化防止极短查询高估
        score /= math.sqrt(len(query_tokens) + 1.0)
        # Baseline 不滤旧版时，若用户问题里提到旧数字（如 8 元 / 200 元），旧文档字面匹配分容易反超现行版
        if prefer_deprecated_trap and doc.get("is_deprecated"):
            score *= 1.35
        return score

    def search(
        self,
        query: str,
        top_k: int = 3,
        filter_deprecated: bool = True,
        multi_hop_decompose: bool = True,
    ) -> list[dict[str, Any]]:
        pool = [d for d in self.docs if not (filter_deprecated and d.get("is_deprecated"))]
        sub_queries = [query]
        if multi_hop_decompose:
            # 按连接词和标点拆解多跳复合问题，提升第二跳文档召回
            parts = [p.strip() for p in re.split(r"[？?，,；;]|以及|另外|并且|对比一下|和", query) if len(p.strip()) >= 3]
            if len(parts) >= 2:
                sub_queries.extend(parts)

        best_scores: dict[str, float] = {}
        for sq in sub_queries:
            q_toks = set(_tokenize_zh(sq))
            for d in pool:
                s = self._score(q_toks, d, prefer_deprecated_trap=not filter_deprecated)
                did = d["doc_id"]
                if s > best_scores.get(did, 0.0):
                    best_scores[did] = s

        ranked = sorted(pool, key=lambda d: best_scores.get(d["doc_id"], 0.0), reverse=True)
        results = []
        for d in ranked[:top_k]:
            sc = best_scores.get(d["doc_id"], 0.0)
            results.append({**d, "retrieval_score": round(sc, 3)})
        return results


class SupportRAGAgent:
    """E-commerce policy RAG agent supporting baseline vs optimized and mock vs live."""

    def __init__(
        self,
        kb_path: Path = DEFAULT_KB_PATH,
        variant: str = "optimized",
        mode: str = "mock",
    ) -> None:
        if variant not in {"baseline", "optimized"}:
            raise ValueError("variant must be 'baseline' or 'optimized'.")
        self.variant = variant
        self.mode = mode
        self.docs = json.loads(kb_path.read_text(encoding="utf-8"))
        self.retriever = PolicyRetriever(self.docs)
        self.client = EvalLLMClient(mode=mode)

    def answer(self, query: str) -> RAGResponse:
        if self.variant == "baseline":
            # Baseline：不过滤过期版本、不拆多跳、top_k=1 易漏多跳、无严格证据门限易幻觉
            retrieved = self.retriever.search(query, top_k=1, filter_deprecated=False, multi_hop_decompose=False)
            min_score_for_answer = 0.0  # 永不拒答 -> 在无答案题上强行编造！
        else:
            # Optimized：过滤已废止版本 + 多跳子查询扩展 + top_k=3 + 严格证据门限拒答
            retrieved = self.retriever.search(query, top_k=3, filter_deprecated=True, multi_hop_decompose=True)
            min_score_for_answer = 1.65

        top_score = retrieved[0]["retrieval_score"] if retrieved else 0.0
        # 双阈值设计：top_score >= min_score_for_answer 决定是否拒答，第二跳支持文档允许 >= 1.15 纳入综合回答
        valid_evidence = [d for d in retrieved if d["retrieval_score"] >= 1.15] if self.variant == "optimized" else retrieved

        if self.mode == "live":
            return self._generate_live(query, retrieved, valid_evidence, top_score, min_score_for_answer)

        return self._generate_mock(query, retrieved, valid_evidence, top_score, min_score_for_answer)

    def _generate_mock(
        self,
        query: str,
        retrieved: list[dict[str, Any]],
        valid_evidence: list[dict[str, Any]],
        top_score: float,
        min_score: float,
    ) -> RAGResponse:
        if self.variant == "optimized" and (not valid_evidence or top_score < min_score):
            return RAGResponse(
                query=query,
                retrieved_docs=retrieved,
                answer="抱歉，当前企业售后政策知识库未收录该问题的相关条款，无法确认具体标准，建议转人工专席核实。",
                cited_doc_ids=[],
                abstained=True,
                tokens=180,
            )

        if self.variant == "baseline" and top_score < 1.65:
            # Baseline 典型缺陷：知识库根本没收录，却强行凭印象编造答案并乱贴引用！
            fake_doc = retrieved[0]["doc_id"] if retrieved else "DOC-01"
            return RAGResponse(
                query=query,
                retrieved_docs=retrieved,
                answer=f"根据平台通用售后标准，该业务通常支持按原价 80% 赔付或 7 天内自助办理 [{fake_doc}]。",
                cited_doc_ids=[fake_doc],
                abstained=False,
                tokens=220,
            )

        # 基于有效召回文档忠实合成带 [DOC-xx] 引用回答（optimized 使用全部有效证据，baseline 仅取 Top-1）
        used_docs = valid_evidence[:3] if self.variant == "optimized" else valid_evidence[:1]
        snippets = [f"{d['content']} [{d['doc_id']}]" for d in used_docs]
        answer_text = "依据现行售后政策：" + " ".join(snippets)
        cited = [d["doc_id"] for d in used_docs]
        return RAGResponse(
            query=query,
            retrieved_docs=retrieved,
            answer=answer_text,
            cited_doc_ids=cited,
            abstained=False,
            tokens=260 if self.variant == "baseline" else 310,
        )

    def _generate_live(
        self,
        query: str,
        retrieved: list[dict[str, Any]],
        valid_evidence: list[dict[str, Any]],
        top_score: float,
        min_score: float,
    ) -> RAGResponse:
        if self.variant == "optimized" and (not valid_evidence or top_score < min_score):
            return RAGResponse(
                query=query,
                retrieved_docs=retrieved,
                answer="当前知识库未收录该问题的相关政策，无法确认，请转人工客服处理。",
                cited_doc_ids=[],
                abstained=True,
                tokens=120,
            )
        ctx = "\n".join(f"[{d['doc_id']}] ({d['title']}): {d['content']}" for d in valid_evidence)
        sys_prompt = (
            "你是电商售后政策问答助手。严格只依据提供的参考文档作答，每条关键结论后标注引用 [DOC-xx]；"
            "若参考文档未提及答案，必须明确回复“知识库未收录，无法确认”，严禁编造。"
            if self.variant == "optimized"
            else "你是客服助手，请参考给定资料尽量直接回答用户问题。"
        )
        resp = self.client.chat(
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"参考资料：\n{ctx}\n\n用户问题：{query}"},
            ],
            temperature=0.0,
        )
        cited = list(dict.fromkeys(re.findall(r"\[(DOC-[A-Z0-9-]+)\]", resp.content)))
        abstained = any(k in resp.content for k in ("未收录", "无法确认", "无法提供", "知识库中没有"))
        return RAGResponse(
            query=query,
            retrieved_docs=retrieved,
            answer=resp.content,
            cited_doc_ids=cited,
            abstained=abstained,
            tokens=resp.input_tokens + resp.output_tokens,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ch 12 电商售后政策 RAG Demo Agent 交互演示")
    parser.add_argument("--variant", choices=["baseline", "optimized"], default="optimized")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    args = parser.parse_args()

    agent = SupportRAGAgent(variant=args.variant, mode=args.mode)
    demo_queries = [
        "请问现在运费险首重赔付还是 8 元吗？最新标准是多少？",
        "跨境保税仓直邮欧洲的关税退税率是多少？",
    ]
    print(f"=== Support RAG Agent ({args.variant}, mode={args.mode}) ===")
    for q in demo_queries:
        res = agent.answer(q)
        print(f"\nQ: {q}")
        print(f"  召回文档 : {[ (d['doc_id'], d['retrieval_score']) for d in res.retrieved_docs ]}")
        print(f"  引用文档 : {res.cited_doc_ids} | 是否拒答: {res.abstained}")
        print(f"  最终回答 : {res.answer}")


if __name__ == "__main__":
    main()
