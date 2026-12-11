# LiveCodeBench：面向代码大语言模型的全面、无污染评测

- **英文原标题**：LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code
- **作者 / 机构**：Naman Jain, King Han, Alex Gu, Wen-Ding Li, Armando Solar-Lezama, Koushik Sen, Ion Stoica 等（UC Berkeley / MIT / Cornell）
- **发布日期**：2024-03-12
- **原文链接**：https://arxiv.org/abs/2403.07974
- **PDF 链接**：https://arxiv.org/pdf/2403.07974
- **对应教程章节**：Ch 08（代码基座抗污染评测）、Ch 11（代码 Agent 评测对比）

---

## 一、摘要全文中文翻译

应用于代码场景的大语言模型（LLMs）已成为备受学术界与工业界瞩目的重要领域。然而，随着新一代高性能 LLM 层出不穷，现有的静态评测基准（如 HumanEval、MBPP）已不足以准确评估其真实能力。

本项工作提出 **LiveCodeBench**——一个全面且无污染的代码大模型评测基准，能够随时间推移持续从三大编程竞赛平台（**LeetCode、AtCoder 与 Codeforces**）收集最新题目。值得强调的是，除传统的代码生成外，我们的基准还系统覆盖了更广泛的编程相关能力，包括**代码自修复（Self-Repair）、代码执行推演（Code Execution）以及测试输出预测（Test Output Prediction）**。

论文初版即收录了 2023 年 5 月至 2024 年 5 月间发布的 400 道高质量竞赛编程题，并对 18 个基座模型与 34 个指令微调模型进行了评测。我们系统呈现了关于数据污染的实证发现、全景性能对比、现有静态基准上的潜在过拟合现象以及精细的模型横向对比，并向社区开源了全部 Prompt、模型输出以及可扩展的场景评测工具包。

---

## 二、核心贡献与工程启示

1. **时间戳切分（Temporal Cut-off）精准验污染**：将题目按发布日期分组，对比模型在“知识截止日期之前”与“之后”的通过率断崖——如果某模型旧题 90%、新题骤降到 30%，即可实锤数据污染或过拟合。
2. **四维代码能力矩阵**：超越单一 `Code Generation`，同步考核 **Self-Repair（看报错改代码）**、**Execution（模拟运行推算输出）**与 **Test Output Prediction**，与真实研发和 Coding Agent 所需能力高度契合。
