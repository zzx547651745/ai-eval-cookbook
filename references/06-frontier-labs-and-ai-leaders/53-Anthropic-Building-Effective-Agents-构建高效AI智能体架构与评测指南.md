# 构建高效的 AI 智能体：工作流、智能体架构与评测原则（Anthropic 中文精译）

- **英文原标题**：Building Effective Agents
- **发布机构**：Anthropic Research（Erik Schluntz & Barry Zhang）
- **原文链接**：https://www.anthropic.com/research/building-effective-agents
- **对应教程章节**：Ch 01（范式认知）、Ch 10–15（全谱系 Agent 架构与评测边界）

---

## 一、核心主旨：越简单的可组合模式，越容易评测与上线

Anthropic 基于与数十个行业团队合作落地智能体的经验指出：**最成功的生产实现往往并不依赖臃肿复杂的黑盒框架，而是使用简单、可组合的底层模式（Composable Patterns）**。文章严格区分了两种截然不同的系统形态：
- **工作流（Workflows）**：由预定义确定性代码路径编排 LLM 与工具（可预测、高一致、易做单元测试）；
- **自主智能体（Agents）**：由 LLM 动态自主规划流程与工具调用，在环境反馈循环中决策（高灵活、高成本、易复合出错，必须配沙箱与强评测护栏）。

---

## 二、五大经典工作流 + 自主 Agent 架构模式（及对应评测要点）

1. **Prompt Chaining（提示词链）**：将任务拆分为顺序步骤，**每一步中间都可插入程序化 Gate 校验断言**，极大降低错误传播。
2. **Routing（前置路由）**：先分类再分发给专属 Prompt 或不同体量模型（既提精度又降成本，需独立评测路由分类混淆矩阵）。
3. **Parallelization（并行化：分片 Sectioning / 投票 Voting）**：将子任务并行加速，或用多次独立运行投票提升关键判断与安全护栏置信度。
4. **Orchestrator-Workers（总控-执行者）**：中央 LLM 动态拆解未知子任务并派发给 Worker，最后汇总（对应 Multi-Agent 轨迹与交接评测）。
5. **Evaluator-Optimizer（评估器-优化器循环）**：一个 LLM 生成、另一个 LLM 按清晰准则给反馈并迭代改写——天然要求具备高质量、经校准的 Evaluator。
6. **Autonomous Agents（自主循环智能体）**：核心前提是拥有**“环境真实 Ground Truth 反馈”**（例如工具返回值、代码测试结果、系统状态），并必须配置**最大迭代步数、沙箱隔离与人工检查点（Checkpoints）**。

---

## 三、对工具设计与评测的黄金建议（ACI：Agent-Computer Interface）

- **像打磨 UI（人机界面）一样打磨 ACI（智能体-工具界面）**：很多时候“Agent 评测分低”不是模型蠢，而是工具参数设计反人类、报错信息模糊或格式容易转义出错。
- **通过评测驱动工具防错（Poka-yoke）**：在真实评测集上反复观察 Agent 调错参数的轨迹，然后直接修改工具接口签名（例如强制使用绝对路径、精简返回 JSON 噪声），往往比狂改 10 遍 Prompt 见效更快。
