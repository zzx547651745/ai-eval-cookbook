# FrugalGPT：如何在降低大模型调用成本的同时提升性能

- **英文原标题**：FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance
- **作者 / 机构**：Lingjiao Chen, Matei Zaharia, James Zou（Stanford University）
- **发布日期**：2023-05-09（TMLR 2024）
- **原文链接**：https://arxiv.org/abs/2305.05176
- **PDF 链接**：https://arxiv.org/pdf/2305.05176
- **对应教程章节**：Ch 09（帕累托选型）、Ch 19（FinOps 成本治理与模型级联）

---

## 一、摘要全文中文翻译

市面上按量付费的大语言模型（LLMs）正呈爆发式增长。我们系统调研了主流 LLM API（如 GPT-4、ChatGPT、J1-Jumbo 等）的调用成本，发现不同模型之间存在高度异构的定价体系，**调用单价差异可达两个数量级（100 倍以上）**。因此，在大规模查询与海量文本处理场景下直接全量调用昂贵模型会产生极其高昂的开销。

受此驱动，我们系统归纳并探讨了用户可用于大幅降低 LLM 推理成本的**三大核心策略**：
1. **Prompt 适配与压缩（Prompt Adaptation）**：精简冗长 Prompt 与合并批量查询以减少输入 Token；
2. **LLM 近似替代（LLM Approximation）**：通过语义缓存（Completion Cache）与微调轻量专用小模型替代高频重复的大模型调用；
3. **LLM 级联（LLM Cascade）**：按模型成本由低到高依次调用，先由便宜模型作答并经打分器评估置信度，仅在不够可靠时逐级升级至更强、更贵的模型。

作为代表性实现，我们提出 **FrugalGPT**——一种简洁灵活的 LLM 级联框架，能够自动学习针对不同查询应组合使用哪些模型以实现降本增效。实验表明，FrugalGPT 能够在**保持与最强单体模型（如 GPT-4）同等性能的前提下降低高达 98% 的 API 成本**，或者在**相同预算下将准确率相比 GPT-4 再提升 4%**。本文的思想与实证发现为可持续、高性价比地规模化使用大语言模型奠定了理论与工程基础。

---

## 二、工程权衡提示（级联 Cascading 的适用边界）

- **优势**：在离线批处理、文档抽取、数据标注与异步评测场景下，Cascading 的质量兜底能力极强、降本效果惊人。
- **短板**：在实时流式对话场景中，若便宜模型答错触发二次升级，最坏首字延迟（P99 TTFT）会成倍恶化——因此实时交互场景通常优先采用下一篇 **RouteLLM（前置动态路由）** 配合 **Prompt Caching**。
