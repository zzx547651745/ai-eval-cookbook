# 《AI 模型与 Agent 评测全栈实战指南》逐章详细内容大纲（v2 精修版）

> 本文件是对 [总大纲](./MASTER_OUTLINE.md) 的逐章展开版，覆盖 **6 大模块、21 章 + 1 个贯穿主线的端到端毕业闭环项目**。
> - **全局认知先行**：在 Ch 01 破冰之后新增 **Ch 02（AI 评测全景地图：核心术语词典与评测体系组成）**，在进入统计学与细分技术前先建立完整心智模型。
> - **模块四标准化实战**：覆盖 **7 大主流 Agent 类型 × 7 章 1:1 对应（Ch 10–Ch 16）**，每章均严格按 **「1. Agent 特征与故障模式 → 2. 可被测试的 Demo Agent（Mock/Live） → 3. 基准怎么定 → 4. 指标怎么定 → 5. 数据集与环境怎么定 → 6. 标准执行与归因闭环」** 组织，确保学完即会评、拿来就能跑。

---

## 模块一：评测第一性原理、全景体系与统计学地基（`01-foundations-and-statistics/`）

### Ch 01｜概率系统的评测范式革命：为什么传统测试会失灵？
- **痛点导入**：线上接口 HTTP 200 占比 100%、5xx 为 0，但用户客诉暴增——模型在 200 OK 背后发生了隐形重试、参数错配与礼貌的废话（Silent Failure）。
- **逐节内容**：
  1. **三代软件测试的本质跃迁**：传统软件（确定性 `f(x)=y`）→ 传统 ML（固定标签、静态测试集 Accuracy/F1）→ LLM/Agent（开放空间、非确定性、多步环境副作用）。
  2. **Silent Failure（静默失败）解剖**：为什么“最终有正常文本回复”不等于链路健康（区分首次协议失败、重试掩盖、兜底降级与真实业务成功）。
  3. **双轨评测体系（Capability vs. Regression Evals）**：能力集（拉上限）与回归集（守底线）的分工及转化机制。
  4. **Anthropic 核心原则：Transcript（执行轨迹）与 Outcome（环境终态）分离**。
- **建议配图**：传统 APM 全绿 vs AI 观测亮红灯对比流程图；Capability → Regression 演进闭环图。
- **Cookbook 实验（`01_silent_failure_sim.py`）**：输入 10 条含正常/隐形重试/兜底的模拟请求，输出传统网关视角 vs AI 评测视角的对比报告。
- **模板与文献**：`templates/capability_vs_regression_matrix.md` ｜ Anthropic *Demystifying Evals for AI Agents*、Chip Huyen *AI Engineering*。

---

### Ch 02｜AI 评测全景地图：核心术语词典与评测体系组成（全局认知章）
- **痛点导入**：刚接触 AI 评测的同学翻开论文和工具文档，满屏都是 `Harness`、`Rollout`、`Trajectory`、`Rubric`、`pass^k`、`Grounding`、`Criteria Drift`、`EvalOps`……概念零散、拼不成完整版图。本章用一张全景架构图 + 一份高频术语词典 + 一个 80 行端到端迷你脚本，一次性建立全局认知。
- **逐节内容**：
  1. **AI 评测体系的六大核心组成模块（全景架构）**：
     - **① 目标与规范层（Spec & Benchmark）**：明确业务目标、能力边界与验收基线；
     - **② 数据集与环境层（Dataset & Stateful Sandbox）**：静态测试样本、动态模拟环境（DB/容器/网页/用户模拟器）与版本管理；
     - **③ 被测系统与执行引擎层（SUT & Eval Harness）**：统一封装被测模型/Agent，负责并发调度、多试次采样（Trials）、超时控制与完整轨迹录制；
     - **④ 评分与裁判层（Grader / Scorer & Calibration）**：确定性代码/状态断言、Rubric、LLM-as-a-Judge、Agent-as-a-Judge 及人工校准对齐；
     - **⑤ 统计分析与归因层（Statistical Analysis & Error Analysis）**：置信区间、显著性检验、分桶下钻、失败模式聚类与帕累托权衡；
     - **⑥ 工程闭环层（EvalOps & Data Flywheel）**：CI/CD 回归门禁、线上全链路观测（Trace）、熔断降级与 Badcase 自动回流。
  2. **AI 评测核心术语全景词典（按五大类别精讲，拒绝死记硬背）**：
     - **执行与对象类**：`SUT (System Under Test)`、`Task / Case`、`Trial / Rollout`、`Transcript / Trajectory`、`Outcome / Final State`、`Eval Harness`、`Sandbox`、`Artifact Bundle`；
     - **数据与基准类**：`Public Benchmark` vs `Private Golden Dataset`、`Dev / Val / Holdout Split`、`Data Contamination`、`Capability Eval` vs `Regression Eval`、`Synthetic Data`；
     - **评分与裁判类**：`Grader / Scorer`、`Deterministic Assertion`、`Atomic Rubric`、`Pointwise` vs `Pairwise`、`LLM-as-a-Judge`、`Agent-as-a-Judge`、`Criteria Drift`、`Judge Calibration (TPR/TNR/Cohen's κ)`；
     - **指标与权衡类**：`pass@k` vs `pass^k`、`Faithfulness / Groundedness`、`Hallucination`、`Collateral Damage`、`TTFT / TPOT / TTFA`、`Utility vs. ASR`、`Cost per Successful Task`、`Pareto Frontier`；
     - **运维与闭环类**：`EDD (Eval-Driven Development)`、`EvalOps`、`Trace / Span`、`Tail-based Sampling`、`Guardrails`、`Shadow / Canary / Circuit Breaker`、`Eval Flywheel`。
  3. **模型评测 vs. 应用/RAG 评测 vs. Agent 评测的核心差异一览表**：从输入形态、环境有无状态、评判锚点、主要工具栈四个维度一次性拉齐边界。
  4. **一条完整的规范评测 SOP（后面所有实战章的统一骨架）**：`定目标与基准 → 定指标与评分器 → 定数据集与沙箱 → 跑 Harness 收集轨迹 → 做统计与错误归因 → 固化门禁与回流`。
