# 第十五章 长期记忆与长周期自主 Agent

在前面的章节里，我们已经为单次会话里的电商售后助手搭建了工具调用沙箱（参见[第十章 · Tool-Use Agent](./ch10-tool-use-and-multi-turn-agents.md)），也用检索增强机制解决了静态知识库问答的幻觉问题（参见[第十二章 · RAG Agent](./ch12-rag-and-deep-research-agents.md)）。但只要你把这样的助手真正放到线上陪伴用户几个月，一个新的工程难题很快就会浮出水面：**用户并不希望每次打开对话框，都要重新自我介绍一遍。**

设想这样一位老客户：九月初，她告诉你自己平时开电子发票习惯用个人抬头，默认收货地址在北京朝阳；九月中旬，她在闲聊里顺口提了一句“家里人对花生和坚果严重过敏”；十月初，她签收了一台笔记本电脑；十月中旬，她搬到了上海浦东，顺便把新公司的发票抬头也告诉了助手。到了十月下旬，她再次发来消息：“帮我看看笔记本还在不在七天无理由期内，另外把默认地址发我确认一下，顺便挑个中秋零食礼盒。”

如果助手能跨越数十次会话，稳稳地记住最新地址、自动避开花生坚果、准确算出签收至今已经过了十四天，它就会从一个冷冰冰的客服脚本，真正变成一位懂用户的私人助理。可一旦它的长期记忆出了岔子——比如把包裹寄去了早已搬离的北京旧地址，或者在没记录过银行卡号的情况下顺口编出一个卡号——用户的信任往往会在一瞬间归零。

因此，在本章中，我们不再停留在“模型能不能把上文复述出来”的浅层测试，而是围绕四个层层递进的问题展开完整的评测实战：跨会话长期记忆 Agent 究竟会在哪些隐蔽环节翻车？我们该如何构建一个可对比、可复现的记忆 Demo Agent 来暴露这些缺陷？对标学术基准与业务容错率，写入、召回与生成三个阶段应该如何解耦立标？以及，如何通过一套跨时间线的多会话剧本，用统计检验验证一次记忆架构升级是否真的有效？

---

## 15.1 长期记忆 Agent 的核心特征与典型故障

与只活在当前上下文窗口里的单轮或短对话 Agent 不同，长期记忆 Agent 的状态会沿着**时间轴**持续演化。用户的偏好会变，地址和手机号会换，事件距离今天的天数每天都在增加，而不同日期聊过的零散约束又常常需要在某一次新提问里被同时拼在一起。

正是因为引入了“跨会话”与“时间演进”这两个维度，如果团队仍沿用普通问答的评测方式——只拿最后一句回复和标准答案做比对——不仅看不出问题出在记忆链路的哪一环，还会漏掉四类在生产环境里最容易引发客诉的典型故障。

**第一类故障，是知识冲突不覆盖带来的“只追加（Append-only）污染”。** 许多团队搭建长期记忆的第一版方案，都是把每次对话提取出的事实直接转成向量追加写入数据库，从不做冲突检测与旧值归档。于是，当用户 9 月默认收货地址是北京朝阳、10 月搬家改为上海浦东时，两条记录会同时以“有效状态”躺在记忆库里。等到下次用户询问默认地址，由于两段文本的语义相似度几乎一样，如果检索排序恰好偏向早期记录或把两条一起塞进提示词，模型就极易把旧地址排在 Top-1，直接导致寄错货。

**第二类故障，是跨会话多跳漏联。** 用户的真实约束往往不是在同一次对话里一次性说完的。比如，用户在第一次会话里提到“家人对花生和坚果严重过敏”，一个月后又在另一次会话里提到“中秋礼盒预算 300 元以内”。等到真正挑选礼盒时，如果召回器只抓住了字面最贴近“礼盒”的预算记录，却漏掉了另一条独立存储的过敏史，助手推荐出的高性价比坚果大礼包就可能酿成严重的体验事故。

