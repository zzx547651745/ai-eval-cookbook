# 系统化提升 RAG 的评测飞轮方法论（Jason Liu 中文精译）

- **英文原标题**：Systematically Improving Your RAG（及配套文章 *The RAG Playbook*）
- **作者**：Jason Liu（`Instructor` 结构化输出库作者，顶级 AI 应用工程顾问）
- **原文链接**：
  - Systematically Improving Your RAG：https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/
  - The RAG Playbook：https://jxnl.co/writing/2024/08/19/the-rag-playbook/
- **对应教程章节**：Ch 05（合成测试集与错误聚类）、Ch 12（RAG 与深度研究 Agent 评测）

---

## 一、核心工程信条：先评检索，再评生成！

Jason Liu 在大量企业 RAG 咨询项目中发现一个高频通病：团队一遇到回答不准，就疯狂调生成模型的 System Prompt 或换更贵的旗舰模型；但事实是——**如果你的检索器根本没把包含答案的文档块召回进来，哪怕换神仙模型也只会更流利地编造幻觉**。

因此，RAG 工程的第一铁律是：**先把检索模块当成独立搜索引擎做极速单元测试（算 Recall@k / MRR / NDCG），把检索召回调到足够高，再去优化生成模型！** 检索评测不调大模型、毫秒级跑完、零成本，迭代速度比端到端评测快 100 倍。

---

## 二、RAG 六维核心关系评测矩阵（The 6 Core RAG Evaluations）

Jason Liu 将 RAG 链路拆解为三个实体（**Query 查询、Context 检索片段、Response 最终回答**）之间的核心验证关系：
1. **Query → Context（检索相关性 & 召回率）**：召回的文档块是否真正覆盖并匹配用户意图（检索侧核心指标）；
2. **Context → Response（忠实度 Faithfulness）**：最终回答的每一条陈述是否严格源自召回上下文，杜绝无中生有；
3. **Query → Response（答案相关性与完备性）**：回答是否真正解决了用户问题，而不是围绕上下文答非所问；
4. **Query → Rewritten Query / Metadata Filter（查询理解与路由准确率）**：针对多库/带过滤条件的企业 RAG，单独评测时间/部门/文档类型过滤参数有没有提对。

---

## 三、数据驱动的 RAG 持续改进飞轮

1. **冷启动用合成数据跑通检索基线**：直接从企业现有文档块反向生成“带标准文档 ID 映射的合成查询集”，第一天就能算出 Embedding + Chunk 切块策略的精确 Recall@k 与 MRR。
2. **线上聚类找高价值空白区（Topic & Failure Clustering）**：对线上真实用户提问做主题聚类，画出 **“提问频次 × 满意度/召回率”四象限图**——优先补齐“高频提问但低召回/知识库缺失”的头号痛点区。
3. **把 RAG 当推荐系统做重排与元数据工程**：结合结构化过滤、混合检索（BM25 + 向量）、专职 Reranker 与表格/PDF 专用解析器，每改一个组件立刻在检索黄金集上验证 Recall 增益。
