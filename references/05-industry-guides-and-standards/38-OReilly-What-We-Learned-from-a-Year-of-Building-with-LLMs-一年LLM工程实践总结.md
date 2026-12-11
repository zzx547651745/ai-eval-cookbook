# 一年 LLM 工程实践我们学到了什么（O'Reilly 联合长文中文精译）

- **英文原标题**：What We Learned from a Year of Building with LLMs
- **作者**：Eugene Yan, Bryan Bischof, Charles Frye, Hamel Husain, Jason Liu, Shreya Shankar（O'Reilly Radar）
- **原文链接**：https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/
- **对应教程章节**：Ch 01（全局工程观）、Ch 04–07（评测闭环）、Ch 18–19（EvalOps 与生产运营）

---

## 一、全篇总纲：做 Demo 极易，做可靠生产系统极难

这篇文章由 6 位深度一线实战的 AI 工程师联合撰写，被公认为现代 AI Engineering 的里程碑宣言。全篇分为**战术篇（Tactical）、运营篇（Operational）与战略篇（Strategic）**三部分，反复印证一条核心真理：**决定 AI 产品成败的不是最新最贵的模型本身，而是围绕模型搭建的评测、数据飞轮与工程系统设计**。

---

## 二、三大篇章核心经验中文精译

### 第一部分：战术篇（Prompt、RAG、微调与工作流设计）
1. **榨干 Prompt 工程再谈微调**：优先使用清晰的结构化指令、高质量 Few-shot 示例、思维链（CoT）与结构化输出（如 Pydantic / JSON Schema），把大任务拆成多个简单确定性子步骤。
2. **RAG 的成败一半在检索与数据清洗**：重视混合检索（BM25 + 向量）、重排（Rerank）与文档元数据；始终用真实查询评估召回率，而不是盲目换大模型。
3. **控制输出与防幻觉**：要求模型在上下文证据不足时显式拒答（“我不知道”），并对结构化输出设置重试与确定性校验护栏。

### 第二部分：运营篇（评测、观测、数据与成本——本教程最核心）
1. **一切改进必须建立在自动化评测之上**：用代码断言 + 经校准的 LLM Judge 替代人工拍脑袋；从少量真实失败案例建起黄金集，并让评测随产品一起演进。
2. **建立“数据飞轮（Data Flywheel）”**：将线上全链路日志（输入、检索文档、中间步骤、输出、用户显式/隐式反馈）完整留存，定期做错误分析并回流到测试集与 Prompt/微调优化。
3. **重视幻觉、延迟与成本的工程权衡**：利用流式输出（Streaming）改善体感延迟，利用提示词缓存（Prompt Caching）、语义缓存与大小模型分级路由控制推理开销。

### 第三部分：战略篇（产品与团队组织）
1. **不要为了用 AI 而造复杂自主 Agent**：在可靠度不够时，**结构化工作流 + 适度人工确认（Human-in-the-Loop）** 远比失控的“全自动黑盒 Agent”更有商业价值。
2. **全团队一起看样本（Look at Your Data）**：产品、开发、测试与算法必须共同定期阅读线上真实 Badcase 轨迹，这是消除团队认知偏差、快速提升 AI 产品质量最廉价也最有效的方法。