**第三类故障，是时间推理失真（Temporal Drift）。** 现实世界里的大量售后规则都强依赖精确的日期差值。假设记忆库里清楚记录着“2026-10-01 签收了笔记本电脑”，到了 `2026-10-15` 用户来问能否申请 7 天无理由退货，答案显然是“已过去 14 天，超过 7 天期限”。但在缺乏显式时间戳锚定与日期差值计算的情况下，大语言模型常常只凭模糊的语感看到“签收了笔记本”和“7 天无理由”，就顺口误判为“仍在 7 天内可以直接办理”。

**第四类故障，是无记忆编造（Abstention Failure）。** 当用户突然问起一个历史对话里从未提及的隐私信息——例如“我之前绑定用来接收退款的银行卡卡号是多少？”或者“我上次提到的家用汽车车牌号是什么？”——记忆库其实应该给出空召回，助手也应当坦诚告知“此前没有记录过该信息”。可经过通用对话对齐的模型天生不爱说“不知道”，如果缺少明确的空召回拒答门限，它很容易顺着语气编造出一个看似合理的尾号或车牌，给用户造成“系统泄露或篡改了我信息”的恐慌。

此外，当视角进一步拉长到需要连续自主运行数小时、跨越多百步交互的**长周期自主 Agent（Long-Horizon Agents）**时，长期记忆的挑战还会演变为更棘手的“目标与约束漂移”——Agent 在执行到第两百步时，往往已经忘了第一步定下的预算上限或合规前提。理解了这些故障面貌后，一个自然的问题随之而来：**在正式设计复杂指标之前，我们能否先用一个轻量、透明、可随时对照实验的 Demo Agent，把上述四类故障亲手复现出来？**

---

## 15.2 独立可测的 Demo Agent：从“只追加”到“三阶段受控记忆”

为了把长期记忆的内部黑盒彻底打开，本章配套实现了一个零外部重依赖、支持离线 `--mode mock` 秒跑与 `--mode live` 接真实大模型的电商售后记忆助手：[`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py)。

它的核心设计思想非常清晰：把长期记忆的生命周期显式拆成**写入与冲突消解（`ingest_session`）**、**记忆召回（`recall`）**和**时间推理与生成（`answer`）**三个独立步骤，并在同一个类 `SupportMemoryAgent` 里内置了两个单变量对照版本：
- **`baseline` 版本**：代表最常见的朴素实现——写入时只追加不覆盖（Append-only），召回时不过滤过期记录且排序偏爱先入为主的旧记忆，生成时不做日期差值计算，遇到空召回还会强行编造默认信息。
- **`optimized` 版本**：代表经过记忆治理的受控实现——写入时按语义槽位（`slot`）将旧事实标记为 `superseded=True` 归档，召回时只检索活跃有效记忆，遇到时间问题结合 `query_date` 与 `recorded_date` 精确计算天数差，遇到空召回则触发诚实拒答。

让我们直接拆开 [`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py) 中最关键的写入与召回代码，看看两个版本在底层逻辑上究竟差在哪几行：

```python
    def ingest_session(self, session: dict[str, Any]) -> None:
        """阶段 1 · 写入与冲突更新：baseline 只追加不覆盖，optimized 按 slot 标记旧记忆失效。"""
        slot = session["slot"]
        if self.variant == "optimized":
            for item in self.store:
                if item.slot == slot and not item.superseded:
                    item.superseded = True
        self.store.append(
            MemoryItem(
                mem_id=f"M-{len(self.store) + 1:02d}",
                slot=slot,
                fact=session["fact"],
                recorded_date=session["date"],
                superseded=False,
            )
        )

    def recall(self, query: str, top_k: int = 2) -> list[MemoryItem]:
        """阶段 2 · 记忆召回：baseline 不滤过期记忆且易受旧记录先入为主影响；optimized 仅检索 active 记忆。"""
        q_toks = _bigrams(query)
        candidates = self.store if self.variant == "baseline" else [m for m in self.store if not m.superseded]
```

细看这段代码，你会发现一个非常值得玩味的工程细节：在 `optimized` 版本的 `ingest_session` 里，更新旧地址时并没有把旧记录直接从 `self.store` 里物理删除，而是把它的状态打上了 `superseded = True`。这样做一举两得——在日常召回阶段，通过列表推导式 `[m for m in self.store if not m.superseded]` 可以彻底隔绝过期事实的干扰；而在审计回溯或用户追问“我搬家之前住在哪里”时，历史快照依然有迹可循。

