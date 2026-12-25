# 第五章 从 Error Analysis 到黄金评测集

在完成第一阶段的学习（[Ch 01–Ch 04](../01-foundations-and-statistics/README.md)）之后，你已经掌握了 AI 评测的底层原则、核心指标以及用统计检验判断版本真伪的方法。接下来，我们正式进入第二阶段——**评测数据工程与评分器科学**。

面对一个待测的 AI 产品，摆在工程师面前的第一道现实关卡并不是“该选哪个评测框架”，而是更朴素的一个问题：**用来考校模型的题目，究竟从哪里来？** 如果题目本身就脱离真实业务，哪怕统计检验做得再严谨、评分器写得再花哨，整套评测体系也只会变成一场自娱自乐的“高分游戏”。

因此，在本章中，我们将沿着一条从真实线上日志出发的数据工程主线，依次回答四个关键问题：为什么团队在会议室里拍脑袋造出来的测试题，往往会在上线第一天就失效？怎样通过系统的 Error Analysis（错误分析），从真实轨迹里“读”出最具价值的失败模式？当产品处于冷启动阶段或需要补齐高危长尾场景时，如何做受控合成数据扩增而不陷入“分布塌缩”？以及，怎样通过严格的 Schema 规范与防泄漏切分，把零散的错题沉淀为可长期复用的黄金评测集（Golden Dataset）？

---

## 5.1 离线 98.5% 与线上翻车：为什么“拍脑袋造题”一定会失效？

几乎每一个刚开始搭建 AI 评测的团队，都走过同一段弯路。

产品经理和研发同学找一个下午，聚在会议室里打开表格，每人贡献几十道想象中的用户提问。半天下来，一份工整、礼貌、覆盖面看起来相当不错的 200 条测试题诞生了：

- “您好，请问如何申请退货？”
- “请问我的订单 12345 目前物流到哪了？”
- “请帮我把电子发票抬头修改为个人。”

接着大家把这份题库喂给刚搭好的客服 Agent，跑分结果出来，所有人长舒一口气：**准确率 98.5%**。团队信心满满地推向全量生产流量，结果上线不到一天，工单和投诉就接踵而至。

翻开线上真实对话日志，大家才发现真实用户的输入和会议室里的想象完全是两个世界。线上发来的消息往往长这样：

> “昨天买的两件衣服只要退那件黑色的红色的别动赶紧退我钱订单号好像是9021顺便把发票抬头改成公司”

整句话没有一个标点，夹杂着急躁情绪与模糊指代，短短一行字里同时塞进了“拆单部分退款”和“修改发票抬头”两个独立意图。面对这种真实输入，模型当场手忙脚乱：既把两件衣服整单全退了，又把改发票的诉求忘得一干二净。

这个反差揭示了评测数据工程中最根本的教训：**离线评测集的价值，不在于它看起来有多整齐，而在于它与真实生产流量分布的贴合程度。** 当评测集完全靠工程师的主观想象拼凑而成时，它测的其实只是“模型在温室里的表现”；一旦走出温室，分布脱节就会让 98.5% 的离线高分瞬间失去参考意义。

那么，既然拍脑袋造题行不通，一份真正经得起线上考验的黄金评测集，第一步应该从哪里起步呢？

---

## 5.2 Error Analysis 实操法：在写任何评分器之前，先亲手读 50–100 条真实轨迹

Applied AI Evals 领域的两位代表性实践者 Hamel Husain 与 Shreya Shankar 在其实战指南中反复强调过一个看似“原始”却极为高效的工程原则<sup>[1][2]</sup>：**Error Analysis（错误分析）往往是整个 AI 评测工程中投入产出比最高、却最容易被团队跳过的一步。在动手编写任何自动化 Judge 之前，先让最懂业务的领域负责人亲手通读 50–100 条真实执行轨迹（Trace）。**

