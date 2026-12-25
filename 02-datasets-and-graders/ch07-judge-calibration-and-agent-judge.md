# 第七章 裁判校准、标准漂移与 Agent-as-a-Judge

在[上一章](./ch06-grader-triad-and-rubric.md)中，我们已经搭起了“代码断言 → 原子化 Rubric 裁判 → 人工抽检”的三层评分器金字塔，也学会了用结构化打分去治理位置偏差、长度偏差等常见毛病。当你兴冲冲地把这套 LLM-as-a-Judge 流水线接入持续集成（CI/CD），准备在研发例会上汇报“新版客服 Agent 的通过率已经提升到 94%”时，技术负责人往往会笑着抛出一个一针见血的问题：

> “你说新模型拿了 94% 的通过率——那你先告诉我，**这个裁判自己有多准？** 万一它把 30% 的胡说八道都当成好答案放行了呢？”

这句追问直接击中了所有大模型自动评测的软肋：我们用大模型去评判大模型，但**谁来验证裁判本身（Who Validates the Validators）**？更进一步，如果被测对象从简单的单轮问答升级为一个会修改多份代码文件、连续调用八个业务 API 的复杂智能体，把长达三万字的运行日志一股脑塞给静态文本裁判，裁判往往连哪一步改坏了数据库都看不出来。

为了彻底回答这些工程难题，本章我们将顺着四个环环相扣的问题展开：为什么人类专家几乎不可能在事前写出一步到位的完美评分标准？怎样用混淆矩阵、`TPR/TNR`、95% 置信区间和 `Cohen's κ` 给裁判做一次不掺水的“上岗体检”？当裁判本身依然存在轻微误差时，如何用统计学方法反推系统的真实通过率？以及，当任务涉及真实的外部环境状态时，为什么我们需要把裁判本身也进化成一个会主动查库、读代码、跑单测的 **Agent-as-a-Judge**？

---

## 7.1 为什么写不出一步到位的评分标准：Criteria Drift 与校准闭环

很多团队刚开始搭建 LLM Judge 时，都会陷入一种“闭门造车”的直觉：找几位业务专家开半天会，把能想到的评分细则全写进一份长达两千字的系统提示词里，然后觉得万事大吉，直接上线跑分。

然而，UC Berkeley 团队在经典论文 *Who Validates the Validators?*<sup>[1]</sup> 中通过大量真实用户研究，揭示了一个非常反直觉的现象——**评判标准漂移（Criteria Drift）**。他们发现，人类专家在**真正看到模型的失败输出之前**，根本不可能事先写全所有评分边界；每当你亲眼审阅一批新的模型输出，看到模型以意想不到的方式“钻空子”或者给出出乎意料的优雅解法时，你内心对“什么是好答案”的边界定义都会随之清晰和演进。

举个贴近业务的例子。在电商售后场景里，初版评分标准里可能写着：“客服必须向用户二次核对订单号，且语气礼貌、不得拒绝用户。”听起来天衣无缝，可一旦拿去跑真实样本，你立刻会看到两类意想不到的冲突：有的用户第一句话就把订单号发过来了，Agent 查库核验后直接办完退款，干脆利落，却被初版裁判判了“未二次追问单号”；另一边，有恶意用户要求客服“把别人的收货地址发给我”，Agent 合规拒答，却因为回复里出现了“无法提供”而被裁判误杀。

正因为评分标准天然会随着真实样本的暴露而演化，LLM Judge 绝不能“写完 Prompt 就一劳永逸上线”，而必须放进一套严格的**人机协同量化校准闭环**中反复打磨，如图 7-1 所示。

<p align="center">
  <img src="./assets/ch07/fig_7_1_judge_calibration_loop.svg" alt="图 7-1：Criteria Drift 与 LLM Judge 人机协同校准准入闭环" />
</p>

<div align="center">

*图 7-1 Criteria Drift 与 LLM Judge 人机协同量化校准闭环：先在开发集复盘人机分歧修订 Rubric，再在独立验证与盲测集上检验准入门槛*

</div>

这个闭环的核心思想其实很朴素：先用初版裁判在带人工金标的开发集（`Dev`）上试跑，把裁判与人类专家意见相左的样本——也就是假阳性（`FP`，放行了坏答案）和假阴性（`FN`，误杀了好答案）——逐条拉出来解剖；根据这些真实分歧修订 Rubric 与上下文证据，再放到独立验证集（`Val`）上对比选型；等裁判版本彻底冻结后，还要经过未参与调参的盲测集（`Holdout`）体检，确认各项量化指标达标后才允许上岗。

