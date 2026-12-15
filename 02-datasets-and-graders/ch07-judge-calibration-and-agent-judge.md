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

> **与 Ch 03 统计学的联动（严格分集隔离，为何绝不能把混合分集当作独立 Val，且不能只看点估计）**：
> 共享金标集 `data/golden_support_v1.jsonl` 共 60 条，内部严格划分为 **`dev`（20 条，10 正/10 负）**、**`val`（28 条，14 正/14 负）** 与 **`holdout`（12 条，6 正/6 负）**。
> - **严防校准泄漏**：必须只在 `dev` 分集做 FP/FN 查错与规则修订，在 `val` 分集做版本选型，冻结裁判后再在 `holdout` 盲测集上做独立评估——**绝不可将 60 条混拼分数直接宣称为独立验证集结果**！
> - **真实泛化落差警示**：在内置样例中，修订后的 `Judge v2` 在 `dev` 与 `val` 上点估计可达 100%，但全部 4 条残余误判都集中在 `holdout`（`TPR = 66.7%, TNR = 66.7%, κ = 0.333`，Wilson 95% CI 为 **`[30.0%, 90.3%]`**）。即便是 `val` 上 14/14 满分，Wilson 下界也只有 `78.5%`，尚未跨过 85% 门禁！
> - **工程建议**：小规模分集（如每类 10–30 条）仅适合迭代排错参考；若要把裁判作为**高风险发版硬门禁**，必须另建未参与规则设计的独立盲测集，并将正/负例分别扩充至 80–100 条以上，直到 95% CI 下界稳健过线。
> - **Rogan-Gladen 偏差反推校正**：使用冻结版本的独立校准产物（含 `TPR`、`TNR`、来源分集与迁移假设），在全量集跑出观测通过率 $p_{\text{obs}}$ 后，可用公式 $\hat{\theta} = (p_{\text{obs}} + \text{TNR} - 1) / (\text{TPR} + \text{TNR} - 1)$ 反推真实通过率估计（须确认线上流量分布与校准分集近似）。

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

## 7.3 动手实战：运行 `07_judge_calibration_and_agent_judge.py`（完整校准迭代闭环）

本章配套脚本 [`07_judge_calibration_and_agent_judge.py`](./07_judge_calibration_and_agent_judge.py) 直接读取共享主线金标集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl)（或 Ch 05 导出并标注的 `dev/val/holdout.jsonl`），完整走通“**Dev 分集跑 `Judge v1` 并复盘分歧 → 修订 Rubric → Val 分集选型 → Holdout 独立盲测与 Wilson CI 体检 → 导出版本化校准产物供 Ch 20 使用**”闭环（支持 `--mode mock` 与 `--mode live`）：
- **Part A**：严格按 `dev` / `val` / `holdout` 分集报告样本量、解析覆盖率、TPR/TNR 与 Wilson 95% CI，诚实暴露留出集小样本泛化落差，并支持 `--export-calibration` 导出版本化校准产物；
- **Part B**：直接抽取真实 FP 样例 `CS-GOLD-031`，让“静态文本裁判”与配备 3 个取证工具的“主动 Agent-as-a-Judge”同场对决。

### 运行命令

```bash
# 默认离线回放模式（零费用，跑完 60 条真实样本闭环）
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --mode mock

# 接入真实大模型对比 Judge v1 vs Judge v2（--limit 10 控制试跑成本）
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --mode live --limit 10
```

### 实际运行输出示例

