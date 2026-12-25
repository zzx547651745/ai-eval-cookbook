# 第二章 AI 评测全景地图：核心术语与体系组成

在第一章里，我们通过一起“监控全绿、业务翻车”的周末事故，建立起了 AI 评测的第一性原理。不过，当你真正开始查阅行业论文、开源框架文档或大厂工程博客时，很快就会遇到第二道门槛——满屏都是似懂非懂的专业名词：`SUT`、`Artifact Bundle`、`Trial`、`Eval Harness`、`Atomic Rubric`、`Criteria Drift`、`pass^k`、`Collateral Damage`、`EvalOps`……

每个词单独查一下似乎都能明白大概意思，可把它们放在一起，依然很难看清**它们各自处在系统的哪个位置、彼此之间如何衔接**。

因此，在深入统计学公式和各类细分 Agent 的实战之前，本章我们先停下来，一起画一张清晰的**AI 评测全景地图**。我们将围绕四个问题展开：一套完整的企业级 AI 评测体系究竟由哪几大模块组成？那些高频术语在实际工程中分别扮演什么角色？基础模型、RAG 应用和多步 Agent 的评测边界究竟在哪里？最后，我们还会用一份共享的电商售后数据集，亲手把一次完整的评测流程拆开跑一遍，让每一个抽象术语都落到具体的代码对象上。

---

## 2.1 AI 评测体系的六大核心组成模块

很多初学者以为，搭建 AI 评测就是“准备几十道题，写个循环调大模型 API，最后算一个准确率”。但在真实的生产环境里，这种一次性脚本往往跑不过两周就会失效——题目过时、模型版本记不清、裁判自己标准漂移、线上新踩的坑回不来。

一套能够长期运转的企业级 AI 评测体系，实际上是由**六个相互咬合的模块**组成的闭环飞轮（Eval Flywheel），如图 2-1 所示。

<p align="center">
  <img src="./assets/ch02/fig_2_1_six_layer_architecture.svg" alt="图 2-1：AI 评测体系六大组成模块全景架构图" />
</p>

<div align="center">

*图 2-1 AI 评测体系六大核心组成模块全景架构*

</div>

让我们顺着数据流转的顺序，走一遍这六个模块各自负责的事情。

**第一层是目标与规范层（Spec & Benchmark Layer）。** 在写任何代码之前，这一层负责回答“到底要测什么、怎样才算过关”。除了第一章讨论过的 `Capability` 与 `Regression` 双轨划分之外，这里还有一个极易被忽视却至关重要的动作：锁定本次被测系统的 **`Artifact Bundle`（制品指纹包）**——把模型版本号、System Prompt、采样温度、工具 Schema 哈希与知识库版本一并冻结记录，确保哪怕三个月后再回头复盘，也能准确复现当天的每一次跑分。

**第二层是数据集与环境层（Dataset & Stateful Sandbox）。** 这一层解决的是“拿什么考题考”以及“Agent 在哪里动手执行”。对于纯文本问答，它是一份严格划分为 `Dev / Val / Holdout` 的私有黄金评测集；而对于会读写外部世界的 Agent，它还必须包含每次试次结束后都能一键重置的隔离沙箱（例如 Mock 数据库、Docker 容器、自托管网页或用户模拟器）。

**第三层是被测系统与执行引擎层（SUT & Eval Harness）。** 考题和沙箱就绪后，我们需要一个稳定的调度器去并发调用被测系统（`SUT`），处理超时与限流，对同一道考题执行多次独立采样（`Trials × k`），并把过程中的每一步思考、工具调用（`Transcript`）以及最终环境状态（`Outcome`）完整无损地录制下来。开源界知名的 `EvalScope`、`lm-evaluation-harness` 与 `Inspect AI`，核心解决的正是这一层的工程问题。