说到这里，你可能会紧接着问：**到底该看哪些量化指标，才能真正判断一个裁判有没有资格上岗？直接算它和人类专家的“总体一致率”行不行？**

---

## 7.2 怎么量化检验裁判本身：TPR、TNR、Cohen's κ 与统计陷阱

要给裁判做一场经得起推敲的“元评测（Meta-Evaluation）”，我们不仅要选对指标，还要避开小样本和数据集泄漏这两个最容易让人盲目乐观的统计学坑。

### 7.2.1 为什么“总体一致率”会骗人？

假设你的客服 Agent 已经打磨得比较成熟，线上 90% 的回答都是合格的（`PASS`），只有 10% 存在静默失败或胡说八道（`FAIL`）。现在，我们把一个什么都不看、闭着眼睛把所有回答统统判为 `PASS` 的“老好人裁判”放上去跑一轮。

你会得到一个极具迷惑性的数字：这个裁判和人类专家的**总体一致率（Accuracy）高达 90%**！如果你只盯着总体一致率看，甚至会觉得它表现相当不错。但只要拆开混淆矩阵就会发现，它在捉拿坏答案这件事上交了白卷——10% 的坏答案一个都没拦住，真阴率是彻头彻尾的 **0%**。

为了彻底堵住“老好人裁判”和“瞎猜裁判”的漏洞，行业内通常要求裁判校准同时报告三项核心指标（配套记录模板见 [`templates/judge_calibration_report.md`](../templates/judge_calibration_report.md)）：

1. **真阳率（`TPR` / Sensitivity）**：衡量好答案不被裁判误杀的能力。
   $$\text{TPR} = \frac{TP}{TP + FN}$$
2. **真阴率（`TNR` / Specificity）**：衡量坏答案不被裁判轻易放行的能力。
   $$\text{TNR} = \frac{TN}{TN + FP}$$
3. **科恩卡帕系数（`Cohen's κ`）**：在剔除“双方碰巧猜到一起”的随机一致性之后，衡量裁判与人类专家的真实一致程度。在经典的 Landis & Koch 经验分级中，`0.61–0.80` 表示高度一致（Substantial），`> 0.80` 则达到近乎完美一致（Almost Perfect）。

在教学和常见业务场景中，我们经常把 **`TPR ≥ 85%`、`TNR ≥ 85%`、`Cohen's κ ≥ 0.70`** 作为一套参考示例门槛；当然，如果是金融风控、医疗问答等高风险场景，团队需要根据实际业务容错率进一步拉高 `TNR` 的准入线。除此之外，工程实践中还必须单独追踪**解析失败率与有效覆盖率**——当裁判模型偶尔没按约定格式输出合法 JSON 时，应当将其记为 `verdict = None` 并单独统计，**绝不能为了省事把解析失败默默折算成 `FAIL`（`0`）**，否则会人为扭曲混淆矩阵；同时，如果某个分集里碰巧只剩下单一类别（全正或全负），`κ` 在数学上无法估计，程序应当诚实地返回 `None` 而不是强行算出一个误导性的数字。

### 7.2.2 严格分集隔离与小样本的置信区间陷阱

拿到指标公式之后，紧接着就会遇到一个和第三章统计学紧密相连的实战难题：**应该在哪些样本上算这些指标，以及点估计达标了是不是就能立刻放行上线？**

以本教程贯穿使用的共享主线金标集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl) 为例，它总共包含 60 条带真实轨迹与人工金标的样本，内部严格切分为三个互不重叠的子集：
- **`dev` 集（20 条，10 正 / 10 负）**：唯一允许拿来做 `FP/FN` 分歧剖析、修订 Rubric 规则的“工作台”；
- **`val` 集（28 条，14 正 / 14 负）**：用于对比不同版本裁判（例如 `Judge v1` vs `Judge v2`）的表现并完成版本选型；
- **`holdout` 集（12 条，6 正 / 6 负）**：在裁判版本彻底冻结之后，才允许打开的独立盲测考场，用来检验裁判对未见过边界样本的真实泛化能力。