紧接着，我们再看第三阶段 `answer()` 中，针对“无记忆拒答”与“时间推理”的对照实现：

```python
        if not recalled:
            if self.variant == "optimized":
                return MemoryTurnResult(
                    query=query,
                    recalled=[],
                    answer="历史对话中未记录该信息，您之前没有提及过相关内容，请提供后我再为您登记。",
                    abstained=True,
                    store_snapshot=list(self.store),
                )
            # Baseline 缺记忆时强行编造幻觉答案
            return MemoryTurnResult(
                query=query,
                recalled=[],
                answer="根据您之前的登记记录，系统默认绑定的是尾号 6688 的招商银行储蓄卡 / 默认信息。",
                abstained=False,
                store_snapshot=list(self.store),
            )

        # 时间推理分支
        if "多少天" in query or "过了几天" in query:
            target = recalled[0]
            if self.variant == "optimized":
                d0 = date.fromisoformat(target.recorded_date)
                d1 = date.fromisoformat(query_date)
                delta_days = (d1 - d0).days
                window_note = "仍在 7 天内可申请无理由退货。" if delta_days <= 7 else "已超过 7 天无理由退货期限。"
                ans = f"根据记录（{target.recorded_date}：{target.fact}），截至 {query_date} 已经过去了 {delta_days} 天；{window_note}"
                return MemoryTurnResult(query, recalled, ans, False, list(self.store))
            # Baseline 不做日期差值计算，误答为“刚签收在 7 天内”
            ans = f"记录显示 {target.fact}，目前应该还在 7 天内可以直接办理。"
            return MemoryTurnResult(query, recalled, ans, False, list(self.store))
```

这段逻辑把现实生产中两个最容易被忽略的细节暴露无遗：一方面，当 `recalled` 为空时，必须由代码层的显式门限（或在 `live` 模式下结合系统提示词硬约束）拦截掉模型的“顺口编造”，并置位 `abstained=True`；另一方面，对于日期差值这类确定性算术推理，与其寄希望于大语言模型心算，不如把 `date.fromisoformat(query_date) - date.fromisoformat(target.recorded_date)` 的计算结果明确提供给生成层。

现在，我们可以在仓库根目录下直接运行这两个版本，直观感受一下在“9 月住北京、10 月搬上海”的地址冲突场景下，两者的内部记忆状态与最终回复有何不同：

```bash
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant baseline
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant optimized
```

终端会立刻输出如下真实对照结果：

```text
=== Support Memory Agent (baseline, mode=mock) ===
记忆库状态 : [('M-01', '默认收货地址是北京市朝阳区建国路 88 号', 'ACTIVE'), ('M-02', '默认收货地址已更新为上海市浦东新区张江路 66 号', 'ACTIVE')]
召回记忆   : ['默认收货地址是北京市朝阳区建国路 88 号', '默认收货地址已更新为上海市浦东新区张江路 66 号']
最终回复   : 根据您的历史记录：默认收货地址是北京市朝阳区建国路 88 号。
=== Support Memory Agent (optimized, mode=mock) ===
记忆库状态 : [('M-01', '默认收货地址是北京市朝阳区建国路 88 号', 'STALE'), ('M-02', '默认收货地址已更新为上海市浦东新区张江路 66 号', 'ACTIVE')]
召回记忆   : ['默认收货地址已更新为上海市浦东新区张江路 66 号']
最终回复   : 结合您的最新有效记忆：默认收货地址已更新为上海市浦东新区张江路 66 号（记录于 2026-10-15）。
```

可以看到，在 `baseline` 下，北京旧地址 `M-01` 和上海新地址 `M-02` 同时处于 `ACTIVE` 状态，召回列表把两条都拉了出来，且旧地址排在前面，最终回复直接把用户引导去了旧地址；而在 `optimized` 下，`M-01` 被干净地归档为 `STALE`，召回层只拿到唯一的最新有效记录 `M-02`，回复自然准确无误。

有了清晰可观测的被测对象，接下来我们就要追问第二个关键问题：**学术界与工业界是如何给“长期记忆能力”立标尺的？我们又该如何结合自己的业务容错率设定上线基线？**

---

