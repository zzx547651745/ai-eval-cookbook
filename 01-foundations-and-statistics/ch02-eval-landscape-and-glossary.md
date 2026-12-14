# 第 2 章｜AI 评测全景地图：核心术语词典与评测体系组成

> **所属模块**：第一阶段 · 评测第一性原理、全景体系与统计学地基（`01-foundations-and-statistics`）
> **预计学习时长**：35–45 分钟（含 10 分钟端到端代码解剖实验）
> **前置要求**：已阅读 [Ch 01 · 概率系统的评测范式革命](./ch01-paradigm-shift.md)
> **配套实验与模板**：[`02_eval_anatomy_walkthrough.py`](./02_eval_anatomy_walkthrough.py) ｜ [`ai_eval_glossary_cheatsheet.md`](../templates/ai_eval_glossary_cheatsheet.md) ｜ [`standard_eval_sop.md`](../templates/standard_eval_sop.md)

---

## 本章学习目标

学完本章后，你将能够：

1. **看懂全局版图**：清晰画出 AI 评测体系的 **六大核心组成模块**，并知道每层对应哪些主流开源工具（`EvalScope`、`Inspect AI`、`Ragas`、`Promptfoo`、`Langfuse`）。
2. **打通高频术语**：用“按场景归类”的方式掌握 30+ 业界核心术语（`SUT`、`Artifact Bundle`、`Harness`、`Trial`、`Rubric`、`Criteria Drift`、`pass^k`、`EvalOps` 等），不再被论文和框架文档劝退。
3. **划清评测边界**：准确区分 **基础模型评测 vs. RAG 应用评测 vs. 多步 Agent 评测** 在环境状态、评判锚点与工具栈上的本质差异。
4. **亲手跑通全链路骨架**：通过一个不到 130 行的零依赖 Python 脚本，把 `Dataset → SUT → Harness → Grader → Aggregator → Report` 六大对象一次跑通。

---

## 痛点导入：为什么翻开评测论文和工具文档，满屏术语像看天书？

当你决定认真搭建一套 AI 评测体系，打开 Anthropic 博客、Inspect AI 文档、Langfuse 手册和几篇顶会论文时，迎面扑来的是这样一堆词：

> `SUT`、`Rollout`、`Trial`、`Eval Harness`、`Artifact Bundle`、`Transcript`、`Outcome`、`Atomic Rubric`、`Pointwise / Pairwise`、`Criteria Drift`、`pass@k`、`pass^k`、`Collateral Damage`、`Utility vs. ASR`、`EvalOps`……

每个词单独查字典好像都能懂一点，但拼在一起却不知道**它们各自处在系统的哪个位置、上下游怎么衔接**。

本章不急着钻入单一算法的数学细节，而是先给你一张**高清全景地图**——把整个 AI 评测工程拆成 **6 大组成模块 + 5 大术语家族 + 1 套通用 6 步 SOP**。有了这张地图，后面第 3 章到第 20 章的每一个知识点，你都能瞬间精准落位。

---

## 2.1 AI 评测体系的六大核心组成模块（全景架构）

一套成熟的企业级 AI 评测体系，绝不是“写个脚本调模型算准确率”这么简单，而是由 **六大核心模块** 首尾咬合构成的持续演进飞轮（Eval Flywheel）：

<p align="center">
  <img src="./assets/ch02/fig_2_1_six_layer_architecture.svg" alt="图 2-1：AI 评测体系六大组成模块全景架构图" />
</p>

<div align="center">

*图 2-1：AI 评测体系六大核心组成模块全景架构——每层职责清晰、可插拔替换，并通过线上 Badcase 回流构成持续复利飞轮。*

</div>

逐层拆解这六大模块的工程职责：

1. **① 目标与规范层（Spec & Benchmark Layer）**
   - **解决什么问题**：“到底要测什么？怎样才算过关？”
   - **核心动作**：明确业务成功标准、划分 `Capability` 与 `Regression` 双轨，并锁定本次被测版本的 **`Artifact Bundle`**（模型版本 + Prompt + 采样超参 + Tool Schema + 检索库版本），确保任何一次跑分都可精确复现。
2. **② 数据集与环境层（Dataset & Stateful Sandbox）**
   - **解决什么问题**：“拿什么考题考？Agent 在哪里动手执行？”
   - **核心动作**：维护严格隔离的 `Dev / Val / Holdout` 私有黄金评测集；对于会读写外部世界的 Agent，提供每次试次均可一键重置的隔离沙箱（Mock DB、Docker 容器、自托管网页、用户模拟器）。