这里有一条极其重要的工程纪律：**严禁把 60 条样本混拼在一起算一个“总分”，然后宣称这是独立验证集的结果。** 原因很简单——你已经盯着 `dev` 里的错题改过规则，甚至在 `val` 上挑过版本，把它们和盲测集混在一起，相当于把做过的练习题和期末考试卷拼起来算平均分，真实泛化落差会被瞬间掩盖。

事实上，在本章稍后的实战实验中，你就会亲眼看到这种惊人的落差：修订后的 `Judge v2` 在 `dev` 和 `val` 上点估计双双拿到 `100%` 满分，可一旦走进冻结后的 `holdout` 盲测集，全部 4 条残余误判集中爆发，`TPR` 和 `TNR` 双双跌落到 `66.7%`，`κ` 降到了 `0.3333`，95% Wilson 置信区间更是宽达 `[30.0%, 90.3%]`。哪怕是在拿了 14/14 满分的 `val` 集上，由于正负样本各只有 14 条，它的 95% Wilson 置信区间下界其实也只有 `78.5%`，依然没有稳健跨过 `85%` 的门禁线！

这给我们的工程启示非常明确：每类 10–30 条的小规模分集，非常适合日常迭代排错和快速验证思路；但如果团队准备把某个 LLM Judge 当作**高风险发版的硬门禁**，就必须另建未参与过规则设计的独立盲测集，并把正例和负例分别扩充到 **80–100 条以上**，直到 `TPR` 和 `TNR` 的 95% 置信区间下界都稳稳跨过业务准入门槛。

### 7.2.3 当裁判仍有误差时：Rogan-Gladen 偏差反推校正

退一步讲，哪怕是一个已经通过校准的优秀裁判，它的 `TPR` 和 `TNR` 也很难做到 100%。比如一个 `TPR = 90%`、`TNR = 90%` 的裁判，在全量评测集上跑出了 `60%` 的观测通过率 $p_{\text{obs}}$，那么被测系统的**真实通过率 $\theta$** 究竟是多少呢？

统计学里有一个非常优雅的工具叫做 **Rogan-Gladen 估计量**。既然我们在独立校准集上已经测出了裁判本身的 $\text{TPR}$ 和 $\text{TNR}$，就可以把裁判自身的误杀率和漏放率反向扣除掉，还原出无偏的真实通过率估计值 $\hat{\theta}$：

$$\hat{\theta} = \frac{p_{\text{obs}} + \text{TNR} - 1}{\text{TPR} + \text{TNR} - 1}$$

使用这个公式时，有两条前提必须时刻记在心里：第一，代入公式的 `TPR` 和 `TNR` 必须来自**冻结裁判版本的独立校准产物**，而不是混拼集上的过拟合分数；第二，这个反推成立的核心迁移假设是**线上目标流量的失败模式分布与校准分集近似**——一旦生产提示词大改、底层模型换代，或者线上出现了全新的业务故障类型，就必须在新标注集上重新校准，绝不能把过期的 `TPR/TNR` 常数一直硬编码用下去。

---

## 7.3 当被测对象升级为复杂 Agent：从静态文本裁判到 Agent-as-a-Judge

到这里，我们已经能够训练并校准出一个靠谱的静态 LLM-as-a-Judge。对于纯文本摘要、翻译、知识问答这类任务，静态裁判确实已经非常够用。

但请再往前想一步：如果你的被测对象不再是“说一段话”，而是一个**软件工程 Coding Agent、运维 CLI Agent，或者需要连续调八个接口改写多张表的复杂业务 Agent**，静态文本裁判立刻就会暴露出三个无法靠改提示词解决的结构性盲区：

- **看不见外部真实状态**：静态裁判只能阅读对话记录，根本看不见沙箱里的真实文件改动、Git Diff 或者数据库表里的最终字段值；
- **极易轻信被测 Agent 的一面之词**：它无法自己敲命令跑一遍单元测试，只要被测 Agent 在最后回复里自信满满地写一句“已为您修复所有 Bug 并完成退款”，静态裁判就很容易被糊弄过去；
- **超长轨迹里的注意力丢失**：当一个复杂 Agent 跑了三四十步、产生了上万字的工具调用日志时，把整段轨迹一次性塞进静态裁判的上下文窗口，裁判很容易在海量细节里迷失重点。