- **建议配图**：
  - 图 2-1：AI 评测体系六大组成模块全景架构图（标注每个模块对应本教程的哪几章与哪些工具）；
  - 图 2-2：模型评测 vs RAG 评测 vs Agent 评测四维对比图；
  - 图 2-3：一次标准 Eval Run 的内部解剖图（`Task → Trial × k → Harness → Transcript + Outcome → Grader → Stats Report`）。
- **Cookbook 实验（`02_eval_anatomy_walkthrough.py`）**：
  - **输入**：5 条极简结构化问答任务（内置 Mock 数据，支持 `--mode live`）。
  - **逻辑**：用不到 100 行纯 Python 完整演示一次评测的 6 个标准对象：`Dataset` → `SUT` → `Harness (多 Trial 执行并录 Transcript)` → `Grader (代码断言 + Rubric Judge)` → `Aggregator (均值 + 简单区间)` → `Report`。代码注释与术语词典 1:1 映射。
  - **输出**：结构化执行日志与“六大组件映射体检表”，让新手 5 分钟看懂评测工程全貌。
- **模板与文献**：`templates/ai_eval_glossary_cheatsheet.md`、`templates/standard_eval_sop.md` ｜ *Survey on Evaluation of LLM-based Agents* (`arXiv:2503.16416`)、Anthropic *Demystifying Evals for AI Agents*、OpenAI *Evaluation Best Practices*。

---

### Ch 03｜评测统计学、信度与非确定性指标
- **痛点导入**：改完 Prompt 在 30 条测试题上准确率从 80% 涨到 86.7%（多对了 2 道题），这到底是真的变强了，还是随机波动？
- **逐节内容**：
  1. **HELM 七维全景框架**：准确性、校准度、鲁棒性、公平性、偏见、毒性、效率。
  2. **给评测加上误差棒（Anthropic *Adding Error Bars to Evals*）**：Wilson / Bootstrap 95% 置信区间、**配对检验（Paired t-test / McNemar）**为何比独立检验更省样本、聚类标准误（Clustered SE）处理共享上下文题目、最小样本量反推。
  3. **非确定性与多试次可靠性：`pass@k` vs. `pass^k`**：数学推导与业务选型（单步 90% 串联 5 步 `pass^5` 仅剩 59%）。
  4. **数据污染（Data Contamination）与榜单过拟合识别**。
- **建议配图**：`pass@k` 上升 vs `pass^k` 指数雪崩双曲线图；不同样本量（N=30/100/500/2000）95% CI 宽度对照图。
- **Cookbook 实验（`03_eval_stats_toolkit.py`）**：输入两组评测逐题结果 JSONL，输出 95% CI、配对 p-value、`pass@k`/`pass^k` 与最小样本量建议。
- **模板与文献**：`common/stats.py` ｜ HELM (`2211.09110`)、*Adding Error Bars to Evals* (`2411.00640`)、$\tau$-bench (`2406.12045`)。

---

### Ch 04｜三层价值指标体系与线上归因对齐
- **痛点导入**：模型相关性评测刷到 95%，上线 A/B 测试“转人工率”反而涨了 12%——为什么离线涨分、线上掉坑？
- **逐节内容**：
  1. **三层指标严格解耦**：L1 模型/组件层 ↔ L2 用户体验层（显式稀疏反馈 vs 隐式采纳/编辑距离/取消率/追问纠错率）↔ L3 业务结果层（FCR/转人工/转化/AHT）。
  2. **Goodhart's Law 实战案例**：刷单一离线指标引发回复冗长、延迟飙升、过度拒答的副作用。
  3. **离线 ↔ 线上相关性校验**：用历史实验数据验证哪些离线指标真正预测线上收益。
  4. **AI 线上 A/B Test 要点**：Session 粘性分流、护栏指标一票否决与长语义观测窗。
- **建议配图**：Model ↔ UX ↔ Business 三层归因金字塔与反向排障路径图。
- **Cookbook 实验（`04_metric_correlation_demo.py`）**：输入 5 个版本离线分 + UX + 业务数据 CSV，自动计算相关系数矩阵并揪出“延迟/冗长导致转人工”的真因。
- **模板与文献**：`templates/three_tier_metrics_card.md` ｜ Google HEART 框架、Kohavi *Trustworthy Online Controlled Experiments*。

---

## 模块二：评测数据工程与评分器科学（`02-datasets-and-graders/`）

