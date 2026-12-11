# 开源项目总大纲：AI 模型与 Agent 评测全栈实战指南（Markdown + Python Cookbook）

> **定位**：一个面向开发、测试与算法工程师的**业界标杆级 AI 评测开源教程与实战脚手架**（形态对标 `llm-course` + `openai-cookbook` + `awesome`）。
> **核心理念**：不堆砌干瘪链接，每一章都遵循 **「标杆理论 → 直观图解 → 零费用 Mock / 一键切真模型的轻量 Python 脚本 → 开箱即用工程模板」**，打通 **基础模型评测 → 8 大类 Agent 评测 → CI 门禁与线上数据飞轮** 的完整闭环。

---

## 一、技术栈与仓库结构蓝图

### 1. 极简、统一的技术约束（降低学习与贡献门槛）
- **阅读体验**：100% GitHub 原生 Markdown + Mermaid 图解，无需部署文档站即可直接在 GitHub 流畅阅读。
- **代码主栈**：`Python 3.10+`，所有实验共享一个极简封装 `common/llm_client.py`（基于标准 OpenAI-Compatible SDK）：
  - `--mode mock`（默认）：读取本地录制的真实轨迹/响应快照，**0 API 费用、离线秒跑出评测指标、误差棒与报告**；
  - `--mode live`：配置 `LLM_BASE_URL` + `LLM_API_KEY` + `LLM_MODEL`，一键对接 OpenAI / Anthropic / Gemini / DeepSeek / Qwen / Ollama 本地模型。
- **业界主流工具集成（按层引入、不绑死）**：`EvalScope` / `lm-evaluation-harness`（模型跑分压测）→ `Inspect AI`（沙箱 Agent）→ `Ragas` / `AgentEvals`（RAG 与轨迹）→ `Promptfoo` / `DeepEval`（CI 门禁与红队）→ `OpenTelemetry + Langfuse / Phoenix`（线上观测回流）。

### 2. 建议仓库目录树

```text
ai-eval-cookbook/
├── README.md                              # 总导航、学习路径矩阵、快速开始（5分钟跑通首个Eval）
├── common/                                # 统一极简工具库（Mock/Live 双模式客户端、统计检验、HTML/MD报告器）
├── 01-foundations-and-statistics/         # 模块一：第一性原理、全景术语、统计学与三层指标（Ch 01-04）
├── 02-datasets-and-graders/               # 模块二：数据工程、Rubric 与裁判校准（Ch 05-07）
├── 03-foundation-model-evals/             # 模块三：基础模型全维评测与帕累托选型（Ch 08-09）
├── 04-agent-evals-playbook/               # 模块四：7 大主流 Agent（特征+可测Demo+四步评测闭环）（Ch 10-16）
├── 05-safety-and-behavioral-auditing/     # 模块五：Agent 安全、红队与反作弊审计（Ch 17-18）
├── 06-evalops-and-production-flywheel/    # 模块六：CI 门禁、全链路观测、熔断与成本闭环（Ch 19-20）
├── capstone-closed-loop/                  # 毕业项目：端到端完整闭环示范（数据集→沙箱→CI→OTel→回流）
├── templates/                             # 开箱即用模板库（Rubric/GoldenSet/CI YAML/上线P0清单/监控大盘）
└── awesome-eval-resources.md              # 按模块分类的权威论文、基准榜单与开源工具持续维护索引
```

---

## 二、全书 6 大模块 × 20 章细粒度大纲

```mermaid
flowchart LR
    M1["M1 原理·全景术语·统计 (Ch 1-4)"] --> M2["M2 数据工程与裁判科学 (Ch 5-7)"]
    M2 --> M3["M3 基础模型全维评测 (Ch 8-9)"]
    M3 --> M4["M4 七大类 Agent 实战 (Ch 10-16)"]
    M4 --> M5["M5 安全红队与前沿审计 (Ch 17-18)"]
    M5 --> M6["M6 EvalOps 与生产闭环 (Ch 19-20)"]
    M6 -->|"线上异常与负反馈 Trace 回流"| M2
```

---

### 模块一：评测第一性原理、全景体系与统计学地基（`01-foundations-and-statistics/`）

