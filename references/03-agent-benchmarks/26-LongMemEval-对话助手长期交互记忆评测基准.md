# LongMemEval：对话助手长期交互记忆评测基准

- **英文原标题**：LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **作者 / 机构**：Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu（UCLA / Tencent AI Lab / UCSD）
- **发布日期**：2024-10-14（ICLR 2025）
- **原文链接**：https://arxiv.org/abs/2410.10813
- **PDF 链接**：https://arxiv.org/pdf/2410.10813
- **开源项目**：https://github.com/xiaowu0162/LongMemEval
- **对应教程章节**：Ch 15（长期记忆、长周期自主与多智能体协作评测）

---

## 一、摘要全文中文翻译

近期基于大语言模型（LLM）的对话助手纷纷集成记忆组件，以持续追踪用户与助手的交互历史，从而提供更精准、个性化的回复。然而，它们在持续多轮跨会话交互中的长期记忆能力仍缺乏系统评估。

我们推出 **LongMemEval**——一个全面的评测基准，专门评估对话助手的**五大核心长期记忆能力**：
1. **信息抽取（Information Extraction）**；
2. **跨会话多跳推理（Multi-Session Reasoning）**；
3. **时间推理（Temporal Reasoning）**；
4. **知识更新（Knowledge Updates，新事实覆盖旧记忆）**；
5. **诚实拒答（Abstention，不瞎编历史中不存在的事实）**。

LongMemEval 包含 **500 道精心设计的测试问题**，嵌入到长度可自由扩展的用户-助手历史对话流中。实验表明，该基准对现有记忆系统构成了严峻挑战：商用对话助手与长上下文大模型在持续跨会话记忆任务中均出现了**高达 30% 的准确率下滑**。进一步地，我们提出了一个将长期记忆系统拆解为**索引（Indexing）、检索（Retrieval）与阅读（Reading）**三阶段的统一框架，并基于实验洞察提出会话粒度拆解、事实增强键扩展与时间感知查询扩展等优化策略，显著提升了记忆召回率与下游问答准确率。基准与代码已全部开源。

---

## 二、对教程与工程实践的启示

- **记忆 Agent 评测的黄金五维分类**：几乎所有企业级个性化记忆助手的评测集都可以直接照搬 LongMemEval 的 5 个维度配比，尤其是最容易出事故的 **知识冲突更新（Knowledge Update）** 与 **时间推理（Temporal Reasoning）**。
- **三阶段归因解耦**：将记忆故障精准定位到 `写入/索引阶段`、`召回/检索阶段` 还是 `阅读/合成阶段`，避免笼统归咎于“模型记性不好”。