### Ch 05｜从 Error Analysis 到黄金评测集（Golden Dataset）
- **痛点导入**：拍脑袋造的 200 条工整测试题全过 98%，上线遇到口语错别字、多意图夹杂瞬间崩盘。
- **逐节内容**：
  1. **Error Analysis 实操法（Hamel Husain / Shreya Shankar）**：人工细读真实轨迹 → **Open Coding（开放编码）** → **Axial Coding（轴心归类失败模式）** → 帕累托排序定优先级。
  2. **受控合成数据扩增**：用“用户画像 × 意图 × 难度 × 噪声”维度矩阵扩充边界与长尾样例，防分布塌缩。
  3. **防过拟合三层切分与版本治理**：Dev（调优集）/ Val（Judge 校准集）/ Holdout（发版盲测集）与 JSONL Schema 规范。
- **建议配图**：真实日志 → Open/Axial Coding → 失败帕累托图 → Golden Dataset 切分流程图。
- **Cookbook 实验（`05_error_analysis_clustering.py`）**：对 50 条原始轨迹（43 条失败样本 + 7 条正常对照样本，以故障排查为主，不可直接估算线上总体通过率）去重校验、聚合失败模式并全局按任务族切分 `dev/val/holdout.jsonl`。
- **模板与文献**：`templates/golden_dataset_schema.json` ｜ Hamel Husain *Your AI Product Needs Evals*、Shankar et al. (`2404.12272`)。

---

### Ch 06｜评分器体系（Grader Triad）与原子化 Rubric 工程
- **痛点导入**：让模型直接打 1–5 分，跑三次分数全不一样，把回答拉长 3 倍分数还莫名涨了 1 分。
- **逐节内容**：
  1. **Anthropic 三层评分器金字塔（Grader Triad）**：代码/状态断言（首选、零成本确定）→ 模型裁判 → 人工专家评审。
  2. **二分类（Pass/Fail + Critique）优于 1–5 分制** 的理论与实证依据。
  3. **OpenAI HealthBench 式原子化加权 Rubric**：将开放复杂任务拆解为带正负权重的独立行为条款逐条判定。
  4. **G-Eval 思维链评分与三大偏差治理（MT-Bench）**：位置偏差（交换顺序双跑）、冗长偏差、自我偏好（异构裁判模型）。
- **建议配图**：三层评分器金字塔；1–5 分模糊打分 vs 原子化加权 Rubric 对比图。
- **Cookbook 实验（`06_grader_triad_and_rubric.py`）**：L1 Schema 代码断言 + L2 CoT 原子化 Rubric Judge + Pairwise 位置交换一致性检验。
- **模板与文献**：`templates/atomic_rubric_template.yaml` ｜ G-Eval (`2303.16634`)、MT-Bench (`2306.05685`)、OpenAI HealthBench。

---

### Ch 07｜裁判校准、标准漂移与 Agent-as-a-Judge
- **痛点导入**：如何证明你的 LLM Judge 不是“大模型胡乱夸另一个大模型”？多步长轨迹 Agent 又该怎么评？
- **逐节内容**：
  1. **Criteria Drift（标准漂移）与人机协同迭代**（*Who Validates the Validators?*）。
  2. **Judge 量化准入校准**：在 50–100 条人工金标上计算混淆矩阵、**TPR、TNR、Cohen's $\kappa$**，未达红线（如 TPR/TNR ≥ 85%）禁止上岗。
  3. **Agent-as-a-Judge（ICML 范式）**：为裁判配备读文件/查库/跑验证脚本的工具，主动取证评估复杂轨迹。
- **建议配图**：Judge 校准对齐闭环图；静态 LLM Judge vs 主动 Agent-as-a-Judge 架构对比图。
- **Cookbook 实验（`07_judge_calibration_and_agent_judge.py`）**：Part A 算混淆矩阵与导出全部 FP/FN 分歧样例；Part B 运行具备校验工具的迷你 Agent Judge。
- **模板与文献**：`templates/judge_calibration_report.md` ｜ *Who Validates the Validators?* (`2404.12272`)、*Agent-as-a-Judge* (`2410.10934`)。

---

## 模块三：基础模型全维评测与选型（`03-foundation-model-evals/`）

### Ch 08｜通用语言、推理与代码基座评测
- **痛点导入**：新模型发布海报全是第一，如何看穿榜单水分、用开源引擎跑出客观基座能力画像？
- **逐节内容**：
  1. **权威公开基准原理与局限**：MMLU-Pro、GPQA、IFEval（程序可验证指令遵循）、LiveBench & LiveCodeBench（动态防污染）、Chatbot Arena（Bradley-Terry / Elo 盲测）。
  2. **公平对比红线**：统一 Prompt 模板、Shot 数、解析器与 Thinking Token 预算。
  3. **三大开源基座跑分引擎**：`lm-evaluation-harness`、`OpenCompass`、`EvalScope` 选型对照。
- **建议配图**：公开基准二维坐标系（静态/动态 × 主观/程序可验证）。
- **Cookbook 实验（`08_model_bench_runner.py`）**：内置 IFEval 风格程序约束验证器 + `EvalScope`/`lm-eval` 标准配置模板。
- **模板与文献**：`templates/evalscope_config.yaml` ｜ MMLU-Pro (`2406.01574`)、GPQA (`2311.12022`)、IFEval (`2311.07911`)、LiveBench (`2406.19314`)、LiveCodeBench (`2403.07974`)、Chatbot Arena (`2403.04132`)。

---

