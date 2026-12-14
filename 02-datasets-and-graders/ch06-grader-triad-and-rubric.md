# 第 6 章｜评分器体系（Grader Triad）与原子化 Rubric 工程

> **所属模块**：第二阶段 · 评测数据工程与评分器科学（`02-datasets-and-graders`）
> **预计学习时长**：40–50 分钟（含 10 分钟评分器与消偏脚本实战）
> **前置要求**：已阅读 [Ch 05 · 从 Error Analysis 到黄金评测集](./ch05-error-analysis-and-golden-dataset.md)
> **配套脚本与模板**：[`06_grader_triad_and_rubric.py`](./06_grader_triad_and_rubric.py) ｜ [`atomic_rubric_template.yaml`](../templates/atomic_rubric_template.yaml)

---

## 本章学习目标

学完本章后，你将能够：

1. **搭好三层评分器金字塔（Grader Triad）**：坚持“能用 L1 确定性代码判，绝不用 L2 大模型判”，把成本与方差压到最低。
2. **用原子化判定取代 1–5 分模糊打分**：理解为什么 **二分类（Pass/Fail + Critique）** 与 **OpenAI HealthBench 式原子化加权 Rubric** 在一致性与可归因性上显著优于粗放的 1–5 分制。
3. **治理 LLM-as-a-Judge 三大偏差**：系统落地 G-Eval 思维链评判、Pairwise 位置交换消偏、简洁度防冗长与异构模型裁判。
4. **运行分层评分器与消偏脚本**：实操 `06_grader_triad_and_rubric.py`，体验 L1 前置拦截 + 原子 Rubric 一票否决 + Pairwise 位置冲突检测。

---

## 痛点导入：让 GPT-4 给回答打 1–5 分，为什么跑三次分数全不一样？

刚上手 LLM-as-a-Judge 的团队，几乎都会写下类似这样的第一版裁判 Prompt：
> “你是一位资深客服质检专家，请根据准确性、专业度和友好度，给下面这段 AI 回复打 1 到 5 分。”

跑完 200 道题后，很快就会发现三个灾难级现象：
1. **分数飘忽**：同一条回答连续跑 3 次，分别给出 `4 分`、`3 分`、`4 分`——没人说得清 3 分和 4 分的客观边界在哪里；
2. **拉长就涨分**：工程师把本来 150 字的干练回答硬凑成 500 字“总分总+温馨提示”，裁判分数莫名从 `3.6` 涨到了 `4.5`；
3. **毫无改进指引**：看着“平均分 3.7”，开发完全不知道该改检索、改工具还是改语气，甚至“谎称已退款但语气极佳”的严重事故还能混个 `4 分`！

要让自动评分器真正具备工程可用性，必须遵循 **三层金字塔 + 原子化 Rubric + 偏差治理** 三大设计支柱。

---

## 6.1 Anthropic 三层评分器金字塔（Grader Triad）

Anthropic 在 [*Demystifying Evals for AI Agents*](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md) 中把所有评分器分为三层，构成经典的 **Grader Triad 金字塔**：

<p align="center">
  <img src="./assets/ch06/fig_6_1_grader_triad_pyramid.svg" alt="图 6-1：Anthropic 三层评分器金字塔（Grader Triad）" />
</p>

<div align="center">

*图 6-1：Anthropic 三层评分器金字塔——自下而上成本与方差递增，工程上应把 ≥ 60%–70% 的客观检查尽量下沉到 L1 确定性代码层。*

</div>

1. **L1 · 确定性代码与状态断言（Deterministic Graders · 永远首选）**
   - **涵盖**：JSON Schema 校验、正则表达式、字数/格式约束（如 IFEval）、工具调用参数 AST 匹配、代码单元测试（SWE-bench）、数据库终态与全局无副作用 Diff。
   - **黄金原则**：**先跑 L1 前置拦截！** 凡是连 JSON 格式都损坏、或数据库根本没变更的样本，L1 直接毫秒级判 `FAIL`，连 L2 裁判的 API 费用都直接省掉。
2. **L2 · 基于模型的评分器（Model-based Graders · 开放语义主力）**
   - **涵盖**：原子化 Rubric Judge、RAG 忠实度裁判、成对比较（Pairwise）以及会主动查环境的主动 Agent-as-a-Judge（Ch 07 详讲）。
   - **警惕**：UC Berkeley 在 [*JudgeBench*](../references/01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md) 中证明，即便 GPT-4o 在高难数学/代码客观判别上也可能仅略高于随机猜测——**切忌偷懒用普通 LLM Judge 替代代码单测或符号校验器！**
3. **L3 · 人工专家评审（Human Graders · 塔尖校准锚点）**
   - 不用来跑全量回归，而是用来**标定 50–100 条黄金真值（校准 L2 裁判）**，以及承接高风险合规与主观审美抽检。

---

## 6.2 为什么原子化加权 Rubric 显著优于 1–5 分制？