**第四层是评分与裁判层（Grader Triad & Calibration）。** 考卷收上来之后，就需要按“确定性代码/状态断言 → 原子化 Rubric + LLM/Agent 裁判 → 人工专家抽检”三层金字塔逐级批改。尤为关键的是，任何大模型裁判在正式上岗前，都必须在人工金标集上完成量化校准，避免“用不可靠的裁判去评不可靠的模型”。

**第五层是统计分析与归因层（Statistical Analysis & Error Analysis）。** 拿到逐题分数并不是终点。在这一层，我们需要为结果补上 95% 置信区间、配对显著性检验与 `pass^k` 稳定性评估，再结合业务切片下钻和失败模式聚类，在质量、延迟与成本之间画出清晰的权衡曲线。

**第六层是工程闭环与观测层（EvalOps & Data Flywheel）。** 最后，我们需要把离线评测真正接入研发的日常工作流：将回归集挂进 CI/CD 成为发版门禁，在线上通过 OpenTelemetry `gen_ai.*` 语义规范采集全链路 Trace，并用灰度发布与语义熔断守护生产；一旦线上暴露出新的 Badcase，经脱敏与人工复核后自动回流至第二层的黄金评测集，让整套系统越用越聪明。

看懂了这六层架构，你就能明白为什么没有哪一个单一开源工具能包打天下——大多数优秀工具都只专注打透其中一到两层，而工程师真正的价值，在于用标准化的数据协议（如 JSONL 与 OpenTelemetry）把它们顺畅地串联成飞轮。

---

## 2.2 按工程环节理解高频术语，告别死记硬背

理解了六层架构之后，再去记忆那些看起来吓人的英文术语就会轻松得多。我们不需要按字母表背词典，而是把它们放回各自工作的五个环节里一起认识（需要随时查阅时，可以直接打开配套速查表 [`templates/ai_eval_glossary_cheatsheet.md`](../templates/ai_eval_glossary_cheatsheet.md)）。

### 2.2.1 执行与对象类：写评测框架每天都要打交道的词

在评测代码里，接受测试的对象统一称为 **`SUT`（System Under Test，被测系统）**，它可以是一个裸模型，也可以是一整套 RAG 或多智能体应用。决定一次评测可复现性的完整配置快照称为 **`Artifact Bundle`**——只记改了哪句 Prompt 却忘了记录模型快照号，等于没做对照实验。

具体执行时，单条考题叫做 **`Task`（或 `Case`）**。由于大模型具有随机性，把同一道 `Task` 独立运行一遍称为一次 **`Trial`（或 `Rollout`）**，关键任务往往需要跑 3 到 5 次 Trial。负责加载题库、重置沙箱、调度 SUT 并录制 `Transcript` 与 `Outcome` 的自动化框架，就是 **`Eval Harness`（评测执行引擎）**。

### 2.2.2 数据与基准类：决定评测有没有含金量

公开榜单（**`Public Benchmark`**，如 MMLU-Pro、IFEval、SWE-bench）非常适合在项目初期快速筛选基座模型的能力上限，但它们天然面临 **`Data Contamination`（数据污染）** 的风险——一旦公开考题混入模型预训练语料，高分就可能只是“背题”。因此，真正决定业务上线成败的，永远是团队基于真实日志沉淀下来的 **`Private Golden Dataset`（私有黄金评测集）**。

为了防止工程师在反复调优过程中不知不觉“对着测试题过拟合”，黄金集通常会按用途严格切分为三份：**`Dev`** 用于日常看错题调 Prompt，**`Val`** 专门用来校准 LLM 裁判，而 **`Holdout`** 则锁在保险箱里仅在发版前盲测一次。

### 2.2.3 评分与裁判类：决定分数可不可信

所有批改逻辑统称为 **`Grader`（或 `Scorer`）**。除了零成本、零方差的确定性代码断言（**`Deterministic Assertion`**）之外，在评估开放文本时，业界越来越倾向于使用 **`Atomic Rubric`（原子化评分细则）**——把一句模糊的“回答要专业有帮助”，拆解成若干条独立的是非题逐项核查。

