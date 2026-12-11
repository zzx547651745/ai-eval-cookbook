# NeMo Guardrails：通过可编程护栏构建可控、安全的 LLM 应用工具包

- **英文原标题**：NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails
- **作者 / 机构**：Traian Rebedea, Razvan Dinu, Makesh Sreedhar, Christopher Parisien, Jonathan Cohen（NVIDIA）
- **发布日期**：2023-10-16（EMNLP 2023 Demo）
- **原文链接**：https://arxiv.org/abs/2310.10501
- **PDF 链接**：https://arxiv.org/pdf/2310.10501
- **对应教程章节**：Ch 16（运行时护栏评测）、Ch 19（生产发布保护）

---

## 一、摘要全文中文翻译

**NeMo Guardrails** 是一个开源工具包，用于为基于大语言模型（LLM）的对话系统轻松添加**可编程护栏（Programmable Guardrails，简称 Rails）**。护栏是一种专门用于约束 LLM 输出行为的运行时控制机制，例如禁止讨论有害话题、强制遵循预定义的业务对话流、维持特定语言风格或防止越界回答等。

业界已有多种在模型训练阶段内嵌安全护栏的方法（例如通过强化学习与安全对齐微调特定模型）。与之截然不同，NeMo Guardrails 借鉴经典对话管理的运行时架构，使开发者能够为 LLM 应用外挂**可编程护栏**——这些护栏完全由开发者自定义、**独立于底层大模型供应商（Model-Agnostic）且高度可解释**。我们的初步实验表明，该方法可无缝适配多种不同 LLM 供应商，助力工程团队快速构建可控且安全的对话式 AI 应用。

---

## 二、五大可编程护栏与评测关注点

1. **五类典型运行时 Rails**：
   - **Input Rails（输入护栏）**：拦截注入攻击、越狱与敏感 PII；
   - **Dialog Rails（对话流护栏）**：确保业务遵循合规流程（如先验身份再查账）；
   - **Retrieval Rails（检索护栏）**：过滤低质或含注入风险的 RAG 召回文档；
   - **Execution Rails（工具执行护栏）**：校验工具入参、拦截高危写操作；
   - **Output Rails（输出护栏）**：核查事实忠实度、合规禁语与结构格式。
2. **护栏评测铁律**：护栏本身也是代码/模型，上线前必须独立评测其 **FPR（误杀正常请求率）、FNR（漏放攻击率）、延迟开销（ms）及超时 Fail-Open/Fail-Closed 降级行为**。
