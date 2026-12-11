# IFEval：大语言模型可验证指令遵循评测

- **英文原标题**：Instruction-Following Evaluation for Large Language Models (IFEval)
- **作者 / 机构**：Jeffrey Zhou, Tianjian Lu, Swaroop Mishra, Siddhartha Brahma, Denny Zhou, Le Hou 等（Google Research）
- **发布日期**：2023-11-14
- **原文链接**：https://arxiv.org/abs/2311.07911
- **PDF 链接**：https://arxiv.org/pdf/2311.07911
- **开源代码**：https://github.com/google-research/google-research/tree/master/instruction_following_eval
- **对应教程章节**：Ch 06（确定性代码评分器）、Ch 08（通用基座指令遵循评测）

---

## 一、摘要全文中文翻译

遵循自然语言指令是大语言模型（LLMs）最核心的能力之一。然而，对该能力的评测长期缺乏统一标准：人工评测成本高、速度慢且难以客观复现，而基于 LLM 的自动评测则可能存在系统偏差，或受限于裁判模型自身的能力上限。

为克服上述问题，我们提出面向大语言模型的**指令遵循评测基准（Instruction-Following Eval, IFEval）**。IFEval 是一种简单直观且极易复现的评测基准，聚焦于一组**“可客观验证的指令（Verifiable Instructions）”**，例如“撰写超过 400 个词”以及“至少提及关键词 AI 三次”。我们系统梳理了 **25 类可验证指令**，并构建了约 **500 条测试 Prompt**，每条 Prompt 包含一项或多项可验证约束。我们在市面上两款主流大模型上展示了评测结果，并开源了全部代码与数据集。

---

## 二、25 类可验证约束与工程价值

1. **代表性程序可验证维度**：字数/句数/段落数上下限、关键词出现频次与禁用词、输出格式（严格 JSON / Markdown 标题 / 列表项数量）、大小写规则、标点符号限制、特定开头/结尾句式、双语重复等。
2. **严格指标 vs 宽松指标（Strict vs. Loose Accuracy）**：分别评估原始输出直接过检率，以及做轻量格式清洗（如剥离 Markdown 代码围栏）后的通过率，并区分 **Prompt-level**（整条指令全约束同时满足）与 **Instruction-level**（单个子约束满足率）。
3. **对工程实践的启发**：业务系统中大量的格式、长度、合规、结构化输出要求都可以模仿 IFEval 写成 **100% 确定性 Python 规则断言**，零延迟、零成本且无裁判噪声。
