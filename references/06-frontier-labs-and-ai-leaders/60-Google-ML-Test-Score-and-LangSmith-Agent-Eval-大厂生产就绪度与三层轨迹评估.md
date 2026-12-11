# Google ML Test Score 与大厂生产三层轨迹评测实践（Google Research / LangChain 中文精译）

- **英文原标题**：
  1. *The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction*（Google Research, IEEE Big Data 2017）
  2. *LangSmith Evaluation & Agent Testing Hierarchy*（LangChain Engineering Docs）
- **作者 / 机构**：Eric Breck, Shanqing Cai, Eric Nielsen, Michael Salib, D. Sculley（Google）｜ LangChain / LangSmith 团队
- **原文链接**：
  - Google ML Test Score：https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/
  - LangSmith Evaluation 文档：https://docs.smith.langchain.com/evaluation
  - LangChain Agent Tool Use 评测博客：https://blog.langchain.dev/benchmarking-agent-tool-use/
- **对应教程章节**：Ch 01（从 ML 生产验收演进到 LLM 上线清单）、Ch 15（多步轨迹三层测试）、Ch 18–19（CI 门禁与线上反馈飞轮）

---

## 一、Google《ML Test Score》：AI 上线验收清单的工程鼻祖

早在 2017 年，Google 团队总结海量生产级机器学习系统事故后，提出了包含 **4 大维度、28 项具体测试与监控项**的《ML Test Score》评分表，奠定了整个 AI 工程“上线就绪度门禁（Production Readiness Checklist）”的方法论基石：
1. **数据与特征测试（Tests for Features and Data）**：输入 Schema 校验、分布漂移检测、隐私合规检查（在 LLM 时代演进为：输入长度/PII 护栏、RAG 语料新鲜度与权限隔离检查）。
2. **模型开发与质量测试（Tests for Model Development）**：代码审查、离线质量与线上指标相关性验证、切片分桶评测（防整体均值掩盖长尾人群崩坏）、模型对比基线门禁。
3. **基础设施与发布测试（Tests for ML Infrastructure）**：流水线可复现性、集成测试、**上线前灰度验证与一键快速回滚演练（Rollback）**。
4. **线上监控与告警测试（Monitoring Tests）**：训练-线上服务偏差（Training-Serving Skew）、延迟与吞吐实时监控、数值与语义质量持续漂移告警。

> **核心打分机制**：每个维度取最低单项得分作为木桶短板分——提醒团队：**上线可靠性取决于最薄弱的那一块短板，而不是你模型刷得有多高**。

---

## 二、现代大厂 Agent 评测三层粒度体系（LangChain / LangSmith & DoorDash 生产实践）

面向现代多步 Agent（如客服、搜索、研发助手），一线大厂工程实践将离线测试与线上观测统一划分为**三层评测粒度**：
1. **Run Level（单步/节点级）**：针对单个 LLM 调用或工具调用做快速、低成本验证（JSON Schema 合规、工具参数准确、单步分类与抽取精度）。
2. **Trace Level（全链路轨迹级）**：审查完整单次请求的多步执行路径——不仅看最终答案是否正确，还校验工具调用顺序（Strict / Unordered / Subset Match）、步数效率与是否绕开业务政策。
3. **Thread Level（多轮会话级）**：借助基于历史真实对话构建的用户模拟器（如 DoorDash 等大厂的离线模拟评估平台），在数分钟内并行跑完数千通多轮对话，在切模型或改 Prompt 上线前把回归风险拦截在发布门外。

---

## 三、对本教程的串联价值

- Google《ML Test Score》提供了**上线验收 P0 清单的顶层治理框架**，而 LangSmith / 大厂三层粒度体系给出了 **Agent 从单步 → 轨迹 → 多轮会话 → 线上 Trace 回流数据集** 的完整工程落地路径。