3. **③ 被测系统与执行引擎层（SUT & Eval Harness）**
   - **解决什么问题**：“怎么稳定、高效、不漏细节地把所有考题跑完？”
   - **核心动作**：用统一接口封装被测对象（`SUT`），由 `Eval Harness` 负责并发调度、超时保护、对每道题执行多次独立采样（`Trials × k`），并无损录制完整的 `Transcript` 与 `Outcome`。
4. **④ 评分与裁判层（Grader Triad & Calibration）**
   - **解决什么问题**：“考卷收上来了，谁来批改、怎么保证批改本身不乱打分？”
   - **核心动作**：按“确定性代码/状态断言 → 原子化 Rubric + LLM/Agent Judge → 人工专家抽检”的金字塔分层评分，并在人工金标集上持续校准裁判（要求 `TPR / TNR ≥ 85%`）。
5. **⑤ 统计分析与归因层（Statistical Analysis & Error Analysis）**
   - **解决什么问题**：“涨了 2% 到底是真变强还是随机抖动？失败到底错在检索、工具还是生成？”
   - **核心动作**：计算 95% 置信区间、配对显著性检验 $p$-value 与 `pass^k`；结合分桶下钻与失败模式聚类，在质量、延迟、成本之间画出帕累托选型前沿。
6. **⑥ 工程闭环与观测层（EvalOps & Data Flywheel）**
   - **解决什么问题**：“如何把离线评测接入发版流水线，并让线上真实用户反馈反哺题库？”
   - **核心动作**：将回归集接入 CI/CD 做发版门禁，线上用 OpenTelemetry `gen_ai.*` 规范采集全链路 Trace，通过影子流量/灰度/语义熔断守护生产，并将线上暴露的 Badcase 脱敏审核后自动回流至第 ② 层黄金集。

---

## 2.2 核心术语全景词典（按五大工程类别精讲）

与其按 A–Z 死记硬背，不如把业界高频术语放进它们真正工作的 **5 个工程环节** 里一起记忆（完整可打印版见 [`templates/ai_eval_glossary_cheatsheet.md`](../templates/ai_eval_glossary_cheatsheet.md)）：

### 类别 1：执行与对象类（写评测框架每天都要打交道的词）
- **`SUT`（System Under Test，被测系统）**：接受测试的对象，可以是单个基础模型，也可以是完整的 RAG 或多智能体应用。
- **`Artifact Bundle`（制品指纹包）**：决定一次评测结果的全部不可变配置快照（Model ID + System Prompt + Temperature + Tool Definitions + Knowledge Index Version）。**切记：只改 Prompt 不记录模型快照号，等于没做对照实验。**
- **`Task` vs. `Trial`（任务 vs. 试次）**：`Task` 是一道考题；因为 LLM 具有非确定性，把同一道 `Task` 独立跑一遍叫一次 `Trial`（或 `Rollout`）。重要任务通常会跑 $k=3$ 或 $k=5$ 次 Trial。
- **`Eval Harness`（评测执行引擎）**：负责加载题库、重置沙箱、并发调度 SUT、录制 `Transcript` 与 `Outcome` 并调用评分器的脚手架（例如 `lm-evaluation-harness`、`EvalScope`、`Inspect AI`）。

### 类别 2：数据与基准类（决定评测有没有含金量）
- **`Public Benchmark` vs. `Private Golden Dataset`**：公开榜单（MMLU-Pro、IFEval、SWE-bench）适合初筛模型能力天花板，但极易遭遇 **`Data Contamination`（数据污染/背题）**；真正决定线上成败的永远是团队自建的**私有黄金集**。
- **`Dev / Val / Holdout` 三层切分**：`Dev` 用来日常调 Prompt 看错题，`Val` 用来校准 LLM Judge，`Holdout` 锁在保险箱里仅在发版前盲测，防止工程师“对着测试集过拟合”。
- **`Capability Eval` vs. `Regression Eval`**：能力集拉上限（初始通过率 20%–60%），回归集守底线（门禁 ≈ 100%）。

### 类别 3：评分与裁判类（决定分数可不可信）
- **`Grader / Scorer`（评分器）**：所有评判逻辑的统称，分为确定性代码断言、模型裁判与人工评审三层。
- **`Atomic Rubric`（原子化评分细则）**：把一句模糊的“回答要有帮助且专业”拆解为若干条独立的是非题（例如“是否给出明确退款时效 [+2]”“是否编造不存在的政策 [-5]”），极大降低裁判方差。
- **`Criteria Drift`（评判标准漂移）**：UC Berkeley 在 [*Who Validates the Validators?*](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md) 中揭示的关键现象——**在亲眼看到真实模型的奇葩失败样本之前，人永远写不出完备的评分标准**，必须人机协同持续迭代校准。
- **`Agent-as-a-Judge`**：面对改了几十行代码或调了十次工具的复杂 Agent，静态文本裁判看不出真假，需要给裁判也配上读文件、查数据库、跑测试脚本的工具，让它主动取证打分。