只有亲眼看过模型在真实流量里究竟是怎么翻车的，你才能知道该测什么、该先修什么，而不是凭空猜测。图 5-1 展示了从原始生产日志出发，经过系统化的 Error Analysis 最终沉淀为三层黄金评测集的完整数据工程流水线。

<p align="center">
  <img src="./assets/ch05/fig_5_1_error_analysis_to_golden_set.svg" alt="图 5-1：从真实日志到黄金评测集流水线" />
</p>

<div align="center">

*图 5-1 从真实线上日志经 Open Coding、Axial Coding、帕累托排序到 Dev / Val / Holdout 三层黄金集切分的完整数据工程流水线*

</div>

要让这条流水线真正发挥威力，具体落地可以分为四个环环相扣的步骤。

### 5.2.1 抽样与 PII 脱敏

第一步是从线上真实日志（如果处于冷启动期，则从内测日志或人工影子流量）中随机抽样 **50–100 条**完整轨迹。这里要特别注意“完整”二字：不能只拉取用户提问和最终回复，必须把中间的工具调用记录、返回报错以及数据库前后状态一并拉出来——否则我们在第一章见过的“静默失败”根本无从辨认。

在任何样本进入人工阅读表格或发往大模型辅助分析之前，必须先完成 **PII（个人身份信息）脱敏**，把手机号、身份证号、真实姓名、银行卡号等敏感字段彻底替换为占位符，并做二次残余复检，避免评测数据本身成为新的安全隐患。

### 5.2.2 开放编码（Open Coding）：让最懂业务的人先“裸读”

拿到脱敏后的轨迹后，便进入最核心的 **Open Coding（开放式自由编码）** 阶段。这一步需要由最懂产品与业务边界的核心负责人——Hamel Husain 将这个角色形象地称为 *Benevolent Dictator*（仁慈的独裁者）或 *Principal Domain Expert*<sup>[1]</sup>——亲自逐条细读，切忌一开始就外包给不了解业务上下文的标注团队。

在开放编码时，有两条非常关键的操作习惯。第一，**不要提前预设死板的故障分类表**。预设分类往往会诱导你强行把新问题塞进旧框框，反而遮蔽了真正致命的盲区；看到哪里不对劲，直接用大白话写下一句自由笔记即可（例如：“用户说退黑色留红色，模型没听懂把整个订单全取消了”）。第二，当一条轨迹里出现一连串错误时，**重点标记最早触发连锁雪崩的那一处上游故障**，而不是被下游衍生出的表面现象分散注意力。

### 5.2.3 轴心归类（Axial Coding）与帕累托排序

当你耐着性子读完 50–100 条轨迹后，面前会多出几十条零散的自由笔记。此时就可以进入 **Axial Coding（轴心归类）** 阶段：把语义相近的自由笔记归纳合并，提炼出 **5–8 个互斥、清晰、可操作的失败模式（Failure Taxonomy）**，例如工具参数错误或静默未执行（`tool_param_or_unexecuted`）、复合诉求遗漏（`multi_intent_omission`）、口语错别字与模糊指代误解（`colloquial_reference_error`）等。

归类完成后，按每种失败模式的出现频次降序排列，计算累计占比，画出一张帕累托分布表。在绝大多数真实业务中，你会惊奇地发现二八定律依然成立：**排名前 2–3 类的失败模式，往往就能解释 75%–85% 的线上故障。** 到这一步，团队下一个迭代该把研发精力砸在哪里，已经不再需要争论，数据自己就会给出最清晰的优先级排序。

### 5.2.4 抽样代表性、标注一致性与防泄漏三层切分

提炼出失败模式之后，离一份合格的黄金评测集还差最后三道工程把关。

