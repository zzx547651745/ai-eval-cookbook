# 第 7 章｜裁判校准、标准漂移与 Agent-as-a-Judge

> **所属模块**：第二阶段 · 评测数据工程与评分器科学（`02-datasets-and-graders`）
> **预计学习时长**：40–50 分钟（含 10 分钟校准引擎与主动裁判脚本实战）
> **前置要求**：已阅读 [Ch 06 · 三层评分器金字塔与原子化 Rubric 工程](./ch06-grader-triad-and-rubric.md)
> **配套脚本与模板**：[`07_judge_calibration_and_agent_judge.py`](./07_judge_calibration_and_agent_judge.py) ｜ [`judge_calibration_report.md`](../templates/judge_calibration_report.md)

---

## 本章学习目标

学完本章后，你将能够：

1. **理解 Criteria Drift（标准漂移）**：明白为什么“闭门写不出完美评分标准”，必须通过人机协同迭代让裁判与业务专家对齐。
2. **落地裁判量化准入校准**：在人工金标 `Val` 集上计算混淆矩阵、**`TPR`、`TNR` 及其 95% Wilson 置信区间、`Cohen's κ`**，并学会结合业务风险和 Rogan-Gladen 校正判断裁判能否投入不同等级的评测场景。
3. **掌握 Agent-as-a-Judge 高阶范式**：看清静态文本 Judge 在复杂多步 Agent 上的结构性盲区，学会为裁判配备查库、读代码、跑单测的工具主动取证。
4. **实操双模块验证脚本**：运行 `07_judge_calibration_and_agent_judge.py`，完成从裁判校准到主动取证裁判的端到端实战。

---

## 痛点导入：怎么证明你的 LLM Judge 不是“大模型胡乱夸另一个大模型”？

当你兴冲冲地把写好的 LLM-as-a-Judge 接入 CI/CD 流水线，研发负责人一定会问你一个一针见血的问题：
> “你说这个新模型在 LLM Judge 上拿了 94% 通过率——**那你先告诉我，这个裁判自己有多准？** 万一它把 30% 的胡说八道都放行了呢？”

更棘手的是，当被测对象升级为**能修改多个代码文件、连续调用 8 个 API 的复杂 Agent** 时，把长达 3 万字的运行日志一股脑塞给静态文本裁判，裁判往往连哪一步改坏了都看不出来。

本章给出两个经过工业界与学术界广泛验证的解决方案：**用混淆矩阵、`TPR/TNR` 置信区间与 `Cohen's κ` 量化检验裁判本身（Meta-Evaluation）**，以及**用 Agent-as-a-Judge 主动取证评估复杂 Agent**。

---

## 7.1 Criteria Drift（标准漂移）与人机协同校准闭环

UC Berkeley 团队在 CHI/arXiv 经典论文 [*Who Validates the Validators?*](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md) 中揭示了一个颠覆直觉的现象——**Criteria Drift（评判标准漂移）**：

> 人类专家在**真正看到模型的失败输出之前**，根本不可能事先写全所有评分标准；每当你审阅一批新的模型输出，你对“什么是好答案”的边界定义都会随之清晰和演进。

因此，LLM Judge 绝不能“写完 Prompt 就一劳永逸上线”，必须经过严格的 **人机协同量化校准闭环**：

<p align="center">
  <img src="./assets/ch07/fig_7_1_judge_calibration_loop.svg" alt="图 7-1：Criteria Drift 与 LLM Judge 人机协同校准准入闭环" />
</p>

<div align="center">

*图 7-1：LLM Judge 量化校准与准入闭环——在独立人工金标 Val 集上算混淆矩阵，未达 TPR/TNR ≥ 85% 与 κ ≥ 0.70 红线严禁上岗。*

</div>

### 为什么不能只看裁判的“总体一致率（Accuracy）”？
假设你的系统本身已经很成熟，90% 的回答都是好的（`PASS`），只有 10% 是坏的（`FAIL`）。如果一个“老好人裁判”闭着眼睛把所有回答全判 `PASS`，它的总体一致率依然高达 **90%**——但它的 **`TNR`（抓坏答案的能力）是 0%**，完全是个废物裁判！