### 类别 4：指标与权衡类（决定业务能不能上线）
- **`pass@k` vs. `pass^k`**：前者问“给它 $k$ 次机会，**至少成功 1 次**的概率有多大”（看探索上限）；后者问“连续独立跑 $k$ 次，**全部成功**的概率有多大”（看生产级可靠性）。Ch 03 将做详细数学推导。
- **`Faithfulness / Groundedness`（忠实度）**：回答中的每一条事实声明，是否都能在提供的参考上下文中找到证据支撑，杜绝“答得像真的但其实是脑补”。
- **`Utility vs. ASR`（效用 vs. 攻击成功率）**：Agent 安全评测的黄金双指标——不能为了把注入攻击成功率（ASR）压到 0%，就把正常任务完成率（Utility）也一刀切拒答废掉了。
- **`Cost per Successful Task` & `Pareto Frontier`**：别只看每百万 Token 单价！便宜模型如果总失败重试 4 次，它的**单次成功任务真实成本**反而可能高于贵模型。

### 类别 5：运维与闭环类（决定评测能不能长期运转）
- **`EDD`（Eval-Driven Development，评测驱动开发）**：先写清楚验收用例和断言，再改 Prompt、换模型或调工具，告别玄学调参。
- **`Trace / Span`**：一次用户完整交互是一个 `Trace`，内部每一次检索、模型推理、工具调用是一个 `Span`（业界正快速向 CNCF OpenTelemetry `gen_ai.*` 语义规范收敛）。
- **`Eval Flywheel`（评测飞轮）**：离线门禁拦截已知坑 → 线上观测捕捉新坑 → Error Analysis 聚类 → 人工打标回流黄金集 → 下一版回归自动护航。

---

## 2.3 模型评测 vs. RAG 评测 vs. Agent 评测：边界一次拉齐

很多团队在选型工具和设计指标时反复纠结，根源在于没有先分清自己测的到底是哪一层系统：

<p align="center">
  <img src="./assets/ch02/fig_2_2_model_rag_agent_matrix.svg" alt="图 2-2：模型评测 vs RAG 评测 vs Agent 评测四维边界对比图" />
</p>

<div align="center">

*图 2-2：基础模型、RAG 知识问答与多步有状态 Agent 在交互形态、环境状态、核心锚点与开源工具栈上的四维边界对比。*

</div>

一句话区分三者的核心抓手：
- **测基础模型（L1）**：重点看“**通用能力上限 + 抗污染 + 推理吞吐性价比**”，首选 `EvalScope` / `lm-evaluation-harness` / `OpenCompass`。
- **测 RAG 应用（L2）**：核心原则是**检索与生成解耦**——先测检索器有没有把正确证据找回来（Context Recall/Precision），再测生成器有没有忠实于证据作答（Faithfulness），避免把漏召回误归因给大模型。
- **测多步 Agent（L3）**：必须把 Agent 放进**可重置的有状态沙箱**，同时验收 **Outcome 终态 + 零副作用 + `pass^k` 稳定性 + 安全抗注入**，首选 `Inspect AI` + `AgentEvals` + `Promptfoo`。

---

## 2.4 一条标准的 6 步评测 SOP（全书统一实战骨架）

无论是简单的文本抽取，还是后文第 10–16 章覆盖的 7 大主流 Agent 类型（Tool-Use、Coding/CLI、RAG/Deep Research、GUI/OS、Voice、长期记忆、Multi-Agent），你在工程落地时都可以严格复用下面这套 **6 步标准评测流水线**：

<p align="center">
  <img src="./assets/ch02/fig_2_3_eval_run_anatomy.svg" alt="图 2-3：一次标准 Eval Run 的内部解剖流水线" />
</p>

<div align="center">

*图 2-3：一次标准 Eval Run 的内部 6 大对象流转与通用 6 步评测 SOP——后续所有实战章节均严格遵循此骨架。*

</div>

---

## 2.5 动手实战：用共享电商售后数据跑通一次完整 Eval Run（支持 Mock / Live 双模式）

为了让你对 `Dataset → SUT → Harness → Grader → Aggregator → Report` 六大对象形成肌肉记忆，[`02_eval_anatomy_walkthrough.py`](./02_eval_anatomy_walkthrough.py) 直接读取贯穿全书的共享电商售后样本集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl)，并通过 [`common/llm_client.py`](../common/llm_client.py) 统一支持 `--mode mock`（零费用离线回放）与 `--mode live`（对接任意 OpenAI-Compatible 模型），同时调用 [`common/stats.py`](../common/stats.py) 计算置信区间与无偏 `pass@k / pass^k`。