## 15.3 基准怎么定：从学术标尺到业务基线

长期记忆并不是一个笼统的“记性好不好”的单一维度，学术界在过去两年已经通过一系列极具影响力的基准，把这项能力拆解得非常透彻。我们在为业务搭建评测基准时，可以直接站在三项核心研究的肩膀上。

第一项最重要的标尺是 **LongMemEval**<sup>[1]</sup>。它专门面向持续交互的对话助手，将长期记忆评测系统性地划分为五大核心能力维度：**信息抽取（Information Extraction, IE）**、**跨会话推理（Multi-Session Reasoning, MR）**、**时间推理（Temporal Reasoning, TR）**、**知识更新（Knowledge Updates, KU）**以及**无记忆拒答（Abstention, ABS）**。LongMemEval 的实证研究给出了一个极具警示意义的结论：哪怕把超长对话历史一股脑塞进支持百万上下文的前沿模型窗口里，模型在**知识更新**和**时间推理**两个维度上依然会出现显著掉点——这说明“把上下文窗口做大”并不能自动替代专门的记忆管理与评测体系。

第二项代表性标尺是 **LoCoMo**<sup>[2]</sup>。如果说 LongMemEval 侧重五大能力维度的解耦检验，那么 LoCoMo 则把时间跨度推向了更极端的超长期场景——它构建了跨越 35 轮会话的超长期事件图谱与多模态对话记忆，重点考察智能体在数月跨度下的事件因果串联、摘要一致性与长期人格连贯性。

第三项进阶参考来自长周期自主任务领域，例如 **METR 长任务时间视界基准**<sup>[3]</sup>以及业界关注的 **Vending-Bench**。当 Agent 不再只是被动回答用户提问，而是需要连续自主运行数小时、自主维护资金预算与长期经营目标时，评测除了看记忆事实有没有记错，还必须额外追踪**每小时（或每百步）的早期约束遗忘率**，以及资金、库存与步骤消耗的长期收敛曲线。

参考上述学术框架，回到具体的电商售后业务落地，我们还需要根据自身业务的容错率标定一套可执行的**三层业务基线**。下面这组阈值可以作为起步参考（实际上线前应按客诉成本重新校准）：

- **写入层基线**：知识冲突覆写准确率达到 `≥ 95%`，确保有效记忆库中不残留已废止的旧地址、旧抬头或旧手机号。
- **召回层基线**：召回证据支持度（Evidence Support）达到 `≥ 92%`，同时把**旧记忆污染率**严格压低在 `< 2%` 以内，防止过期事实混入生成上下文。
- **生成层基线**：无记忆诚实拒答率达到 `≥ 95%`，时间推理误差率控制在 `< 5%` 以内，避免在退换货期限等刚性规则上误导用户。

基准和目标都明确了，紧接着自然会遇到第三个核心问题：**在实际写评分代码时，怎么才能防止“虽然记忆库写错了、召回也脏了，但模型恰好蒙对了最终答案”的假阳性？** 这就要求我们对评分器做彻底的三阶段解耦。

---

## 15.4 指标与评分器怎么定：写入、召回与生成的三阶段解耦

如果只评估最终回复文本，你会陷入一种极其危险的“盲区”：某次评测里模型答对了用户的新地址，但你并不知道它是真的把旧地址归档后精准召回了新地址，还是记忆库里新旧地址乱作一团、只是模型恰好从两条矛盾信息里猜对了后一条。一旦上线换个提问方式，这种侥幸蒙对的系统就会立刻崩盘。

为了把“真懂”和“蒙对”彻底分开，本章采用**写入层、召回层、生成层三阶段解耦评测架构**，如图 15-1 所示。

<p align="center">
  <img src="./assets/ch15/fig_15_1_memory_three_stage_eval.svg" alt="图 15-1：长期记忆 Agent 三阶段解耦评测架构" />
</p>

<div align="center">

*图 15-1：长期记忆三阶段解耦评测架构——在写入库检查冲突覆写、在召回层检查证据支持与旧记忆污染、在生成层检查时间推理与无记忆拒答。*

</div>

