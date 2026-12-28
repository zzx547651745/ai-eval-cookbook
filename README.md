# AI Eval Cookbook：AI 模型与 Agent 评测全栈实战指南

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](./pyproject.toml)
[![Curriculum](https://img.shields.io/badge/Curriculum-6%20Modules%20%C2%B7%2021%20Chapters-16a34a.svg)](./docs/MASTER_OUTLINE.md)
[![References](https://img.shields.io/badge/References-60%20Chinese%20Notes-f59e0b.svg)](./references/README.md)

> 一套对标 **Anthropic、OpenAI、Google DeepMind、METR、UK AISI (Inspect AI)、Stanford HELM、UC Berkeley、CNCF OpenTelemetry** 等业界标杆的 **AI 模型评测 + 全谱系 Agent 评测开源教程与实战脚手架**。
>
> **核心理念**：用 **纯 GitHub 原生 Markdown 教材 + 轻量 Python Cookbook + 开箱即用工程模板**，打通 **「评测科学与统计学 → 数据与裁判工程 → 基础模型评测 → 7 大主流 Agent 沙箱实战 → 安全红队与 EvalOps 闭环」** 的完整链路。
>
> **实验分层说明**：纯统计学与方法论实验（Ch 01/03/04）零外部依赖本地直跑；Agent 与裁判实战实验逐步统一接入 `common/llm_client.py` 双模式（`--mode mock` 离线回放零费用 / `--mode live` 对接任意 OpenAI-Compatible 模型）。

---

## 全景闭环：Eval-Driven Development & Eval Flywheel

```mermaid
flowchart LR
    M1["M1 原理·全景术语·统计 (Ch 01-04)"] --> M2["M2 数据工程与裁判科学 (Ch 05-07)"]
    M2 --> M3["M3 基础模型全维评测 (Ch 08-09)"]
    M3 --> M4["M4 七大类 Agent 实战 (Ch 10-16)"]
    M4 --> M5["M5 安全红队与前沿审计 (Ch 17-18)"]
    M5 --> M6["M6 EvalOps 与生产闭环 (Ch 19-21)"]
    M6 -->|"线上 Badcase 与负反馈回流"| M2
```

---

## 快速阅读入口（推荐顺序）

| 文档 | 说明 | 入口 |
| :--- | :--- | :--- |
| **课程总大纲** | 6 大模块 × 21 章总览、技术栈、7 类 Agent 速查矩阵与演进路线图 | [docs/MASTER_OUTLINE.md](./docs/MASTER_OUTLINE.md) |
| **逐章详细大纲** | 每章痛点导入、逐节知识点、配图设计、Cookbook 规格与模板清单 | [docs/DETAILED_SYLLABUS.md](./docs/DETAILED_SYLLABUS.md) |
| **开源工具链与建设手册** | 理论–基准–四层开源工具选型矩阵（EvalScope / Inspect AI / Promptfoo / Langfuse）及 12 章实战营浓缩蓝图 | [docs/FULL_CURRICULUM_HANDBOOK.md](./docs/FULL_CURRICULUM_HANDBOOK.md) |
| **60 篇中文文献译注库** | 44 篇核心论文官方摘要忠实中译 + 16 篇厂商/AI 大佬/大厂指南精译（全含原文直链） | [references/README.md](./references/README.md) |
| **开箱即用工程模板库** | 上线 P0 验收清单、5 维监控矩阵、原子 Rubric、标准评测 SOP | [templates/README.md](./templates/README.md) |

---

## 仓库目录结构

```text
ai-eval-cookbook/
├── README.md                              # 仓库总览与导航（本文件）
├── AGENTS.md                              # AI Agent 协作与课程编写强制规范入口
├── LICENSE                                # MIT 开源协议
├── CONTRIBUTING.md                        # 社区贡献规范与提交前质检指引
├── pyproject.toml                         # Python 依赖与可选工具栈配置
├── .env.example                           # OpenAI-Compatible 模型配置模板
├── docs/
│   ├── AUTHORING_GUIDE.md                 # 课程编写、原创动态 SVG、脚本与论文全译工程规范
│   ├── MASTER_OUTLINE.md                  # 全书总大纲（6 大模块 × 21 章）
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
├── common/                                # 统一极简工具库（Mock/Live 客户端 + 统计 + 统一 PII 脱敏审计）
│   ├── llm_client.py                      # 零费用 Mock / OpenAI-Compatible 客户端（自动加载 .env，分离 mock 上下文）
│   ├── pii.py                             # 统一 PII 识别、递归脱敏与残余复检（手机/邮箱/身份证/银行卡/密钥）
│   └── stats.py                           # Wilson 95% CI、方向性配对/聚类/非劣效检验、无偏 pass^k、切片回归
├── data/                                  # 贯穿主线的共享电商售后离线轨迹与金标集（Ch 02/05/06/07 共用）
│   ├── support_traces.jsonl               # 50 条未预分类原始生产轨迹（含 2 条重复日志验证去重）
│   └── golden_support_v1.jsonl            # 60 条带真实轨迹与人工金标的评测/校准样本集
├── templates/                             # 开箱即用工程模板与上线清单
├── 01-foundations-and-statistics/         # 模块一：第一性原理、全景术语、统计与三层指标（Ch 01–04）
├── 02-datasets-and-graders/               # 模块二：Error Analysis、原子 Rubric 与裁判校准（Ch 05–07）
├── 03-foundation-model-evals/             # 模块三：基础模型跑分与帕累托选型（Ch 08–09）
├── 04-agent-evals-playbook/               # 模块四：7 类 Agent 特征 + 可测 Demo Agent + 四步评测（Ch 10–16）
├── 05-safety-and-behavioral-auditing/     # 模块五：Agent 安全红队与反作弊审计（Ch 17–18）
├── 06-evalops-and-production-flywheel/    # 模块六：CI 门禁、线上观测监控、熔断降级与 FinOps 飞轮（Ch 19–21）
├── special-01-audio-and-speech-evals/     # 专题一：音频与语音模型全栈评测专项（S1–S8：声学/ASR/ST/TTS/S2S/端侧/广义音频/声纹对比）
├── scripts/
│   └── check_curriculum_quality.py        # 一键课程质量门禁脚本（Lint / SVG / 链接 / 文风 / 脚本输出一致）
├── tests/                                 # 统计学、防泄漏与模板一致性自动化护栏测试
└── capstone-closed-loop/                  # 毕业项目：电商售后助理端到端闭环示范
```

---

## 模块导航与七大 Agent 覆盖矩阵

### 6 大核心模块
1. **[模块一：第一性原理、全景体系与统计学地基](./01-foundations-and-statistics/README.md)**（Ch 01–04）
2. **[模块二：评测数据工程与评分器科学](./02-datasets-and-graders/README.md)**（Ch 05–07）
3. **[模块三：基础模型全维评测与帕累托选型](./03-foundation-model-evals/README.md)**（Ch 08–09）
4. **[模块四：全谱系 Agent 评测实战（7 类 Agent × 7 章 1:1 可测 Demo）](./04-agent-evals-playbook/README.md)**（Ch 10–16）
5. **[模块五：安全红队对抗与前沿行为审计](./05-safety-and-behavioral-auditing/README.md)**（Ch 17–18）
6. **[模块六：EvalOps 工程化与生产闭环](./06-evalops-and-production-flywheel/README.md)**（Ch 19–21）
7. **[毕业实战项目：电商售后助理端到端评测飞轮](./capstone-closed-loop/README.md)**

### 专题扩展模块
- **[专题一：音频与语音模型全栈评测专项（S1–S8）](./special-01-audio-and-speech-evals/README.md)**：声学与表征基础（S1）→ ASR 与说话人分离（S2）→ 语音翻译与同传（S3）→ TTS 与声音克隆（S4）→ 原生全双工语音大模型（S5）→ 端侧与嵌入式多设备音频（S6）→ 广义音频理解与音乐生成（S7）→ 声纹对比与联合防伪（S8），配套 10 张原创动态图解、8 个零依赖实操脚本与 [全栈音频评测选型模板](./templates/audio_eval_matrix_template.md)。

---

## 按角色推荐学习路线

不同背景的工程师不必从第 1 章线性通读到底，可按目标切入：

| 学习路线 | 适用角色 | 推荐阅读与实战顺序 | 核心收获 |
| :--- | :--- | :--- | :--- |
| **路线 A · 质量保障** | AI 测试 / QA 工程师 | Ch 01–02 → Ch 05–07 → Ch 10 / 12 / 15 → Ch 17–18 → Ch 19–21 | 黄金集防泄漏治理、分层评分器与裁判校准、核心 Agent 回归门禁与线上质量监控 |
| **路线 B · 应用迭代** | AI 应用开发工程师 | Ch 01–02 → Ch 04–07 → Ch 09 → Ch 10 / 12 / 16 → Ch 19–21 | 用 Error Analysis + 切片回归驱动 Prompt/RAG/工具迭代，落地可验证的帕累托选型与闭环 |
| **路线 C · 科学方法** | 模型 / 评测算法工程师 | Ch 03 → Ch 05–08 → Ch 09 → Ch 11 / 13–15 → Ch 18 | 置信区间、方向性配对与非劣效检验、无偏 `pass^k`、抗污染基准与行为审计 |

> **教材严谨性约定**：全书明确区分四类信息——**论文结论**（附原始文献链接）、**工程建议**（注明适用条件）、**教学示例**（便于理解概念的简化场景）与**业务阈值示例**（如 85% 裁判校准目标、7–14 天观测窗，均需结合自身业务风险重新标定）。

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

## 快速体验（安装、环境自检与零费用离线首跑）

> **版本口径说明**：课程内容版本为 **v1.1.0（质量与可信度修订版）**；本地 Python 工具包（`pyproject.toml`）版本为 **v0.1.0**（两者分别追踪教材演进与代码包版本）。

```bash
# 1. 克隆仓库并安装依赖（包含测试工具 pytest / pyyaml / python-dotenv / openai）
pip install -e ".[dev]"

# 2. 离线环境自检（运行全量统计学、防泄漏、反例、故障注入与跨章集成护栏测试）
pytest -q

# 3. 零 API 费用离线首跑（纯标准库统计 + Ch 05→06→07 串联 + 毕业闭环）
python -m common.stats
python 02-datasets-and-graders/05_error_analysis_clustering.py --mode mock
python capstone-closed-loop/run_capstone_flywheel.py --enforce

# 4. 可选：接入真实模型（OpenAI / DeepSeek / Qwen / Claude / Gemini / Ollama）
cp .env.example .env
# 在仓库根目录 .env 中填写 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL；
# common/llm_client.py 会自动加载 .env，无需手工 export，随后可运行各章节脚本的 --mode live
```

---

## 开源演进路线图（Roadmap）

采用 **“夯实统计与数据底座 → 纵深打通电商售后闭环 → 横向补齐全谱系 Agent 与生产治理 → 全面可信度审核修订”** 的交付节奏：

- [x] **v0.1.0**：完成 6 模块 21 章总大纲与逐章细纲、60 篇中文文献译注库（全核实直链）、`common/` 统计与双模式底座、`templates/` 核心模板及 **Ch 01–07 完整教材与可执行实验**。
- [x] **v0.1.5**：修复统计学方向检验、无偏 `pass^k`、分组防泄漏切分、YAML Rubric 单一事实源与 Judge CI / Rogan-Gladen 校正，新增切片回归分析、非劣效检验与 `pytest` 护栏测试。
- [x] **v0.2.0**：构建共享电商售后主线数据集（`data/support_traces.jsonl` + `data/golden_support_v1.jsonl`），打通 Ch 02 / 05 / 06 / 07 真实端到端数据与裁判校准流水线，并交付主线三核心 Agent（**Ch 10 Tool/SQLite、Ch 12 RAG、Ch 15 Memory**）。
- [x] **v0.3.0**：交付 **Ch 19 (CI 门禁)、Ch 20 (OTel 线上观测)、Ch 21 (语义熔断 / FinOps / 回流飞轮) 与 `capstone-closed-loop/` 一键通关端到端闭环**。
- [x] **v1.0.0**：全书 **6 大模块、21 章完整教材 + 全部 7 类独立可测 Agent 沙箱 + 模块三基座帕累托选型（Ch 08–09）+ 模块五安全红队与反作弊审计（Ch 17–18）+ 16 份工程模板** 交付完毕。
- [x] **v1.1.0（当前 · 质量与可信度修订版）**：依据 [《全课程审核报告》](./docs/COURSE_AUDIT_2026-12-15.md) 全面修复 P0/P1 工程与统计缺陷——统一 `common/pii.py` 全字段脱敏复检、自动 `.env` 加载与 SDK 参数隔离、Ch 05→06→07 三阶段真实打通、Ch 07 严格分集隔离校准、Ch 09/Capstone 结论门控、Ch 10 任务级聚类推断、Ch 11 未审计代码执行门禁、Ch 16 零金标泄漏重写、Ch 19 冻结基线+按 ID 对齐门禁，以及反例/防泄漏/故障注入自动化测试套件。

欢迎通过 Issue / PR 参与共建，详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。
