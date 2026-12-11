# SimpleQA Verified：衡量参数化知识的高保真事实性基准（Google DeepMind）

- **英文原标题**：SimpleQA Verified: A Reliable Factuality Benchmark to Measure Parametric Knowledge
- **作者 / 机构**：Lukas Haas, Gal Yona, Giovanni D'Antonio, Sasha Goldshtein, Dipanjan Das（Google DeepMind）
- **发布日期**：2025-09-09
- **原文链接**：https://arxiv.org/abs/2509.07968
- **PDF 链接**：https://arxiv.org/pdf/2509.07968
- **官方榜单与数据**：https://www.kaggle.com/benchmarks/deepmind/simpleqa-verified
- **对应教程章节**：Ch 05（测试集清洗去噪）、Ch 08（参数化事实性评测）

---

## 一、摘要全文中文翻译

我们推出 **SimpleQA Verified**——基于 OpenAI SimpleQA 深度重构的 **1,000 题高保真短文本事实性评测基准**。它直面并修复了原版 SimpleQA 中存在的关键数据缺陷，包括**带噪声的错误标注、主题分布严重失衡以及高度重复的冗余题目**。

SimpleQA Verified 通过一套严谨的多阶段清洗流水线构建而成，涵盖**语义去重（De-duplication）、学科主题均衡（Topic Balancing）与权威信源交叉核对（Source Reconciliation）**，产出了一套更可靠、更具区分度的基准测试集，同时全面优化了自动评分器（Autorater）的裁判 Prompt。在该清洗后的新基准上，Gemini 2.5 Pro 取得了 55.6 的 F1 分数（论文发布时领先包含 GPT-5 在内的其他前沿模型）。本项工作为社区提供了更高保真度的工具，用于追踪模型参数化知识事实性的真实进步并治理幻觉。

---

## 二、对教程与工程实践的启示（“Verified 运动”的工程意义）

- 从 **SWE-bench → SWE-bench Verified**，再到 **SimpleQA → SimpleQA Verified**，业界顶级大厂反复验证了一条铁律：**评测集本身的标注噪声（哪怕只有 5%–10% 脏题）就会在模型达到高水平后彻底淹没真实差异**！定期对黄金评测集做去重、均衡与信源复核（Data Hygiene）是 EvalOps 的必修课。
