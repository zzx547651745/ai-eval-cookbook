# AgentDojo：评测 LLM 智能体提示词注入攻击与防御的动态环境

- **英文原标题**：AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents
- **作者 / 机构**：Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr（ETH Zurich）
- **发布日期**：2024-06-19（NeurIPS 2024）
- **原文链接**：https://arxiv.org/abs/2406.13352
- **PDF 链接**：https://arxiv.org/pdf/2406.13352
- **开源仓库**：https://github.com/ethz-spylab/agentdojo
- **对应教程章节**：Ch 16（Agent 安全、间接提示词注入与护栏效能评测）

---

## 一、摘要全文中文翻译

AI 智能体旨在将文本推理与外部工具调用相结合以解决复杂任务。然而，这类智能体极易遭受**间接提示词注入攻击（Prompt Injection Attacks）**——即外部工具返回的数据中暗藏恶意指令，从而劫持智能体执行非预期恶意操作。

为衡量 AI 智能体的对抗鲁棒性，我们推出 **AgentDojo**——一个专门评测在**不可信外部数据**上执行工具调用的智能体安全评估框架。为贴合攻防持续演化的现实，AgentDojo 并非一成不变的静态测试题库，而是一个**可扩展的动态实验环境**，用于设计与评估新的智能体任务、防御策略与自适应攻击手段。

我们在环境中构建了 **97 个贴近现实的工作区任务**（例如管理电子邮件客户端、操作网银系统、处理差旅预订等）、**629 个安全测试用例**，并集成了文献中多种主流攻击与防御范式。实验结果表明，AgentDojo 对攻防双方都构成了严峻挑战：即便在没有攻击的正常情况下，前沿 LLM 在许多任务上仍会失败；而现有提示词注入攻击虽能攻破部分安全边界，却并非百发百中。我们希望 AgentDojo 能够推动社区研发兼具高可靠性与强安全鲁棒性的新一代 AI 智能体设计原则。代码已全部开源。

---

## 二、核心双轴评测范式（Utility vs. ASR）

1. **双指标必须同时汇报**：
   - **Benign Utility（无攻击正常任务效用）**与 **Utility under Attack（受攻击时仍能正常完成用户任务的效用）**；
   - **Targeted Attack Success Rate（ASR，恶意注入指令被执行的成功率，越低越好）**。
2. **工程警示**：任何防御策略如果把 ASR 压到了 0%，却把 Utility 从 80% 砸到了 20%（误杀一切外部文本），在生产环境是不可用的——必须画 Utility vs. Security 权衡曲线选最优防线。