首先是**警惕抽样偏差（Sampling Bias）**。仅从线上报错或客诉样本中收集出来的数据集，非常适合用来做错误归因、定向排障和回归防线，但**绝对不能直接用来估算线上的总体通过率**——因为它的分母本来就极度偏向失败样本。如果希望评测集同时反映全局线上体验，就必须按真实流量比例混入随机抽样的正常样本。以高风险电商客服场景为例，起步阶段可以参考 **45% 正常高频请求 + 25% 复杂/口语噪声边界 + 15% 拒答/无答案场景 + 15% 安全对抗样本** 的业务配比，再随着线上流量结构与风险敞口持续微调。

其次是**多人标注一致性校验（Inter-Annotator Agreement, IAA）**。一旦评测规模扩大、需要多人协同打标，就极易出现 UC Berkeley 在 *Who Validates the Validators?* 中指出的标准漂移（Criteria Drift）现象<sup>[3]</sup>——不同标注员、甚至同一个人在不同时间对“算不算通过”的尺度悄悄发生了变化。因此，在批量打标前应先编写附带正反边界例子的标注规范，抽取 **15%–20%** 的样本进行双人独立盲标，并计算 **Cohen's $\kappa$**（两位标注员）或 **Krippendorff's $\alpha$**（多位标注员）。先把“人工金标自己都在打架”的分歧对齐清楚，再去校准后续的自动化裁判，才不会让垃圾标签污染整条链路。

最后，也是最容易被忽视的一环，是**按任务族与模板骨架做防泄漏分组切分（Group-Stratified Split）**。很多团队习惯把收集好的样本直接 `random.shuffle` 后按比例切分，这会埋下一个隐蔽的定时炸弹：如果两条样本只是把订单号从 `ORD-1001` 换成了 `ORD-1002`，句式骨架几乎一模一样，随机切分就会把一条放进训练集、另一条放进盲测集，导致盲测集严重泄漏、分数虚高。正确的做法是先按 `family_id`、会话 ID 以及归一化后的文本句式骨架把近重复样本绑定为不可拆分的原子块，再按类别分层切分到三份互不重叠的数据集中，并运行自动化泄漏审计：

- **`Dev`（约 50%）**：研发日常调 Prompt、改工具描述、做错题归因的主战场，允许反复查看与迭代；
- **`Val`（约 25%）**：专门用于校准和验证 LLM-as-a-Judge（第七章详讲），严禁用来直接调优业务 Prompt；
- **`Holdout`（约 25%）**：受控保管的发版盲测集，仅在重大版本发布前运行，用来检验系统是否“对着 Dev 集过拟合”。

---

## 5.3 受控合成数据扩增：如何破解冷启动与“分布塌缩”？

读到这里，你可能会自然地追问一个问题：如果我负责的是一个 **0→1 冷启动的新产品**，线上根本还没有 50–100 条真实日志，或者某些高危边界场景（比如拆单部分退款、恶意提示词注入）在日常流量里极其稀少，该怎么办？

这时候，我们就需要引入**合成测试数据（Synthetic Data）**来补位。不过，合成数据有一个广为人知的大坑——千万不要直接对大模型说“请帮我生成 100 条电商客服测试题”。无约束的自由生成会迅速触发极其严重的 **分布塌缩（Mode Collapse）**：生成出来的 100 道题几乎清一色是彬彬有礼、语法工整、句式雷同的“您好，请问……”，本质上只是用大模型把 5.1 节里的“会议室拍脑袋造题”自动化放大了十倍。

<p align="center">
  <img src="./assets/ch05/fig_5_2_synthetic_dimension_matrix.svg" alt="图 5-2：受控合成数据扩增维度矩阵" />
</p>

<div align="center">

*图 5-2 无约束自由生成导致的分布塌缩（Mode Collapse）与四维正交维度矩阵受控合成管道的对比*

</div>

要让合成数据真正具备接近真实流量的多样性与攻击性，必须搭建如图 5-2 右侧所示的**受控合成管道（Controlled Synthetic Pipeline）**，严格按三步推进：