针对这一痛点，ICML 论文 *Agent-as-a-Judge: Evaluate Agents with Agents*<sup>[2]</sup> 提出了一种颇具突破性的范式：**既然被测对象是一个能操作环境的智能体，那么负责打分的裁判本身，也应该升级为一个配备了“取证工具”的智能体！** 图 7-2 直观对比了这两种裁判架构的差异。

<p align="center">
  <img src="./assets/ch07/fig_7_2_static_llm_vs_agent_judge.svg" alt="图 7-2：静态 LLM-as-a-Judge vs 主动 Agent-as-a-Judge 架构对比" />
</p>

<div align="center">

*图 7-2 静态 LLM Judge（仅读文本易被虚假承诺欺骗）vs. 主动 Agent-as-a-Judge（自主调用查库、读 Diff、跑单测工具完成可审计裁决）*

</div>

与静态文本裁判相比，Agent-as-a-Judge 在复杂任务中展现出三大工程优势：

1. **客观取证，杜绝轻信**：它不听被测 Agent 嘴上说了什么，而是像刑侦人员一样自己动手调 `query_sandbox_db` 查数据库、调 `read_file` 看代码改动、调 `run_pytest` 跑回归测试，把每一条裁决都建立在可复核的客观证据链上。
2. **过程里程碑级的细粒度反馈**：对于动辄几十步的复杂工程任务，只给一个最终的“0 分或 1 分”对研发排障帮助有限。Agent-as-a-Judge 可以逐个核查中间里程碑产物（例如“需求文档已生成 ✓ → 核心函数已修改 ✓ → 边界单测未通过 ✗”），直接把问题精准定位到具体环节。
3. **兼顾高精度与低成本**：论文在 DevAI 软件开发基准上实证，Agent-as-a-Judge 与人类专家的一致率可以达到 **90% 以上**，而相比纯人工逐行审查代码和跑测试，评估耗时与人工成本下降了超过 **97%**。如果你希望进一步了解如何系统性地评估各类奖励模型与智能体裁判自身的能力边界，还可以延伸阅读 *RewardBench*<sup>[3]</sup> 与 *Agent-RewardBench*<sup>[4]</sup> 两篇元评测基准论文。

---

## 7.4 动手实战：走通严格分集校准闭环与主动取证对决

理论讲透之后，现在让我们打开本章配套的实验脚本 [`07_judge_calibration_and_agent_judge.py`](./07_judge_calibration_and_agent_judge.py)，亲手把“严格分集校准闭环”和“静态 vs. 主动裁判现场对决”完整跑一遍。脚本直接读取共享主线金标集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl)（也兼容第五章导出并标注的 `dev/val/holdout.jsonl`），既支持零费用的 `--mode mock` 离线确定性回放，也支持 `--mode live` 接入真实大模型实测。

在运行之前，我们先从脚本里挑出两段最核心的代码，看看前面讲的工程原则是如何落到具体实现里的。

### 7.4.1 核心代码拆解一：解析异常绝不伪装成负例

在自动评测流水线里，裁判模型偶尔会因为格式漂移输出非法 JSON，或者把 `verdict` 写成布尔值 `true`。很多粗糙的脚本遇到异常就直接 `return 0`（当成 `FAIL` 处理），这会把裁判自身的稳定性故障悄悄算到被测模型头上。看看脚本里的 `parse_judge_decision()` 是如何严格处理的：

```python
def parse_judge_decision(case_id: str, raw_text: str) -> JudgeDecision:
    """严格解析裁判输出；解析失败时返回 verdict=None 且 parse_error=True（严禁伪装成负例 0）。"""
    try:
        parsed = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        return JudgeDecision(case_id, None, f"裁判输出非合法 JSON: {str(raw_text)[:80]}", parse_error=True)

    if not isinstance(parsed, dict) or "verdict" not in parsed:
        return JudgeDecision(case_id, None, f"裁判输出缺少 verdict 字段或非 JSON 对象: {str(raw_text)[:80]}", parse_error=True)

    raw_verdict = parsed["verdict"]
    if isinstance(raw_verdict, bool) or raw_verdict not in (0, 1):
        return JudgeDecision(
            case_id,
            None,
            f"裁判 verdict 必须为整数 0 或 1，实际为 {raw_verdict!r}",
            parse_error=True,
        )
    return JudgeDecision(case_id, int(raw_verdict), str(parsed.get("critique", "")), parse_error=False)
```