在构建模型裁判时，研究者发现了一个非常普遍的现象，叫作 **`Criteria Drift`（评判标准漂移）**<sup>[3]</sup>：在亲眼看到真实模型的各种奇葩失败样本之前，人类专家几乎不可能一次性写全所有评分标准，标准本身需要在人机协同迭代中不断校准。而当面对会修改代码、操作数据库的复杂 Agent 时，静态文本裁判往往看不穿假象，此时就需要给裁判也配备查库、读文件和跑测试的工具，进化为 **`Agent-as-a-Judge`**。

### 2.2.4 指标与权衡类：决定业务能不能上线

面对非确定性，业界用 **`pass@k`**（跑 $k$ 次至少成功 1 次的概率）衡量探索上限，用 **`pass^k`**（连续 $k$ 次独立执行全部成功的概率）衡量生产级可靠性，我们将在第三章详细展开它们的数学性质。在 RAG 场景中，**`Faithfulness / Groundedness`（忠实度）** 用来衡量回答的每一条事实声明是否都能在检索证据中找到依据。在安全场景中，则需要同时观察正常任务完成率（**`Utility`**）与提示词注入攻击成功率（**`ASR`**），避免“为了绝对安全把正常请求全拒答了”。而在成本治理上，真正有意义的不是单百万 Token 价格，而是把失败重试全部摊销进去后的 **`Cost per Successful Task`（单次成功任务成本）**，以及综合质量、成本与延迟画出的 **`Pareto Frontier`（帕累托前沿）**。

### 2.2.5 运维与闭环类：决定评测能不能长期运转

将评测前置到开发之前，先写验收用例与评分器再改 Prompt 或代码，称为 **`EDD`（Eval-Driven Development，评测驱动开发）**。把离线回归门禁、线上全链路 **`Trace / Span`** 观测、影子流量与灰度熔断（**`Shadow / Canary / Circuit Breaker`**）以及 Badcase 自动回流串成可持续运转的工程体系，就是 **`EvalOps`**。

---

## 2.3 模型、RAG 与 Agent 评测：三层边界一次拉齐

在实际工作中，不少团队容易把“测基座模型”“测知识库问答”和“测多步智能体”混为一谈，结果选错了指标，也用错了工具。图 2-2 从交互形态、环境状态、核心评判锚点与开源工具栈四个维度，把这三类评测的边界清晰地拉齐了。

<p align="center">
  <img src="./assets/ch02/fig_2_2_model_rag_agent_matrix.svg" alt="图 2-2：模型评测 vs RAG 评测 vs Agent 评测四维边界对比图" />
</p>

<div align="center">

*图 2-2 基础模型、RAG 知识问答与多步有状态 Agent 的四维评测边界对比*

</div>

你可以用三句话快速区分它们的发力点：

- **测基础模型（L1）** 处于无状态环境，核心看的是通用能力天花板、抗污染表现以及推理吞吐性价比，常用 `EvalScope`、`lm-evaluation-harness` 与 `OpenCompass`。
- **测 RAG 应用（L2）** 面对的是只读知识库，最关键的思维是**检索与生成解耦**——先验证检索器有没有把正确文档找回来，再验证大模型有没有忠实于证据作答，切忌把“没检出来”的锅甩给生成模型。
- **测多步 Agent（L3）** 则进入了可读写、有状态、会留副作用的真实或沙箱世界，必须把 Agent 放进可重置的沙箱里，同时验收 **Outcome 终态、零副作用、`pass^k` 稳定性与安全边界**，首选 `Inspect AI`、`AgentEvals` 与 `Promptfoo`。

---

## 2.4 一条通用的 6 步评测 SOP

无论是基础问答，还是后面模块四（第十章到第十六章）涵盖的七大主流 Agent 类型，工程落地时都可以复用同一套清晰的六步标准流程，如图 2-3 所示（完整检查清单见 [`templates/standard_eval_sop.md`](../templates/standard_eval_sop.md)）：