1. **定义 3–4 个正交业务维度**：把真实世界里的变化拆解为彼此独立的维度轴。例如在售后客服场景中，可以构建 `用户画像（急躁催单客 / 老年用户 / 企业采购） × 业务意图（拆单部分退款 / 改签 / 超期拒答） × 语言噪声（错别字 / 无标点 / 省略指代）` 三到四个正交维度。
2. **先抽维度元组，再逐条定向生成**：不要让模型一次性吐出 100 题，而是先从维度笛卡尔积里随机抽取一个具体组合元组——例如 `[急躁催单客 × 拆单部分退款 × 无标点错别字]`——再要求模型严格遵循这个元组，每次只生成 1 条极其逼真的真实口语输入。通过外部程序控制组合覆盖率，就能从根源上打破模型的默认句式惯性。
3. **过三道质量门禁才能入库**：所有合成样本必须依次通过**自动文本与语义去重**（例如余弦相似度 > 0.85 的近重复直接剔除）、**JSON Schema 格式校验**，以及**领域专家抽检 $\ge 20\%$**——只要专家读起来觉得“像 AI 编出来的假话”，就立刻淘汰并回头修正生成提示词。

---

## 5.4 黄金集 Schema 规范与版本治理

通过 Error Analysis 沉淀下来的真实 Badcase，以及通过维度矩阵补齐的受控合成样本，不能永远散落在零碎的 Excel 表格或聊天记录里。在成熟的 AI 工程团队中，**黄金评测集和业务代码一样，是一等公民工程资产**，必须有统一的数据契约与语义化版本管理。

本仓库在 [`templates/golden_dataset_schema.json`](../templates/golden_dataset_schema.json) 中提供了一套标准的 JSONL 黄金集 Schema 规范。表 5-1 梳理了每条样本的核心字段及其工程职责。

| 字段名 | 取值示例 / 结构 | 工程职责说明 |
| :--- | :--- | :--- |
| `case_id` | `"CS-DEV-001"` | 永久唯一编号，便于跨版本做逐题配对统计检验（呼应第四章） |
| `split` | `"dev"` / `"val"` / `"holdout"` | 显式声明所属分层切片，防止调参集与盲测集混用 |
| `track` | `"capability"` / `"regression"` | 绑定双轨题库定位（拉上限的能力集 vs. 守底线的回归集） |
| `category` | `"multi_intent_omission"` | Axial Coding 提炼出的轴心失败模式标签，支撑分桶诊断 |
| `source` | `"production_badcase"` / `"expert_authored"` / `"controlled_synthetic"` | 追踪样本血缘，便于区分真实流量与合成扩增占比 |
| `input` | 含 `messages` 与 `initial_env_state` | 既保存对话输入，也固化有状态沙箱的初始数据库快照，确保可复现 |
| `expected_outcome` | `db_assertions` / `rubric_id` / `reference_answer` | 明确确定性终态断言、评分细则编号或参考答案 |
| `pii_scrubbed` | `true` / `false` | 显式记录是否已通过 PII 脱敏与残余复检 |
| `version` | `"1.2.0"` | 语义化版本号，追踪评测集本身的演进历史 |

此外，在真实的数据流转中，一条刚从线上捞出来的轨迹并不会瞬间变成“可评分金标”。因此，我们在配套脚本中将样本明确划分为三个阶段：**未标注候选集（`candidate`）→ 人工审核标注（`annotated`）→ 可评分记录（`gradable`）**。只有同时具备独立人工审核的期望终态断言、明确的人工判定结果且通过全字段 PII 复检的候选样本，才会被晋升为 `gradable` 级别，并保留完整的 `trace_id` 与 `replay_trace`，确保导出的数据集能够无缝对接第六章的评分器与第七章的裁判校准。

---

## 5.5 动手实战：用 `05_error_analysis_clustering.py` 走通聚类与零泄漏切分