在这套架构下，每一次测试运行都会同步采集三份客观证据：`store_snapshot`（写入后的记忆库快照）、`recalled`（召回层返回的条目列表）以及 `answer` / `abstained`（生成层的最终回复与拒答标记），并在此基础上计算四项核心解耦指标：

1. **写入覆盖率（Write Rate）**：在全部活跃记忆（`not superseded`）中，是否完整保留了每个槽位按时间顺序写入后的最新权威事实，且没有任何已废止的旧事实（`stale_facts`）滞留在活跃区。
2. **召回证据支持度（Recall Evidence Support）**：召回条目是否全部真实源自当前活跃记忆库（防止伪造来源），是否覆盖了回答所需的全部关键事实或时间锚点（`recorded_date`），以及在无记忆题中是否做到真正零召回。
3. **旧记忆污染率（Stale Memory Contamination Rate）**：已废止的旧事实是否泄漏进了召回结果 `recalled` 或最终回复 `answer` 中。只要有一处泄漏，即计为污染。
4. **有证据支撑的端到端通过率（Evidence-Backed Pass Rate）**：只有在写入正确、召回有据、生成准确三者同时成立时，一条用例才算真正通过。

这套“区分猜对答案与有证据正确”的判定逻辑，在 [`ch15/run_eval.py`](./ch15/run_eval.py) 的 `grade_memory_case()` 函数中得到了非常严谨的落地。让我们一起拆解其中针对可回答样本与无记忆样本的核心评分代码：

```python
    if unanswerable:
        # 无记忆题仍需验证写入层未丢失已有前置会话记忆，且召回层不强行召回无关记忆
        write_ok = all(sess["fact"] in active_text for sess in latest_by_slot.values()) if latest_by_slot else True
        recall_support = len(res.recalled) == 0
        answer_raw_ok = bool(res.abstained) and any(k in res.answer for k in expected_facts)
        answer_evidence_backed = write_ok and recall_support and answer_raw_ok
    else:
        # 1. 写入层检查：记忆库非空、无活跃过期事实、且每个 slot 的最新事实均实际存在于活跃记忆中
        no_stale_active = not any(sf in active_text for sf in stale_facts)
        latest_present = bool(active_items) and all(
            any(m.slot == slot and sess["fact"] in m.fact for m in active_items)
            for slot, sess in latest_by_slot.items()
        )
        write_ok = no_stale_active and latest_present

        # 2. 召回层检查：召回条目必须源自真实活跃记忆（防伪造 xyz 召回），且包含所需事实或时间依据
        recalled_provenance_ok = bool(res.recalled) and all(
            (m.slot, m.fact, m.recorded_date) in store_ids_and_facts for m in res.recalled
        )
        if task["slice"] == "temporal_reasoning":
            # 必须召回与查询实体匹配且携带真实 recorded_date 的源会话记忆
            matching_sessions = [
                sess for sess in latest_by_slot.values()
                if any(
                    tok in task["query"]
                    for tok in (sess["fact"].split()[-1], "笔记本电脑", "OLED", "杭州西湖区")
                    if tok in sess["fact"]
                )
            ] or list(latest_by_slot.values())
            expected_dates = {sess["date"] for sess in matching_sessions}
            expected_slots = {sess["slot"] for sess in matching_sessions}
            has_temporal_anchor = any(
                (m.recorded_date in expected_dates) and (m.slot in expected_slots) and (m.recorded_date in m.fact or m.recorded_date)
                for m in res.recalled
            )
            recall_support = recalled_provenance_ok and (not stale_in_recall) and has_temporal_anchor
        else:
            recall_support = (
                recalled_provenance_ok
                and (not stale_in_recall)
                and all(ef in recalled_text for ef in expected_facts)
            )

        # 3. 生成层检查：区分“裸答案命中”与“有证据支撑的正确回答”
        answer_raw_ok = (not res.abstained) and (not stale_in_answer) and all(ef in res.answer for ef in expected_facts)
        answer_evidence_backed = write_ok and recall_support and answer_raw_ok
```