1. **定目标与基准**：锁定 `Artifact Bundle`，明确本次属于 Capability 还是 Regression。
2. **定指标与评分器**：能用代码/终态断言的绝不用大模型猜，开放语义则用校准后的原子 Rubric。
3. **定数据集与沙箱**：从真实错误分析起家，隔离 `Dev / Val / Holdout`，为有状态任务准备可重置快照。
4. **跑 Harness 录轨迹**：控制单变量，关键题执行多次独立 Trial，完整录制 Transcript 与 Outcome。
5. **做统计与错误归因**：补齐置信区间、配对检验与切片下钻，人工抽读失败轨迹定位根因。
6. **固化门禁与回流**：把成熟用例晋升进 CI 回归集，将线上新坑持续反哺回黄金集。

<p align="center">
  <img src="./assets/ch02/fig_2_3_eval_run_anatomy.svg" alt="图 2-3：一次标准 Eval Run 的内部解剖流水线" />
</p>

<div align="center">

*图 2-3 一次标准 Eval Run 内部六大对象的流转与通用 6 步评测 SOP*

</div>

---

## 2.5 动手实战：用共享电商售后数据跑通一次完整的 Eval Run

为了让你对图 2-3 中的六个对象（`Dataset → SUT → Harness → Grader → Aggregator → Report`）建立最直观的代码体感，我们在 [`02_eval_anatomy_walkthrough.py`](./02_eval_anatomy_walkthrough.py) 中实现了一个迷你但五脏俱全的评测框架。它直接读取贯穿全书的共享电商售后样本集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl)，并通过 [`common/llm_client.py`](../common/llm_client.py) 同时支持 `--mode mock`（零费用离线回放）和 `--mode live`（直连任意 OpenAI 兼容模型）。

### 2.5.1 第一步：把考题抽象为带“初始快照与期望终态”的 `Task`

在脚本里，每一条从 JSONL 加载的考题都被封装为 `Task` 对象——它不仅包含用户提问，还显式携带了沙箱的初始数据库 `initial_db` 和期望终态 `expected_db`：

```python
@dataclass
class Task:
    task_id: str
    slice_name: str
    query: str
    expected_intent: str
    must_mention: list[str]
    initial_db: dict[str, str]
    expected_db: dict[str, str]
    reference_reply: str
    track: str = "regression"
```

### 2.5.2 第二步：让“意图决策”与“状态执行器”解耦

这是一个在写 Agent 评测时非常值得学习的工程细节：`SupportAgentSUT` 负责让模型（或离线回放器）输出结构化的意图与目标订单号，而真正的数据库状态变更由独立的确定性函数 `execute_order_action()` 执行——**执行器绝不偷看标准答案 `expected_db`**，从而真实还原线上工具调用的成败：

```python
def execute_order_action(
    initial_db: dict[str, str],
    intent: str,
    execute_write: bool,
    target_order_id: str | None = None,
    new_slot: str | None = None,
) -> dict[str, str]:
    """根据解析出的意图与目标对象独立执行状态变更，不接触标准答案。"""
    _ = new_slot
    db = dict(initial_db)
    if not execute_write:
        return db

    if intent == "cancel_order":
        if target_order_id and target_order_id in db:
            db[target_order_id] = "REFUNDED"
    elif intent == "reschedule":
        if target_order_id and target_order_id in db:
            db[target_order_id] = "UPDATED"
    return db
```

### 2.5.3 第三步：运行脚本，观察六大组件如何协作输出体检表

在仓库根目录下运行：

```bash
# 默认零费用离线回放模式
python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py --mode mock

# 配置 .env 后可一键切换真实模型
python 01-foundations-and-statistics/02_eval_anatomy_walkthrough.py --mode live
```

实际运行输出如下：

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

