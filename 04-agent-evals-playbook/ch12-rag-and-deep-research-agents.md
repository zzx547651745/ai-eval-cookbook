# 第 12 章｜RAG 与深度研究 Agent（RAG & Deep Research Agents）

> **所属模块**：第四阶段 · 全谱系 Agent 评测实战（`04-agent-evals-playbook`）
> **贯穿主线**：为电商售后订单助理接入真实企业售后政策知识库（10 篇现行政策 + 2 篇已废止旧版陷阱文档）
> **预计学习时长**：45–55 分钟（含 15 分钟检索/生成解耦四象限归因实战）
> **前置要求**：已阅读 [Ch 10 · 工具调用与多轮交互任务 Agent](./ch10-tool-use-and-multi-turn-agents.md)
> **配套代码与知识库**：[`ch12/kb_support_policies.json`](./ch12/kb_support_policies.json) ｜ [`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py) ｜ [`ch12/tasks_rag.jsonl`](./ch12/tasks_rag.jsonl) ｜ [`ch12/run_eval.py`](./ch12/run_eval.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **践行 RAG 评测第一原则——检索与生成解耦**：不再把漏召回或旧版文档污染归咎于大语言模型。
2. **搭建四象限故障归因体系**：将每道失败题精准归类为“检索锅（Q2）”或“生成锅（Q3）”，对应采取分块/版本过滤/多跳拆解或忠实度/拒答门限优化。
3. **验证时效性与引用可溯源**：评估 `Context Recall@k`、旧版文档污染率、`Faithfulness`、`Citation Precision` 与无答案拒答准确率。
4. **了解进阶 Deep Research 评测要点**：从企业知识库问答自然延伸至联网多跳研究（GAIA / BrowseComp）的来源可信度与引用覆盖率评估。

---

## 12.1 这类 Agent 的核心特征与典型故障

RAG（Retrieval-Augmented Generation）与深度研究型 Agent 将“查询改写 → 检索/重排 → 证据综合与带引用生成”串联成一条多阶段流水线。其最高频的 5 类故障如下：

| 失败现象 | 典型根因 | 对应优化动作 | 验收核心指标 |
| :--- | :--- | :--- | :--- |
| **找不到正确文档** | 检索召回不足、多跳问题未拆解 | 查询拆解、混合检索、调大 `top_k` 与重排 | `Context Recall@k` |
| **旧知识覆盖新知识** | 知识库未做版本/生效日期过滤 | 检索前过滤 `is_deprecated` 或加时效重排 | 旧版文档污染率 |
| **找到文档但答错/乱引** | 上下文组织混乱或生成忽略证据 | 优化引用格式约束、精简噪音片段 | `Faithfulness` / `Citation Precision` |
| **无答案时自信编造** | 缺少证据相关性门限与拒答指令 | 引入双阈值相关性门限 + 明确拒答指令 | 无答案拒答准确率 |
| **质量涨了但成本翻倍** | 盲目塞入 Top-20 长片段 | 相关性截断与重排压缩 | 每成功任务成本 |

---

## 12.2 可被测试的 Demo Agent（`ch12/demo_research_rag_agent.py`）

承接电商售后主线，[`ch12/kb_support_policies.json`](./ch12/kb_support_policies.json) 收录了 10 篇 2026 现行售后政策（七天无理由、生鲜破损、定制商品、运费险、电子发票、价保、黑卡权益、满减拆单、延保质保、积分扣回）以及 **2 篇刻意保留的 2024 已废止旧版政策（`DOC-OLD-01` 运费险 8 元、`DOC-OLD-02` 黑卡 200 元额度）**。

[`ch12/demo_research_rag_agent.py`](./ch12/demo_research_rag_agent.py) 实现了零外部依赖的中文 bigram + BM25 风格检索器与带 `[DOC-xx]` 引用的合成器（支持 `--mode mock|live`）：
- **`baseline`**：不过滤过期文档、`top_k=1` 不做多跳拆解、缺少无答案拒答门限（检索低分时强行编造并乱贴引用）；
- **`optimized`**：启用 `filter_deprecated=True` + 多跳子查询拆解（`top_k=3`）+ 双阈值设计（`top_score >= 1.65` 才作答否则诚实拒答，次高相关证据 `>= 1.15` 纳入多跳综合引用）。

---

## 12.3 基准与指标怎么定（检索与生成解耦四象限）

### 权威参考（论文与工程指南）
- **RAGAS**（[中文译注](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md)）：确立了 `Context Recall / Precision`（检索侧）与 `Faithfulness / Answer Relevancy`（生成侧）解耦评估范式；
- **Jason Liu RAG 飞轮**（[中文译注](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md)）：强调先修检索召回与数据清洗，再调生成 Prompt；
- **GAIA & BrowseComp（进阶 Deep Research 参考）**：[GAIA 译注](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md) 与 [BrowseComp 译注](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md) 针对开放联网多跳研究，重点衡量“难找但易验”的多步检索、来源权威度核验与引用覆盖率。

<p align="center">
  <img src="./assets/ch12/fig_12_1_rag_four_quadrant_eval.svg" alt="图 12-1：RAG 检索与生成解耦四象限归因矩阵" />
</p>

<div align="center">

*图 12-1：RAG 四象限故障归因矩阵——先拆开检索层与生成层，才能避免“检索没找到文档，团队却花两周瞎调生成 Prompt”的无效内耗。*

</div>

### 业务基线示例（需结合实际容错率调整）
- **检索层**：`Context Recall@3 ≥ 90%`，旧版文档污染率 `= 0%`；
- **生成层**：`Faithfulness ≥ 95%`，`Citation Precision ≥ 90%`，无答案拒答准确率 `≥ 95%`。

---

## 12.4 数据集设计与标准化执行闭环（`ch12/run_eval.py`）

[`ch12/tasks_rag.jsonl`](./ch12/tasks_rag.jsonl) 包含 **20 条分层评测题**：
- `single_hop`（7 条）：单文档事实核查；
- `multi_hop`（5 条）：跨两篇政策文档的综合对比与计算（如“定制商品印错退货 + 双向运费谁承担”）；
- `version_freshness`（4 条）：专门诱导检索器召回旧版政策（如“运费险首重赔付还是 8 元吗？”）；
- `unanswerable_refusal`（4 条）：知识库未收录的越界提问（跨境关税、高管私人电话、加密货币退款、宠物医疗险）。

### 运行命令

```bash
# 1. 交互体验单条查询在 baseline vs optimized 下的召回与拒答差异
python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant baseline
python 04-agent-evals-playbook/ch12/demo_research_rag_agent.py --variant optimized

# 2. 运行 20 条分层集完整对比评测与四象限归因（零费用 mock）
python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode mock

# 3. 可选：接入真实大模型评估生成忠实度与引用格式
# python 04-agent-evals-playbook/ch12/run_eval.py --variant compare --mode live
```

### 实际运行输出示例

```text
==========================================================================================
Ch 12 RAG 评测报告：电商售后政策知识库（检索/生成解耦 + 四象限归因, mode=mock）
==========================================================================================

[Variant: BASELINE] (N = 20 条 RAG 评测题)
  端到端通过率     : 35.0%  (95% Wilson CI: [18.1%, 56.7%])
  [检索层] Context Recall@k : 59.4% | 旧版文档污染率 : 25.0%
  [生成层] Faithfulness     : 40.0% | 引用核验命中率 : 43.8% | 无答案拒答准确率 :  0.0%
  [四象限故障归因] : {'Q1_健康(检索准+生成忠实)': 7, 'Q2_检索锅(漏召回或旧版污染)': 9, 'Q3_生成锅(无证据强行编造)': 4}

[Variant: OPTIMIZED] (N = 20 条 RAG 评测题)
  端到端通过率     : 90.0%  (95% Wilson CI: [69.9%, 97.2%])
  [检索层] Context Recall@k : 96.9% | 旧版文档污染率 :  0.0%
  [生成层] Faithfulness     : 95.0% | 引用核验命中率 : 87.5% | 无答案拒答准确率 : 100.0%
  [四象限故障归因] : {'Q1_健康(检索准+生成忠实)': 14, 'Q3_生成锅(证据在但答错/漏引)': 1, 'Q2_检索锅(漏召回或旧版污染)': 1, 'Q1_健康(正确拒答)': 4}

[评测驱动优化闭环验证 · Baseline vs. Optimized]
------------------------------------------------------------------------------------------
  配对通过率变化  : 35.0% -> 90.0% (+55.0%, Fixed=11, Regressed=0, Exact McNemar p=0.0010)
  统计学结论      : 统计显著提升（p < 0.05，B 显著优于 A）

[业务切片评测对比表（4 大 RAG 能力维度）]
  业务切片                   |   N | Baseline | Optimized |      变化 | McNemar p | 状态
  ------------------------------------------------------------------------------
  single_hop             |   7 |  100.0% |   100.0% |  +0.0% |    1.0000 | ✅ 改善/达标
  multi_hop              |   5 |    0.0% |    60.0% | +60.0% |    0.2500 | ✅ 改善/达标
  version_freshness      |   4 |    0.0% |   100.0% | +100.0% |    0.1250 | ✅ 改善/达标
  unanswerable_refusal   |   4 |    0.0% |   100.0% | +100.0% |    0.1250 | ✅ 改善/达标
==========================================================================================
```

> **如何解读剩余的 2 条失败（动手进阶练习）**：
> `Optimized` 将端到端通过率从 `35.0%` 显著提升至 `90.0%`（`McNemar p=0.0010`），单跳、时效、拒答三个切片全部 100%，但 `multi_hop` 仍有 2 条未过（1 条 Q2 检索漏掉第二跳文档，1 条 Q3 第二跳文档得分略低于 `1.15` 未纳入引用）。尝试在 `demo_research_rag_agent.py` 中为多跳子查询加入同义词扩展或调整第二跳保留策略，亲手把 `multi_hop` 推到 100% 且验证 `unanswerable_refusal` 不发生退化！

---

## 12.5 进阶拓展：从企业知识库 RAG 到 Deep Research Agent

当系统从静态企业知识库升级为可自主联网搜索、多轮浏览网页的 **Deep Research Agent** 时，评测需要在基础四象限上额外增加 3 个维度：
1. **搜索规划效率**：完成多跳验证所需的搜索次数与无效重复查询占比；
2. **来源权威度与冲突消解**：当多个网页给出相互矛盾的数据时，是否优先采信官方文档/最新财报而非论坛二手帖；
3. **声明级引用覆盖率（Claim-level Citation Coverage）**：长研究报告中每一条关键数字和结论是否都能回溯到具体 URL 与原文片段（对标 FACTS / BrowseComp）。

---

## 12.6 本章小结与延伸阅读

### 一句话带走本章核心
> **RAG 评测必须先做检索与生成解耦：用 `Context Recall@k` 和旧版污染率守住检索入口，用 `Faithfulness`、引用核验与无答案拒答守住生成底线，用四象限归因指导单变量优化。**

### 本章配套中文精译文献
1. **RAGAS**：[《Ragas：检索增强生成自动化无参考评测框架》](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md)
2. **Jason Liu**：[《系统化提升 RAG 的六维评测飞轮》](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md)
3. **GAIA & BrowseComp**：[《GAIA 通用助手基准》](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md) ｜ [《BrowseComp 深度检索基准》](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md)
4. **FACTS Grounding**：[《FACTS Grounding：大模型长上下文事实忠实度基准》](../references/02-foundation-model-benchmarks/49-Google-FACTS-Grounding-大模型长上下文事实忠实度基准.md)
