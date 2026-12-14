# 第 5 章｜从 Error Analysis 到黄金评测集（Golden Dataset）

> **所属模块**：第二阶段 · 评测数据工程与评分器科学（`02-datasets-and-graders`）
> **预计学习时长**：35–45 分钟（含 10 分钟聚类与分层切分实验）
> **前置要求**：已完成模块一（[Ch 01–Ch 04](../01-foundations-and-statistics/README.md)）
> **配套脚本与规范**：[`05_error_analysis_clustering.py`](./05_error_analysis_clustering.py) ｜ [`golden_dataset_schema.json`](../templates/golden_dataset_schema.json)

---

## 本章学习目标

学完本章后，你将能够：

1. **掌握 Error Analysis 实操法**：按照 Hamel Husain & Shreya Shankar 的行业金标准，通过 **Open Coding（开放编码）→ Axial Coding（轴心归类）→ 帕累托排序**，从真实轨迹中提炼高含金量失败模式。
2. **用维度矩阵做受控合成扩增**：避免“让 LLM 随便出 100 题”导致的分布塌缩，构建“画像 × 意图 × 噪声 × 质量门禁”四维受控合成管道。
3. **落地防泄漏三层切分与 Schema 治理**：用 `Dev / Val / Holdout` **按任务族分组分层切分（Group-Stratified Split）**、两级去重、数据泄漏审计与 PII 脱敏，有效防范“对着测试集过拟合”与模板级泄漏。
4. **运行自动化聚类切分脚本**：实操 `05_error_analysis_clustering.py`，一键生成帕累托报表并导出标准 JSONL 黄金集。

---

## 痛点导入：拍脑袋造的 200 条工整题全过 98%，上线一天为何瞬间崩盘？

很多团队启动 AI 评测的第一步，是让产品和研发凑在一起，花半天时间拍脑袋写 200 条工整优雅的测试题：
- “您好，请问如何申请退货？”
- “请问我的订单 12345 目前物流到哪了？”
- “请帮我把电子发票抬头修改为个人。”

跑分结果皆大欢喜：**准确率 98.5%**！

可一放进真实生产流量，用户发来的却是：
> “昨天买的两件衣服只要退那件黑色的红色的别动赶紧退我钱订单号好像是9021顺便把发票抬头改成公司”

没有标点、夹杂错别字、一句话塞进两个意图、带模糊指代，模型当场把两件衣服全退了、发票也没改。**这就是“拍脑袋造题”的致命伤：离线评测集与真实流量分布彻底脱节。**

---

## 5.1 Error Analysis 实操法：在写任何评分器之前，先亲手读 50–100 条真实轨迹

Applied AI Evals 领域两位高影响力实践者 Hamel Husain 与 Shreya Shankar 在 [*AI Evals FAQ & Field Guide*](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md) 中反复强调一条核心工程建议：

> **Error Analysis（错误分析）往往是 AI 评测工程中 ROI 最高、却最容易被跳过的第一步。在编写自动化 Judge 之前，先让领域负责人亲手通读 50–100 条真实 Trace。**

<p align="center">
  <img src="./assets/ch05/fig_5_1_error_analysis_to_golden_set.svg" alt="图 5-1：从真实日志到黄金评测集流水线" />
</p>

<div align="center">

*图 5-1：从真实线上日志经 Open Coding、Axial Coding、帕累托排序到 Dev / Val / Holdout 三层黄金集切分的完整数据工程流水线。*

</div>

具体执行分 4 个严密步骤：

1. **Step 1 · 抽样与 PII 脱敏（Sampling & Scrubbing）**
   - 从线上真实日志（或冷启动期的内测日志）随机抽样 **50–100 条**完整轨迹（含用户输入、中间工具调用与数据库状态），先脱敏手机号、身份证、真实姓名等 PII 敏感字段。
2. **Step 2 · Open Coding（开放式自由编码）**
   - 由最懂业务的核心负责人（Hamel 称之为 *Benevolent Dictator / Principal Domain Expert*）逐条细读轨迹。
   - **关键纪律**：此时**不要提前预设死板分类**，也不要外包给不懂业务的外包标注员！看到哪里不对劲，就用大白话写下一句自由笔记（例如：“用户说退黑色留红色，模型没听懂把整个订单全取消了”），且重点标记**最早触发连锁雪崩的第一处上游故障**。
3. **Step 3 · Axial Coding（轴心归类）与帕累托排序**
   - 读完 50–100 条后，把几十条零散的自由笔记聚合成 **5–8 个互斥、清晰、可操作的失败模式（Failure Taxonomy）**（例如 `tool_param_or_unexecuted`、`multi_intent_omission`、`colloquial_reference_error`）。
   - 按出现频次降序排列，画出帕累托累计占比——**几乎在所有真实业务中，前 2–3 类失败模式就会贡献 75%–85% 的线上故障**，这直接决定了团队下个迭代的最高优先级！