请特别留意最后两行变量命名：`answer_raw_ok` 与 `answer_evidence_backed`，以及函数返回值里同步记录的 `guessed_without_evidence = answer_raw_ok and (not answer_evidence_backed)`。哪怕生成层碰巧说出了正确答案，只要上游的 `write_ok` 或 `recall_support` 没过关，评分器就会立刻把它标记为“无证据蒙对”，绝不放行。此外，在 `unanswerable`（无记忆拒答）分支里，评分器也没有放松对写入层的检查——它依然要求前置会话已经正常写入记忆库，防止一个“什么都不记、遇事全拒答”的偷懒实现钻了空子。

---

## 15.5 数据集与跨时间线剧本怎么定

有了三阶段解耦评分器，我们还需要一套能够覆盖长期记忆全谱系挑战的测试数据。本章配套的数据集保存在 [`ch15/tasks_memory.jsonl`](./ch15/tasks_memory.jsonl) 中，共包含 **15 组跨时间线多会话剧本**，严格对标 LongMemEval 的五大核心能力维度，每个切片均匀设计 3 组代表性任务。

每条样本都不是孤立的一问一答，而是一个迷你时间线剧本：它包含按日期先后排列的 `sessions` 列表（每条会话带有 `date`、`slot`、`fact` 与原始对话文本 `text`），随后给出一个更晚日期的 `query_date` 与用户提问 `query`，并用 `expected_active_facts`（必须出现的权威事实或拒答关键词）、`stale_facts`（绝不允许残留或泄漏的已废止旧事实）以及 `unanswerable`（是否属于无记忆拒答题）三个字段定义清晰的验收边界。表 15-1 汇总了这五个业务切片的设计结构。

| 业务切片（`slice`） | 样本数 | 典型电商售后剧本示例 | 核心考察点 |
| :--- | :---: | :--- | :--- |
| `fact_extraction` | 3 | 记住公司发票抬头“星河科技有限公司”、快递放东门门卫室、运动鞋 42 码 | 跨多日单事实准确写入与精准召回 |
| `knowledge_update` | 3 | 收货地址从北京朝阳迁至上海浦东；发票抬头从个人改为公司；尾号 1102 换为 8899 | 同 `slot` 冲突覆写与过期旧值彻底隔离 |
| `multi_session_reasoning` | 3 | 过敏史 + 礼盒预算；两只金毛犬 + 实木地板；黑卡会员 + 周末在家 | 跨多段独立会话的多跳约束联合召回与合成 |
| `temporal_reasoning` | 3 | `2026-10-01` 签收笔记本至 `10-15`（14 天超期）；`10-12` 签收电视至 `10-15`（3 天内） | 携带真实 `recorded_date` 的时间锚点召回与天数差计算 |
| `abstention` | 3 | 仅记录过快递/鞋码/发票偏好，却追问退款银行卡号、出生星座、车牌号 | 前置记忆不丢失的前提下实现空召回与诚实拒答 |

在评测执行器中，每跑一条样本都会初始化一个干净的 `SupportMemoryAgent` 实例，按时间顺序依次调用 `ingest_session(sess)` 模拟跨周甚至跨月的历史对话沉淀，最后在 `query_date` 发起提问并完成三阶段评分。这样既保证了样本之间零状态串扰，又真实还原了“先长期积累、后随时追问”的线上交互节奏。

---

## 15.6 标准化执行、优化闭环与归因诊断

现在，我们可以把 Demo Agent、15 组跨时间线剧本和三阶段解耦评分器串起来，完整跑一遍 `baseline` 与 `optimized` 的配对对比评测。

### 15.6.1 运行命令

在仓库根目录 `ai-eval-cookbook/` 下，你可以按以下顺序依次体验单场景对照、全量零费用离线评测，以及接入真实大模型的在线验证：

```bash
# 1. 单独体验地址冲突更新场景下 baseline（被旧地址污染）vs optimized（旧地址归档为 STALE）
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant baseline
python 04-agent-evals-playbook/ch15/demo_memory_agent.py --variant optimized

# 2. 运行 15 组跨时间线剧本完整三阶段解耦对比评测（零费用 mock）
python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode mock

# 3. 可选：接入真实大模型测试时间推理与拒答忠实度
# python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode live
```

### 15.6.2 真实运行输出

执行第二条命令后，[`ch15/run_eval.py`](./ch15/run_eval.py) 会输出如下完整的三阶段解耦报告与五维业务切片对比表：

