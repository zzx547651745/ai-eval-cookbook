# Chatbot Arena：基于人类偏好的开放大语言模型评测平台

- **英文原标题**：Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference
- **作者 / 机构**：Wei-Lin Chiang, Lianmin Zheng, Ying Sheng, Anastasios Nikolas Angelopoulos, Michael Jordan, Joseph E. Gonzalez, Ion Stoica 等（UC Berkeley / LMSYS）
- **发布日期**：2024-03-07
- **原文链接**：https://arxiv.org/abs/2403.04132
- **PDF 链接**：https://arxiv.org/pdf/2403.04132
- **平台地址**：https://chat.lmsys.org
- **对应教程章节**：Ch 03（统计置信区间与排序模型）、Ch 08（人类双盲偏好评测）

---

## 一、摘要全文中文翻译

大语言模型（LLMs）开启了前所未有的能力与应用空间，但如何准确评估模型与人类偏好之间的对齐程度仍是重大挑战。为此，我们推出 **Chatbot Arena**——一个基于人类偏好的开放式 LLM 评测平台。我们的方法采用**匿名双盲成对比较（Pairwise Comparison）**机制，通过众包汇聚多元化真实用户群体的偏好判断。

平台持续运行数月已积累超过 **24 万条真实人类投票**。本文系统介绍了平台架构、已收集数据的分布特征，以及我们用于高效、准确评估和排序模型的经典统计方法（Bradley-Terry 模型、Bootstrap 置信区间与自适应抽样配对）。分析验证表明，众包提问具备充分的多样性与区分度，且众包用户投票与领域专家评审员之间存在高度一致性，从而为 Chatbot Arena 的公信力奠定了坚实基础。凭借独特的开放性与真实用户信号价值，Chatbot Arena 已成为全球最具影响力的 LLM 排行榜之一，被各大模型厂商与开发者广泛引用。

---

## 二、统计方法与生产使用边界

1. **匿名双盲 + 成对比较 + Bradley-Terry 排序**：相比让用户直接给单个模型打 1–5 分，双盲 A/B 对比大幅降低了打分尺度漂移，并用 Bootstrap 给出每个模型排名的 95% 置信区间（而非虚假精确的单一整数排名）。
2. **合理使用边界（教材必提醒）**：
   - Chatbot Arena 极擅长衡量通用对话体感，但天然偏爱**格式美观、排版友好、回答详尽**的风格（后续平台也专门引入了 Style Control 风格控制榜单）；
   - 它**绝不能替代业务私有黄金评测集**（尤其是结构化工具调用、特定行业合规、RAG 忠实度与成本/延迟约束）。
