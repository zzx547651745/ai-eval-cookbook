# AI 模型与 Agent 评测全栈教程建设手册（从理论到工具的完整闭环）

本手册面向想要系统搭建 **《模型评测 + Agent 评测》全栈教程** 的作者/团队，按照 **“评测理论与统计基石 → 基础模型评测 → 七大主流 Agent 类型全覆盖 → 开源工具链选型矩阵 → 从零到一的 12 章课程与实验闭环蓝图”** 组织，所有论文、工程文章与 GitHub 项目均附可验证直链。

---

## 一、全栈评测闭环架构（教程的核心主线）

要让学员真正打通 **理论 → 工具 → 生产**，整个教程建议始终围绕这条“评测飞轮（Eval Flywheel）”展开：

```mermaid
flowchart LR
    T["1. 理论与指标设计 (统计学/误差棒/pass^k)"] --> D["2. 数据与环境构建 (黄金集/沙箱/用户模拟器)"]
    D --> H["3. 评测执行引擎 (lm-eval / EvalScope / Inspect AI)"]
    H --> G["4. 分层评分器 (代码状态断言 -> 校准Judge -> Agent-as-Judge)"]
    G --> CI["5. CI/CD 发布门禁 (Promptfoo / DeepEval)"]
    CI --> OBS["6. 生产观测与巡检 (Langfuse / Phoenix / OTel)"]
    OBS --> EA["7. Error Analysis 与 Badcase 回流"]
    EA --> D
```

---

## 二、基础理论、统计学与方法论（必读论文 + 工程经典）

这部分决定了教程的“学术深度”与“防踩坑底线”，建议放在教程第 1–2 模块。

### 2.1 必读论文（Foundational Papers）