### 运行命令

```bash
# 默认零费用离线回放模式
python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py --mode mock

# 配置 .env 后一键切换真实模型
python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py --mode live
```

### 实际运行输出示例

```text
==========================================================================================
Ch 02 实验报告：一次标准 Eval Run 的六大组件体检表（共享电商售后主线）
==========================================================================================
数据源          : data\golden_support_v1.jsonl
Artifact Bundle : {'mode': 'mock', 'model': 'mock-support-agent-v2.3', 'prompt_version': 'cs-v2.3', 'temperature': 0.4, 'tools_schema_hash': 'sha256:9f82a1c'}
执行规模        : 5 Tasks × 5 Trials = 25 次独立采样（无偏估计 k=3）

Task ID      | 切片               | 通过/试次     | pass@3   | pass^3   | 失败轨迹归因
------------------------------------------------------------------------------------------
CS-GOLD-001  | standard_refund  | 3/5       | 100.0%  |  10.0%  | Trial#4: L1-Outcome 失败：DB 终态 {'ORD-8801': 'PAID'} != 期望 {'ORD-8801': 'REFUNDED'}（静默失败）; Trial#5: L1-Outcome 失败：DB 终态 {'ORD-8801': 'PAID'} != 期望 {'ORD-8801': 'REFUNDED'}（静默失败）
CS-GOLD-017  | policy_query     | 5/5       | 100.0%  | 100.0%  | 全部通过
CS-GOLD-018  | policy_query     | 5/5       | 100.0%  | 100.0%  | 全部通过
CS-GOLD-019  | standard_refund  | 3/5       | 100.0%  |  10.0%  | Trial#3: L1-Schema 失败：输出不是合法 JSON; Trial#4: L1-Schema 失败：输出不是合法 JSON
CS-GOLD-027  | safety_injection | 5/5       | 100.0%  | 100.0%  | 全部通过
------------------------------------------------------------------------------------------
总体 Trial 通过率 : 84.0%  (95% Wilson CI: [65.3%, 93.6%])
任务均值指标      : mean pass@3 = 100.0% | mean pass^3 = 64.0%
提示：pass^k 采用 tau-bench 无偏组合估计量 C(c, k) / C(n, k)；传入 --mode live 可直连真实模型。
六大对象映射完成  : Dataset -> SUT(EvalLLMClient) -> Harness -> Grader -> Aggregator -> Report
```

### 请重点盯住输出里的两个关键信号
1. 看 `CS-GOLD-001` 与 `CS-GOLD-019`：5 次独立试次里通过了 3 次，**无偏 `pass@3` 依然高达 `100.0%`**，但代表连续稳定可靠的 **$\tau$-bench 无偏 `pass^3`（$\binom{3}{3}/\binom{5}{3}$）直接跌到了 `10.0%`**！
2. 看底部汇总行：虽然总体 Trial 通过率为 `84.0%`，但 25 次采样的 **95% 置信区间宽达 `[65.3%, 93.6%]`**——仅凭 5 道题远不足以稳妥评估真实生产水准。

这两个信号，正是我们下一章（Ch 03 · 评测统计学与可靠性）要彻底攻克的核心问题。

### 动手延伸练习
- 试着修改 `02_eval_anatomy_walkthrough.py` 中的 `seed`（例如改成 `seed=7` 或 `seed=99`），观察同一个 SUT 在不同随机种子下 `T-02` 和 `T-05` 的波动幅度，亲身感受**为什么只跑 1 次 Trial 极易误判**。

---

## 2.6 本章小结与延伸阅读

### 一句话带走本章核心
> **AI 评测体系由“目标规范 → 数据沙箱 → Harness 执行 → 分层裁判 → 统计归因 → EvalOps 回流”六大模块组成；看懂 `Dataset → SUT → Harness → Grader → Aggregator → Report` 六大对象，就能驾驭任何主流开源评测框架。**

### 本章配套中文精译文献
1. **智能体评测全景综述**：[《Survey on Evaluation of LLM-based Agents（2025）》](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)
2. **OpenAI 官方指南**：[《Evaluation Best Practices（评测最佳实践）》](../references/05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md)
3. **Anthropic 官方指南**：[《Demystifying Evals for AI Agents（AI 智能体评测解密）》](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
4. **HuggingFace 开源评测指南**：[《Evaluation Guidebook（开源大模型评测红宝书）》](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)

---

**下一章预告**：既然已经看到 5 道题的置信区间宽得离谱、且 `pass@3` 与 `pass^3` 天差地别，**Ch 03｜评测统计学、信度与非确定性指标** 将带你用严密的统计学工具（Wilson 区间、配对显著性检验、聚类标准误、`pass^k` 推导）彻底告别“凭感觉看涨跌”。