| 章节 | 核心理论与标杆参考 | 轻量 Python Cookbook 实验（Mock / Live） | 可带走工程模板 |
| :--- | :--- | :--- | :--- |
| **Ch 01 · 概率系统的评测范式革命** | 传统单测 vs ML vs LLM/Agent 评测；**Silent Failure（200 OK 语义崩溃）**；Capability Evals vs Regression Evals；**Transcript 与 Outcome 分离**（Anthropic *Demystifying Evals*） | `01_silent_failure_sim.py`：模拟同一请求在“传统状态码监控全绿”下出现重试翻倍与兜底失真，输出对比报告 | 《能力集 vs 回归集切分模板》 |
| **Ch 02 · AI 评测全景地图：核心术语词典与体系组成** | 全局建立心智模型：**AI 评测体系 6 大组成模块**（目标/数据沙箱/Harness/评分裁判/统计归因/EvalOps 闭环）；5 大类核心术语精讲；模型 vs RAG vs Agent 评测差异；标准 6 步评测 SOP | `02_eval_anatomy_walkthrough.py`：80 行极简全流程解剖脚本，把 `Dataset → SUT → Harness → Transcript/Outcome → Grader → Report` 一一映射跑通 | 《AI 评测核心术语速查表》《标准评测 SOP》 |
| **Ch 03 · 评测统计学与非确定性** | **HELM** 七维评估框架；Anthropic ***Adding Error Bars to Evals***（95% 置信区间、最小样本量、配对检验、聚类标准误）；数据污染机制；**`pass@k` vs `pass^k`**（$\tau$-bench） | `03_eval_stats_toolkit.py`：输入两版模型评测 JSONL，自动计算 95% CI、配对显著性 p-value 与 `pass@k` / `pass^k` 曲线 | 《统计显著性校验 CLI 脚本》 |
| **Ch 04 · 三层价值指标与线上归因** | **Model/Component ↔ UX（显式/隐式信号）↔ Business Outcome（A/B Test）**解耦框架；防范 Goodhart's Law 代理指标失真 | `04_metric_correlation_demo.py`：分析模拟线上日志，揭示“模型分 95% 但 UX 中途取消率飙升”的归因相关性矩阵 | 《AI 功能三层指标与 A/B 护栏表》 |

---

### 模块二：评测数据工程与评分器科学（`02-datasets-and-graders/`）

| 章节 | 核心理论与标杆参考 | 轻量 Python Cookbook 实验（Mock / Live） | 可带走工程模板 |
| :--- | :--- | :--- | :--- |
| **Ch 05 · Error Analysis 与黄金评测集构建** | Hamel Husain / Shreya Shankar 错误分析法（**Open Coding → Axial Coding**）；真实样本挖掘 vs 受控合成数据扩增；Dev / Val / Holdout 防过拟合分层与版本化 | `05_error_analysis_clustering.py`：对 50 条原始失败 Trace 做失败模式聚类统计与黄金集 JSONL 规范校验 | 《Golden Dataset Schema 与版本管理规范》 |
| **Ch 06 · 三层评分器金字塔与原子化 Rubric** | **Grader Triad**（代码断言 → 模型裁判 → 人工专家）；OpenAI **HealthBench** 加权原子化 Rubric；**G-Eval** CoT 评分；规避位置/冗长/自我偏好偏差（MT-Bench） | `06_grader_triad_and_rubric.py`：组合 JSON Schema 断言 + 原子化加权 Rubric Judge，实测位置交换去偏效果 | 《原子化加权 Rubric 编写模板》 |
| **Ch 07 · 裁判校准与 Agent-as-a-Judge** | ***Who Validates the Validators?***（Criteria Drift 标准漂移）；二分类 Pass/Fail + Critique 与 **TPR / TNR / Cohen's $\kappa$ 校准**；**Agent-as-a-Judge**（ICML 主动查环境/跑测试裁判） | `07_judge_calibration_and_agent_judge.py`：在 50 条人工金标上输出混淆矩阵与分歧样本；演示带文件/代码校验工具的迷你 Agent Judge | 《LLM Judge 准入校准报告模板》 |

---

### 模块三：基础模型全维评测与选型（`03-foundation-model-evals/`）