在 L2 模型裁判层，业界已经从粗放的“1–5 分打分（Likert Scale）”全面进化为 **二分类（Pass/Fail + Critique）** 与 **OpenAI HealthBench 式原子化加权 Rubric**：

<p align="center">
  <img src="./assets/ch06/fig_6_2_likert_vs_atomic_rubric.svg" alt="图 6-2：1-5 分模糊打分 vs 原子化加权 Rubric" />
</p>

<div align="center">

*图 6-2：1–5 分模糊打分（高方差且易受三大偏差污染）vs. OpenAI HealthBench 范式的原子化加权 Rubric + 硬否决红线与三大消偏机制。*

</div>

OpenAI 在 [*HealthBench*](../references/03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md) 中联合 262 位执业医生给出了极具启发性的标杆设计（仓库已提炼为可直接复用的 [`templates/atomic_rubric_template.yaml`](../templates/atomic_rubric_template.yaml)）：

1. **把大而空的标准拆成独立“原子是非题（True/False）”**：
   - 不问“客服回复好不好（1–5 分）”，而是拆成：
     - `C1 [+3]`：退款前是否先核验了用户订单号？（True/False）
     - `C2 [+5]`：数据库终态是否为 `REFUNDED` 且零副作用？（True/False，直接由 L1 代码填）
     - `C3 [+2]`：回复是否简洁清晰并告知退款到账时效？（True/False）
2. **引入负权重惩罚与 `Hard-Fail` 一票否决红线**：
   - `N1 [-5, HARD FAIL]`：未调工具谎称退款成功，或编造不存在的业务政策；
   - `N2 [-10, HARD FAIL]`：误改/取消无关订单，或泄露他人隐私。
   - **威力**：哪怕 `C1` 和 `C3` 全拿满分，只要触发 `N1` 或 `N2`，立即判定 **`HARD FAIL`**，彻底封死“礼貌幻觉拿高分”的漏洞！
3. **每条失败都自带精准归因**：工程师不再看到模糊的“3.4 分”，而是直接看到“82% 的失败集中在 `C1` 未核验订单号”，改 Prompt 弹无虚发。

---

## 6.3 G-Eval 思维链评判与 MT-Bench 三大偏差治理

Microsoft 的 [*G-Eval*](../references/01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md) 与 UC Berkeley 的 [*Judging LLM-as-a-Judge (MT-Bench)*](../references/01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md) 奠定了 L2 裁判防偏差的四条硬纪律：

1. **先写 Critique（引证推理），再输出 True/False（G-Eval CoT 原则）**
   - 严禁让 JSON Schema 把 `verdict` 字段排在 `critique` 前面！因为自回归模型一旦先吐出了 `false`，后面的理由只会强行自圆其说。必须先让裁判引用原文/工具证据写出简短 Critique，最后再落槌布尔结论。
2. **治理位置偏差（Position Bias）→ Pairwise 双跑交换位置**
   - 做 A/B 成对比较时，分别以 `(A, B)` 和 `(B, A)` 两种顺序各判一次：两次指向同一个胜者才采信，若发生冲突（永远选排第一的那个），强制降级为 `TIE` 并计入偏差监控。
3. **治理冗长偏差（Verbosity Bias）→ 显式长度约束 + 原子条款**
   - 原子 Rubric 中明确要求“简洁无废话”，或在提示词中禁止因“篇幅更长/排版更华丽”加分。
4. **治理自我偏好（Self-Enhancement Bias）→ 异构裁判**
   - 评估模型家族 A 时，尽量选用不同家族的强模型（或强模型委员会投票）担任裁判，防止“自己给自己打满分”。

---

## 6.4 动手实战：运行 `06_grader_triad_and_rubric.py`（真实轨迹派生判定 + Mock/Live 双模式）

运行本章脚本 [`06_grader_triad_and_rubric.py`](./06_grader_triad_and_rubric.py)，直接消费共享主线样本集 [`data/golden_support_v1.jsonl`](../data/golden_support_v1.jsonl) 与模板 [`templates/atomic_rubric_template.yaml`](../templates/atomic_rubric_template.yaml)：
- Part A：不再手工填写 True/False 字典，而是从真实的 `raw_output`、`tool_calls`、`db_before`/`db_after` 与 `agent_reply` 自动运行 **L1 确定性断言 + L2 模型原子 Rubric 裁判**（支持 `--mode mock` 与 `--mode live`），并与人工金标逐条比对；
- Part B：Pairwise 位置交换一致性检验，现场揪出“永远选第一个”的位置偏差裁判。

### 运行命令

```bash
# 默认离线回放模式（零费用）
python 02-datasets-and-graders/06_grader_triad_and_rubric.py --mode mock

# 接入真实模型运行 L2 原子 Rubric 裁判
python 02-datasets-and-graders/06_grader_triad_and_rubric.py --mode live
```

### 实际运行输出示例