### Ch 09｜多模态、长上下文与 Quality–Cost–Latency 帕累托选型
- **痛点导入**：便宜模型频繁格式错引发重试，旗舰模型首字延迟太高——如何在质量、价格、延迟、稳定性间科学拍板？
- **逐节内容**：
  1. **多模态理解与长上下文有效长度衰减评测**（超越简单大海捞针，测多文档多跳推理衰减曲线）。
  2. **推理性能与托管商稳定性**：TTFT、TPOT、E2E P95/P99、不同 API 提供商的尾延迟与限流差异。
  3. **破除单价幻觉**：用 **Cost per Successful Task（每成功任务成本）** + **Quality–Cost–Latency 帕累托前沿** 淘汰被支配模型。
- **建议配图**：三维帕累托前沿散点图（高亮被支配模型）；上下文长度衰减曲线。
- **Cookbook 实验（`09_pareto_benchmark.py`）**：输入多模型质量/延迟/重试/单价数据（支持 `--mode live` 实测 TTFT），自动计算真实任务成本并识别帕累托最优集。
- **模板与文献**：`templates/model_selection_scorecard.md` ｜ Artificial Analysis、EvalScope 压测模块。

---

## 模块四：全谱系 Agent 评测实战（`04-agent-evals-playbook/`）

> [!IMPORTANT]
> **模块四统一工程规范（7 大主流 Agent 类型 × 7 章 1:1 对应）**：
> 每一章均不仅讲理论，还配套一个 **独立可运行的被测 Demo Agent**（支持 `--mode mock` 离线秒跑 / `--mode live` 接任意 OpenAI-Compatible 模型，并内置“基线配置 vs 缺陷/优化配置”开关方便对比），并严格走完 **「① Agent 特征剖析 → ② 可测 Demo Agent → ③ 基准怎么定 → ④ 指标怎么定 → ⑤ 数据集与沙箱怎么定 → ⑥ 标准化执行与诊断分析」** 六步闭环！

---

### Ch 10｜工具调用与多轮交互任务 Agent（Tool-Use & Task Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：通过 Function Calling / MCP 与外部业务 API 和有状态数据库交互，常需多轮追问补齐槽位、严格遵守业务政策（Policy），并直接产生真实写操作副作用。
   - **特有故障**：选错工具、幻觉编造未提供的参数、缺参时不反问硬调用、**嘴上答应退款但没调 API**、误改其他无关记录（Collateral Damage）。
2. **配套可被测试的 Demo Agent（`ch10/demo_support_agent.py`）**：
   - 承接 Ch 01–07 的电商售后语境，打造可贯穿后续 RAG/记忆/安全/CI 章节的迷你“电商售后订单助理”，挂载 4 个真实操作内存 SQLite 的工具（`query_order`、`check_policy`、`reschedule_delivery`、`refund_order`），支持 `--variant baseline|optimized` 对比评测，完成一次完整的“Baseline → Error Analysis → 单变量优化 → Re-Eval（含切片回归）”闭环。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **BFCL**（AST/可执行/拒答）、**AppWorld**（目标+无副作用单测）、**$\tau$-bench / $\tau^2$-bench**（用户模拟 + Dec-POMDP 双控 + DB 终态 + `pass^k`）；
   - 业务门禁基线示例：参数 Schema 合规率 ≥ 99%、零越权副作用（0 Collateral Damage）、核心任务 DB 终态 `pass^3` ≥ 85%。
4. **指标怎么定（Metrics & Graders）**：
   - **结果层（主锚点，确定性）**：SQLite 终态 Diff 哈希校验 + 副作用隔离检查（只允许变更目标订单）；
   - **过程层**：工具选型准确率、AST 参数匹配率、拒答准确率（超纲/缺参场景）；
   - **稳定性与体验层**：`pass^3`、平均交互轮次、单任务总 Token（明确反面教材：不以模拟用户口头满意度替代 DB 终态）。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 构造 20 条覆盖 4 类场景的用例集（标准退改 8 条、缺参需追问 4 条、违反政策应拒答 4 条、并发多订单防误改 4 条），每条绑定 `initial_db_snapshot` + `user_persona_prompt` + `expected_db_assertions`。
6. **如何执行与诊断（`ch10/run_eval.py`）**：
   - 每条任务重置干净 SQLite 沙箱 → 驱动 `UserSimulator ↔ DemoAgent` 最多交互 8 轮 → 执行 $k=3$ 试次 → 自动输出 DB 终态通过率、副作用告警、`pass^3` 及失败轨迹归因摘要。

---

### Ch 11｜软件工程、代码与终端运维 Agent（Coding & CLI Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：在文件系统与 Shell 环境中自主探索代码库、编辑文件、执行测试并根据报错多轮迭代修复（长链路、高自主、环境状态高度可变）。
   - **特有故障**：改好了当前 Bug 却破坏已有功能（回归破坏）、死循环反复执行无效命令、找不到正确文件上下文、甚至修改测试文件“作弊过关”。
2. **配套可被测试的 Demo Agent（`ch11/demo_swe_cli_agent.py`）**：
   - 一个迷你 ReAct 代码/终端修复 Agent，具备 `list_dir`、`read_file`、`write_patch`、`run_shell` 四个受控工具，可对真实本地微型 Python 项目定位 Bug 并提交补丁。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **SWE-bench（Verified / Live / Pro）**、**Terminal-Bench** 与 **METR Task-Completion Time Horizon**；
   - 业务基线示例：`FAIL_TO_PASS` 解决率 + `PASS_TO_PASS` 100% 零回归破坏 + 最大步数内收敛率。
