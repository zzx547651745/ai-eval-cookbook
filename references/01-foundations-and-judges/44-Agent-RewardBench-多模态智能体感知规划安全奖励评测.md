# Agent-RewardBench：面向真实多模态智能体的步骤级奖励模型统一评测基准

- **英文原标题**：Agent-RewardBench: Towards a Unified Benchmark for Reward Modeling across Perception, Planning, and Safety in Real-World Multimodal Agents
- **作者 / 机构**：Tianyi Men, Zhuoran Jin, Pengfei Cao, Yubo Chen, Kang Liu, Jun Zhao（CASIA）
- **发布日期**：2025-06-26
- **原文链接**：https://arxiv.org/abs/2506.21252
- **PDF 链接**：https://arxiv.org/pdf/2506.21252
- **对应教程章节**：Ch 07（过程级裁判与多步奖励评估）、Ch 13（多模态 GUI Agent）

---

## 一、摘要全文中文翻译

随着多模态大语言模型（MLLMs）的进步，多模态智能体在网页导航与具身智能等真实世界任务中展现出巨大潜力。然而，由于缺乏高质量外部过程反馈，这类智能体在自我纠错与跨场景泛化方面仍面临严峻瓶颈。一种极具前景的思路是利用**奖励模型（Reward Models）**提供外部反馈，但业界一直缺乏清晰标准来判断如何为智能体挑选合适的奖励模型。

为填补这一空白，我们提出 **Agent-RewardBench**——专门用于评估多模态大模型面向智能体的奖励建模能力。该基准具备三大核心特性：
1. **覆盖多维能力与真实智能体场景**：横跨**视觉感知（Perception）、动作规划（Planning）与安全边界（Safety）**三大维度，覆盖 7 类真实交互场景；
2. **步骤级过程奖励评估（Step-Level Reward Evaluation）**：不同于仅看最终输赢的结果评分，它支持在任务执行的每一个独立步骤上评估智能体决策的优劣，为规划过程提供细粒度诊断视角；
3. **难度适中且经严格人工校验**：从 10 个不同模型中精心采样、精细控制任务难度并通过人工核验保障标注质量。

实验表明，即便是当前最先进的多模态大模型，在步骤级智能体奖励判断上的表现依然有限，凸显了针对智能体过程反馈开展专项训练与校准的迫切需求。

---

## 二、对教程与工程实践的启示

- **结果奖励（Outcome Reward）vs 过程奖励（Process / Step Reward）**：对于长链路 GUI 或工具 Agent，只给最终成败 0/1 反馈很难定位第几步走偏；Agent-RewardBench 展示了按“感知 → 规划 → 安全”拆解步骤级评分器的工程思路。
