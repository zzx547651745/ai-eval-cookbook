# 生成式 AI 产品架构模式与智能体 Harness 工程（Martin Fowler / Thoughtworks 中文精译）

- **英文原标题**：Emerging Patterns in Building GenAI Products & Exploring Generative AI (Evals, Testing Non-Deterministic Systems & Harness Engineering)
- **作者 / 机构**：Martin Fowler & Thoughtworks 技术团队
- **原文链接**：
  - Emerging Patterns in Building GenAI Products：https://martinfowler.com/articles/gen-ai-patterns.html
  - Exploring Generative AI 系列专栏：https://martinfowler.com/articles/exploring-gen-ai.html
- **对应教程章节**：Ch 01（传统软件测试到 AI 测试演进）、Ch 11（代码 Agent 与 TDD）、Ch 18（Harness 与 CI/CD 工程化）

---

## 一、软件工程视角：如何用确定性工程驾驭随机性大模型？

软件架构大师 Martin Fowler 与 Thoughtworks 团队站在经典软件工程（TDD、持续交付、微服务架构）的视角，系统阐述了开发与测试工程师面对非确定性 AI 时的核心思维转变：**不要指望把大模型本身改造成 100% 确定性的黑盒，而是用高度确定性的“工程围栏与测试脚手架（Harness）”把随机性组件严密包裹起来**。

---

## 二、核心工程模式与测试原则（中文精译）

### 1. 构建分层自动化 Eval 作为新的“测试金字塔”
- **底层（极速确定性测试）**：测试 Prompt 拼装逻辑、工具封装、JSON Schema 解析、重试与降级控制流（用 Mock 隔离真实 LLM，毫秒级运行）。
- **中层（组件级与语义级 Evals）**：将特定 Prompt / RAG 检索 / 工具选择隔离出来，用真实模型跑 Golden Dataset，结合确定性规则断言与经人类验证的 LLM-as-a-Judge 检验相关性与忠实度。
- **顶层（端到端轨迹与线上可观测性）**：监测完整用户会话流程，把线上真实故障轨迹持续沉淀回回归测试集。

### 2. 智能体时代的“Harness Engineering（测试与运行脚手架工程）”
- 随着 Coding Agent 与自主智能体深入研发与业务流程，软件工程师的核心职责正发生迁移——**设计高质量的 Harness** 变得与写业务代码同等重要：
  - **可观测探针（Sensors & Telemetry）**：精准记录 Agent 每一步动作、报错与状态改变；
  - **自动化反馈回路（Automated Verification Loops）**：为 Agent 配备强类型检查、静态分析、单元测试与契约测试（TDD 成为约束 Coding Agent 不跑偏的最强锚点）；
  - **确定性边界控制（Architectural Guardrails）**：通过代码层硬约束（而非口头 Prompt 乞求）限制 Agent 的文件读写范围、API 权限与执行预算。

### 3. 持续交付中的 AI 变更管理
- 将模型版本号、Prompt 模板、检索参数与评测数据集一起纳入持续交付流水线；把 Eval 阈值当作质量红线，同时接受统计学上的微小波动，用趋势监控与显著性检验替代传统“非 0 即 1”的脆性断言。