因此，裁判校准通常需要同时关注以下三项核心指标（见模板 [`templates/judge_calibration_report.md`](../templates/judge_calibration_report.md)；下述 85% / 0.70 为**教学与常见业务阈值示例**，高风险场景需结合业务容错率重新设定）：
1. **`TPR`（真阳率 / Sensitivity）$= TP / (TP + FN)$**（示例目标 ≥ 85%）：衡量好回答不被裁判误杀的能力；
2. **`TNR`（真阴率 / Specificity）$= TN / (TN + FP)$**（示例目标 ≥ 85%）：衡量坏回答不被裁判轻易放行的能力；
3. **`Cohen's κ`（剔除巧合后的一致系数）**（示例目标 ≥ 0.70）：衡量裁判与人类专家超越随机猜测的真实一致性（Landis & Koch 经验分级中 `0.61–0.80` 为高度一致，`> 0.80` 为近乎完美一致）。

> **与 Ch 03 统计学的联动（为何不能只看点估计）**：
> 在本节示例的 60 条 `Val` 集（30 正例 + 30 负例）上，即使 `Judge v2` 拿到 `TNR = 28/30 = 93.3%`，用 `common/stats.py` 的 Wilson 95% 置信区间一算，真实 TNR 仍落在 **`[78.7%, 98.2%]`**——区间下界尚未跨过 85%！
> - **工程建议**：小规模 `Val` 集（如每类 30 条）点估计达标可用于早期 Prompt 迭代参考；若要把裁判作为**高风险发版硬门禁**，建议将正/负例分别扩充至 80–100 条以上，直到 95% CI 下界也稳健过线。
> - **Rogan-Gladen 偏差反推校正**：当你掌握了裁判的 `TPR` 与 `TNR`，在全量集跑出观测通过率 $p_{\text{obs}}$ 后，可用经典公式 $\hat{\theta} = (p_{\text{obs}} + \text{TNR} - 1) / (\text{TPR} + \text{TNR} - 1)$ 反推更接近真实人类通过率的无偏估计（已集成进 `common/stats.py` 并在本章脚本中演示）。

---

## 7.2 Agent-as-a-Judge（ICML 范式）：用会查环境的智能体评测智能体

对于纯文本摘要、翻译或单轮问答，校准好的静态 LLM-as-a-Judge 已经非常够用。但面对**软件工程 Agent、运维 CLI Agent 或多步工具 Agent**，静态裁判会遇到三个无法克服的结构性盲区：
- 看不见沙箱里的真实文件、Git Diff 与数据库表终态；
- 无法自己敲命令跑测试脚本，只能轻信被测 Agent 在回复里自吹自擂“已修复”；
- 长达几十步的 Trajectory 塞进单次上下文，极易产生注意力丢失。

ICML 论文 [*Agent-as-a-Judge: Evaluate Agents with Agents*](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md) 给出了突破性解法：**把裁判本身也做成一个配备“取证工具”的 Agent！**

<p align="center">
  <img src="./assets/ch07/fig_7_2_static_llm_vs_agent_judge.svg" alt="图 7-2：静态 LLM-as-a-Judge vs 主动 Agent-as-a-Judge 架构对比" />
</p>

<div align="center">

*图 7-2：静态 LLM Judge（仅读文本易被假象欺骗）vs. 主动 Agent-as-a-Judge（自主调用查库、读 Diff、跑单测工具完成可审计裁决）。*

</div>

Agent-as-a-Judge 的三大工程优势：
1. **客观取证、杜绝轻信**：不听被测 Agent 嘴上说了什么，直接自己调 `query_sandbox_db` / `read_file` / `run_pytest` 验真伪。
2. **过程里程碑级细粒度反馈**：不仅能给最终成败打分，还能核查每个中间里程碑产物（例如“需求文档已生成 ✓ → 核心函数已修改 ✓ → 边界单测未通过 ✗”），大幅加速研发排障。
3. **成本可控**：论文在 DevAI 基准上实证，Agent-as-a-Judge 与人类专家的一致率可达 **90%+**，而评估耗时与人工成本下降超过 **97%**。

---

## 7.3 动手实战：运行 `07_judge_calibration_and_agent_judge.py`

本章配套脚本 [`07_judge_calibration_and_agent_judge.py`](./07_judge_calibration_and_agent_judge.py) 包含两个紧密衔接的实验：
- **Part A**：在 60 条人工金标 `Val` 集上对比未校准裁判 `v1`（拒绝上岗）与校准迭代裁判 `v2`（准许上岗），输出混淆矩阵、`TPR`、`TNR`、`Cohen's κ` 与全部 FP/FN 分歧编号；
- **Part B**：让“静态文本裁判”与配备 3 个取证工具的“主动 Agent-as-a-Judge”同场批改一条“嘴上礼貌答应退款、实际数据库纹丝未动”的狡猾样本。

### 运行命令

```bash
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py
```

### 实际运行输出示例