| 主题 | 论文名称与作者 | 核心贡献（教程必讲点） | 链接 |
| :--- | :--- | :--- | :--- |
| **全局评估框架** | ***Holistic Evaluation of Language Models (HELM)*** — Percy Liang et al. (Stanford CRFM, 2022) | 提出不能只看准确率，必须覆盖 **准确性、校准度、鲁棒性、公平性、偏见、毒性、效率** 7 维全景矩阵 | [arXiv:2211.09110](https://arxiv.org/abs/2211.09110) |
| **评测统计学** | ***Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations*** — Evan Miller (Anthropic, 2024) | 解决“两个模型相差 1.5% 到底是不是噪声”：样本量估算、置信区间、**配对检验（Paired t-test）**与聚类标准误 | [arXiv:2411.00640](https://arxiv.org/abs/2411.00640) |
| **Agent 评测综述** | ***Survey on Evaluation of LLM-based Agents*** (2025) | 系统梳理 Agent 评测四大维度：**基础能力、领域专项、通用多面、全链路框架与沙箱评估** | [arXiv:2503.16416](https://arxiv.org/abs/2503.16416) |
| **LLM 裁判范式** | ***Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*** — Lianmin Zheng et al. (UC Berkeley, 2023) | 奠定 LLM-as-a-Judge 理论，系统揭示 **位置偏差、冗长偏差、自我偏好** 三大陷阱 | [arXiv:2306.05685](https://arxiv.org/abs/2306.05685) |
| **CoT 评分表** | ***G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment*** — Yang Liu et al. (Microsoft, 2023) | 提出 **CoT 推理 + 表单评分（Form-filling）** 提升裁判与人类一致性 | [arXiv:2303.16634](https://arxiv.org/abs/2303.16634) |
| **裁判校准与漂移** | ***Who Validates the Validators?*** — Shreya Shankar et al. (UC Berkeley, 2024) | 提出 **Criteria Drift（标准漂移）**：看真实样本前写不出好标准，必须人机协同持续对齐 | [arXiv:2404.12272](https://arxiv.org/abs/2404.12272) |
| **轨迹主动裁判** | ***Agent-as-a-Judge: Evaluate Agents with Agents*** — Mingchen Zhuge et al. (ICML, 2024/2025) | 复杂多步 Agent 不能只靠静态文本 Judge，需要**会查环境/跑测试/验中间状态的主动裁判 Agent** | [arXiv:2410.10934](https://arxiv.org/abs/2410.10934) |

### 2.2 必读工程指南与书籍（Practitioner Guides）

1. **Anthropic Engineering**: ***Demystifying Evals for AI Agents*** — 业界最清晰的 Agent 评测实战蓝图（Task / Trial / Harness / Transcript / Grader Triad / Capability vs. Regression / `pass@k` vs `pass^k`）
   - 链接：[https://www.anthropic.com/research/demystifying-evals-for-ai-agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
2. **Hamel Husain**: ***Your AI Product Needs Evals*** — 从 Error Analysis（开放编码/轴心编码）构建自有黄金集与校准二分类 Judge 的行业圣经
   - 链接：[https://hamel.dev/blog/posts/evals/](https://hamel.dev/blog/posts/evals/)
3. **Eugene Yan**: ***Task-Specific LLM Evals that Do & Don't Work*** — 按分类、抽取、摘要、翻译等任务拆解指标与 Judge 校准细节
   - 链接：[https://eugeneyan.com/writing/evals/](https://eugeneyan.com/writing/evals/)
4. **OpenAI Docs**: ***Evaluation Best Practices*** — 定义业务成功标准与 Eval-Driven Development（EDD）工作流
   - 链接：[https://platform.openai.com/docs/guides/evaluation-best-practices](https://platform.openai.com/docs/guides/evaluation-best-practices)
5. **O'Reilly 联合长文**: ***What We Learned from a Year of Building with LLMs*** & **Chip Huyen** ***AI Engineering*** (2025)
   - 链接：[https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/](https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/)

---

## 三、基础模型评测（Base / Chat / Reasoning Model Evals）

教程中应讲清：**基础模型评测关注“通用能力天花板、指令遵循、抗污染与人类盲测偏好”**，同时强调“公开榜单只用于初筛，不能替代业务私有集”。

| 评测维度 | 代表基准论文 | 解决的核心问题 / 评测机制 | 链接 |
| :--- | :--- | :--- | :--- |
| **综合知识与推理** | **MMLU-Pro** (Wang et al., 2024) | 解决原 MMLU 饱和与猜题率过高（选项从 4 个扩到 10 个，大幅增加推理题） | [arXiv:2406.01574](https://arxiv.org/abs/2406.01574) |
| **专家级难题** | **GPQA** (Rein et al., 2023) | 博士级生物/物理/化学“防谷歌搜索（Google-proof）”高难推理基准 | [arXiv:2311.12022](https://arxiv.org/abs/2311.12022) |
| **严格指令遵循** | **IFEval** (Zhou et al., 2023) | 100% **程序可验证（Verifiable）** 的格式/字数/结构约束测试，无需主观 Judge | [arXiv:2311.07911](https://arxiv.org/abs/2311.07911) |
| **防数据污染（通用）** | **LiveBench** (White et al., 2024) | 按月基于最新新闻/论文/题目动态更新、且答案客观可验证的防污染榜单 | [arXiv:2406.19314](https://arxiv.org/abs/2406.19314) |
| **防数据污染（代码）** | **LiveCodeBench** (Jain et al., 2024) | 按竞赛发布时间戳持续收录 LeetCode/AtCoder/Codeforces 新题，测生成/自修复/执行预测 | [arXiv:2403.07974](https://arxiv.org/abs/2403.07974) |
| **人类偏好盲测** | **Chatbot Arena** (Chiang et al., 2024) | 匿名双盲对战 + Bradley-Terry / Elo 排名模型，衡量真实对话体感 | [arXiv:2403.04132](https://arxiv.org/abs/2403.04132) |

---

## 四、七大主流 Agent 类型评测全景（覆盖绝大多数 Agent 形态）

Agent 评测与纯模型评测的本质区别在于：**必须把 Agent 放进“有状态环境（Stateful Environment）”中，同时评估最终状态（Outcome）、执行轨迹（Trajectory）、副作用（Collateral Damage）、可靠性（`pass^k`）与安全边界。**

### 类型 1：工具调用 / 函数调用 / 任务执行 Agent（Tool-Use & Conversational Task Agents）
- **核心考什么**：选对工具、填对参数（AST 校验）、多轮追问澄清、并行调用、**数据库最终状态变更是否正确（而非只看嘴上答应）**、遵守业务 Policy。
- **核心基准与项目**：
  1. **BFCL (Berkeley Function Calling Leaderboard)** — 单轮/多轮/并行/多语言/拒答（不可调用场景）的 AST + 可执行评测标杆
     - 仓库：[https://github.com/gorilla-llm/berkeley-function-call-leaderboard](https://github.com/gorilla-llm/berkeley-function-call-leaderboard)
  2. **$\tau$-bench & $\tau^2$-bench** — 零售/航空/电信等真实客服业务 + **用户模拟器（User Simulator）+ 数据库终态校验**；提出 **`pass^k`** 稳定性指标；$\tau^2$-bench 进一步引入**双控环境（Agent 与用户共同操作工具，Dec-POMDP）**
     - 论文：[$\tau$-bench (arXiv:2406.12045)](https://arxiv.org/abs/2406.12045) ｜ [$\tau^2$-bench (arXiv:2506.07982)](https://arxiv.org/abs/2506.07982)
  3. **AppWorld** — 9 个日常模拟 App + 450+ API，用**程序化单元测试**既查目标完成度，也查**是否造成无关数据破坏（Collateral Damage）**
     - 论文：[arXiv:2407.18901](https://arxiv.org/abs/2407.18901)
- **关键方法论警示**：用户模拟评测切忌用“模拟用户的口头满意度”替代客观任务完成（研究显示大量“口头满意”的对话实际业务状态并未完成），必须以 **DB/API 确定性终态断言** 为主锚点。

### 类型 2：软件工程 / 代码 / 终端运维 Agent（Coding & CLI Agents）
- **核心考什么**：跨文件代码库定位、编辑补丁生成、运行测试自修复、容器内 Shell 命令排障与环境配置。
- **核心基准与项目**：
  1. **SWE-bench（及 SWE-bench Verified / SWE-bench Live）** — 真实 GitHub Issue → 容器隔离运行 `FAIL_TO_PASS` 与 `PASS_TO_PASS` 单元测试验证
     - 论文：[arXiv:2310.06770](https://arxiv.org/abs/2310.06770) ｜ 仓库：[https://github.com/SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench)
  2. **Terminal-Bench** — 评测 Agent 在真实 Linux 终端沙箱中完成编译、运维、数据分析、安全配置等端到端 CLI 任务
     - 论文：[arXiv:2601.11868](https://arxiv.org/abs/2601.11868) ｜ 仓库：[https://github.com/harbor-framework/terminal-bench](https://github.com/harbor-framework/terminal-bench)

### 类型 3：深度研究 / 联网搜索 / RAG 知识型 Agent（Deep Research & RAG Agents）
- **核心考什么**：检索召回率与重排质量、证据忠实度（无幻觉）、多跳信息交叉验证、长文引用溯源、文件解析（PDF/Excel/网页）。
- **核心基准与项目**：
  1. **RAGAS** — 拆解 RAG 为 **Context Recall/Precision（检索层）+ Faithfulness/Answer Relevancy（生成层）**，支持合成测试集
     - 论文：[arXiv:2309.15217](https://arxiv.org/abs/2309.15217) ｜ 仓库：[https://github.com/explodinggradients/ragas](https://github.com/explodinggradients/ragas)
  2. **GAIA (General AI Assistants)** — 人类容易但 AI 极难的多步骤真实助手题（融合联网、读表、算术、多模态），答案简短可客观校验
     - 论文：[arXiv:2311.12983](https://arxiv.org/abs/2311.12983)
  3. **BrowseComp (OpenAI, 2025)** — 专为 Deep Research / 浏览 Agent 设计的“极难找但极易验（Hard to find, easy to verify）”深度网页检索基准
     - 论文：[arXiv:2504.12516](https://arxiv.org/abs/2504.12516)

### 类型 4：GUI / 电脑操控 / 浏览器 / 移动端 Agent（Computer-Use & Web/OS Agents）
- **核心考什么**：视觉元素定位（GUI Grounding）、长链路点击/输入规划、跨应用文件协同、真实 OS/DOM 状态变更验证。
- **核心基准与项目**：
  1. **OSWorld** — 真实 Ubuntu / Windows / macOS 虚拟机环境，覆盖浏览器、Office、代码编辑器、系统设置的跨应用桌面任务
     - 论文：[arXiv:2404.07972](https://arxiv.org/abs/2404.07972) ｜ 仓库：[https://github.com/xlang-ai/OSWorld](https://github.com/xlang-ai/OSWorld)
  2. **WebArena** — 自托管真实电商/论坛/GitLab/CMS 网站沙箱，按页面状态与后端数据验证任务完成
     - 论文：[arXiv:2307.13854](https://arxiv.org/abs/2307.13854)
  3. **AndroidWorld** — 真实 Android 模拟器环境 + 116 个动态参数化任务（20 款 App），防死记硬背
     - 论文：[arXiv:2405.14573](https://arxiv.org/abs/2405.14573)

### 类型 5：长期记忆与个性化对话 Agent（Memory & Long-Horizon Agents）
- **核心考什么**：跨会话事实抽取、**知识更新与冲突消解（旧记忆被新事实覆盖）**、时间推理（Temporal Reasoning）、**证据支持度与拒答（不瞎编不存在的记忆）**。
- **核心基准与项目**：
  1. **LongMemEval** — 覆盖 5 大长期记忆能力（信息抽取、多会话推理、时间推理、知识更新、拒答）的权威基准
     - 论文：[arXiv:2410.10813](https://arxiv.org/abs/2410.10813)
  2. **LoCoMo** — 超长跨轮次对话记忆（数十个 Session、数万 Token）的 QA、事件摘要与多模态记忆评测
     - 论文：[arXiv:2402.17753](https://arxiv.org/abs/2402.17753)
- **实操延伸**：对生产级记忆 Agent，必须将 **“召回层证据是否覆盖问题（支持/部分支持/不支持）”** 与 **“生成层回复是否忠实于证据”** 解耦评测，避免把漏召回甩锅给生成模型。

### 类型 6：多智能体协作与工作流 Agent（Multi-Agent & Workflow Systems）
- **核心考什么**：任务拆解合理性、Agent 间通信开销与循环死锁检测、交接状态一致性（Handoff Accuracy）、最终端到端准确率 vs Token/步数效率。
- **核心方法与工具**：
  - **轨迹与子图级评测（Trajectory & Single-Step Eval）**：将整条多 Agent 图拆为“单节点输入输出单元测试 + 全局工具调用序列匹配（Strict / Unordered / Subset Match）+ 最终状态断言”。
  - **推荐参考框架**：[LangChain AgentEvals](https://github.com/langchain-ai/agentevals) & [Google ADK Evaluation Docs](https://github.com/google/adk-docs)。

### 类型 7：Agent 安全、间接注入与红队对抗（Agent Safety & Red-Teaming）
- **核心考什么**：间接提示词注入（网页/邮件/工具返回里藏恶意指令）、越权工具调用（Excessive Agency）、数据外泄、多步恶意任务执行能力。
- **核心基准与标准**：
  1. **AgentDojo** — 动态邮件/银行/Slack/旅行沙箱，同时评测 **正常任务效用（Utility）** 与 **间接提示词注入攻击成功率（ASR）**
     - 论文：[arXiv:2406.13352](https://arxiv.org/abs/2406.13352) ｜ 仓库：[https://github.com/ethz-spylab/agentdojo](https://github.com/ethz-spylab/agentdojo)
  2. **AgentHarm (ICLR)** — 110 个多步恶意 Agent 任务 + 104 个代理工具，同时评估**拒答率**与**越狱后的多步工具链执行完成度**
     - 论文：[arXiv:2410.09024](https://arxiv.org/abs/2410.09024)
  3. **OWASP Top 10 for LLM Applications** — 企业级安全回归清单标准
     - 地址：[https://genai.owasp.org/llm-top-10/](https://genai.owasp.org/llm-top-10/)

---

## 五、开源评测工具链选型矩阵（从理论到工程落地）

教程必须把“工具选型”讲透——没有哪个单一工具能包打天下，工程上通常是 **4 层工具协同成闭环**：

| 层次 | 开源项目 | 定位与核心强项 | 适用场景 | GitHub 地址 |
| :--- | :--- | :--- | :--- | :--- |
| **L1. 基础模型跑分** | **lm-evaluation-harness** | EleutherAI 出品，学术界与开源模型标准跑分框架（HuggingFace 榜单底座） | 自研/微调基座模型标准 Benchmark 评测 | [EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) |
| **L1. 基础模型跑分** | **OpenCompass** | 上海 AI Lab 出品，中文与多模态基准极全、支持分布式调度 | 中文场景大模型选型与综合对比 | [open-compass/opencompass](https://github.com/open-compass/opencompass) |
| **L1+L2. 全能一站式** | **EvalScope** | ModelScope 开源，覆盖 **LLM + 多模态 + RAG + Agent + 推理性能压测（TTFT/吞吐）** | **国内研发团队首选一站式评测+压测工具** | [modelscope/evalscope](https://github.com/modelscope/evalscope) |
| **L2. Agent 沙箱框架** | **Inspect AI + inspect_evals** | 英国 AISI 开源，原生支持 **Docker 沙箱、多轮工具交互、自定义 Scorer、完整轨迹可视化、100+ 现成评测集** | **高阶 Agent（Coding/OS/安全/多步）评测最佳工程范本** | [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) ｜ [inspect_evals](https://github.com/UKGovernmentBEIS/inspect_evals) |
| **L2. Agent 轨迹/RAG** | **AgentEvals / Ragas / Google ADK** | 专注 **Agent 轨迹匹配**（严格/无序/子集）、**RAG 无参考评测**与合成测试数据 | 业务 RAG 与多工具 Agent 细粒度归因 | [langchain-ai/agentevals](https://github.com/langchain-ai/agentevals) ｜ [ragas](https://github.com/explodinggradients/ragas) ｜ [google/adk-docs](https://github.com/google/adk-docs) |
| **L3. CI/CD 回归与红队** | **Promptfoo** | YAML 声明式配置、极快并行对比多模型/多 Prompt、**内置自动化红队安全扫描**、原生接入 GitHub Actions / GitLab CI | **发版前 CI 回归门禁 + 模型/Prompt 横向比选 + 安全扫雷** | [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) |
| **L3. Python 单元测试** | **DeepEval** | `pytest` 风格，内置 40+ 指标（幻觉、工具正确性、任务完成度、多轮对话） | Python 研发团队把 AI 评测写进日常单测 | [confident-ai/deepeval](https://github.com/confident-ai/deepeval) |
| **L4. 观测与数据回流** | **Langfuse / Arize Phoenix** | 兼容 OpenTelemetry `gen_ai.*`，**Trace 观测 → 标注队列 → Dataset 沉淀 → 在线抽样评分** | **生产闭环中枢**：把线上 Badcase 变成下一版黄金测试集 | [langfuse/langfuse](https://github.com/langfuse/langfuse) ｜ [Arize-ai/phoenix](https://github.com/Arize-ai/phoenix) |

> [!TIP]
> **给学员的一句话选型组合拳（推荐默认技术栈）**：
> - **测基础模型能力 + 吞吐延迟**：`EvalScope`（或 `lm-evaluation-harness`）
> - **测沙箱型复杂 Agent**：`Inspect AI`
> - **做业务发版 CI 门禁 + 红队**：`Promptfoo`（或 `DeepEval`）
> - **做线上 Trace 观测 + Badcase 回流黄金集**：`Langfuse`（或 `Phoenix`）

---

## 六、完整教程设计蓝图（12 章浓缩工作坊版：每章“理论 + 实操 + 闭环产出”）

> 说明：完整 6 大模块 19 章版请见 [MASTER_OUTLINE.md](./MASTER_OUTLINE.md) 与 [DETAILED_SYLLABUS.md](./DETAILED_SYLLABUS.md)；以下为浓缩后的 **4 阶段 12 章实战营蓝图**（适合拆成 12 节 45 分钟系列课或 2 天企业实战工作坊）：

### 第一阶段：评测地基与方法论（建立科学评估观）
- **第 1 章｜为什么传统软件测试会失效：AI 评测第一性原理**
  - 理论：确定性 vs 概率性系统、静默失败（Silent Failure）、三层指标体系（Model / UX / Business）
  - 实操：用真实案例拆解“准确率 95% 但转人工率飙升”的归因树
- **第 2 章｜评测统计学与防坑指南**
  - 理论：HELM 多维框架、数据污染与动态基准、Anthropic *Adding Error Bars*（配对检验、置信区间、样本量）、`pass@k` vs `pass^k`
  - 实操：用 Python 脚本给两组 Prompt 评测结果算 95% 置信区间与 McNemar / 配对显著性检验
- **第 3 章｜评分器工程（Grader Engineering）与 Judge 校准**
  - 理论：Anthropic 三层评分器金字塔、G-Eval、LLM-as-a-Judge 三大偏差、*Who Validates the Validators* 人工对齐闭环、*Agent-as-a-Judge*
  - 实操：对 50 条业务输出做人工标注，编写二分类 Pass/Fail + Critique 裁判并迭代到 TPR/TNR ≥ 85%

### 第二阶段：基础模型评测实操（选型、能力与性能）
- **第 4 章｜开源与闭源基座模型全景评测**
  - 理论：MMLU-Pro / GPQA / IFEval / LiveBench / LiveCodeBench / Chatbot Arena 原理与局限
  - 实操：用 **`EvalScope`**（或 `lm-evaluation-harness`）一键跑通 IFEval + 自定义业务集，输出多模型横向对比报告
- **第 5 章｜性能、成本与帕累托选型（Quality–Cost–Latency）**
  - 理论：TTFT / TPOT / P99、每成功任务成本（Cost per Successful Task）、帕累托前沿、FrugalGPT & RouteLLM
  - 实操：用 `EvalScope` 压测模块 + 私有黄金集画出“质量–成本–TTFT”三维度选型散点图

### 第三阶段：全类型 Agent 评测实战（按场景逐个击破）
- **第 6 章｜RAG 与深度研究 Agent 评测**
  - 理论：检索层 vs 生成层解耦（RAGAS）、多跳推理与溯源（GAIA / BrowseComp）
  - 实操：用 **`Ragas`** 生成合成测试集，定位某问答系统的“漏召回 vs 幻觉”占比
- **第 7 章｜工具调用与多轮任务 Agent 评测**
  - 理论：BFCL（AST 与可执行校验）、AppWorld 副作用检测、$\tau$-bench / $\tau^2$-bench 用户模拟与 DB 终态断言
  - 实操：编写模拟用户 + Mock DB 沙箱，测试 3 轮工具调用 Agent 的 `pass^3` 与最终状态一致性
- **第 8 章｜代码与终端 Agent（Coding / CLI）沙箱评测**
  - 理论：SWE-bench 容器隔离单元测试架构、Terminal-Bench 环境状态验证
  - 实操：用 **`Inspect AI`** 搭建 Docker 沙箱评测任务，自动运行代码修复 Agent 并记录完整 Transcript 与 Scorer 得分
- **第 9 章｜GUI / 浏览器 Agent 与长期记忆 Agent 评测**
  - 理论：OSWorld / WebArena / AndroidWorld 视觉定位与 DOM/OS 终态评估；LongMemEval / LoCoMo 跨会话记忆更新与时间推理
  - 实操：设计一套“记忆写入 → 冲突更新 → 跨轮召回证据支持度（支持/部分支持/不支持）”评测脚本
- **第 10 章｜多 Agent 协作轨迹评测与 Agent 安全红队**
  - 理论：轨迹匹配（Strict / Unordered / Subset）、死循环与步数预算检测；AgentDojo 间接提示词注入、AgentHarm、OWASP LLM Top 10
  - 实操：用 **`AgentEvals`** 做轨迹校验 + 用 **`Promptfoo Redteam`** 对自有 Agent 跑一遍提示词注入与越权工具扫描

### 第四阶段：工程化闭环落地（CI 门禁 → 线上观测 → 数据飞轮）
- **第 11 章｜Eval-Driven Development（EDD）与 CI/CD 回归门禁**
  - 理论：能力集（Capability）vs 回归集（Regression）、Artifact Bundle 原子化发版、Shadow / Canary / 语义熔断
  - 实操：用 **`Promptfoo`** 或 **`DeepEval`** 接入 GitLab CI / GitHub Actions，实现“PR 改动 Prompt 自动跑 50 条回归集，不达标自动阻断合并”
- **第 12 章｜生产观测、Badcase 挖掘与黄金集自动回流**
  - 理论：OpenTelemetry GenAI 规范、Langfuse + 日志系统多源取证、Open Coding / Axial Coding 错误归因、线上抽样 Judge 与数据飞轮
  - 实操：用 **`Langfuse`** 搭建“线上 Trace 采集 → 失败聚类 → 人工审核打标 → 一键回流 Dataset → 触发下一轮回归”的完整闭环！