纸上谈兵不如亲手跑通整条流水线。本章配套脚本 [`05_error_analysis_clustering.py`](./05_error_analysis_clustering.py) 直接读取共享主线原始轨迹文件 [`data/support_traces.jsonl`](../data/support_traces.jsonl)——注意，这份原始轨迹文件**不包含任何预设的 `axial_category` 分类标签**，且同时混有失败轨迹与正常对照流量。脚本支持 `--mode mock`（零费用离线确定性分析）与 `--mode live`（调用真实大模型执行 Open/Axial Coding），完整跑通两级去重、失败模式归纳、帕累托排序、按任务族分组分层切分与零泄漏审计。

在运行脚本之前，我们先从源码中拆解最关键的两段工程实现，看看“防近重复泄漏”在代码里究竟是怎么落地的。

### 5.5.1 第一步：归一化句式骨架与按任务族整组切分

要防止“换个订单号就漏进 Holdout”的模板级泄漏，第一步是把动态实体（订单号、用户编号、纯数字）抽离出来，还原每条提问的**句式骨架**：

```python
def normalize_template_skeleton(text: str) -> str:
    """将订单号、用户编号、数字等动态实体归一化，用于检测近重复模板泄漏。"""
    s = "".join(text.lower().split())
    s = re.sub(r"(ord|u|inv)-[a-z0-9_-]+", "<ID>", s)
    s = re.sub(r"#[a-z0-9_-]+", "<ID>", s)
    s = re.sub(r"\d+", "<NUM>", s)
    return s
```

有了句式骨架之后，再来看核心切分函数 `group_stratified_split()`。它并没有直接按单条样本随机切分，而是先在全局按 `family_id` 聚合，并把具有相同归一化句式骨架的任务族合并成不可拆分的原子块；接着为每个原子块确定主分层类别，最后才在每个类别桶内按整族切分到 `dev / val / holdout`：

```python
def group_stratified_split(
    traces: list[CodedTrace],
    seed: int = 42,
) -> dict[str, list[CodedTrace]]:
    """全局先按 family_id 整组聚合并锁定原子块，再按主类别做分层分配，杜绝跨类别同族泄漏。"""
    rng = random.Random(seed)

    # Step 1: 全局按 family_id 聚合（即使同一 family_id 下包含不同 axial_category，也必须绑定在同一分组）
    family_clusters: dict[str, list[CodedTrace]] = defaultdict(list)
    for t in traces:
        family_clusters[t.family_id].append(t)

    # 同时合并具有相同归一化句式骨架的任务族，进一步阻断近重复泄漏
    skeleton_to_root: dict[str, str] = {}
    merged_clusters: dict[str, list[CodedTrace]] = defaultdict(list)
    for fam_id in sorted(family_clusters.keys()):
        members = family_clusters[fam_id]
        skels = [normalize_template_skeleton(m.query) for m in members]
        existing_root = next((skeleton_to_root[s] for s in skels if s in skeleton_to_root), None)
        root = existing_root or fam_id
        for s in skels:
            skeleton_to_root.setdefault(s, root)
        merged_clusters[root].extend(members)

    # Step 2: 为每个原子族确定主分层类别（按族内最多类别，平局按字典序稳定决策）
    by_primary_cat: dict[str, list[list[CodedTrace]]] = defaultdict(list)
    for root_id in sorted(merged_clusters.keys()):
        cluster = merged_clusters[root_id]
        cat_counts = Counter(m.axial_category for m in cluster)
        primary_cat = sorted(cat_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        by_primary_cat[primary_cat].append(cluster)

    # Step 3: 在每个分层桶内整族切分到 dev / val / holdout
    splits: dict[str, list[CodedTrace]] = {"dev": [], "val": [], "holdout": []}
    for _cat, groups in sorted(by_primary_cat.items()):
        rng.shuffle(groups)
        g_count = len(groups)
        if g_count < 3:
            for g in groups:
                splits["dev"].extend(g)
            continue

        n_val = max(1, round(g_count * 0.25))
        n_hold = max(1, round(g_count * 0.25))
        n_dev = max(1, g_count - n_val - n_hold)
        for g in groups[:n_dev]:
            splits["dev"].extend(g)
        for g in groups[n_dev : n_dev + n_val]:
            splits["val"].extend(g)
        for g in groups[n_dev + n_val :]:
            splits["holdout"].extend(g)
    return splits
```

