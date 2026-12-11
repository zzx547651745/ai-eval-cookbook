# BrowseComp：简单却极具挑战性的网页浏览智能体基准

- **英文原标题**：BrowseComp: A Simple Yet Challenging Benchmark for Browsing Agents
- **作者 / 机构**：Jason Wei, Zhiqing Sun, Spencer Papay, Scott McKinney, Hyung Won Chung, William Fedus, Amelia Glaese 等（OpenAI）
- **发布日期**：2025-04-16
- **原文链接**：https://arxiv.org/abs/2504.12516
- **PDF 链接**：https://arxiv.org/pdf/2504.12516
- **开源评测代码**：https://github.com/openai/simple-evals
- **对应教程章节**：Ch 12（深度研究与联网搜索 Agent 评测）

---

## 一、摘要全文中文翻译

我们提出 **BrowseComp**——一个简洁却极具挑战性的基准，专门用于衡量 AI 智能体的深度网页浏览与信息检索能力。BrowseComp 共包含 **1,266 道问题**，要求智能体在互联网上持续不断地导航探索，以定位极其隐蔽、多线索交织（entangled）的复杂信息。

尽管题目本身难度极高，BrowseComp 的评测机制却极为简单易用：每道题的预期答案都**简短明确，能够极其轻松地与参考答案进行客观核对**。BrowseComp 之于网页浏览智能体，正如编程竞赛之于代码智能体——它虽不能覆盖真实用户查询的全部维度（例如撰写长篇综述或消解模糊意图），却精准度量了深度研究类智能体最核心的底层素质：**在信息检索过程中展现出的持久探索毅力（Persistence）与策略创造力（Creativity）**。BrowseComp 已开源发布于 `openai/simple-evals`。

---

## 二、核心出题范式：“难找易验（Hard to Find, Easy to Verify）”

1. **反向出题法**：出题者先锁定一个明确客观的冷门实体或事实，再反向组合多条交叉线索构造题面，确保靠单次普通搜索引擎查询或模型自身参数记忆完全无法答出，必须经过数十次查询改写、翻页与交叉验证才能找到。
2. **与业务评测的结合点**：企业构建自己的 Deep Research / 竞品分析 / 法规检索 Agent 评测集时，可专门划分出一批“难找易验”核心事实题作为客观回归锚点，再叠加原子 Rubric 评估长报告结构与引用溯源。