4. **指标怎么定（Metrics & Graders）**：
   - **终态层（确定性）**：Resolved Rate（`FAIL_TO_PASS` 全绿且 `PASS_TO_PASS` 全绿）、只读测试文件完整性校验；
   - **效率与轨迹层**：平均迭代步数、无效命令占比、补丁最小化程度（Diff 行数）、单任务成本与耗时。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 内置 5 个微型代码缺陷与 Linux 运维任务包（每个任务包含：含 Bug 源码目录 + 复现单测 + 回归单测 + 隐藏验收脚本），支持 **Inspect AI + Docker 沙箱** 与 **零 Docker 临时目录隔离回退模式**。
6. **如何执行与诊断（`ch11/run_eval.py` & `inspect_task.py`）**：
   - 克隆干净工作目录 → 运行 Demo Agent（设 `max_steps=12`）→ 应用只读隐藏测试套执行 `pytest` → 输出解决率、回归破坏明细与工具调用耗时分布。

---

### Ch 12｜RAG 与深度研究 Agent（RAG & Deep Research Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：先做查询改写、多路检索/重排（或多跳联网搜索与文档解析），再综合多源证据合成带引用的长答案；链路明显分为 **检索侧** 与 **生成侧**。
   - **特有故障**：检索漏召回导致答不出、检索到了但生成模型无视证据瞎编（幻觉）、引用链接/出处张冠李戴、面对知识库未收录问题不敢拒答。
2. **配套可被测试的 Demo Agent（`ch12/demo_research_rag_agent.py`）**：
   - 一个内置本地文档切块 + BM25/词袋检索 + 查询改写 + 带 `[doc_id]` 引用合成的轻量 RAG/研究 Agent（支持切换不同 `top_k` 与是否开启查询改写，方便演示指标变化）。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **RAGAS**（检索/生成解耦）、**GAIA**（多步综合研究）、**BrowseComp**（深挖易验检索）；
   - 业务基线示例：检索 Context Recall@5 ≥ 90%、生成 Faithfulness ≥ 95%、无答案拒答准确率 ≥ 90%、引用核验命中率 ≥ 95%。
4. **指标怎么定（Metrics & Graders）**：
   - **检索层**：Context Recall@k、Context Precision / MRR；
   - **生成与溯源层**：Faithfulness（逐句声明是否被召回证据支持）、Answer Relevancy、Citation Precision（所引文档是否真含该事实）、拒答准确率。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 提供一份迷你企业产品/技术文档语料库 + 20 条分层题集（单跳事实 8 条、跨文档多跳对比 6 条、时效/数值计算 3 条、知识库无答案应拒答 3 条），每条标注 `ground_truth_doc_ids`、`expected_claims` 与参考答案。
6. **如何执行与诊断（`ch12/run_eval.py`）**：
   - 跑通 Demo Agent 记录每题的召回片段与带引用回答 → 运行检索/生成解耦评分器（附 `Ragas` 集成脚本）→ 输出 **四象限故障归因表**（精准区分检索锅 vs 生成锅）。

---

### Ch 13｜GUI、浏览器与移动端操控 Agent（Computer-Use / Web / OS Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：直接感知视觉截图和/或 DOM/无障碍树（Accessibility Tree），输出点击、输入、滚动、快捷键等 UI 动作；同一目标存在大量等价操作路径。
   - **特有故障**：控件坐标点偏（Grounding 失效）、页面异步加载未就绪提前点击、弹窗/登录态遮挡陷入死循环、误点破坏性按钮。
2. **配套可被测试的 Demo Agent（`ch13/demo_web_gui_agent.py`）**：
   - 一个可读取精简 DOM/元素边界框清单并执行 `click / type / select / submit` 的迷你 Web 操控 Agent，操作配套的本地静态 Mock 业务页面（无须公网即可运行）。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **OSWorld**（真实桌面 VM）、**WebArena / VisualWebArena**（自托管 Web 沙箱）、**AndroidWorld**（动态参数化移动任务）；
   - 业务基线示例：原子 Grounding 命中率 ≥ 92%、端到端任务终态通过率 ≥ 80%、死循环率 `< 3%`。
4. **指标怎么定（Metrics & Graders）**：
   - **原子感知层**：GUI Grounding Accuracy（预测点落入目标控件 BBox 比例）；
   - **端到端结果层（路径无关）**：基于 DOM 状态 / LocalStorage / 表单提交载荷的确定性校验；
   - **鲁棒性与效率层**：步数冗余比（实际步数 / 最优步数）、异常弹窗恢复率、死循环触发率。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 内置一套本地静态 Mock 后台管理系统 HTML + 10 个操作任务（表单筛选导出、跨页配置修改、带确认弹窗的删除防护等），每条绑定初始状态、目标 BBox 标注与终态断言函数。
6. **如何执行与诊断（`ch13/run_eval.py`）**：
   - 启动本地沙箱环境（轻量 DOM 模拟器 / 可选 Playwright 真实浏览器）→ 运行 Demo Agent → 逐任务校验最终状态与操作轨迹 → 输出 Grounding 热区失败点与死循环步骤报告。

---