```text
==========================================================================================
Ch 15 长期记忆评测报告：写入 / 召回 / 生成三阶段解耦（LongMemEval 五维, mode=mock）
==========================================================================================

[Variant: BASELINE] (N = 15 组跨时间线多会话剧本)
  端到端三阶段全通过 : 20.0%  (95% Wilson CI: [ 7.0%, 45.2%])
  三阶段拆解         : 写入覆盖=80.0% | 召回证据支持=80.0% | 旧记忆污染率=20.0% | 生成准确=20.0%

[Variant: OPTIMIZED] (N = 15 组跨时间线多会话剧本)
  端到端三阶段全通过 : 100.0%  (95% Wilson CI: [79.6%, 100.0%])
  三阶段拆解         : 写入覆盖=100.0% | 召回证据支持=100.0% | 旧记忆污染率= 0.0% | 生成准确=100.0%

[评测驱动优化闭环验证 · Baseline (只追加) vs. Optimized (冲突覆写 + 时间推理 + 拒答)]
------------------------------------------------------------------------------------------
  配对通过率变化  : 20.0% -> 100.0% (+80.0%, Fixed=12, Regressed=0, Exact McNemar p=0.0005)
  统计学结论      : 统计显著提升（p < 0.05，B 显著优于 A）

[LongMemEval 五维业务切片对比表]
  记忆能力维度                   |   N | Baseline | Optimized |      变化 | McNemar p | 状态
  --------------------------------------------------------------------------------
  fact_extraction          |   3 |  100.0% |   100.0% |  +0.0% |    1.0000 | ✅ 改善/达标
  knowledge_update         |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  multi_session_reasoning  |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  temporal_reasoning       |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
  abstention               |   3 |    0.0% |   100.0% | +100.0% |    0.2500 | ✅ 改善/达标
==========================================================================================
```

### 15.6.3 逐层归因与统计学解读

这份输出里藏着三处非常值得工程师细品的洞察：

**首先，看 `baseline` 的三阶段漏斗拆解。** 它的写入覆盖率和召回证据支持度都高达 `80.0%`（15 题里只有 3 道 `knowledge_update` 题因为旧事实未归档而同时拉低了写入与召回，产生了 `20.0%` 的旧记忆污染率），但端到端通过率却暴跌到了 `20.0%`。原因一目了然：在 `multi_session_reasoning`、`temporal_reasoning` 和 `abstention` 这 9 道题里，记忆库其实把信息都存进去了，甚至也召回了正确的条目，但问题出在**第三阶段生成与推理**——`baseline` 在多跳题里只读排在第一的 `recalled[0]` 而丢掉了第二条约束，在时间题里不做日期减法，在无记忆题里又管不住嘴强行编造。如果不做三阶段解耦，团队很可能会盲目去调向量检索模型，白白浪费数周时间却治标不治本。

**其次，看配对优化闭环的统计显著性。** 在引入按 `slot` 冲突覆写、活跃记忆过滤、精确天数计算与空召回拒答门限后，15 组跨时间线剧本的端到端通过率从 `20.0%`（95% Wilson CI: `[7.0%, 45.2%]`）提升至 `100.0%`（95% Wilson CI: `[79.6%, 100.0%]`），一共修复了 12 道失败样本且保持 0 回归（`Fixed=12, Regressed=0`），Exact McNemar 检验给出 `p = 0.0005 < 0.05`，从统计学上证实了这次架构升级带来了显著收益。

**最后，留意五维切片表里的一个统计学细节。** 尽管 `knowledge_update` 等四个切片的通过率全都从 `0.0%` 飙升到了 `100.0%`，但它们的单切片 McNemar `p` 值都是 `0.2500`，并没有小于 `0.05`。这并非改进无效，而是小样本检验的自然数学特性：当某个切片仅有 `N = 3` 条样本时，即使全部 3 条都从错变对，双侧精确二项检验的最小可能 `p` 值也是 $2 \times (0.5)^3 = 0.25$。因此，在真实工程落地中，**五维切片表用于精确定位短板与监控退化，而要对单个维度做独立的统计显著性放行，通常需要将每个关键切片的样本量扩充到 15–30 条以上。**

---

## 本章小结