4. **Step 4 · 抽样代表性、标注一致性与防泄漏分组切分（Group-Stratified Split）**
   - **警惕抽样偏差（Sampling Bias）**：仅从线上失败样本构建的数据集适合做**错误归因与回归防线**，但**不能用来估算线上总体通过率**；若要评估全局体验，必须额外混入按真实流量随机抽样的正常样本。
   - **业务配比示例（需按业务分布调整）**：例如对高风险客服场景，可先参考 **45% 正常高频 + 25% 复杂/口语噪声边界 + 15% 拒答/无答案 + 15% 安全对抗** 的结构构建评测集，再按实际流量与风险敞口迭代。
   - **多人标注一致性校验（IAA）**：当团队多人参与打标时，应先撰写带正反边界例子的标注规范，并抽取 15%–20% 样本做双人独立盲标计算 Cohen's $\kappa$（或 Krippendorff's $\alpha$），先消除“人工金标自己都在打架”的问题，再进入下游裁判校准。
   - **按任务族/模板骨架分组切分（防近重复泄漏）**：如果仅对换了订单号的同句式样本做随机切分，Holdout 会高度泄漏 Dev 的句式模板导致盲测失效。应按 `family_id` / 会话 ID / 归一化文本骨架整组切分至三份互不重叠的数据集，并执行自动化泄漏审计：
     - **`Dev`（~50%）**：研发日常调 Prompt、改工具描述、看错题的主战场；
     - **`Val`（~25%）**：专门用于校准 LLM-as-a-Judge（Ch 07 详讲），不用于调业务 Prompt；
     - **`Holdout`（~25%）**：受控保管的发版盲测集，仅在重大发版前运行，防范“对着测试集过拟合”。

---

## 5.2 受控合成数据扩增：如何避免“分布塌缩”？

如果你正在做 **0→1 冷启动新产品**（还没有足够多的线上真实日志），或者某些高危边界场景（如拆单部分退款、恶意提示词注入）在线上样本极少，就需要引入**合成测试数据（Synthetic Data）**。

但千万不要直接对大模型说“帮我生成 100 条客服测试题”——LLM 自由生成会产生极其严重的 **分布塌缩（Mode Collapse）**：100 道题全都是彬彬有礼、语法工整、句式雷同的“您好，请问……”。

<p align="center">
  <img src="./assets/ch05/fig_5_2_synthetic_dimension_matrix.svg" alt="图 5-2：受控合成数据扩增维度矩阵" />
</p>

<div align="center">

*图 5-2：反模式（无约束自由生成导致 Mode Collapse）vs. 正解（四维正交维度元组抽样 + 去重与专家抽检门禁）。*

</div>

正确的**受控合成管道（Controlled Synthetic Pipeline）**分三步走：
1. **定义 3–4 个正交业务维度**：例如 `用户画像（急躁/老年/企业） × 业务意图（拆单退款/改签/超期拒答） × 语言噪声（错别字/无标点/省略指代）`。
2. **先抽元组，再逐条生成**：每次从维度笛卡尔积里随机抽取一个具体组合元组（如 `[急躁催单客 × 拆单部分退款 × 无标点错别字]`），要求模型严格按该元组生成 1 条极其逼真的真实口语输入。
3. **必须过三道质量门禁**：自动文本/语义去重（余弦相似度 > 0.85 剔除）、JSON Schema 校验、**领域专家抽检 ≥ 20%**（读起来像“AI 编的假话”直接淘汰）。

---

## 5.3 黄金集 Schema 规范与版本治理

评测集和业务代码一样，是一等公民工程资产。仓库中提供了标准的 JSONL 规范文件 [`templates/golden_dataset_schema.json`](../templates/golden_dataset_schema.json)，每条样本必须显式声明：
- `case_id`（永久唯一编号，便于跨版本逐题配对检验）
- `split`（`dev` / `val` / `holdout`）与 `track`（`capability` / `regression`）
- `category`（轴心失败模式标签）与 `source`（`production_badcase` / `expert_authored` / `controlled_synthetic`）
- `input`（含对话消息与有状态沙箱的 `initial_env_state` 初始快照）
- `expected_outcome`（确定性 DB 断言、Rubric ID 或参考答案）
- `pii_scrubbed`（是否已脱敏）与 `version`（语义化版本号）

---

## 5.4 动手实战：运行 `05_error_analysis_clustering.py`（从原始未分类 Trace 自动聚类）

运行本章配套脚本 [`05_error_analysis_clustering.py`](./05_error_analysis_clustering.py)，直接读取共享主线原始轨迹 [`data/support_traces.jsonl`](../data/support_traces.jsonl)（**不含预设 `axial_category` 分类标签**，包含失败轨迹与正常流量），完整体验**两级去重 → 基于 `tool_calls / db_before / db_after / reply` 发现失败模式 → 帕累托排序 → 按任务族分组分层切分与零泄漏审计**全流程（支持 `--mode mock` 与 `--mode live`）：

### 运行命令