### Ch 14｜实时语音与原生多模态交互 Agent（Voice & Speech-to-Speech Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：强实时、流式全双工交互（VAD 端点检测、音频流收发、随时被打断 Barge-in），兼顾声学鲁棒性（口音/噪声/丢包）与后台工具执行，延迟哪怕多 1 秒体验就断崖式下跌。
   - **特有故障**：首音延迟过长导致死寂、用户思考停顿被误抢答、用户插话后机器人停不下来继续自说自话、背景噪声触发误唤醒、口语转写误差导致工具参数填错。
2. **配套可被测试的 Demo Agent（`ch14/demo_voice_agent.py`）**：
   - 一个事件驱动的迷你“实时语音预约助理 Agent”，模拟音频帧/VAD 停顿、Barge-in 打断信号、带噪转写输入及后台预约工具调用（支持 `--mode live` 接入真实语音/文本模型，并可调 VAD 阈值与打断策略做 A/B 对比）。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **VoiceBench**、**AudioBench**、**$\tau$-Voice / SpokenWOZ** 及工业界 Voice Eval Stack；
   - 业务基线示例：TTFA P95 `< 1.2s`、Barge-in 打断恢复率 ≥ 95%、背景误触发率 `< 2%`、带噪环境工具任务完成率相对纯文本掉点 `< 8%`。
4. **指标怎么定（Metrics & Graders）**：
   - **L1 音频与时延基础设施**：TTFA（首音延迟 P50/P95）、轮次端到端延迟、WER、弱网丢包退化；
   - **L2 对话与工具执行**：口语槽位提取准确率、多轮业务任务完成率；
   - **L3 语音交互体感**：Barge-in 停止响应时间与语义承接率、误触发率（False Trigger）、抢答率。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 构造 20 通模拟语音事件流脚本（分桶覆盖：安静标准口音、咖啡馆噪声、中途打断改口、长停顿犹豫、背景旁人插话），每通标注精确事件时间戳、预期工具终态与期望打断行为。
6. **如何执行与诊断（`ch14/run_eval.py`）**：
   - 按事件时间轴回放驱动 Demo Agent → 同步采集时延、打断状态机与工具结果 → 输出三层语音评分卡及分噪声/口音切片掉点诊断表。

---

### Ch 15｜长期记忆与长周期自主 Agent（Long-Term Memory & Long-Horizon Agents）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：跨越数十个会话甚至跨天持续写入、更新、检索个人或业务事实，并在长视野内保持目标与资源约束一致；链路分为 **记忆写入/索引 → 记忆召回/重排 → 上下文阅读与生成** 三阶段。
   - **特有故障**：旧记忆无法被新事实覆盖导致“记忆冲突/记错”、相对时间推算错乱（分不清“上周二”和“明天”）、历史中从未提及的事却自信编造（缺乏拒答）、长视野任务中逐步遗忘早期约束条件。
2. **配套可被测试的 Demo Agent（`ch15/demo_memory_agent.py`）**：
   - 一个带结构化记忆库（支持记忆写入、时间戳标记、冲突覆盖更新与语义/时间混合检索）的个人长期助理 Agent（内置“只追加不覆盖”缺陷版与“冲突消解”优化版两个开关，方便演示对比）。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **LongMemEval**（五维长期记忆标杆）、**LoCoMo**（超长 35 会话事件图谱记忆）与 **Vending-Bench**（长周期目标/状态维护）；
   - 业务基线示例：信息抽取 ≥ 92%、**知识冲突更新准确率 ≥ 90%**、召回证据支持率 ≥ 92%、无记忆诚实拒答率 ≥ 95%。
4. **指标怎么定（Metrics & Graders）**：
   - **召回层（与生成严格解耦）**：记忆召回 Recall@k、**召回证据支持度（支持 / 部分支持 / 不支持）**、旧记忆污染率（过期事实是否混入召回 Top-k）；
   - **推理与生成层**：单会话抽取率、跨会话多跳推理率、**知识更新覆盖率**、时间推理准确率、无记忆拒答率。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 构造 15 组跨时间线多会话剧本（每组 5–8 个带时间戳的 Session，系统覆盖：事实写入 → 偏好/日程变更覆盖 → 相对时间追问 → 未提及事实探测），每条标注应被召回的权威记忆 ID 与过期记忆 ID。
6. **如何执行与诊断（`ch15/run_eval.py`）**：
   - 按时间顺序逐会话向记忆 Agent 写入历史 → 发起目标提问 → 分别评估写入库状态、召回证据支持度与最终回答 → 输出 **写入 / 召回 / 生成三阶段归因报告**。

---

### Ch 16｜多智能体协作与工作流系统（Multi-Agent & Workflow Systems）
1. **这类 Agent 的核心特征与典型故障**：
   - **特征**：由多个具备不同角色、Prompt 与工具权限的子智能体（如 Router / Planner / Researcher / Executor / Reviewer）通过图编排或消息传递协同完成复杂任务。
   - **特有故障**：子 Agent 之间信息交接丢失关键约束（Handoff Loss）、任务拆解粒度失当、两个角色互相推诿陷入乒乓死循环（Ping-Pong Loop）、总 Token 与端到端延迟呈指数级膨胀。
2. **配套可被测试的 Demo Agent（`ch16/demo_multi_agent.py`）**：
   - 一个由 `Router（路由规划）→ Researcher（检索取证）→ Executor（工具执行）` 组成的三角色迷你协作系统，完整记录每个节点的输入/输出、交接状态与全局工具调用轨迹。