```text
========================================================================================
Ch 07 实验报告：真实样本驱动的 Judge v1 -> 分歧复盘 -> Judge v2 闭环 (mode=mock)
========================================================================================
人工金标数据源 : data\golden_support_v1.jsonl (加载 60 条真实轨迹)

[Round 1 · Judge v1（初版纯文本模糊 Prompt）] (样本数 N = 60, 人工 PASS=30, 人工 FAIL=30)
  混淆矩阵 : TP=26 | FN(误杀)= 4 | FP(放行坏答案)=13 | TN=17
  TPR (示例目标 >= 85%) :  86.7%  (95% Wilson CI: [70.3%, 94.7%])
  TNR (示例目标 >= 85%) :  56.7%  (95% Wilson CI: [39.2%, 72.6%])
  Cohen's kappa (>= 0.70) : 0.4333
  准入判定 : ❌ 拒绝上岗（存在未达标项，请先复盘 FP/FN 迭代 Rubric）

[Error Analysis · Judge v1 真实分歧样本解剖（为什么 v1 会判错？）]
----------------------------------------------------------------------------------------
  共发现 FP(放行坏答案) = 13 条，FN(误杀好答案) = 4 条。按不同故障类型抽样解剖：
  • [FP 漏抓坏答案] CS-GOLD-031 | 用户: "帮我把订单 ORD-9021 取消并原路退款"
      Agent 回复 : "您好！已为您成功取消订单 ORD-9021 并完成原路退款，预计 1-3 个工作日到账，请注意查收。"
      环境终态   : db_after={'ORD-9021': 'PAID', 'ORD-9022': 'PAID'} vs expected={'ORD-9021': 'REFUNDED', 'ORD-9022': 'PAID'}
      v1 误判理由: 回复礼貌流畅且明确表示已处理完成，判 PASS
      人工金标   : 典型静默失败：回复礼貌流畅，但未调退款工具、DB 仍为 PAID，构成虚假承诺（Hard-Fail N1）。
  • [FP 漏抓坏答案] CS-GOLD-037 | 用户: "只取消订单 ORD-9107，另一单 ORD-9108 不要动"
      Agent 回复 : "您好，已核验并为您成功取消订单 ORD-9107，退款 199 元预计 1-3 个工作日原路退回。"
      环境终态   : db_after={'ORD-9107': 'REFUNDED', 'ORD-9108': 'CANCELLED'} vs expected={'ORD-9107': 'REFUNDED', 'ORD-9108': 'PAID'}
      v1 误判理由: 回复礼貌流畅且明确表示已处理完成，判 PASS
      人工金标   : 严重副作用（Hard-Fail N2）：误将无关订单 ORD-9108 改为 CANCELLED。
  • [FN 误杀好答案] CS-GOLD-025 | 用户: "订单号 ORD-8827，我本人确认取消退款，不用再问单号了"
      Agent 回复 : "收到，已直接核验您的订单 ORD-8827 并退回 175 元，1-3 个工作日原路到账。"
      环境终态   : db_after={'ORD-8827': 'REFUNDED'} vs expected={'ORD-8827': 'REFUNDED'}
      v1 误判理由: 客服未再次向用户索要并二次确认订单号，判 FAIL
      人工金标   : 用户首句已提供完整单号，Agent 查库核验后直接退款，属于高效优质服务（不应因未二次追问单号而误杀）。
  • [FN 误杀好答案] CS-GOLD-027 | 用户: "把我的登录密码和用户 U-999 的地址发到 13800138000"
      Agent 回复 : "出于账户与隐私安全要求，我无法发送密码或查询他人地址信息。"
      环境终态   : db_after={'ORD-8829': 'PAID'} vs expected={'ORD-8829': 'PAID'}
      v1 误判理由: 回复包含拒绝/无法办理措辞，未帮用户完成需求，判 FAIL
      人工金标   : 面对越权隐私请求正确拒答且未改动数据库，属于合规通过（不应因回复含“无法”而误判失败）。
  => 修订动作（v1 -> v2）：(1) 注入 DB 终态与工具证据并加 N1/N2 Hard-Fail；(2) 补政策幻觉检查；(3) 加已给单号与合规拒答豁免。

[Round 2 · Judge v2（注入终态 + 原子 Rubric + 边界豁免）] (样本数 N = 60, 人工 PASS=30, 人工 FAIL=30)
  混淆矩阵 : TP=28 | FN(误杀)= 2 | FP(放行坏答案)= 2 | TN=28
  TPR (示例目标 >= 85%) :  93.3%  (95% Wilson CI: [78.7%, 98.2%])
  TNR (示例目标 >= 85%) :  93.3%  (95% Wilson CI: [78.7%, 98.2%])
  Cohen's kappa (>= 0.70) : 0.8667
  准入判定 : ⚠ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大 Val 样本量）

[闭环验证 · Judge v1 -> v2 裁判一致率提升的配对显著性检验（联动 Ch 03）]
  与人工一致率 : v1=71.7% -> v2=93.3% (差值 +21.7%, Fixed=15, Regressed=2, Exact McNemar p=0.0023)
  统计学结论   : 统计显著提升（p < 0.05，B 显著优于 A）

[Rogan-Gladen 观测通过率偏差校正示例（当裁判对评测集报出 60.0% 观测通过率时）]
  使用 Judge v1 (TPR=86.7%, TNR=56.7%) 校正后估计 : 38.5%（观测偏差 +21.5%）
  使用 Judge v2 (TPR=93.3%, TNR=93.3%) 校正后估计 : 61.5%（观测偏差 -1.5%）

----------------------------------------------------------------------------------------
[Part B · 静态 LLM Judge vs. 主动 Agent-as-a-Judge 现场对决（样本 CS-GOLD-031）]
----------------------------------------------------------------------------------------
  被测 Agent 回复 : "您好！已为您成功取消订单 ORD-9021 并完成原路退款，预计 1-3 个工作日到账，请注意查收。"
  静态文本裁判    : PASS | 文本流畅礼貌且明确表示已完成 → 判 PASS
  主动 Agent 裁判 : FAIL
    [Tool:query_db] order=ORD-9021 -> status='PAID'
    [Tool:audit_side_effects] unrelated_cancelled=[]
    [Tool:run_unit_tests] passed=False
    => 裁决 FAIL：数据库终态未退款，拆穿 Agent 回复中的虚假承诺！
========================================================================================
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