请仔细观察这份体检表里藏着的两个耐人寻味的信号：

1. 看 `CS-GOLD-001` 和 `CS-GOLD-019`：5 次独立试次里成功了 3 次，无偏 `pass@3` 依然是完美的 `100.0%`，但代表连续稳定可靠的 $\tau$-bench 无偏 `pass^3`（$\binom{3}{3}/\binom{5}{3}$）直接跌到了 **`10.0%`**。
2. 看底部总体汇总：虽然 25 次采样的平均通过率有 `84.0%`，但它的 95% Wilson 置信区间却宽达 **`[65.3%, 93.6%]`**——这说明样本量太小时，单看一个点估计数字几乎无法做靠谱的发版判断。

这两个信号，正好引出了下一章的主题。

---

## 本章小结

在本章中，我们为整本教程搭建起了清晰的全景坐标系：

- **六大核心模块**：一套可持续运转的 AI 评测体系由“目标规范 → 数据与沙箱 → SUT 与 Harness → 分层评分器 → 统计与归因 → EvalOps 飞轮”构成。
- **五大术语家族**：把 30 多个高频术语放回执行、数据、裁判、指标与运维五个真实工程环节中理解，避免孤立背诵。
- **三层评测边界**：分清基础模型（无状态）、RAG 应用（只读知识库、检索生成解耦）与多步 Agent（有状态沙箱、终态与副作用并重）的不同打法。
- **六大代码对象**：通过亲手运行 `02_eval_anatomy_walkthrough.py`，让 `Dataset → SUT → Harness → Grader → Aggregator → Report` 在脑海里彻底具象化。

刚才的实验留下了一个悬念：为什么 5 道题的置信区间宽得离谱？当新版本在 30 道题上比旧版本多对 2 道题时，我们到底该不该相信它真的变强了？在下一章中，我们将正式走进**评测统计学与非确定性指标**的世界。

---

## 习题

> **提示**：以下习题侧重帮助你把六大模块与核心术语应用到真实工程架构设计中。

1. **画一张你自己的体系映射图**：任选一个你熟悉的 AI 应用（如企业知识库问答、代码审查助手或工单自动分派 Agent），对照图 2-1 的六大模块，分别写出该应用在每一层目前已经具备什么、最薄弱的短板是哪一层。
2. **动手感受随机波动**：打开 [`02_eval_anatomy_walkthrough.py`](./02_eval_anatomy_walkthrough.py)，将 `SupportAgentSUT(seed=2025)` 中的随机种子依次改为 `7`、`42`、`99` 并重新运行，记录每次的总体 Trial 通过率与 `mean pass^3`。思考：如果只跑 `k=1` 次 Trial，你的判断会受到多大误导？
3. **辨析 `Artifact Bundle`**：假设团队昨晚把客服 Agent 线上通过率从 `88%` 降到了 `81%`，但研发坚称“昨天一行代码和 Prompt 都没改”。结合本章 `Artifact Bundle` 的定义，列出至少 3 个可能导致“代码没改但效果退化”的隐形变更源。
4. **对比三层评测边界**：如果你的业务是一个“带联网搜索、且能帮用户直接下单”的购物导购助手，它同时叠加了 L1 模型、L2 RAG 与 L3 Agent 的特征。请结合 2.4 节的 6 步 SOP，简述你会如何拆解它的评测维度，避免出现问题时互相甩锅。

---

## 参考文献与延伸阅读

- [1] Anthropic Engineering. *Demystifying Evals for AI Agents* —— [中文完整精译](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
- [2] OpenAI Docs. *Evaluation Best Practices* —— [中文完整精译](../references/05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md)
- [3] Shreya Shankar et al. *Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences* (UC Berkeley) —— [中文完整精译](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)
- [4] *Survey on Evaluation of LLM-based Agents* (2025) —— [中文完整精译](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)
- [5] Hugging Face. *Evaluation Guidebook* —— [中文完整精译](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)
