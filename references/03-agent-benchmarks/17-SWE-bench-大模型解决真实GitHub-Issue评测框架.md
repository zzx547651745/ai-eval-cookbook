# SWE-bench：大语言模型能否解决真实的 GitHub Issue？

- **英文原标题**：SWE-bench: Can Language Models Resolve Real-World GitHub Issues?
- **作者 / 机构**：Carlos E. Jimenez, John Yang, Alexander Wettig, Shunyu Yao, Kexin Pei, Ofir Press, Karthik Narasimhan（Princeton University）
- **发布日期**：2023-10-10（ICLR 2024）
- **原文链接**：https://arxiv.org/abs/2310.06770
- **PDF 链接**：https://arxiv.org/pdf/2310.06770
- **开源项目**：https://github.com/SWE-bench/SWE-bench
- **对应教程章节**：Ch 11（软件工程、代码与终端运维 Agent 评测）

---

## 一、摘要全文中文翻译

大语言模型的发展速度已经超越了我们对其进行有效评测的能力，但要指引未来演进，精准刻画模型能力前沿至关重要。我们发现，**真实世界的软件工程**是评估下一代语言模型丰富、可持续且极具挑战性的绝佳测试床。

为此，我们推出 **SWE-bench**——一个由 **2,294 个真实软件工程问题**组成的评测框架，全部取材于 **12 个热门 Python 开源仓库**的真实 GitHub Issue 及对应 Pull Request。给定完整代码仓库与待解决的 Issue 描述，语言模型必须直接编辑代码库以解决该问题。解决 SWE-bench 中的 Issue 通常需要同时理解并协调跨越多个函数、类乃至多个文件的改动，要求模型与真实执行环境交互、处理极长上下文并开展远超传统函数级代码生成的复杂推理。

论文初版评测显示，无论是前沿闭源模型还是微调后的 SWE-Llama，当时都只能解决最简单的一小部分问题，表现最好的 Claude 2 解决率仅为 **1.96%**。在 SWE-bench 上的持续突破，标志着语言模型正一步步迈向更实用、更智能与更自主的软件工程智能体。

---

## 二、核心评测架构与后续演进（Verified / Live / Pro）

1. **黄金双测试集门禁**：在隔离 Docker 容器内打上 Agent 生成的 Git Patch 后，同时运行：
   - **`FAIL_TO_PASS`**：复现原 Issue 的单元测试必须从失败变为通过；
   - **`PASS_TO_PASS`**：仓库既有单元测试必须保持全部通过（严防“修一个 Bug 炸十个旧功能”）。
2. **重要衍生版本（教程必讲）**：
   - **SWE-bench Verified**：OpenAI 与作者团队联合人工筛选的 500 道高信噪比子集，剔除了描述模糊、测试过于苛刻或环境不可解的脏题，成为业界最广泛使用的编码 Agent 标尺；
   - **SWE-bench Live / Multilingual / Pro**：持续采集最新 Issue 防数据污染，并扩展至多语言与更高难度企业工程任务。