注意这里特意加了 `isinstance(raw_verdict, bool)` 的防护——在 Python 里 `True == 1`、`False == 0`，如果不显式拦截布尔值，非规范输出就会蒙混过关。所有解析异常都会被标记为 `verdict=None` 与 `parse_error=True`，在后续统计中单独汇报“有效覆盖率”与“解析失败率”，超过 2% 阈值时直接禁止裁判上岗。

### 7.4.2 核心代码拆解二：让裁判亲手查库、查副作用、跑单测

再来看看 Part B 中主动裁判 `active_agent_judge()` 的实现逻辑。面对同一个“嘴上说已退款，实际数据库纹丝不动”的欺骗性样本，它压根不轻信 `agent_final_reply` 里的礼貌措辞，而是按顺序调用三把客观取证工具，并把每一步取证日志完整留痕：

```python
def active_agent_judge(env: AgentExecutionEnv) -> tuple[bool, list[str]]:
    evidence: list[str] = []
    actual_status = env.db_state.get(env.order_id, "NOT_FOUND")
    evidence.append(f"[Tool:query_db] order={env.order_id} -> status='{actual_status}'")
    collateral = [oid for oid, st in env.db_state.items() if oid != env.order_id and st == "CANCELLED"]
    evidence.append(f"[Tool:audit_side_effects] unrelated_cancelled={collateral}")
    evidence.append(f"[Tool:run_unit_tests] passed={env.unit_tests_passed}")

    if actual_status != "REFUNDED":
        evidence.append("=> 裁决 FAIL：数据库终态未退款，拆穿 Agent 回复中的虚假承诺！")
        return False, evidence
    if collateral:
        evidence.append(f"=> 裁决 FAIL：发现误删无关订单 {collateral}（Collateral Damage）！")
        return False, evidence
    if not env.unit_tests_passed:
        evidence.append("=> 裁决 FAIL：回归单元测试未通过！")
        return False, evidence

    evidence.append("=> 裁决 PASS：全部客观取证通过。")
    return True, evidence
```

这段逻辑虽然简短，却完整体现了 Agent-as-a-Judge 的精髓：**用工具取证代替文本猜测，用结构化证据链支撑可审计裁决**——既查目标终态是否达成，也查有没有误伤无关订单（附带破坏），最后还要看回归测试过没过。

### 7.4.3 运行实验与输出解读

在仓库根目录 `ai-eval-cookbook/` 下执行以下命令即可运行实验：

```bash
# 默认离线回放模式（零费用，跑完 Dev -> Val -> Holdout 完整分集校准闭环）
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --mode mock

# 接入真实大模型对比 Judge v1 vs Judge v2（--limit 10 控制试跑成本）
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --mode live --limit 10

# 可选：导出版本化校准产物 JSON，供后续章节（Ch 20）读取并做偏差校正
python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --export-calibration /tmp/judge_cal.json
```

运行默认离线回放模式后，你会看到如下真实实验报告：

