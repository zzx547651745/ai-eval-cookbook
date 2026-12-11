# Ragas：检索增强生成（RAG）自动化无参考评测框架

- **英文原标题**：Ragas: Automated Evaluation of Retrieval Augmented Generation
- **作者 / 机构**：Shahul Es, Jithin James, Luis Espinosa-Anke, Steven Schockaert（Exploding Gradients / Cardiff University）
- **发布日期**：2023-09-26（EACL 2024）
- **原文链接**：https://arxiv.org/abs/2309.15217
- **PDF 链接**：https://arxiv.org/pdf/2309.15217
- **开源仓库**：https://github.com/explodinggradients/ragas
- **对应教程章节**：Ch 12（RAG 与深度研究 Agent 评测）

---

## 一、摘要全文中文翻译

我们提出 **Ragas（Retrieval Augmented Generation Assessment）**——一个面向检索增强生成（RAG）流水线的**无参考答案（Reference-Free）自动化评测框架**。RAG 系统由检索模块与基于 LLM 的生成模块协同构成，通过向大模型注入来自参考文本库的外部知识，使 LLM 成为用户与知识库之间的自然语言交互层，从而显著降低幻觉风险。

然而，评测 RAG 架构极具挑战，因为必须同时考量多个相互关联的维度：检索系统能否精准召回高度相关且聚焦的上下文片段、LLM 能否忠实地利用这些检索片段作答，以及最终生成答案本身的质量。借助 Ragas，我们提出了一套**无需依赖昂贵人工标注标准答案（Ground Truth）**即可对上述不同维度进行独立量化的指标体系。我们认为，此类框架能够大幅加速 RAG 架构的迭代评测周期，这在 LLM 加速落地的当下尤为关键。

---

## 二、核心四维解耦指标与工程应用

1. **生成层指标**：
   - **Faithfulness（忠实度）**：先将回答拆成原子陈述句，再逐句核验是否能由检索到的 Context 推导出来——直接量化“无中生有式幻觉”；
   - **Answer Relevance（答案相关性）**：反向由回答生成可能对应的问题，与原始用户提问算语义相似度，揪出“答非所问”或“漏答核心诉求”。
2. **检索层指标**：
   - **Context Precision / Relevance（上下文信噪比）**：召回片段中真正有用的占比及排序位置；
   - **Context Recall（上下文召回率，有参考答案时）**：回答所需关键事实是否全部被检索进来。
3. **工程价值**：把 RAG 排障彻底解耦为“检索团队改切块/Embedding/Rerank”与“应用团队改 Prompt/换生成模型”，终结互相甩锅。