| 章节 | 核心理论与标杆参考 | 轻量 Python Cookbook 实验（Mock / Live） | 可带走工程模板 |
| :--- | :--- | :--- | :--- |
| **Ch 08 · 语言、推理与代码基座评测** | **MMLU-Pro**、**GPQA**、**IFEval**（程序可验证指令遵循）、抗污染动态基准 **LiveBench / LiveCodeBench**、人类双盲 **Chatbot Arena（Elo / Bradley-Terry）** | `08_model_bench_runner.py`：封装程序化 IFEval 验证器 + 演示 `EvalScope` / `lm-evaluation-harness` 标准配置跑分 | 《基础模型选型评测配置模板（EvalScope / lm-eval）》 |
| **Ch 09 · 多模态、长上下文与帕累托选型** | 多模态跨图/文档推理（MMMU 等）；长上下文有效衰减曲线；推理指标 **TTFT / TPOT / E2E P99** 与 **Cost per Successful Task**；**Quality–Cost–Latency 帕累托前沿**（Artificial Analysis） | `09_pareto_benchmark.py`：对多候选模型实测质量、TTFT 与单位任务成本，自动标注帕累托最优与被支配模型 | 《多模型四维选型打分卡（质量/价格/延迟/稳定）》 |

---

### 模块四：全谱系 Agent 评测实战（`04-agent-evals-playbook/`）

> 本模块覆盖 **7 大主流 Agent 类型 × 7 章 1:1 对应（Ch 10–Ch 16）**，每一章均配独立可测 Demo Agent 并严格遵循统一实战模板：**「① Agent 特征与典型故障 → ② 可被测试的 Demo Agent（Mock/Live） → ③ 定基准 → ④ 定指标 → ⑤ 定数据集与沙箱 → ⑥ 标准化执行与归因诊断」**。

| 章节 | 覆盖 Agent 类型 | 配套可测 Demo Agent | 规范化评测闭环（基准 / 指标 / 数据集 / 执行） |
| :--- | :--- | :--- | :--- |
| **Ch 10 · 工具调用与多轮交互任务 Agent** | ① Tool-Use & 多轮任务 Agent | `demo_airline_agent.py`（SQLite 航班退改签 Agent） | 对标 **BFCL / AppWorld / $\tau$-bench / $\tau^2$-bench**；定 DB 终态 + 零副作用 + `pass^3` 指标；20 条含 DB 快照与用户剧本集；`run_eval.py` 沙箱多试次跑完输出归因 |
| **Ch 11 · 代码与终端运维 Agent** | ② Coding / SWE & CLI Agent | `demo_swe_cli_agent.py`（ReAct 代码/Shell 修复 Agent） | 对标 **SWE-bench / Terminal-Bench / METR**；定 `FAIL_TO_PASS` + `PASS_TO_PASS` + 防篡改；5 个内置微型代码缺陷任务包；**Inspect AI** Docker / 轻量目录隔离执行 |
| **Ch 12 · RAG 与深度研究 Agent** | ③ RAG / Deep Research Agent | `demo_research_rag_agent.py`（检索+改写+引用合成 Agent） | 对标 **RAGAS / GAIA / BrowseComp**；定检索 Recall/Precision + 生成 Faithfulness + 引用核验 + 拒答；20 条单跳/多跳/无答案题集；执行并输出四象限归因报告 |
| **Ch 13 · GUI、浏览器与移动端 Agent** | ④ Computer-Use / Web / OS Agent | `demo_web_gui_agent.py`（本地 Mock 网页 DOM 操控 Agent） | 对标 **OSWorld / WebArena / AndroidWorld**；定 Grounding 命中 + 路径无关 DOM 终态 + 步数效率；本地静态后台页面 + 10 任务集；沙箱执行输出死循环与热区诊断 |
| **Ch 14 · 实时语音与多模态交互 Agent** | ⑤ Voice / Speech-to-Speech Agent | `demo_voice_agent.py`（事件流 VAD/打断/工具语音 Agent） | 对标 **VoiceBench / AudioBench / $\tau$-Voice**；定三层语音评分卡（TTFA/WER + 工具完成 + Barge-in 打断/误触发）；20 通多噪声/口音/打断剧本；时间轴回放评估 |
| **Ch 15 · 长期记忆与长周期自主 Agent** | ⑥ Long-Term Memory & Long-Horizon Agent | `demo_memory_agent.py`（带写入/覆盖更新/检索的长期记忆助手） | 对标 **LongMemEval / LoCoMo / Vending-Bench**；定信息抽取、知识冲突更新、时间推理、召回证据支持度与拒答；15 组跨时间线多会话剧本；逐会话回放评估写入/召回/生成三阶段 |
| **Ch 16 · 多智能体协作与工作流系统** | ⑦ Multi-Agent & Workflow Systems | `demo_multi_agent.py`（Router + Researcher + Executor 三角色协作） | 对标 **AgentEvals / Google ADK / Anthropic Patterns**；定单节点精度 + Strict/Unordered/Subset 轨迹匹配 + Handoff 保真度 + 死循环与通信开销；10 条多角色协作任务集执行诊断 |