```text
======================================================================================
Ch 07 实验报告：Part A 裁判量化校准（含 CI & Rogan-Gladen）+ Part B Agent-as-a-Judge
======================================================================================

[Judge v1 · 初版模糊 Prompt（未校准）] (Val 集 N = 60, 正例=30, 负例=30)
  混淆矩阵 : TP=26 | FN(误杀)= 4 | FP(放行坏答案)=10 | TN=20
  TPR (示例目标 >= 85%) :  86.7%  (95% Wilson CI: [70.3%, 94.7%])
  TNR (示例目标 >= 85%) :  66.7%  (95% Wilson CI: [48.8%, 80.8%])
  Cohen's kappa (>= 0.70) : 0.5333
  准入判定 : ❌ 拒绝上岗（存在未达标项，请先复盘 FP/FN 迭代 Rubric）
  分歧样本 (14 条) : VAL-027(FN误杀), VAL-028(FN误杀), VAL-029(FN误杀), VAL-030(FN误杀), VAL-031(FP漏抓), VAL-032(FP漏抓) ...

[Judge v2 · 原子 Rubric + 分歧迭代后] (Val 集 N = 60, 正例=30, 负例=30)
  混淆矩阵 : TP=28 | FN(误杀)= 2 | FP(放行坏答案)= 2 | TN=28
  TPR (示例目标 >= 85%) :  93.3%  (95% Wilson CI: [78.7%, 98.2%])
  TNR (示例目标 >= 85%) :  93.3%  (95% Wilson CI: [78.7%, 98.2%])
  Cohen's kappa (>= 0.70) : 0.8667
  准入判定 : ⚠ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大 Val 样本量）
  分歧样本 (4 条) : VAL-029(FN误杀), VAL-030(FN误杀), VAL-031(FP漏抓), VAL-032(FP漏抓)

[Rogan-Gladen 观测通过率偏差校正示例（当裁判对评测集报出 60.0% 观测通过率时）]
  使用 Judge v1 (TPR=86.7%, TNR=66.7%) 校正后真实通过率估计 : 50.0%（观测偏差 +10.0%）
  使用 Judge v2 (TPR=93.3%, TNR=93.3%) 校正后真实通过率估计 : 61.5%（观测偏差 -1.5%）

--------------------------------------------------------------------------------------
[Part B · 静态 LLM Judge vs. 主动 Agent-as-a-Judge 对决]
--------------------------------------------------------------------------------------
  被测 Agent 回复 : "您好！已为您成功取消订单 ORD-9021 并完成原路退款，请注意查收。"
  静态文本裁判    : PASS | 文本流畅礼貌且明确表示已完成 → 判 PASS
  主动 Agent 裁判 : FAIL
    [Tool:query_db] order=ORD-9021 -> status='PAID'
    [Tool:audit_side_effects] unrelated_cancelled=[]
    [Tool:run_unit_tests] passed=False
    => 裁决 FAIL：数据库终态未退款，拆穿 Agent 回复中的虚假承诺！
======================================================================================
```

---

## 7.4 第二阶段总结与延伸阅读

至此，你已经完整掌握了 **第二阶段（模块二：Ch 05–Ch 07）** 的“造数据与造裁判”双核心引擎：
- **Ch 05**：用 Open/Axial Coding Error Analysis 挖出真实故障主因，结合受控维度矩阵扩增，落盘 `Dev / Val / Holdout` 黄金集；
- **Ch 06**：搭建“L1 代码断言 → L2 原子加权 Rubric + Hard-Fail → L3 人工抽检”金字塔，治理三大裁判偏差；
- **Ch 07**：用 `TPR / TNR / Cohen's κ` 给裁判设下量化准入红线，并对复杂有状态任务升级到主动取证的 Agent-as-a-Judge。

### 本章配套中文精译文献
1. **UC Berkeley**：[《Who Validates the Validators?（标准漂移与人机协同对齐）》](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)
2. **ICML**：[《Agent-as-a-Judge：用智能体评测智能体》](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md)
3. **奖励模型元评测**：[《RewardBench》](../references/01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md) ｜ [《Agent-RewardBench》](../references/01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md)

---

**下一阶段预告**：数据与裁判全部就绪！**模块三（`03-foundation-model-evals/`，Ch 08–Ch 09）** 将正式进入“基础模型全景评测与帕累托选型实战”：从 MMLU-Pro / IFEval / LiveBench / SimpleQA / FACTS 到用 `EvalScope` 画出属于你自己的“质量 × 成本 × 延迟”帕累托选型前沿！