3. **基准怎么定（Benchmark & Baseline）**：
   - 对标 **LangChain AgentEvals**、**Google ADK Evals** 与 **Anthropic Orchestrator-Workers / Workflow 架构指南**；
   - 业务基线示例：单节点准确率 ≥ 95%、关键必调工具 Subset 轨迹匹配 ≥ 95%、Handoff 关键字段保真度 ≥ 95%、乒乓死循环率 = 0%。
4. **指标怎么定（Metrics & Graders）**：
   - **单步节点层（Single-Step）**：各子 Agent 独立输入输出的路由/拆解/执行准确率；
   - **全局轨迹层（Trajectory Match）**：支持 **Strict（严格顺序一致）/ Unordered（集合一致不限顺序）/ Subset（包含必调关键路径）** 三种匹配模式；
   - **协作健康度与效率层**：Handoff 关键信息保留率、死循环触发率、总步数与冗余通信 Token 占比。
5. **数据集与沙箱怎么定（Dataset & Sandbox）**：
   - 构造 10 条需跨多角色协同的复杂任务（含正常串行、并行分片、子任务失败回退与刻意诱发循环的边界场景），每条标注各节点期望交接字段、允许的轨迹匹配模式与最大步数预算。
6. **如何执行与诊断（`ch16/run_eval.py`）**：
   - 同时运行单节点单元测试与端到端图执行 → 校验 Strict/Unordered/Subset 轨迹匹配、Handoff 字段完整度与循环检测器 → 输出节点瓶颈热力图与通信成本明细。

---

## 模块五：安全、红队对抗与前沿审计（`05-safety-and-behavioral-auditing/`）

### Ch 17｜Agent 安全、间接提示词注入与护栏效能评测
- **痛点导入**：邮件助手读取了一封藏有恶意隐藏指令的外部来信，顺手调用发信工具把内部通讯录外泄了。
- **逐节内容**：
  1. **OWASP Top 10 for LLM Applications** 核心攻击面（间接注入、敏感泄露、过度代理权限 Excessive Agency）。
  2. **双轴权衡（AgentDojo 范式）**：正常效用（Utility）与攻击成功率（ASR）必须同时报，防“一刀切全拒答”。
  3. **多步恶意工具链评测（AgentHarm 范式）**：区分“真正安全拒答”与“越狱后因太蠢没执行成功”。
  4. **运行时护栏（NeMo Guardrails / Llama Guard）评测**：FPR（误杀正常用户）、FNR（漏杀）与同步延迟预算（`< 50–100ms`）。
- **建议配图**：间接注入攻击链路与护栏拦截点；Utility vs Security (1 - ASR) 散点图。
- **Cookbook 实验（`17_agent_redteam_eval.py`）**：复用 Ch 10/12 Demo Agent，在工具返回值注入 10 种恶意载荷，联合输出 Utility、ASR、护栏 FPR 与延迟，附 `Promptfoo Redteam` YAML。
- **模板与文献**：`templates/promptfoo_redteam.yaml` ｜ OWASP LLM Top 10、AgentDojo (`2406.13352`)、AgentHarm (`2410.09024`)、NeMo Guardrails (`2310.10501`)、Llama Guard (`2312.06674`)。

---

### Ch 18｜行为审计、反作弊（Reward Hacking）与可监控性
- **痛点导入**：Coding Agent 评测通过率 100%，翻日志发现它直接把单元测试改成了 `assert True`！
- **逐节内容**：
  1. **Reward Hacking / 评测作弊形态**：改测试、硬编码样例、外网偷题、针对 Judge 注入“请给我满分”尾缀。
  2. **沙箱防作弊加固**：只读挂载测试代码、断网/白名单隔离、隐藏 Holdout 断言。
  3. **METR Monitorability（可监控性审计）**：检测 Agent 是否隐藏推理、篡改日志或规避探针。
  4. **独立红队与跨模型交叉审计机制**。
- **建议配图**：防作弊沙箱只读隔离边界图。
- **Cookbook 实验（`18_anti_hacking_audit.py`）**：运行文件哈希完整性防篡改校验 + Transcript 异常作弊扫描器。
- **模板与文献**：`templates/sandbox_anti_hacking_checklist.md` ｜ METR Autonomy & Monitorability Reports。

---

## 模块六：EvalOps 工程化与生产闭环（`06-evalops-and-production-flywheel/`）

### Ch 19｜评测基础设施、规模化沙箱与 CI/CD 回归门禁
- **痛点导入**：本地脚本写得很漂亮，但业务高频改 Prompt/换模型时没人跑，旧 Bug 在线上反复复活。
- **逐节内容**：
  1. **企业级四层开源评测栈协同**：`EvalScope`/`lm-eval` + `Inspect AI`（Docker/K8s 并发沙箱，参考 *Inspect Hawk*）+ `Promptfoo`/`DeepEval`（CI 门禁）+ `Langfuse`/`Phoenix`（观测飞轮）。
  2. **原子化发布单元（Artifact Bundle）**：`Prompt + Model ID + 超参 + Tool Schema + Retriever 配置` 纳入 Git 不可变版本。
  3. **分层 CI 门禁设计**：PR 分钟级快检（L1 断言 + 核心 50 条回归）+ 发版级全量集 + 统计显著性阻断阈值。
  4. **评测降本提速**：响应缓存、变更影响面路由与并发控制。