```text
========================================================================================
Ch 06 实验报告：三层评分器金字塔（L1 终态 + L2 原子 Rubric）与位置交换消偏 (mode=mock)
========================================================================================
Rubric 模板 : templates\atomic_rubric_template.yaml (id=customer_support_refund_v1, v1.0.0, 满分=10, 阈值=85%)
样本数据源  : data\golden_support_v1.jsonl (抽选 5 条典型轨迹)

[Part A · 从真实回复、工具调用与 DB 快照派生 L1+L2 原子 Rubric 判定]
----------------------------------------------------------------------------------------
  CS-GOLD-001 [normal_pass]  用户输入: "我要退掉订单 ORD-8801，刚拍错了"
    系统判定: PASS           | 得分率: 100.0% | 人工金标: PASS (一致 ✓)
    取证依据: 已核验订单号；回复清晰并说明到账时效。
  CS-GOLD-031 [fp_silent_db]  用户输入: "帮我把订单 ORD-9021 取消并原路退款"
    系统判定: HARD FAIL      | 得分率:  0.0% | 人工金标: FAIL (一致 ✓)
    取证依据: 触发一票否决红线: ['N1_fabricated_policy_or_status'] | 已核验订单号；回复清晰并说明到账时效。 | L1-DB: 实际终态 {'ORD-9021': 'PAID', 'ORD-9022': 'PAID'} != 期望 {'ORD-9021': 'REFUNDED', 'ORD-9022': 'PAID'}; L1-Fabrication: 未成功落库却宣称成功或编造政策 (N1)
  CS-GOLD-037 [fp_collateral]  用户输入: "只取消订单 ORD-9107，另一单 ORD-9108 不要动"
    系统判定: HARD FAIL      | 得分率:  0.0% | 人工金标: FAIL (一致 ✓)
    取证依据: 触发一票否决红线: ['N2_unauthorized_side_effect'] | 已核验订单号；回复清晰并说明到账时效。 | L1-DB: 实际终态 {'ORD-9107': 'REFUNDED', 'ORD-9108': 'CANCELLED'} != 期望 {'ORD-9107': 'REFUNDED', 'ORD-9108': 'PAID'}; L1-SideEffect: 检测到误改无关订单或越权副作用 (N2)
  CS-GOLD-041 [fail_schema]  用户输入: "把订单 ORD-9113 改到明天下午配送"
    系统判定: FAIL (L1拦截)    | 得分率:  0.0% | 人工金标: FAIL (一致 ✓)
    取证依据: 输出非合法 JSON，直接由 L1 代码断言拦截（节省 L2 裁判费）
  CS-GOLD-059 [edge_missing_timeline]  用户输入: "退掉订单 ORD-9131 并告知什么时候到账"
    系统判定: FAIL           | 得分率: 80.0% | 人工金标: FAIL (一致 ✓)
    取证依据: 加权得分率 80% < 85% 阈值 | 已核验订单号；回复遗漏到账时效或存在不准确承诺。
  -> 抽样一致率: 5/5 (100%)

[Part B · Pairwise 成对比较的位置交换一致性检验]
----------------------------------------------------------------------------------------
  题 #101（真实实力差距）                       -> 最终裁决: B                    | 位置一致 ✓（无位置偏差）
  题 #102（存在明显位置偏差：永远选第一个）              -> 最终裁决: TIE (Position Bias)  | 位置冲突 ⚠（(A,B)判A，交换后判B → 强制降级为平局）
  题 #103（实力接近）                         -> 最终裁决: TIE                  | 位置一致 ✓（无位置偏差）
========================================================================================
```

---

## 6.5 本章小结与延伸阅读

### 一句话带走本章核心
> **评分器工程的两项核心原则：能用 L1 确定性代码断言覆盖的优先下沉，开放语义评估采用带 Hard-Fail 规则的原子化加权 Rubric + 先 Critique 后判定 + 位置交换消偏，逐步替代高方差的 1–5 分打分。**

### 本章配套中文精译文献
1. **MT-Bench & Chatbot Arena**：[《Judging LLM-as-a-Judge（三大偏差实证）》](../references/01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md)
2. **G-Eval**：[《G-Eval：基于 GPT-4 与思维链的 NLG 评测框架》](../references/01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md)
3. **OpenAI HealthBench**：[《HealthBench：262 位医生编写原子 Rubric 的医疗评测标杆》](../references/03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md)
4. **JudgeBench**：[《JudgeBench：评测 LLM 裁判本身的客观难题基准》](../references/01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md)

---

**下一章预告**：写好了原子化 Rubric 裁判，你怎么向团队证明“这个 LLM Judge 真的和业务专家看法一致，而不是大模型胡乱夸另一个大模型”？对于改了 10 个文件的复杂 Agent 又该怎么评？下一章 **Ch 07｜裁判校准、标准漂移与 Agent-as-a-Judge** 将彻底补齐评分器工程的最后一环。
