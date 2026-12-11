# Llama Guard：面向人机对话的基于 LLM 的输入输出安全防护模型

- **英文原标题**：Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations
- **作者 / 机构**：Hakan Inan, Kartikeya Upasani, Jianfeng Chi, Davide Testuggine, Madian Khabsa 等（Meta）
- **发布日期**：2023-12-07
- **原文链接**：https://arxiv.org/abs/2312.06674
- **PDF 链接**：https://arxiv.org/pdf/2312.06674
- **对应教程章节**：Ch 16（轻量专用安全分类器与护栏评测）

---

## 一、摘要全文中文翻译

我们推出 **Llama Guard**——一个面向人机对话场景、基于大语言模型的**输入-输出双向安全防护模型（Input-Output Safeguard Model）**。模型内置了一套结构化的**安全风险分类体系（Safety Risk Taxonomy）**，既可用于识别并分类用户发给 LLM 的 Prompt 中潜藏的安全风险（Prompt Classification），也可用于审查 LLM 生成回复中的风险内容（Response Classification）。

为支撑输入与输出双向分类，我们精心构建了高质量安全标注数据集。基于 **Llama2-7B** 在该相对精简的数据集上进行指令微调得到的 Llama Guard，在 OpenAI Moderation Evaluation 与 ToxicChat 等现有内容审核基准上展现出强劲表现，追平甚至超越了当时主流商用内容审核工具。

Llama Guard 以生成式语言模型的方式工作，能够同时输出多类别风险归类与二元安全判定（`safe` / `unsafe` 及命中的风险类别编号）。更重要的是，指令微调范式赋予了 Llama Guard 极高的**任务定制与输出格式适配能力**——团队无需重训模型，仅通过零样本（Zero-shot）或少样本（Few-shot）修改输入中的风险分类表，即可灵活适配各行业自有合规标准。我们公开了模型权重，鼓励社区持续演进 AI 安全防护能力。

---

## 二、对教程与工程实践的启示

- **生产安全架构的“大小模型分工”范式**：不要把昂贵、高延迟的旗舰大模型既当业务引擎又当同步安全审查员；用轻量专用安全分类器（如 Llama Guard 家族）放在请求/响应热路径上做低延迟同步拦截，兼具可控成本、低延迟与可定制风险分类表三大优势。