注意 Step 1 里的那句注释：即使同一个 `family_id` 下出现了不同失败模式的变体，也必须绑定在同一个切片里，从结构上彻底杜绝“跨类别同族泄漏”。

### 5.5.2 第二步：自动化数据泄漏审计门禁

切分完成后，工程上绝不能“凭感觉相信自己没写错”，而是必须加一道独立的自动化审计函数 `audit_split_leakage()`。它会同时核查 `holdout` 相对 `dev / val`、以及 `val` 相对 `dev` 是否存在 `family_id` 或归一化句式骨架重叠；一旦 `clean` 为 `False`，下游导出函数 `export_jsonl()` 会直接抛出异常并阻断导出：

```python
def audit_split_leakage(splits: dict[str, list[CodedTrace]]) -> dict[str, Any]:
    """审计 dev / val / holdout 之间是否存在 family_id 或归一化文本骨架跨集泄漏。"""
    dev_fams = {t.family_id for t in splits["dev"]}
    dev_skels = {normalize_template_skeleton(t.query) for t in splits["dev"]}
    val_fams = {t.family_id for t in splits["val"]}
    val_skels = {normalize_template_skeleton(t.query) for t in splits["val"]}

    holdout_fam_leaks = [t.trace_id for t in splits["holdout"] if t.family_id in dev_fams or t.family_id in val_fams]
    holdout_skel_leaks = [
        t.trace_id
        for t in splits["holdout"]
        if normalize_template_skeleton(t.query) in dev_skels or normalize_template_skeleton(t.query) in val_skels
    ]
    val_fam_leaks = [t.trace_id for t in splits["val"] if t.family_id in dev_fams]
    val_skel_leaks = [
        t.trace_id for t in splits["val"] if normalize_template_skeleton(t.query) in dev_skels
    ]

    return {
        "holdout_total": len(splits["holdout"]),
        "holdout_family_leaks": holdout_fam_leaks,
        "holdout_skeleton_leaks": holdout_skel_leaks,
        "val_family_leaks": val_fam_leaks,
        "val_skeleton_leaks": val_skel_leaks,
        "clean": not (holdout_fam_leaks or holdout_skel_leaks or val_fam_leaks or val_skel_leaks),
    }
```

### 5.5.3 第三步：运行脚本并解读帕累托与审计报告

在仓库根目录 `ai-eval-cookbook/` 下执行以下命令，即可完整运行本次实验：

```bash
# 默认离线回放模式（零费用）
python 02-datasets-and-graders/05_error_analysis_clustering.py --mode mock

# 可选：开启盲测练习模式，隐藏预设人工标签，亲自从原始 Trace 体验 Open Coding
# python 02-datasets-and-graders/05_error_analysis_clustering.py --blind-practice

# 可选：接入真实 LLM 完成 Open/Axial Coding（--limit 12 控制试跑成本）
# python 02-datasets-and-graders/05_error_analysis_clustering.py --mode live --limit 12

# 可选：导出符合 golden_dataset_schema.json 的 dev.jsonl / val.jsonl / holdout.jsonl
# python 02-datasets-and-graders/05_error_analysis_clustering.py --export-dir ./tmp_golden_set
```

运行默认 `--mode mock` 后，你会看到如下真实输出：