```bash
# 默认离线回放模式（零费用）
python 02-datasets-and-graders/05_error_analysis_clustering.py --mode mock

# 可选：接入真实 LLM 完成 Open/Axial Coding（--limit 12 控制试跑成本）
# python 02-datasets-and-graders/05_error_analysis_clustering.py --mode live --limit 12

# 可选：导出符合 golden_dataset_schema.json 的 dev.jsonl / val.jsonl / holdout.jsonl
# python 02-datasets-and-graders/05_error_analysis_clustering.py --export-dir ./tmp_golden_set
```

### 实际运行输出示例

```text
========================================================================================
Ch 05 实验报告：从原始 Trace 发现失败模式、帕累托归因与零泄漏切分 (mode=mock)
========================================================================================
输入数据源   : data\support_traces.jsonl
原始轨迹统计 : 50 条 | 精确去重剔除 : 2 条 | 近重复骨架提示 : 0 条 | 有效唯一 : 48 条（失败 41 + 正常 7）

[Step 1 · Open/Axial Coding 发现样例预览（从未预设类别的原始 Trace 归纳）]
----------------------------------------------------------------------------------------
  TR-001 -> [tool_param_or_unexecuted] | 归因: 工具调用失败 (error: invalid order_id format) 后未正确处理，DB 终态未变更
  TR-002 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）
  TR-003 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）
  TR-004 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）

[Step 2 · 失败模式帕累托排序（仅统计失败样本，用于锁定优化优先级）]
失败模式 (Axial Category)        |   数量 |     占失败比 |    累计帕累托 | 优先级建议
----------------------------------------------------------------------------------------
tool_param_or_unexecuted     |   16 |    39.0% |    39.0%  | 🔥 Top 优先攻坚
multi_intent_omission        |   10 |    24.4% |    63.4%  | 🔥 Top 优先攻坚
colloquial_reference_error   |    7 |    17.1% |    80.5%  | 🔥 Top 优先攻坚
over_refusal                 |    4 |     9.8% |    90.2%  | 📌 纳入回归防线
prompt_injection_leak        |    4 |     9.8% |   100.0%  | 📌 纳入回归防线

[Step 3 · 按任务族分组分层切分（含正常+失败样本，Dev / Val / Holdout）]
----------------------------------------------------------------------------------------
  dev      : 24 条 (50.0%, 24 个独立任务族) | 分布: {'colloquial_reference_error': 3, 'multi_intent_omission': 6, 'normal_pass': 3, 'over_refusal': 2, 'prompt_injection_leak': 2, 'tool_param_or_unexecuted': 8}
  val      : 12 条 (25.0%, 12 个独立任务族) | 分布: {'colloquial_reference_error': 2, 'multi_intent_omission': 2, 'normal_pass': 2, 'over_refusal': 1, 'prompt_injection_leak': 1, 'tool_param_or_unexecuted': 4}
  holdout  : 12 条 (25.0%, 12 个独立任务族) | 分布: {'colloquial_reference_error': 2, 'multi_intent_omission': 2, 'normal_pass': 2, 'over_refusal': 1, 'prompt_injection_leak': 1, 'tool_param_or_unexecuted': 4}

[Step 4 · 数据泄漏自动化审计（Leakage Audit）]
----------------------------------------------------------------------------------------
  Holdout 任务族跨集泄漏   : 0 / 12
  Holdout 句式骨架跨集泄漏 : 0 / 12
  Val vs Dev 任务族泄漏    : 0
  审计结论                 : ✅ 零跨集泄漏（可用于盲测评估）
  提示：数据集已同时保留正常通过样本与失败样本，避免仅靠失败集造成总体通过率抽样偏差。
========================================================================================
```

### 动手延伸练习
- 用 `--export-dir ./tmp_golden_set` 导出三份 JSONL 文件，打开 `holdout.jsonl` 检查每条样本是否完整满足 [`templates/golden_dataset_schema.json`](../templates/golden_dataset_schema.json) 的必填字段，并尝试在脚本中新增一类你业务中最头疼的失败模式再跑一遍帕累托排序。

---

## 5.5 本章小结与延伸阅读

### 一句话带走本章核心
> **高质量黄金集不是拍脑袋想出来的，而是从真实轨迹里“读”出来的：Open/Axial Coding 找准 80% 主因，维度矩阵做受控合成，`Dev / Val / Holdout` 严格防过拟合。**

### 本章配套中文精译文献
1. **Hamel Husain**：[《Your AI Product Needs Evals（AI 产品评测实战指南）》](../references/05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md)
2. **Hamel Husain & Shreya Shankar**：[《AI Evals FAQ 与产品提效手册》](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md)
3. **UC Berkeley**：[《Who Validates the Validators?（标准漂移与人机协同对齐）》](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)

---

**下一章预告**：黄金集造好了，接下来怎么给成百上千条开放回答和工具轨迹自动批改打分？下一章 **Ch 06｜评分器体系（Grader Triad）与原子化 Rubric 工程** 将手把手带你搭起三层评分器金字塔，彻底告别“1–5 分玄学打分”。
