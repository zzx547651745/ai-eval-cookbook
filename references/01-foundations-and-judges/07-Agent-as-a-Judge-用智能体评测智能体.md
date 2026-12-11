# Agent-as-a-Judge：用智能体评测智能体

- **英文原标题**：Agent-as-a-Judge: Evaluate Agents with Agents
- **作者 / 机构**：Mingchen Zhuge, Changsheng Zhao, Dylan Ashley, Jürgen Schmidhuber 等（KAUST / Meta AI）
- **发布日期**：2024-10-14（ICML）
- **原文链接**：https://arxiv.org/abs/2410.10934
- **PDF 链接**：https://arxiv.org/pdf/2410.10934
- **对应教程章节**：Ch 07（从 LLM-as-a-Judge 到 Agent-as-a-Judge）

---

## 一、摘要全文中文翻译

现有的评测技术已难以胜任智能体系统（Agentic Systems）的评估需求：这些方法要么只关注最终结果而完全忽视智能体逐步执行的过程本质，要么需要耗费极其高昂的人工成本。为突破这一瓶颈，我们提出 **Agent-as-a-Judge** 框架——即**使用智能体系统来评测智能体系统**。这是对 LLM-as-a-Judge 范式的自然演进，通过引入智能体化能力，能够在整个任务求解过程中提供细粒度的中间过程反馈。

我们将 Agent-as-a-Judge 应用于代码生成与自动化开发任务。为克服现有基准的缺陷并为 Agent-as-a-Judge 提供概念验证测试床，我们构建了全新基准 **DevAI**，包含 55 个贴近真实的自动化 AI 开发任务，并附带丰富的人工标注（总计 365 条分层级的用户需求）。我们使用 Agent-as-a-Judge 对三大主流智能体系统进行了基准评测，实验发现 **Agent-as-a-Judge 在准确度与可靠性上大幅超越传统 LLM-as-a-Judge，且达到了与人工专家评测基线相当的可靠水平**。总而言之，Agent-as-a-Judge 通过为动态、可扩展的自我改进提供丰富且可靠的奖励信号，标志着现代智能体评测向前迈出了坚实一步。

---

## 二、从 LLM-as-a-Judge 到 Agent-as-a-Judge 的范式升级

| 维度 | 传统 LLM-as-a-Judge | Agent-as-a-Judge |
| :--- | :--- | :--- |
| **工作模式** | 被动单轮：把全部文本塞进一个大 Prompt 一次性打分 | 主动多步：具备规划、工具调用与环境探查能力 |
| **取证能力** | 仅看截断后的静态日志，看不见真实文件/DB/运行结果 | 可主动**读代码文件、查数据库状态、运行验证命令**收集证据 |
| **长轨迹表现** | 面对几十步工具调用易出现上下文遗忘与漏判 | 按需求清单（Requirements）逐条定向核验中间产物与终态 |
| **人类对齐度** | 在复杂工程任务上显著落后于专家 | 接近人工专家基线，同时成本与耗时远低于人工评审 |

---

## 三、对教程与工程实践的启示

- 面对复杂的 Coding Agent、长链路 Multi-Agent 或多文件产物评审，不要把几万 Token 的原始日志直接扔给单次 LLM Judge，而应设计**带只读取证工具的评测 Agent**，按分层需求清单逐项核查真实产物。