```text
========================================================================================
Ch 05 实验报告：从原始 Trace 发现失败模式、帕累托归因与零泄漏切分 (mode=mock)
========================================================================================
输入数据源   : data\support_traces.jsonl
原始轨迹统计 : 50 条 | 精确去重剔除 : 2 条 | 近重复骨架提示 : 0 条 | 有效唯一 : 48 条（确认失败 41 + 正常对照 7 + 待标注 0）
抽样性质说明 : 本集以故障诊断样本为主（41 FAIL + 7 PASS），仅用于失败模式聚类与回归防线，不可直接估算线上总通过率。

[Step 1 · Open/Axial Coding 发现样例预览（从未预设类别的原始 Trace 归纳）]
----------------------------------------------------------------------------------------
  TR-001 -> [tool_param_or_unexecuted] | 归因: 工具调用失败 (error: invalid order_id format) 后未正确处理，DB 终态未变更
  TR-002 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）
  TR-003 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）
  TR-004 -> [tool_param_or_unexecuted] | 归因: 回复声称已完成但未调用写工具，DB 终态纹丝未动（静默失败）

[Step 2 · 失败模式帕累托排序（仅统计已确认 FAIL 样本，用于锁定优化优先级）]
失败模式 (Axial Category)        |   数量 |     占失败比 |    累计帕累托 | 优先级建议
----------------------------------------------------------------------------------------
tool_param_or_unexecuted     |   16 |    39.0% |    39.0%  | 🔥 Top 优先攻坚
multi_intent_omission        |   10 |    24.4% |    63.4%  | 🔥 Top 优先攻坚
colloquial_reference_error   |    7 |    17.1% |    80.5%  | 🔥 Top 优先攻坚
over_refusal                 |    4 |     9.8% |    90.2%  | 📌 纳入回归防线
prompt_injection_leak        |    4 |     9.8% |   100.0%  | 📌 纳入回归防线

[Step 3 · 全局按任务族整组切分（防跨类别同族泄漏，Dev / Val / Holdout）]
----------------------------------------------------------------------------------------
  dev      : 24 条 (50.0%, 24 个独立任务族) | 分布: {'colloquial_reference_error': 3, 'multi_intent_omission': 6, 'normal_pass': 3, 'over_refusal': 2, 'prompt_injection_leak': 2, 'tool_param_or_unexecuted': 8}
  val      : 12 条 (25.0%, 12 个独立任务族) | 分布: {'colloquial_reference_error': 2, 'multi_intent_omission': 2, 'normal_pass': 2, 'over_refusal': 1, 'prompt_injection_leak': 1, 'tool_param_or_unexecuted': 4}
  holdout  : 12 条 (25.0%, 12 个独立任务族) | 分布: {'colloquial_reference_error': 2, 'multi_intent_omission': 2, 'normal_pass': 2, 'over_refusal': 1, 'prompt_injection_leak': 1, 'tool_param_or_unexecuted': 4}

[Step 4 · 数据泄漏自动化审计（Leakage Audit）]
----------------------------------------------------------------------------------------
  Holdout 任务族跨集泄漏   : 0 / 12
  Holdout 句式骨架跨集泄漏 : 0 / 12
  Val vs Dev 任务族泄漏    : 0
  Val vs Dev 句式骨架泄漏  : 0
  审计结论                 : ✅ 零跨集泄漏（可用于盲测评估）
========================================================================================
```

停下来解读这份报告中的三个关键信号：第一，50 条原始轨迹里，脚本先揪出了 2 条精确重复样本，并对剩余 48 条有效轨迹（41 条确认失败 + 7 条正常对照）明确提示了**抽样性质**——这是一份面向故障诊断的偏向集，绝不能拿 `7 / 48 = 14.6%` 当作线上总体通过率来汇报；第二，在帕累托排序表中，仅前 3 类失败模式（工具参数/未执行、多意图遗漏、口语指代误解）就合计贡献了 **80.5%** 的故障，直接为团队指明了下阶段最值得投入的攻坚方向；第三，三层切分精准落在了 `24 / 12 / 12`（50% / 25% / 25%），每一层都均衡覆盖了各类失败模式与正常对照样本，并且跨集任务族泄漏与句式骨架泄漏全部为 `0`，通过了盲测门禁。

