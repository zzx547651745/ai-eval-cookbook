# RewardBench：大语言模型奖励模型（Reward Models）评测基准

- **英文原标题**：RewardBench: Evaluating Reward Models for Language Modeling
- **作者 / 机构**：Nathan Lambert, Valentina Pyatkin, Jacob Morrison, LJ Miranda, Yejin Choi, Noah A. Smith, Hannaneh Hajishirzi 等（AllenAI / University of Washington）
- **发布日期**：2024-03-20
- **原文链接**：https://arxiv.org/abs/2403.13787
- **PDF 链接**：https://arxiv.org/pdf/2403.13787
- **开源仓库**：https://github.com/allenai/reward-bench
- **对应教程章节**：Ch 06–07（评分器、奖励模型与裁判选型）

---

## 一、摘要全文中文翻译

奖励模型（Reward Models, RMs）是通过 RLHF 将预训练大模型与人类偏好对齐的核心枢纽，但针对奖励模型本身的评测研究却长期匮乏。评估奖励模型不仅能帮助我们理解对齐技术黑盒内部的运作机理，还能揭示模型究竟内化了怎样的价值观；同时，开源社区在奖励模型训练与分析方面也缺少系统资源。

为增进对奖励模型的科学认知，我们推出 **RewardBench**——一个涵盖评测数据集与代码库的综合基准。RewardBench 由一系列 `Prompt–Chosen–Rejected` 三元组构成，跨越**通用对话（Chat）、高难对话（Chat-Hard）、安全合规（Safety）与复杂推理（Reasoning）**四大领域，专门测试奖励模型在具有挑战性、结构化及分布外（OOD）查询上的分辨能力。特别地，我们构建了包含细微但可客观验证差异（例如代码 Bug、隐蔽事实错误）的对比题集。

在 RewardBench 榜单上，我们对采用直接极大似然分类器训练的显式奖励模型与通过 DPO 得到的隐式奖励模型展开了系统评测，并揭示了各类奖励模型在**拒答倾向（过度拒答/漏拒答）、推理局限与指令遵循短板**上的多项核心发现，加深了社区对 RLHF 对齐过程的理解。

---

## 二、对教程与工程实践的启示

- 企业除了用通用大语言模型写 Prompt 当 Judge 外，越来越多团队选择部署低成本、低延迟的**专用奖励模型（RM / 判别式评分器）**做批量自动打分与 Best-of-N 采样——RewardBench 是选型与评估这类专用裁判模型的核心标尺。