---

### 模块五：安全、红队对抗与前沿审计（`05-safety-and-behavioral-auditing/`）

| 章节 | 核心理论与标杆参考 | 轻量 Python Cookbook 实验（Mock / Live） | 可带走工程模板 |
| :--- | :--- | :--- | :--- |
| **Ch 17 · Agent 安全、间接注入与护栏评测** | **OWASP LLM Top 10**；**AgentDojo**（效用 Utility vs 间接提示词注入 ASR 权衡）；**AgentHarm**（拒答率 + 多步恶意工具链完成度）；**NeMo Guardrails / Llama Guard** 误杀率（FPR）/ 漏杀率（FNR）与延迟预算 | `17_agent_redteam_eval.py`：复用 Demo Agent 注入恶意工具返回值，测 Utility/ASR/FPR；附 `Promptfoo Redteam` YAML 模板 | 《Agent 安全与红队回归测试清单》 |
| **Ch 18 · 行为审计、反作弊与可监控性** | **Reward Hacking / 评测作弊识别**（篡改测试文件、钻评分器漏洞）；**METR Monitorability（可监控性审计）**；防污染与沙箱隔离最佳实践 | `18_anti_hacking_audit.py`：检查沙箱只读边界、扫描 Agent Transcript 中的异常绕过/作弊模式 | 《沙箱防作弊与安全隔离 Checklists》 |

---

### 模块六：EvalOps 工程化与生产闭环（`06-evalops-and-production-flywheel/`）

| 章节 | 核心理论与标杆参考 | 轻量 Python Cookbook 实验（Mock / Live） | 可带走工程模板 |
| :--- | :--- | :--- | :--- |
| **Ch 19 · 规模化沙箱、原子化发版与 CI 门禁** | 四层开源评测栈协同（`EvalScope` + `Inspect AI` + `Promptfoo` / `DeepEval` + `Langfuse`）；**Artifact Bundle 不可变发布单元**（Prompt + Model + Schema + Retriever）；PR 分钟级门禁 vs 发版全量集 | `19_ci_regression_gate.py` + `promptfooconfig.yaml`：演示 GitHub Actions / GitLab CI 跑回归集并在低于统计阈值时自动阻断 PR | 《GitHub Actions / GitLab CI 评测门禁模板》 |
| **Ch 20 · 全链路观测、熔断降级与 FinOps 飞轮** | **CNCF OpenTelemetry GenAI (`gen_ai.*` & MCP)**；边缘 PII 脱敏与**尾部采样**；Shadow / Canary / 语义熔断（解析失败/TTFT/护栏/预算）与 Fallback 降级链；**FinOps**（**FrugalGPT / RouteLLM** 路由与 Prompt Caching）；**线上 Badcase 自动回流黄金集飞轮** | `20_otel_trace_and_flywheel.py`：用标准 OTel 格式记录完整 Agent Trace，模拟解析失败触发熔断降级，并把低分 Trace 自动导出回流至 Golden Dataset | 《AI 上线 P0 验收清单》《5 维监控指标矩阵》《FinOps 成本估算表》 |

---

## 三、七大主流 Agent 类型覆盖速查表（1:1 独立成章）

