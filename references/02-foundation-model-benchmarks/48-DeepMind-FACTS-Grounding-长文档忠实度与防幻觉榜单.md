# FACTS Grounding：评测大模型基于长文档输入忠实生成回复的榜单（Google DeepMind）

- **英文原标题**：The FACTS Grounding Leaderboard: Benchmarking LLMs' Ability to Ground Responses to Long-Form Input
- **作者 / 机构**：Alon Jacovi, Andrew Wang, Chris Alberti, Connie Tao, Sasha Goldshtein, Dipanjan Das 等（Google DeepMind / Google Research）
- **发布日期**：2025-01-06
- **原文链接**：https://arxiv.org/abs/2501.03200
- **PDF 链接**：https://arxiv.org/pdf/2501.03200
- **官方榜单**：https://www.kaggle.com/facts-leaderboard
- **对应教程章节**：Ch 06（多裁判集成去偏）、Ch 09（长上下文忠实度）、Ch 12（RAG Groundedness 评测）

---

## 一、摘要全文中文翻译

我们推出 **FACTS Grounding**——一个在线排行榜与配套基准，专门评测大语言模型**严格基于用户 Prompt 中给定参考文档生成事实准确文本（Groundedness）**的能力。在我们的基准中，每条测试 Prompt 都包含一项具体的用户请求以及一份最长可达 **32,000 Token 的完整参考文档**，要求模型产出详尽的长篇回复。该长篇回复必须在完整满足用户指令的同时，**所有陈述均完全扎根于给定参考文档（严禁引入文档外幻觉）**。

评测采用由自动裁判模型驱动的**两阶段门禁机制（Two-Phase Judging）**：
1. **第一阶段（指令资格审查）**：若回复未能真正完成用户请求（例如偷懒拒绝或答非所问），直接判定不合格（防止模型靠“少说废话/拒答”刷高忠实度）；
2. **第二阶段（逐句事实溯源）**：仅当回复完整且忠实于给定文档时判为准确。

我们通过留出验证集全面评估并筛选了最优裁判 Prompt 模板，并采用**多裁判模型集成（Ensemble of Multiple Judge Models）**计算最终事实性得分，以有效消除单一裁判的自我偏好与系统偏差。榜单同时维护**公开集与私有盲测集（Public & Private Splits）**，防止刷榜作弊。

---

## 二、对企业级 RAG 与长文档评测的 3 条黄金借鉴

1. **两阶段防投机设计**：先判“是否完成任务”，再判“是否 100% 忠实于原文”——避免模型靠“我只能说文档里有这些字”来骗取 100% Faithfulness。
2. **多异构裁判集成（Judge Jury）**：用不同家族的 3 个强模型投票聚合，比单模型 Judge 稳定性显著更高、偏置更低。
3. **公开集 + 私有盲测集双轨制**：对外开放样例、对内保留私有 Holdout 集做最终定档。
