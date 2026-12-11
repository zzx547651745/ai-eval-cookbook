# Terminal-Bench：在真实命令行困难任务上评测 AI 智能体

- **英文原标题**：Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces
- **作者 / 机构**：Mike A. Merrill, Alexander G. Shaw, Nicholas Carlini, Andy Konwinski, Ludwig Schmidt 等（Stanford / Laude Institute / 多机构联合）
- **发布日期**：2026-01-17
- **原文链接**：https://arxiv.org/abs/2601.11868
- **PDF 链接**：https://arxiv.org/pdf/2601.11868
- **官网与开源仓库**：https://www.tbench.ai/ ｜ https://github.com/harbor-framework/terminal-bench
- **对应教程章节**：Ch 11（代码与终端运维 Agent 评测）、Ch 18（规模化沙箱 Harness）

---

## 一、摘要全文中文翻译

AI 智能体正迅速迈向能够在多元领域自主完成高价值、长视野（Long-Horizon）任务的阶段。然而，现有的许多基准要么未能衡量真实的工程工作流，要么难度不足以有效区分当前前沿模型的能力差距。

为此，我们推出 **Terminal-Bench 2.0**——一个精心筛选的高难度基准，包含 **89 个真实计算机终端环境下的复杂任务**，全部源自现实世界中的工程与科研工作流（涵盖系统运维、编译构建、科学计算、数据分析、安全排障等）。每一项任务都配备了**独立的容器运行环境、人类专家编写的参考解决方案以及全面严谨的自动化验证测试套**。

评测结果表明，当前最前沿的模型与智能体在该基准上的得分仍**低于 65%**。我们进一步开展了深入的错误分析（Error Analysis），精准定位了限制现有模型与智能体架构表现的关键短板。我们将数据集与完整评测执行框架（Evaluation Harness）全部公开，以助力社区开发者与研究者推动终端自主智能体的演进。

---

## 二、核心亮点与工程启示

1. **超越“写纯代码补丁”**：真实开发与 SRE 工作不仅是改一个 Python 函数，还包括装依赖、查进程端口、修配置、跑编译、处理损坏数据文件与排错——Terminal-Bench 用隔离 Linux 终端直接考察端到端落地能力。
2. **严谨的环境状态验收**：每个任务独立容器 + 专家参考解法（证明 100% 可解）+ 独立验证脚本（只验最终系统/文件/服务状态，不死卡命令路径），是构建企业内部 DevOps/SRE Agent 评测集的绝佳模板。
