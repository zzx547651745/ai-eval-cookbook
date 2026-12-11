# AI Eval Cookbook：AI 模型与 Agent 评测全栈实战指南

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](./pyproject.toml)
[![Curriculum](https://img.shields.io/badge/Curriculum-6%20Modules%20%C2%B7%2020%20Chapters-16a34a.svg)](./docs/MASTER_OUTLINE.md)
[![References](https://img.shields.io/badge/References-60%20Chinese%20Notes-f59e0b.svg)](./references/README.md)

> 一套对标 **Anthropic、OpenAI、Google DeepMind、METR、UK AISI (Inspect AI)、Stanford HELM、UC Berkeley、CNCF OpenTelemetry** 等业界标杆的 **AI 模型评测 + 全谱系 Agent 评测开源教程与实战脚手架**。
>
> **核心理念**：用 **纯 GitHub 原生 Markdown 教材 + 轻量 Python Cookbook（支持 `--mode mock` 零费用秒跑 / `--mode live` 接任意 OpenAI-Compatible 模型）+ 开箱即用工程模板**，打通 **「评测理论与统计学 → 基础模型评测 → 7 大主流 Agent 沙箱实战 → 安全红队与 EvalOps 闭环」** 的完整链路。

---

## 全景闭环：Eval-Driven Development & Eval Flywheel

```mermaid
flowchart LR
    M1["M1 原理·全景术语·统计 (Ch 01-04)"] --> M2["M2 数据工程与裁判科学 (Ch 05-07)"]
    M2 --> M3["M3 基础模型全维评测 (Ch 08-09)"]
    M3 --> M4["M4 七大类 Agent 实战 (Ch 10-16)"]
    M4 --> M5["M5 安全红队与前沿审计 (Ch 17-18)"]
    M5 --> M6["M6 EvalOps 与生产闭环 (Ch 19-20)"]
    M6 -->|"线上 Badcase 与负反馈回流"| M2
```

---

## 快速阅读入口（推荐顺序）

| 文档 | 说明 | 入口 |
| :--- | :--- | :--- |
| **课程总大纲** | 6 大模块 × 20 章总览、技术栈、7 类 Agent 速查矩阵与演进路线图 | [docs/MASTER_OUTLINE.md](./docs/MASTER_OUTLINE.md) |
| **逐章详细大纲** | 每章痛点导入、逐节知识点、配图设计、Cookbook 规格与模板清单 | [docs/DETAILED_SYLLABUS.md](./docs/DETAILED_SYLLABUS.md) |
| **开源工具链与建设手册** | 理论–基准–四层开源工具选型矩阵（EvalScope / Inspect AI / Promptfoo / Langfuse）及 12 章实战营浓缩蓝图 | [docs/FULL_CURRICULUM_HANDBOOK.md](./docs/FULL_CURRICULUM_HANDBOOK.md) |
| **60 篇中文文献译注库** | 44 篇核心论文官方摘要忠实中译 + 16 篇厂商/AI 大佬/大厂指南精译（全含原文直链） | [references/README.md](./references/README.md) |
| **开箱即用工程模板库** | 上线 P0 验收清单、5 维监控矩阵、原子 Rubric、标准评测 SOP | [templates/README.md](./templates/README.md) |

---

## 仓库目录结构

```text
ai-eval-cookbook/
├── README.md                              # 仓库总览与导航（本文件）
├── LICENSE                                # MIT 开源协议
├── CONTRIBUTING.md                        # 社区贡献规范与单章写作模板
├── pyproject.toml                         # Python 依赖与可选工具栈配置
├── .env.example                           # OpenAI-Compatible 模型配置模板
├── docs/
│   ├── MASTER_OUTLINE.md                  # 全书总大纲（6 大模块 × 20 章）
│   ├── DETAILED_SYLLABUS.md               # 逐章详细内容大纲与实验规格书
│   └── FULL_CURRICULUM_HANDBOOK.md        # 评测工具链选型矩阵与全栈建设手册
├── references/                            # 60 篇精选中文文献译注库（可直接点击阅读）
│   ├── README.md                          # 60 篇总索引（含核实原文直链）
│   ├── 01-foundations-and-judges/         # 基础理论、统计学与裁判科学（11 篇）
│   ├── 02-foundation-model-benchmarks/    # 基础模型与事实性前沿基准（11 篇）
│   ├── 03-agent-benchmarks/               # 全谱系 Agent 与领域基准（16 篇）
│   ├── 04-safety-guardrails-and-cost/     # 安全对抗、护栏与成本路由（6 篇）
│   ├── 05-industry-guides-and-standards/  # 工程指南与开放标准（8 篇）
│   └── 06-frontier-labs-and-ai-leaders/   # 大模型厂商、AI 大佬与大厂实践（8 篇）
├── common/                                # 统一极简工具库（Mock/Live 客户端 + 统计检验）
│   ├── llm_client.py                      # 零费用 Mock / 任意 OpenAI-Compatible 模型客户端
│   └── stats.py                           # Wilson 95% CI、配对显著性检验、pass@k / pass^k
├── templates/                             # 开箱即用工程模板与上线清单
├── 01-foundations-and-statistics/         # 模块一：第一性原理、全景术语、统计与三层指标（Ch 01–04）
├── 02-datasets-and-graders/               # 模块二：Error Analysis、原子 Rubric 与裁判校准（Ch 05–07）
├── 03-foundation-model-evals/             # 模块三：基础模型跑分与帕累托选型（Ch 08–09）
├── 04-agent-evals-playbook/               # 模块四：7 类 Agent 特征 + 可测 Demo Agent + 四步评测（Ch 10–16）
├── 05-safety-and-behavioral-auditing/     # 模块五：Agent 安全红队与反作弊审计（Ch 17–18）
├── 06-evalops-and-production-flywheel/    # 模块六：CI 回归门禁、OTel 观测、熔断与 FinOps 飞轮（Ch 19–20）
└── capstone-closed-loop/                  # 毕业项目：端到端完整闭环示范
```

---

## 模块导航与七大 Agent 覆盖矩阵

### 6 大核心模块
1. **[模块一：第一性原理、全景体系与统计学地基](./01-foundations-and-statistics/README.md)**（Ch 01–04）
2. **[模块二：评测数据工程与评分器科学](./02-datasets-and-graders/README.md)**（Ch 05–07）
3. **[模块三：基础模型全维评测与帕累托选型](./03-foundation-model-evals/README.md)**（Ch 08–09）
4. **[模块四：全谱系 Agent 评测实战（7 类 Agent × 7 章 1:1 可测 Demo）](./04-agent-evals-playbook/README.md)**（Ch 10–16）
5. **[模块五：安全红队对抗与前沿行为审计](./05-safety-and-behavioral-auditing/README.md)**（Ch 17–18）
6. **[模块六：EvalOps 工程化与生产闭环](./06-evalops-and-production-flywheel/README.md)**（Ch 19–20）
7. **[毕业实战项目：端到端评测飞轮闭环](./capstone-closed-loop/README.md)**

### 七大主流 Agent 评测覆盖（+ 横向安全红队）
| Agent 类型 | 章节 | 业界标杆基准 | 黄金评测锚点 |
| :--- | :---: | :--- | :--- |
| Tool-Use / 多轮任务 Agent | Ch 10 | BFCL、AppWorld、$\tau$-bench、$\tau^2$-Bench | DB 确定性终态 + 零副作用 + `pass^k` |
| Coding / SWE / CLI Agent | Ch 11 | SWE-bench、Terminal-Bench、METR | 沙箱 `FAIL_TO_PASS` 单测 + 自主时间视界 |
| RAG & Deep Research Agent | Ch 12 | RAGAS、GAIA、BrowseComp、FACTS | 检索召回与生成忠实度解耦 + 引用核验 |
| GUI / Web / Mobile Agent | Ch 13 | OSWorld、WebArena、AndroidWorld | Grounding 命中 + 路径无关环境终态 |
| 实时语音 / 多模态交互 Agent | Ch 14 | VoiceBench、AudioBench、$\tau$-Voice | TTFA/WER + 工具完成 + Barge-in 打断恢复 |
| 长期记忆 & 长周期 Agent | Ch 15 | LongMemEval、LoCoMo、Vending-Bench | 跨会话抽取 + 知识冲突更新 + 时间推理 + 拒答 |
| Multi-Agent 协作系统 | Ch 16 | AgentEvals、Google ADK、Anthropic Patterns | Strict/Unordered/Subset 轨迹匹配 + Handoff + 死循环检测 |
| *横向专题：Agent 安全与红队* | Ch 17–18 | AgentDojo、AgentHarm、OWASP LLM Top 10 | 正常效用（Utility）vs 间接注入 ASR + 反作弊审计 |

---

## 快速体验（零 API 费用运行统计与双模式底座）

```bash
# 1. 克隆仓库并安装基础依赖（或直接使用标准库体验 stats 模块）
python -m common.stats

# 2. 如需接入真实模型（OpenAI / DeepSeek / Qwen / Claude / Gemini / Ollama）
cp .env.example .env
# 填写 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 后运行各章节脚本的 --mode live
```

---

## 开源演进路线图（Roadmap）

- [x] **v0.1.0（当前）**：完成业界标杆 6 模块 20 章总大纲与逐章细纲、60 篇中文文献译注库（全核实直链）、`common/` 双模式底座与 `templates/` 核心工程模板。
- [ ] **v0.2.0**：上线模块一 & 二（Ch 01–07）完整正文教材与可运行 Cookbook（`pass^k`、Error Bars、Error Analysis、Rubric 与 Judge 校准）。
- [ ] **v0.3.0**：上线模块三（Ch 08–09）与模块四（Ch 10–16）全部 7 类可测试 Demo Agent 与标准化评测执行脚本。
- [ ] **v1.0.0**：补齐模块五 & 六（Ch 17–20）与 `capstone-closed-loop/` 端到端完整闭环。

欢迎通过 Issue / PR 参与共建，详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。