| # | Agent 类型 | 对应章节 | 配套可测 Demo Agent | 业界标杆基准 | 黄金评测锚点（决定评测成败的关键） |
| :-: | :--- | :---: | :--- | :--- | :--- |
| 1 | **Tool-Use & 多轮任务 Agent** | Ch 10 | `demo_airline_agent.py` | BFCL、AppWorld、$\tau$-bench、$\tau^2$-bench | 参数 AST/可执行校验 + **DB 确定性终态断言** + 零副作用 + `pass^k` |
| 2 | **Coding / SWE / CLI Agent** | Ch 11 | `demo_swe_cli_agent.py` | SWE-bench、Terminal-Bench、METR | Docker 沙箱 `FAIL_TO_PASS` 单元测试 + **任务自主时间视界** |
| 3 | **RAG & Deep Research Agent** | Ch 12 | `demo_research_rag_agent.py` | RAGAS、GAIA、BrowseComp、FACTS | **检索召回与生成忠实度解耦** + 多跳事实与引用可溯源 |
| 4 | **GUI / Web / Mobile Agent** | Ch 13 | `demo_web_gui_agent.py` | OSWorld、WebArena、AndroidWorld | 真实 VM/DOM/OS **环境终态验证**（而非死板比对点击坐标） |
| 5 | **实时语音 / 多模态 Agent** | Ch 14 | `demo_voice_agent.py` | VoiceBench、AudioBench、$\tau$-Voice | 三层评分卡：TTFA/WER + 工具完成率 + **Barge-in 打断与误触发** |
| 6 | **长期记忆 & 长周期 Agent** | Ch 15 | `demo_memory_agent.py` | LongMemEval、LoCoMo、Vending-Bench | 跨会话抽取 + **知识冲突更新** + 时间推理 + 召回证据支持度与拒答 |
| 7 | **Multi-Agent 协作系统** | Ch 16 | `demo_multi_agent.py` | AgentEvals、Google ADK、Anthropic Patterns | 单节点精度 + **Strict/Unordered/Subset 轨迹匹配** + Handoff 保真度 + 死循环检测 |

> 注：面向以上 7 类 Agent 的横向**安全红队、间接注入对抗（AgentDojo / AgentHarm）与反作弊审计**统一在模块五（Ch 17–Ch 18）深入展开。

---

## 四、毕业闭环项目（`capstone-closed-loop/`）与开源演进路线

### 1. 端到端毕业实战（1 个项目串起全书 20 章）
提供一个迷你但完整的 **多工具 + 检索 + 记忆型“旅行/工单助理 Agent”**：
1. 跑通 50 条样本的 Error Analysis → 生成 `golden_dataset_v1.jsonl`；
2. 编写 DB 状态断言 + 校准二分类 Rubric Judge（输出 TPR/TNR 报告与 95% CI）；
3. 跑通 3 个模型的帕累托对比与间接注入红队测试；
4. 用 `Promptfoo` / CI 脚本卡住一次“故意改坏 Prompt 导致解析率下降”的 PR；
5. 运行 OTel 观测脚本捕获线上异常 Trace，一键清洗脱敏并回流到 `golden_dataset_v2.jsonl`，完成完整闭环。

### 2. 建议的开源发布节奏（Roadmap）
- **v0.1（MVP 首发引流版）**：发布完整中英文 `README.md`、`common/` 双模式客户端、`templates/` 全部工程模板 + **模块一 & 二（Ch 01–07）** 完整图文与可运行脚本（直击开发/测试最痛的“全景体系 + 误差棒 + `pass^k` + Judge 校准”）。
- **v0.2（模型与核心 Agent 实战版）**：补齐 **模块三（Ch 08–09）** + 高频业务 Agent（**Ch 10 Tool/Task、Ch 11 Coding/Inspect AI、Ch 12 RAG、Ch 15 Memory、Ch 16 Multi-Agent**，均含可测 Demo Agent 与四步规范评测流）。
- **v0.3（全谱系与安全闭环完整版）**：补齐 **Ch 13 GUI、Ch 14 Voice、模块五安全红队（Ch 17–18）、模块六 EvalOps（Ch 19–20）** 与 **Capstone 毕业项目**，开放社区 PR 贡献更多垂直领域 Rubric 与沙箱 Case。