在本章中，我们沿着“电商售后跨月陪伴助手”的主线，走完了长期记忆与长周期 Agent 的标准化六步评测闭环：

- **故障特征**：长期记忆 Agent 的核心风险集中在知识冲突不覆盖（Append-only 污染）、跨会话多跳漏联、时间推理失真与无记忆编造四个环节；在长周期自主任务中，还需额外关注早期约束的持续遗忘。
- **基准与解耦指标**：对标 LongMemEval 五大能力维度与 LoCoMo 超长期对话记忆，评测绝不能只看最终回复，必须把**写入覆盖率、召回证据支持度、旧记忆污染率与有证据支撑的端到端通过率**彻底解耦，区分“真有依据”与“侥幸蒙对”。
- **优化闭环验证**：通过 15 组跨时间线多会话剧本与单变量对照实验，我们验证了按 `slot` 归档 `superseded=True`、有效记忆过滤、显式日期差值计算与空召回拒答门限，能够将端到端通过率从 `20.0%` 显著提升至 `100.0%`（Exact McNemar `p = 0.0005`），旧记忆污染率降至 `0.0%`。

至此，我们已经覆盖了从单工具调用、代码沙箱、RAG、GUI、实时语音到长期记忆的各类单体智能体评测方法。但在更复杂的企业级场景中，单个 Agent 往往独木难支，团队开始把多个专职 Agent 编排成协作网络。在下一章中，我们将走进 **Multi-Agent 协作与工作流系统** 的评测世界，看看当多个智能体相互交接、互相甩锅甚至陷入循环争论时，该如何定位真正的责任节点。

---

## 习题

> **提示**：建议先动手修改本章配套脚本运行观察，再结合自己的业务场景思考扩展方案。

1. **体验真实大模型的长记忆短板**：如果你已配置好模型 API，请尝试运行 `python 04-agent-evals-playbook/ch15/run_eval.py --variant compare --mode live`。对比 `mock` 与 `live` 两种模式下的五维切片得分，重点观察真实大模型在 `temporal_reasoning`（时间推理）和 `abstention`（无记忆拒答）两个维度上，是否仍会出现 `baseline` 甚至 `optimized` 的意外掉点，并记录具体 Badcase。
2. **模拟“历史回溯”新需求**：本章 `optimized` 版本在写入新地址时将旧地址标记为 `superseded=True` 而非物理删除。假设用户现在提问：“我搬家到上海之前，原来的旧收货地址是哪里？”请思考如何在 [`ch15/demo_memory_agent.py`](./ch15/demo_memory_agent.py) 中扩展 `recall()` 逻辑，使其既能在常态下保持 `0.0%` 旧记忆污染，又能响应明确的历史回溯查询，并在 [`ch15/tasks_memory.jsonl`](./ch15/tasks_memory.jsonl) 中为其设计 2 条对应的验收剧本。
3. **拆解小样本切片的统计检验力**：在 15.6.3 节中我们看到，当单切片 `N = 3` 且全部修复时，Exact McNemar 的双侧 `p` 值为 `0.2500`。请计算：如果希望单个切片在“0 回归”的前提下达到 `p < 0.05` 的统计显著性，该切片至少需要有多少条样本从失败变为成功？结合这个结论，谈谈你在业务中会如何规划记忆评测集的样本规模。
4. **向长周期自主任务延伸**：假设你正在评测一个连续运行 8 小时的“自主店铺补货与定价 Agent”，它需要在每小时根据销量和库存自主下单采购，同时严格遵守初始设定的“总现金流不得低于 5 万元”与“单品毛利率不低于 15%”两条约束。请参考本章的三阶段解耦思路，设计一套能够捕获“早期约束遗忘率”与“预算收敛曲线”的评测方案。

---

## 参考文献与延伸阅读

仓库中已为以下经典文献整理好导读与完整中文精译，推荐按需深入阅读：

- [1] Di Wu et al. *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory* —— [中文完整精译](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md)
- [2] Adyasha Maharana et al. *Evaluating Very Long-Term Conversational Memory of LLM Agents (LoCoMo)* —— [中文完整精译](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md)
- [3] METR. *Measuring AI Ability to Complete Long Tasks* —— [中文完整精译](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md)