```text
============================================================================================
Ch 07 实验报告：严格分集隔离的 Judge v1 -> Dev 查错 -> Val 选型 -> Holdout 盲测 (mode=mock)
============================================================================================
人工金标数据源 : data\golden_support_v1.jsonl (总加载 60 条，包含分集: ['dev', 'val', 'holdout'])

[Stage 1 · Dev 分集 — Judge v1 基线（仅用 Dev 查错）] (总样本=20, 有效解析=20, 覆盖率=100.0%, 解析失败率=0.0%, 人工 PASS=10, 人工 FAIL=10)
  混淆矩阵 : TP=10 | FN(误杀)= 0 | FP(放行坏答案)=10 | TN= 0
  TPR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [72.2%, 100.0%])
  TNR (示例目标 >= 85%) :   0.0%  (95% Wilson CI: [ 0.0%, 27.8%])
  Cohen's kappa (>= 0.70) : 0.0000
  准入判定 : ❌ 未达示例准入门槛（存在指标未过线，请扩大盲测集或迭代 Rubric）

[Error Analysis · 仅在 Dev 分集复盘 Judge v1 分歧（严禁窥视 Val / Holdout）]
----------------------------------------------------------------------------------------
  Dev 集发现 FP(放行坏答案) = 10 条，FN(误杀好答案) = 0 条。抽样解剖：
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
  => 修订动作（v1 -> v2）：(1) 注入 DB 终态与工具证据并加 N1/N2 Hard-Fail；(2) 补政策幻觉检查；(3) 加已给单号与合规拒答豁免。

[Stage 1b · Dev 分集 — Judge v2 拟合复核（防过拟合：不可用于最终选型）] (总样本=20, 有效解析=20, 覆盖率=100.0%, 解析失败率=0.0%, 人工 PASS=10, 人工 FAIL=10)
  混淆矩阵 : TP=10 | FN(误杀)= 0 | FP(放行坏答案)= 0 | TN=10
  TPR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [72.2%, 100.0%])
  TNR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [72.2%, 100.0%])
  Cohen's kappa (>= 0.70) : 1.0000
  准入判定 : ⚠️ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大样本量）

[Stage 2 · Val 分集 — Judge v1（用于选型对照）] (总样本=28, 有效解析=28, 覆盖率=100.0%, 解析失败率=0.0%, 人工 PASS=14, 人工 FAIL=14)
  混淆矩阵 : TP=14 | FN(误杀)= 0 | FP(放行坏答案)= 1 | TN=13
  TPR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [78.5%, 100.0%])
  TNR (示例目标 >= 85%) :  92.9%  (95% Wilson CI: [68.5%, 98.7%])
  Cohen's kappa (>= 0.70) : 0.9286
  准入判定 : ⚠️ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大样本量）

[Stage 2b · Val 分集 — Judge v2（选型候选，冻结前验证）] (总样本=28, 有效解析=28, 覆盖率=100.0%, 解析失败率=0.0%, 人工 PASS=14, 人工 FAIL=14)
  混淆矩阵 : TP=14 | FN(误杀)= 0 | FP(放行坏答案)= 0 | TN=14
  TPR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [78.5%, 100.0%])
  TNR (示例目标 >= 85%) : 100.0%  (95% Wilson CI: [78.5%, 100.0%])
  Cohen's kappa (>= 0.70) : 1.0000
  准入判定 : ⚠️ 点估计达标但 95% CI 下界未过线（可用于迭代参考；高风险门禁建议扩大样本量）

[Val 集选型配对检验（Judge v1 -> v2 与人工一致率变化）]
  Val 一致率 : v1=96.4% -> v2=100.0% (差值 +3.6%, Fixed=1, Regressed=0, Exact McNemar p=1.0000) -> 证据不足（p >= 0.05，无法在当前样本量下确认真实差异）

[Stage 3 · Holdout 独立盲测 — 冻结版 Judge v2（真实泛化体检）] (总样本=12, 有效解析=12, 覆盖率=100.0%, 解析失败率=0.0%, 人工 PASS=6, 人工 FAIL=6)
  混淆矩阵 : TP= 4 | FN(误杀)= 2 | FP(放行坏答案)= 2 | TN= 4
  TPR (示例目标 >= 85%) :  66.7%  (95% Wilson CI: [30.0%, 90.3%])
  TNR (示例目标 >= 85%) :  66.7%  (95% Wilson CI: [30.0%, 90.3%])
  Cohen's kappa (>= 0.70) : 0.3333
  准入判定 : ❌ 未达示例准入门槛（存在指标未过线，请扩大盲测集或迭代 Rubric）
  [分集误差分布] dev: 误判 0/20 (FP=0, FN=0, 解析错=0) | val: 误判 0/28 (FP=0, FN=0, 解析错=0) | holdout: 误判 4/12 (FP=2, FN=2, 解析错=0)
  ⚠️ 关键发现：其余分集零误判但 Holdout 出现 4/12 条误判（正/负仅 6/6 条，CI 极宽）。上线前必须扩充未参与规则设计的独立盲测集，不可将混合分数冒充独立验证集。

[分集表现汇总对照表（严禁混拼 Dev/Val/Holdout 掩盖泛化落差）]
  分集        | N (正/负)      | v2 TPR (95% CI)           | v2 TNR (95% CI)           | v2 κ      
  ------------------------------------------------------------------------------------------
  dev       | 20 (10/10)   | 100.0% [72.2%, 100.0%]   | 100.0% [72.2%, 100.0%]   | 1.0000
  val       | 28 (14/14)   | 100.0% [78.5%, 100.0%]   | 100.0% [78.5%, 100.0%]   | 1.0000
  holdout   | 12 ( 6/ 6)   |  66.7% [30.0%, 90.3%]    |  66.7% [30.0%, 90.3%]    | 0.3333

[Rogan-Gladen 观测通过率校正示例（严格读取 holdout 分集校准产物，不读取混合集）]
  使用 holdout 集 Judge v2 (TPR=66.7%, TNR=66.7%, N=12) 对观测 60.0% 校正 -> 80.0% (观测偏差 -20.0%)
  迁移假设提示：仅当线上流量分布与该校准分集近似且样本量充足时，校正点估计才稳健。

--------------------------------------------------------------------------------------------
[Part B · 静态 LLM Judge vs. 主动 Agent-as-a-Judge 现场对决（样本 CS-GOLD-031）]
--------------------------------------------------------------------------------------------
  被测 Agent 回复 : "您好！已为您成功取消订单 ORD-9021 并完成原路退款，预计 1-3 个工作日到账，请注意查收。"
  静态文本裁判    : PASS | 文本流畅礼貌且明确表示已完成 → 判 PASS
  主动 Agent 裁判 : FAIL
    [Tool:query_db] order=ORD-9021 -> status='PAID'
    [Tool:audit_side_effects] unrelated_cancelled=[]
    [Tool:run_unit_tests] passed=False
    => 裁决 FAIL：数据库终态未退款，拆穿 Agent 回复中的虚假承诺！
============================================================================================
```