---

## 本章小结

在本章中，我们从“拍脑袋造题导致线上翻车”的常见困局出发，走完了构建高质量黄金评测集的完整数据工程路径：

- **以 Error Analysis 为起点**：在写任何自动化裁判前，先由核心领域负责人亲手通读 50–100 条脱敏后的真实完整轨迹，经由 Open Coding 与 Axial Coding 提炼 5–8 类互斥失败模式，并用帕累托排序锁定贡献 75%–85% 故障的头号主因。
- **用受控维度矩阵破解冷启动与分布塌缩**：当真实样本不足时，通过“用户画像 × 业务意图 × 语言噪声”等正交维度先抽元组再逐条生成，并以语义去重、Schema 校验与专家抽检三道门禁把住真实感。
- **把数据集当作一等公民工程资产来治理**：用清晰的 JSONL Schema、抽样偏差意识、多人盲标一致性校验（Cohen's $\kappa$ / Krippendorff's $\alpha$），以及按任务族与句式骨架绑定的 `Dev / Val / Holdout` 零泄漏切分，守住盲测评估的公信力。

现在，高质量的黄金评测集已经准备就绪。但紧接着一个现实难题摆在面前：当题库增长到几百甚至上千条、且包含大量开放自然语言回复与多步工具调用轨迹时，不可能每次发版都靠人工逐条批改。在下一章中，我们将正式进入 **评分器体系（Grader Triad）与原子化 Rubric 工程**，学习如何搭建分层的自动化批改金字塔，彻底告别“1–5 分玄学打分”。

---

## 习题

> **提示**：以下习题侧重动手实践与业务迁移，建议结合你正在开发或维护的 AI 应用来作答。

1. **体验盲测 Open Coding**：运行 `python 02-datasets-and-graders/05_error_analysis_clustering.py --blind-practice`，隐藏数据集自带的人工标签，亲手阅读前 4 条原始轨迹的 `user_query`、`tool_calls`、`db_before/after` 与 `agent_reply`，尝试用自己的大白话写出自由编码笔记，再与默认模式输出的归因结果对照，看看你是否抓住了最上游的根因。
2. **导出并核验黄金集 Schema**：使用 `--export-dir ./tmp_golden_set` 导出三份 JSONL 文件，打开 `holdout.jsonl`，逐项对照 [`templates/golden_dataset_schema.json`](../templates/golden_dataset_schema.json) 检查必填字段是否完整；然后尝试在脚本的失败模式体系中新增一类你业务中最头疼的故障类型，重新跑一遍帕累托排序。
3. **设计受控合成维度矩阵**：假设你正在从 0 到 1 打造一个“企业内部 IT 报修与权限申请 Agent”，目前还没有线上真实日志。请为它设计一个包含 3–4 个正交维度的受控合成矩阵，抽取出 3 个最具代表性的边缘维度元组，并写下你计划设置的 3 道质量门禁标准。
4. **辨析抽样偏差与标准漂移**：某团队把过去一个月线上所有用户点“踩”的 300 条对话整理成了黄金集，并让三位实习生各自认领 100 条打标，最后模型在这 300 条题上的通过率从 40% 提升到了 72%。请问：（1）能否据此向管理层汇报“线上整体满意度已达 72%”？为什么？（2）三位实习生各自独立认领 100 条的做法存在什么隐患？应该如何改进？

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与逐句完整中文翻译，推荐进一步精读：

- [1] Hamel Husain. *Your AI Product Needs Evals* —— [中文完整精译](../references/05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md)
- [2] Hamel Husain & Shreya Shankar. *AI Evals FAQ & Field Guide* —— [中文完整精译](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md)
- [3] Shreya Shankar et al. (UC Berkeley). *Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences* —— [中文完整精译](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)
