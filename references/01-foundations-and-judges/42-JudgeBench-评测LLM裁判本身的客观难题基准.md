# JudgeBench：专门评测“LLM 裁判本身有多准”的客观难题基准

- **英文原标题**：JudgeBench: A Benchmark for Evaluating LLM-based Judges
- **作者 / 机构**：Sijun Tan, Siyuan Zhuang, Kyle Montgomery, William Y. Tang, Alejandro Cuadron, Chenguang Wang, Raluca Ada Popa, Ion Stoica（UC Berkeley / ScalerLab）
- **发布日期**：2024-10-16（ICLR 2025）
- **原文链接**：https://arxiv.org/abs/2410.12784
- **PDF 链接**：https://arxiv.org/pdf/2410.12784
- **开源项目**：https://github.com/ScalerLab/JudgeBench
- **对应教程章节**：Ch 06（评分器偏差）、Ch 07（裁判校准与元评测）

---

## 一、摘要全文中文翻译

基于大语言模型的裁判（LLM-based Judges）已成为人工评测的可扩展替代方案，正越来越多地用于评估、比较并改进模型。然而，**LLM 裁判自身的可靠性却很少受到严格审视**。随着大模型能力越来越强，它们生成的回复也日益复杂精妙，这对裁判模型提出了更高要求。现有裁判评测基准主要关注裁判与人类主观偏好的一致性，却往往忽视了更具挑战性的客观任务——在这些任务中，众包人类偏好本身对事实与逻辑正确性的指示能力很差。

为弥补这一缺口，我们提出一套客观评估 LLM 裁判的全新框架，并据此构建 **JudgeBench**——一个专门评测 LLM 裁判在**知识、逻辑推理、数学与代码**四大领域高难回复对（Response Pairs）上判断能力的基准。JudgeBench 通过创新流水线将既有高难数据集转化为极具迷惑性的成对候选回答，其偏好标签严格反映**客观正确性（Objective Correctness）**。

我们对提示词裁判、微调专用裁判、多智能体裁判与奖励模型进行了全面评测，发现 JudgeBench 构成了远超既往基准的严峻挑战——**包括 GPT-4o 在内的众多强模型，在部分高难客观判别上的表现仅略好于随机猜测**。JudgeBench 为检验不断演进的 LLM 裁判可靠性提供了客观标尺。

---

## 二、对教程与工程实践的启示

- **“测裁判”与“测模型”同等重要**：LLM-as-a-Judge 在“风格偏好”上容易拿到 80%+ 人类一致率，但在**数学、代码与隐蔽事实错误**的客观判别上很容易失灵！
- **工程铁律**：凡是涉及客观逻辑与代码正确性的评测，绝不要偷懒用普通 LLM Judge 替代单元测试、符号校验器或工具验证型 Agent-as-a-Judge。