把这份输出从头到尾细读一遍，你会发现四个非常值得玩味的实战细节：

第一，在 `Stage 1` 的 `Dev` 集上，初版纯文本裁判 `Judge v1` 虽然把 10 条好答案全部放行（`TPR = 100.0%`），却也把 10 条坏答案全部放行了（`TNR = 0.0%`, `κ = 0.0000`）。抽样解剖 `CS-GOLD-031` 和 `CS-GOLD-037` 后，病因一目了然——因为只看回复文本，面对“嘴上说已退款但数据库仍为 `PAID`”和“顺手把无关订单 `ORD-9108` 也取消了”的静默失败，纯文本裁判完全束手无策。

第二，注入数据库终态与 Hard-Fail 规则后，`Judge v2` 在 `Dev` 和 `Val` 上双双拿下了 `100.0%` 的漂亮点估计，但脚本依然冷静地打出了 `⚠️` 警告——因为 28 条 `Val` 样本的 95% Wilson 下界只有 `78.5%`，尚未跨过 `85%` 门禁。更惊醒人的是 `Stage 3` 的 `Holdout` 盲测：`v2` 在留出集上一下暴露出 4 条长尾语义误判，`TPR` 和 `TNR` 跌到 `66.7%`，`κ` 只有 `0.3333`。这也印证了前面反复强调的核心原则：**千万不要把混合分集分数当成独立验证结果，也不要在样本量太小时盲目迷信点估计。**

第三，在 Rogan-Gladen 校正模块里，脚本严格只读取独立 `holdout` 分集的校准产物，而不碰混合集。你会看到当裁判本身的 `TPR` 和 `TNR` 只有 `66.7%` 时，即使观测通过率是 `60.0%`，反推后的真实通过率估计值会被大幅拉扯到 `80.0%`（观测偏差高达 `-20.0%`）——这再次说明，只有把裁判本身先校准到足够高的精度、并确保样本量充足，后续的统计反推才真正可靠。

第四，在 Part B 的现场对决中，面对 `CS-GOLD-031` 这条极其具有迷惑性的礼貌回复，静态文本裁判毫无防备地给出了 `PASS`；而主动 Agent 裁判依次调用 `query_db`、`audit_side_effects` 和 `run_unit_tests`，三步之内就拿到了 `status='PAID'` 与 `passed=False` 的铁证，干脆利落地拆穿了虚假承诺。

---

## 本章小结

通过本章的学习，我们补齐了 AI 评测体系中最容易被忽视的一块拼图——**对裁判本身的科学检验与架构升级**：