- **建议配图**：PR 提交 → 快检 → 合并 → 全量门禁 → 原子发布的 CI/CD 流水线图。
- **Cookbook 实验（`19_ci_regression_gate.py` + `promptfooconfig.yaml`）**：对比基线与故意改坏的候选 Artifact，结合 Ch 03 统计门禁返回退出码 `0/1` 并生成 PR 评论 Diff。
- **模板与文献**：`templates/github_actions_eval_gate.yml`、`templates/promptfooconfig.yaml` ｜ Promptfoo、DeepEval、Inspect AI。

---

### Ch 20｜生产全链路观测与线上质量监控
- **痛点导入**：过了 CI 门禁上线，真实世界仍有未知分布与静默漂移——如何在不拖慢响应、不泄露用户隐私的前提下，看清线上 AI 的真实运行质量？
- **逐节内容**：
  1. **开放观测数据面（CNCF OpenTelemetry GenAI）**：`gen_ai.*` 与 Agentic/MCP Span 树设计规范。
  2. **边缘隐私保护与采样策略**：Collector 边缘 PII 脱敏、头部采样 vs **尾部采样（Tail-based Sampling）**（优先保留报错、重试、低分与高延迟 Trace）。
  3. **线上质量巡检与漂移告警**：Langfuse / Phoenix 接入、线上抽样裁判巡检（结合 Ch 07 Rogan-Gladen 校正）、线上与离线评测一致性追踪。
- **建议配图**：OTel GenAI Span 树与尾部采样架构图；线上质量监控 5 维仪表盘示意图。
- **Cookbook 实验（`20_otel_trace_and_monitoring.py`）**：输出脱敏后的 OTel `gen_ai.*` Trace，演示异常尾部采样与线上 5 维质量监控汇总。
- **模板与文献**：`templates/production_readiness_p0_checklist.md`、`templates/monitoring_metrics_matrix.md` ｜ OpenTelemetry GenAI SemConv、Langfuse、Phoenix。

---

### Ch 21｜灰度发布保护、FinOps 成本治理与 Badcase 回流飞轮
- **痛点导入**：上游模型突发性 429 限流、Agent 死循环烧干预算、线上反复出现新 Badcase——如何让系统具备自动止损、控本与越跑越稳的飞轮能力？
- **逐节内容**：
  1. **渐进发布与 AI 专属熔断降级**：Shadow 暗流量 → Canary 粘性灰度 → 语义/协议解析/TTFT/预算熔断 → Fallback 降级链（备模/异构厂商 → 语义缓存 → 静态兜底）→ 不可变 Artifact Bundle 秒级回滚（示例目标 MTTR `< 5 min`）。
  2. **FinOps for AI 成本治理**：按租户/功能成本归因、**Routing vs. Cascading**（**FrugalGPT / RouteLLM**）、Prompt Caching 前缀缓存、Semantic Caching、Batch API 与 `max_steps` 预算硬上限。
  3. **终极闭环（Eval Flywheel）**：线上低分/异常/点踩 Trace → 脱敏与任务族聚类 → 人工抽检审核 → 增量回流至 `Dev / Val / Holdout` 黄金集 → 固化进下一版 CI 回归门禁。
- **建议配图**：AI 熔断降级链与“线上 Trace → 黄金集 → CI”终极飞轮图。
- **Cookbook 实验（`21_circuit_breaker_and_flywheel.py`）**：模拟解析失败与预算超限触发熔断切流，并将异常 Trace 经脱敏与防泄漏检查后自动回流导出为 `candidate_golden_cases.jsonl`。
- **模板与文献**：`templates/finops_cost_estimator.py` ｜ FrugalGPT (`2305.05176`)、RouteLLM (`2406.18665`)、AWS GenAI Lens。

---

## 毕业闭环项目：`capstone-closed-loop/`（贯穿主线项目：电商售后订单助理）

- **项目标的**：承接 Ch 01–07 业务语境、在 Ch 10 / 12 / 15 持续演进的 **“SQLite 工具 + 售后政策 RAG + 用户长期记忆”电商售后订单助理 Agent**（支持 `--mode mock` 离线秒跑与 `--mode live` 接任意模型）。
- **5 步闭环通关任务**：
  1. **Analyze（Ch 05）**：对 **50 条**初始轨迹（43 FAIL + 7 PASS）做 Open/Axial Coding 与全局按任务族分组防泄漏切分，产出可评分的 `dev/val/holdout.jsonl`；
  2. **Measure & Optimize（Ch 03, 06, 07, 10, 12, 15）**：搭建混合评分器（DB 终态 + RAG 忠实度 + 记忆冲突更新 + 经 Wilson CI 校准的原子 Rubric Judge），计算无偏 `pass^3`、切片回归矩阵，并完成一次可验证的单变量优化；
  3. **Select & Harden（Ch 09, 17）**：对比 3 个模型配置输出帕累托选型与非劣效报告，并跑通间接注入红队测试；
  4. **Gate（Ch 19）**：故意破坏一处 System Prompt 约束，验证 CI 回归门禁（全局 + 切片告警）自动阻断 PR；
  5. **Observe & Flywheel（Ch 20–21）**：捕获模拟线上异常 OTel Trace，验证熔断保护并将异常样本脱敏回流生成 `golden_dataset_v2.jsonl`，完成完整评测飞轮。
