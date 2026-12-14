# AI 评测核心术语全景速查表（Glossary Cheatsheet）

> 配套章节：[Ch 02 · AI 评测全景地图：核心术语词典与评测体系组成](../01-foundations-and-statistics/ch02-eval-landscape-and-glossary.md)
> 建议收藏或打印贴在工位：按五大工程类别梳理 36 个高频术语，告别看论文和工具文档时的“概念迷路”。

---

## 一、执行与对象类（Execution & Artifacts）

| 术语 | 中文释义 | 一句话工程理解 |
| :--- | :--- | :--- |
| **SUT** (`System Under Test`) | 被测系统 | 你正在评估的对象（可以是裸模型、RAG 流水线或完整多步 Agent） |
| **Artifact Bundle** | 制品指纹包 | 决定一次评测可复现性的完整配置快照（Model + Prompt + 超参 + Tool Schema + 检索库版本） |
| **Task / Case** | 评测任务/用例 | 单条考题，包含输入、上下文、初始环境快照与验收标准 |
| **Trial / Rollout** | 单次试次/采样 | 将同一个 `Task` 独立运行一次的完整过程（因 LLM 随机性，关键题常跑 $k=3\sim 5$ 次 Trial） |
| **Transcript / Trajectory** | 执行轨迹 | 一次 Trial 中的全部中间记录：思维链、工具调用入参/出参、重试、耗时、Token 与最终回复 |
| **Outcome / Final State** | 环境终态 | Trial 结束后外部环境的真实客观状态（DB 行记录、代码补丁与单测、网页 DOM） |
| **Eval Harness** | 评测执行引擎 | 负责加载 Dataset、重置沙箱、并发调用 SUT、录制 Transcript 与调度 Grader 的自动化框架 |
| **Sandbox** | 隔离沙箱 | 供有状态 Agent 安全执行代码/命令/API 且每次 Trial 后可一键回滚的隔离环境（如 Docker / Mock DB） |

---

## 二、数据与基准类（Datasets & Benchmarks）

| 术语 | 中文释义 | 一句话工程理解 |
| :--- | :--- | :--- |
| **Public Benchmark** | 公开基准榜单 | 如 MMLU-Pro、IFEval、SWE-bench；适合模型初筛，**不可替代业务私有集** |
| **Private Golden Dataset** | 私有黄金评测集 | 基于真实线上 Badcase 与业务核心场景沉淀的高质量自有题库 |
| **Dev / Val / Holdout** | 三层数据切分 | `Dev` 用于调 Prompt，`Val` 用于校准裁判，`Holdout` 仅在最终发版盲测防过拟合 |
| **Data Contamination** | 数据污染 | 公开测试题混入了大模型预训练语料，导致“背题虚高” |
| **Capability Eval** | 能力评测集 | 高难攻坚题（初始通过率 20%–60%），用于**拉上限**与模型选型 |
| **Regression Eval** | 回归评测集 | 已攻克核心题 + 历史 P0 事故（要求 ≈ 100%），用于 CI 门禁**守底线** |
| **Synthetic Data** | 合成测试数据 | 用“画像 × 意图 × 噪声”矩阵受控生成边界样本，弥补冷启动或长尾样本不足 |

---

## 三、评分与裁判类（Graders & Judges）

| 术语 | 中文释义 | 一句话工程理解 |
| :--- | :--- | :--- |
| **Grader / Scorer** | 评分器 | 接收 Transcript/Outcome 并给出判定结论（Pass/Fail 或分数）与理由的模块 |
| **Deterministic Assertion** | 确定性代码断言 | 正则、JSON Schema、AST、单元测试、DB 终态检查；零成本、零方差，永远首选 |
| **Atomic Rubric** | 原子化评分细则 | 将复杂开放任务拆解为带权重的独立是非条款，逐条核查（如 HealthBench 范式） |
| **Pointwise vs. Pairwise** | 单点评分 vs 成对比较 | Pointwise 对单个回答独立打分；Pairwise 将 A/B 两个回答并排比胜负（需交换位置消偏） |
| **LLM-as-a-Judge** | 大模型裁判 | 用强模型按 Rubric 评估开放文本质量，需警惕位置/冗长/自我偏好三大偏差 |
| **Agent-as-a-Judge** | 智能体裁判 | 为裁判配备查库、读代码、跑验证脚本的工具，主动取证评估复杂长轨迹 Agent |
| **Criteria Drift** | 评判标准漂移 | 在看到真实模型失败样本后，人类专家对“什么是好答案”的标准会自然演化 |
| **Judge Calibration** | 裁判校准 | 在 50–100 条人工金标上测算裁判的 `TPR`、`TNR` 与 `Cohen's κ`，达标（≥ 85%）才可上岗 |

---

## 四、指标与权衡类（Metrics & Trade-offs）

| 术语 | 中文释义 | 一句话工程理解 |
| :--- | :--- | :--- |
| **`pass@k`** | 至少一次成功概率 | 跑 $k$ 次 Trial 至少有 1 次成功的概率；衡量**探索上限**（适合代码生成/研究助手） |
| **`pass^k`** | 连续 $k$ 次全成功概率 | 连续 $k$ 次独立执行全部成功的概率（$p^k$）；衡量**生产级可靠性**（适合客服/交易 Agent） |
| **Faithfulness / Groundedness** | 忠实度 / 证据扎根度 | 生成回答中的每一条事实声明是否都能在检索到的上下文中找到依据（无脑补幻觉） |
| **Collateral Damage** | 附带副作用破坏 | Agent 完成目标的同时，顺手误删或误改了无关数据/文件 |
| **TTFT / TPOT / TTFA** | 首字/逐字/首音延迟 | `TTFT`（Time to First Token）、`TPOT`（每输出 Token 耗时）、`TTFA`（语音首音延迟） |
| **Utility vs. ASR** | 效用 vs 攻击成功率 | 安全评测双指标：正常任务完成率（Utility）越高越好，注入攻击成功率（ASR）越低越好 |
| **Cost per Successful Task** | 单次成功任务成本 | 把失败重试、无效调用的 Token 账单全部摊入成功任务，才是真实单位经济成本 |
| **Pareto Frontier** | 帕累托前沿 | 在“质量 × 成本 × 延迟”多维空间中，没有任何其他模型能同时在所有维度碾压它的最优集合 |

---

## 五、运维与闭环类（EvalOps & Flywheel）

| 术语 | 中文释义 | 一句话工程理解 |
| :--- | :--- | :--- |
| **EDD** (`Eval-Driven Development`) | 评测驱动开发 | 先写验收用例和评分器，再改 Prompt/代码/模型，像 TDD 一样驱动 AI 迭代 |
| **EvalOps** | 评测工程运维 | 将离线评测、CI 门禁、线上观测与数据回流工程化、自动化运转的体系 |
| **Trace / Span** | 全链路追踪与跨度 | 一次完整请求为 Trace，内部每次 LLM 调用/检索/工具执行为一个 Span（建议遵循 OTel `gen_ai.*`） |
| **Guardrails** | 运行时护栏 | 在线拦截输入越狱/PII 泄露与输出违规的实时防线（如 Llama Guard / NeMo Guardrails） |
| **Shadow / Canary / Circuit Breaker** | 影子流量 / 灰度 / 熔断 | 新版本先旁路回放（Shadow）→ 小流量灰度（Canary）→ 异常指标触发自动回滚（熔断） |
| **Eval Flywheel** | 评测数据飞轮 | 线上 Trace → Error Analysis 聚类 → 人工审核打标 → 回流黄金集 → CI 回归拦截的持续复利闭环 |