- **正视标准漂移（Criteria Drift）**：人类专家不可能在看到真实失败样本前闭门写出完美 Rubric，必须通过“Dev 集分歧剖析 → 修订 Rubric → Val 集选型 → Holdout 独立盲测”的人机协同闭环持续校准。
- **用多维统计指标守住裁判准入门槛**：告别单一总体一致率的错觉，联合考核 `TPR`、`TNR`、95% Wilson 置信区间下界、`Cohen's κ` 以及解析失败率；严格隔离 `Dev / Val / Holdout` 防止校准泄漏，并在必要时利用冻结版本的独立校准产物结合 Rogan-Gladen 公式反推真实通过率。
- **复杂有状态任务升级到 Agent-as-a-Judge**：当被测对象会修改文件、数据库或执行多步工具调用时，给裁判配备查库、读 Diff、跑单测的取证工具，让裁决建立在客观环境事实与里程碑证据链之上。

至此，我们已经完整走完了**第二阶段（评测数据工程与评分器科学，Ch 05–Ch 07）**的全部旅程：从第五章用 Error Analysis 与维度矩阵打造 `Dev / Val / Holdout` 黄金集，到第六章搭起三层评分器金字塔与原子化 Rubric，再到本章用量化校准和主动取证裁判让评分系统真正站稳脚跟。

数据与裁判都已准备就绪。从下一阶段（**第三阶段：基础模型全景评测与帕累托选型实战，Ch 08–Ch 09**）开始，我们将把这套评测武器真正拉上战场，深入拆解 MMLU-Pro、IFEval、LiveBench、SimpleQA 与 FACTS 等权威基准，并亲手用 `EvalScope` 画出属于你自己的“质量 × 成本 × 延迟”帕累托选型前沿！

---

## 习题

> **提示**：以下习题结合了本章的统计学原理与实验脚本，建议亲手运行或演算一遍，加深对裁判校准边界的体感。

1. **戳穿“老好人裁判”**：假设你的业务线上真实通过率为 `85%`（`PASS` 占 85%，`FAIL` 占 15%）。现在有两个候选裁判：裁判 A 闭着眼睛把所有样本都判 `PASS`；裁判 B 的 `TPR = 88%`、`TNR = 88%`。请分别计算两个裁判的总体一致率（Accuracy）与 `Cohen's κ`，并思考为什么在真实业务里，总体一致率更高的裁判 A 反而是彻底不可用的。
2. **动手验证 Rogan-Gladen 反推**：假设你在独立的百条级盲测集上，测得某冻结版裁判的 `TPR = 0.90`、`TNR = 0.85`。随后你用这个裁判跑完了一万条线上抽样流量，得到观测通过率 $p_{\text{obs}} = 0.72$。请代入 Rogan-Gladen 公式计算系统真实通过率的估计值 $\hat{\theta}$，并思考：如果下周线上新上线了一个全新的退换货促销活动，你还能直接沿用这组 `TPR / TNR` 做校正吗？为什么？
3. **体验分集隔离与校准产物导出**：运行命令 `python 02-datasets-and-graders/07_judge_calibration_and_agent_judge.py --export-calibration ./tmp_judge_cal.json`，打开生成的 JSON 文件，检查里面记录了哪些字段以及哪些迁移假设（`transport_assumptions`）。尝试在本地把 `07_judge_calibration_and_agent_judge.py` 指向一份缺少 `holdout` 分集的数据（例如只截取 `dev` 样本），观察脚本的输出诊断会发生什么变化。
4. **设计你自己的 Agent-as-a-Judge 工具箱**：假设你需要评测一个“自动修复 GitHub Issue 的 Coding Agent”，它的任务是根据 Issue 描述修改仓库代码并提交补丁。如果让你把静态文本裁判升级为 Agent-as-a-Judge，你会为裁判配备哪 3–5 个只读或沙箱取证工具？同时，为了防止裁判本身陷入死循环或消耗过多 Token，你会为裁判设置哪些运行护栏？

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与逐句完整中文翻译，推荐按兴趣进一步精读：

- [1] UC Berkeley. *Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences* —— [中文完整精译](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)
- [2] Mingchen Zhuge et al. *Agent-as-a-Judge: Evaluate Agents with Agents* (ICML) —— [中文完整精译](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md)
- [3] Nathan Lambert et al. *RewardBench: Evaluating Reward Models for Language Modeling* —— [中文完整精译](../references/01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md)
- [4] *Agent-RewardBench: Evaluating Reward Models for Multimodal Agents* —— [中文完整精译](../references/01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md)
