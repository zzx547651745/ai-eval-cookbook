# 第十四章 实时语音与原生多模态交互 Agent

在前面的章节里，我们先后评测了会调用工具的客服助手、能读写代码的 CLI 工程师、擅长检索的深度研究智能体，以及能够操作图形界面的 GUI Agent。它们虽然形态各异，却共享一个隐蔽的前提：**交互发生在“回合制”的文本或视觉快照里**——用户输入一整段话，按下回车，系统思考几秒，再交出一份完整答复。

然而，当你把智能体接入电话热线、车载语音或实时音视频通话，进入**实时语音与原生多模态（Voice & Speech-to-Speech）**世界时，这套回合制假设会瞬间崩塌。

不妨先看一个在语音团队里反复上演的真实场景。某智能客服团队已经把文字版预约 Agent 打磨得相当成熟，于是顺理成章地给它接上了语音识别（ASR）和语音合成（TTS）。在安静的办公室里，工程师对着麦克风测了几十通标准预约——“帮我预约明天下午三点的牙科洗牙”“取消周六上午九点的车辆保养”——后台工具落库准确率高达 `100%`。大家信心满满地把系统推上了真实电话热线。

可真实通话流量一进来，客诉却像潮水一样涌来。用户的抱怨五花八门，而且几乎全都是纯文本测试里从未出现过的状况：说完话后电话那头死寂了一秒多，用户忍不住反复追问“喂？你在吗？”；用户刚看一眼日历停顿了大半秒（“帮我预约明天那个……”），系统就急匆匆地抢话，把最关键的时间和项目丢得一干二净；系统刚播报“已为您预约下午三点”，用户急忙插话“等等不对，改成下午四点吧”，语音助手却充耳不闻，自顾自把三点的单子提交了；在咖啡馆里打电话时，“周四上午十点的三号会议室”被噪声干扰成了“周死上午实点的山号会议室”，工具直接填错；更离谱的是，旁边同事或者电视机里飘过一句“帮我订五号会议室”，系统竟然也认真地替旁人把订单改了。

为什么实验室里 `100%` 准确的系统，一上热线就显得既迟钝又鲁莽？在本章中，我们将延续 [第一章至第七章](../02-datasets-and-graders/README.md) 建立的 Outcome 与 Transcript 分离思想、Wilson 置信区间与切片回归方法，沿着模块四统一的六步评测实战脉络，一起拆解四个核心问题：实时语音 Agent 究竟有哪些纯文本评测看不见的特有故障？如何在没有麦克风和语音专线的情况下，用毫秒级事件时间轴搭建可确定性回放的测试沙箱？怎样设计三层解耦的语音评分卡，把时延、抗噪与全双工体感同时管起来？以及，如何用配对统计检验验证一次全双工改造究竟带来了多少真实收益？

本章全部可运行代码与事件流数据集均位于 [`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py)、[`ch14/tasks_voice_sessions.jsonl`](./ch14/tasks_voice_sessions.jsonl) 与 [`ch14/run_eval.py`](./ch14/run_eval.py)，你可以边读原理边动手运行。

---

## 14.1 实时语音 Agent 的核心特征与五类典型故障

在动手搭建评测体系之前，我们需要先弄清楚：实时语音与原生多模态（Speech-to-Speech / Voice-to-Action）Agent，和普通的文字对话 Agent 到底差在哪里？

归纳起来，至少存在三个本质维度上的跃迁。第一是**强实时流式全双工**：在真实通话中，用户的声音输入和系统的语音播报是同时并行的，毫秒级的语音活动检测（VAD，Voice Activity Detection）端点判断，以及随时可中断的打断（Barge-in）状态机，共同决定了对话听起来“像不像真人”。第二是**声学前端误差的级联放大**：咖啡馆噪声、地方口音和弱网丢包会直接制造同音或近音错词，如果下游缺乏槽位纠偏，前端一两个字的识别偏差就会被放大为后台数据库的错误写入。第三是**时延与体感的悬崖效应**：在文字聊天框里多等 1 秒，用户大多毫无察觉；但在语音通话中，首音延迟（TTFA，Time-To-First-Audio）一旦越过 `1.2 秒` 的心理阈值，挂断率与反复确认率就会出现断崖式上升。

把开篇那场热线翻车事故拆解开来，其实正好对应了实时语音 Agent 最常见的五类特有故障，如表 14-1 所示。

| 故障类型 | 表现形态 | 典型危害 | 为什么纯文本/离线单轮测试难发现 |
| :--- | :--- | :--- | :--- |
| **首音延迟死寂（High TTFA）** | 非流式串行等待导致 TTFA P95 `> 1.2s` | 用户误以为掉线，反复“喂？”破坏轮次同步 | 纯文本测试只看答案对错，不约束流式首音时延 |
| **长停顿误抢答（Premature Cut-in）** | 固定短 VAD（如 500ms）在用户犹豫停顿时强行截断 | 丢失后半句核心槽位，预约失败且体验极差 | 文本输入天然是一整句提交，不存在句中停顿 |
| **打断不停播（Barge-in 失效）** | 用户插话改口时 TTS 未在 `< 250ms` 内停播并丢弃旧意图 | 后台误提交已被用户否决的旧预约 | 文本评测缺乏并发双工时间轴 |
| **带噪同音槽位失真** | 低信噪比（SNR）下“周四/三号/十点”转成“周死/山号/实点” | 工具解析失败或写入错误日期、房间 | 干净文本用例未注入真实声学转写噪声 |
| **背景旁人误触发（False Trigger）** | 缺乏主说话人声纹门控，响应电视或旁人插话 | 无人发起请求时误建单，或被旁人篡改主用户槽位 | 静态单说话人输入无法模拟多声源串扰 |

读到这里，你可能会自然地产生一个工程追问：既然这五类故障都藏在毫秒级的声音交错与环境噪声里，我们总不能每次改完一行代码，就派工程师去咖啡馆里打几十通测试电话吧？有没有办法把这些复杂的声学与全双工交互，装进一个在本地秒级运行、完全可复现的评测沙箱里？

这正是下一节要解决的核心问题。

---

## 14.2 可被测试的 Demo Agent：事件驱动的语音预约沙箱

为了无需麦克风和昂贵的语音专线即可在本地精准复现上述全部全双工故障，[`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) 构建了一个事件驱动的**实时语音预约助理（`VoiceBookingAgent`）**。它的整体评测与回放架构如图 14-1 所示。

<p align="center">
  <img src="./assets/ch14/fig_14_1_voice_three_tier_eval.svg" alt="图 14-1：实时语音与全双工多模态 Agent 三层评测架构" />
</p>

<div align="center">

*图 14-1 实时语音 Agent 事件时间轴回放与三层评测架构：用 5 大声学/交互切片事件流驱动全双工管线，联合验收 L1 时延/CER、L2 工具终态与 L3 打断/抢答/误触发体感*

</div>

### 14.2.1 沙箱与全双工状态机的三层设计

在代码实现上，`demo_voice_agent.py` 由三个紧密配合的部分组成：

首先是**确定性预约沙箱（`BookingSandbox`）**。它支持 `book_appointment`、`reschedule_appointment` 和 `cancel_appointment` 三个后台动作，不管前面对话绕了多少弯路，最终都以结构化终态 `final_booking`（包含 `action`、`service`、`date`、`time` 四个槽位）作为 L2 层的确定性验收锚点。

其次是**全双工事件时间轴状态机**。它不再把整通电话压扁成一条静态字符串，而是沿着事件时间戳 `t_ms` / `end_ms` 逐步推进，串联起**主说话人声纹门控 → 语义自适应 VAD → ASR 同音槽位纠偏 → 流式 LLM/TTS 首音延迟建模 → Barge-in 打断停播与槽位覆写**五大环节。

最后是**双版本对照与双模式切换**。通过 [`common/llm_client.py`](../common/llm_client.py)，脚本既支持 `--mode mock` 零成本确定性回放，也支持 `--mode live` 直连真实大模型实测抽槽与真实响应延迟；同时内置了 `baseline`（半双工基线）与 `optimized`（全双工优化版）两套配置，方便我们做严格的对照实验。

### 14.2.2 拆解核心源码：从半双工基线到全双工优化的五个旋钮

两代语音管线的本质差异，并不神秘，就浓缩在 [`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) 的 `VARIANT_CONFIGS` 配置表里：

```python
VARIANT_CONFIGS: dict[str, VoiceAgentConfig] = {
    "baseline": VoiceAgentConfig(
        variant="baseline",
        complete_silence_ms=500,
        incomplete_silence_ms=500,  # 固定 500ms 静默窗 -> 用户思考停顿 700ms 必然抢答
        speaker_conf_threshold=0.0,  # 无主说话人声纹门控 -> 旁人插话/电视误触发
        duplex_barge_in=False,  # 半双工 -> 播报中无视用户打断
        asr_slot_denoise=False,  # 无带噪同音纠偏
        asr_final_ms=190,
        llm_first_token_ms=340,  # 非流式等待整句生成，导致尾延迟突破 1.2s 红线
        tts_first_chunk_ms=210,
        barge_in_stop_base_ms=9999,
    ),
    "optimized": VoiceAgentConfig(
        variant="optimized",
        complete_silence_ms=360,  # 完整句快速端点收尾
        incomplete_silence_ms=1150,  # 语义未完句自适应放宽至 1150ms，避免抢答
        speaker_conf_threshold=0.65,  # 声纹门控过滤旁人插话
        duplex_barge_in=True,  # 全双工即时打断停播 + 槽位热更新
        asr_slot_denoise=True,  # 领域同音槽位纠偏
        asr_final_ms=95,
        llm_first_token_ms=210,  # 流式首句提前吐出
        tts_first_chunk_ms=115,
        barge_in_stop_base_ms=135,
    ),
}
```

请仔细观察这五个工程旋钮是如何一一对应 14.1 节的五类故障的：
- **语义自适应 VAD**：`baseline` 对所有停顿一视同仁采用固定 `500ms` 阈值，结果用户看日历稍微犹豫一下就会被抢答；而 `optimized` 把完整句收尾缩短到 `360ms` 以压低首音延迟，同时把语义未完句的等待窗放宽到 `1150ms`，一举兼顾了“反应快”与“不抢话”。
- **主说话人声纹门控**：将 `speaker_conf_threshold` 从 `0.0` 提升到 `0.65` 后，低声纹置信度的旁人闲聊与电视广告在进入缓冲区前就会被直接丢弃（`GATE_DROP`）。
- **全双工打断与槽位热更新**：开启 `duplex_barge_in=True` 后，一旦在确认播报窗口内收到 `barge_in_chunk`，系统会在约 `135ms`（小于 `250ms` 约束）内掐断旧播报，并以增量覆写逻辑更新槽位，避免提交已被用户否决的旧订单。
- **领域同音纠偏与流式管线**：开启 `asr_slot_denoise=True` 修复高噪环境下的中文谐音错词，同时通过流式 ASR/LLM/TTS 将首音延迟从基线的 P95 约 `1.39s` 压降至约 `0.83s`。

有了可回放的沙箱和对照版本，下一个问题随之而来：我们的语音助手到底做到什么程度才算“合格”？应该参考哪些学术基准，又该如何为真实业务定出合理的上线门槛？

---

## 14.3 基准怎么定：从学术基准到通话 SLA 门禁

在实时语音与原生多模态评测领域，学术界与工业界已经沉淀出一批极具代表性的评测基准与框架，帮助我们避免拍脑袋定标准。

### 14.3.1 权威学术基准参考

- **VoiceBench**<sup>[1]</sup>：系统评测大模型语音助手在合成语音、真实语音、不同说话人、环境噪声与指令遵循下的表现。它用详实的实验数据量化揭示了一个关键规律：许多在纯文本上表现优异的模型，一旦切换到含噪或带口音的语音输入，能力就会出现显著衰减。
- **AudioBench**：覆盖语音理解、音频场景推理与口语问答等多任务维度，常用于检验原生多模态模型在不同声学场景下的泛化边界。
- **$\tau$-Voice / SpokenWOZ 与 $\tau$-bench**<sup>[2]</sup>：将口语多轮槽位追踪与真实后台工具终态校验结合在一起，强调语音助手不仅要“听得清”，更要在多轮口语交互后“把后台业务办对”。
- **CLEAR 框架**<sup>[3]</sup>：在企业级 Agent 评测体系中明确提出，绝不能只盯着任务准确率单一指标，必须把 **Latency（延迟）** 与 **Reliability（可靠性）** 提升为与准确率同等重要的一等公民。

### 14.3.2 业务门禁基线参考

结合上述基准的结论以及语音交互的人因体感规律，我们可以为预约类语音 Agent 设定一组务实的业务发布门禁（实际落地时需结合具体通话场景的 SLA 重新标定）：

- **L1 首音延迟 TTFA P95**：要求 **`< 1200 ms`**，以守住电话通话不产生明显“死寂感”的心理底线（对体验要求更高的高端全双工语音助手，往往会进一步收紧至 `< 800 ms`）。
- **L2 带噪环境工具任务掉点**：咖啡馆等强噪切片（`cafe_noise`）相对安静标准切片（`quiet_standard`）的工具完成率掉点应 **`< 8%`**。
- **L3 Barge-in 打断恢复率**：要求 **`≥ 95%`**，且从用户开口打断到旧 TTS 停播的响应耗时必须 **`< 250 ms`**。
- **L3 背景旁人误触发率（False Trigger Rate）**：要求 **`< 2%`**，防止无关人声或电视音污染会话。
- **跨版本回归要求**：与前序版本对比时，新增退化数 `Regressed = 0`，且所有声学与交互切片均不得出现显著退化。

门禁目标定好之后，接下来的关键在于**如何把这些要求落成客观、可自动执行的评分逻辑**——既不能用单一总分掩盖局部短板，也不能让评测代码本身留下漏测漏洞。

---

## 14.4 指标怎么定：三层解耦语音评分卡

如果把语音 Agent 的所有表现揉成一个模糊的“对话满意度打分”，你会很快发现它既定位不了根因，也拦不住回归。更稳健的做法，是像图 14-1 展示的那样，建立**三层解耦评分卡（Three-Tier Voice Scorecard）**，把基础设施体感、后台业务终态与全双工交互纪律分别考核、联合把关：

1. **L1 音频与时延基础设施层**：重点监控 **TTFA（Time-To-First-Audio）P50 / P95**，即从用户话音结束到系统吐出首包音频的毫秒数（由 `VAD 尾等待 + ASR 终结 + LLM 首 Token + TTS 首包` 构成）；同时在同一批包含主说话人发言的会话集合上，对照统计**原始 CER** 与**纠偏后有效 CER**（中文字符错误率，与英文 WER 同构），直接量化抗噪纠偏的净收益。
2. **L2 对话与工具执行层（确定性终态）**：延续第一章的 Outcome 原则，校验 `BookingSandbox.final_action == expected_tool`（要求 `action`、`service`、`date`、`time` 四个槽位完全一致），得到**工具终态精确匹配率（Tool Exact Match）**；并进一步计算安静切片与带噪切片的工具完成率差值，即**带噪掉点（Noise Drop）**。
3. **L3 全双工交互体感层（时间轴状态机断言）**：追踪三项与真人对话体验息息相关的行为指标——**Barge-in 恢复率与停播耗时**（打断发生时是否在 `250ms` 内停播旧语音并成功落库新意图）、**长停顿抢答率（Premature Cut-in Rate）**（未完句犹豫停顿期间 VAD 是否误截断），以及**背景声误触发率（False Trigger Rate）**（低声纹置信度的旁人或电视音是否错误触发了工具调用或污染主用户意图）。
4. **综合 SLA 与统计显著性检验**：单通会话必须同时满足 L1 时延达标、L2 工具准确以及 L3 零抢答、零误触发、打断成功，才记为综合 SLA `PASS`；随后复用 [`common/stats.py`](../common/stats.py) 计算 Wilson 95% 置信区间、Exact McNemar 配对显著性检验以及 5 大声学切片诊断表。

让我们直接打开 [`ch14/run_eval.py`](./ch14/run_eval.py)，看看 `grade_session()` 是如何把上述三层评分逻辑写成一段干净利落的确定性校验代码的：

```python
def grade_session(
    session: dict[str, Any],
    trace: VoiceSessionTrace,
    ttfa_sla_ms: float = 1200.0,
) -> SessionEvalResult:
    """基于确定性事件时间轴与工具沙箱终态，对单通语音会话进行 L1/L2/L3 三层评分。"""
    expected_tool = session["expected_tool"]
    tool_exact = trace.final_booking == expected_tool

    # L1 时延 SLA：仅预期静默场景（如纯背景旁人且无业务工具动作）允许 ttfa_ms=None；
    # 其余应发声场景缺失 ttfa_ms 必须判 FAIL，并区分漏响应/缺失测量与超时。
    expect_silence = bool(
        session.get(
            "expect_silence",
            session.get("slice") == "background_crosstalk" and expected_tool is None,
        )
    )
    if expect_silence:
        ttfa_ok = trace.ttfa_ms is None
        ttfa_fail_reason = "L1_预期静默却产生发声响应" if not ttfa_ok else None
    elif trace.ttfa_ms is None:
        ttfa_ok = False
        ttfa_fail_reason = "L1_首音延迟缺失(漏响应或探针缺失测量)"
    elif trace.ttfa_ms > ttfa_sla_ms:
        ttfa_ok = False
        ttfa_fail_reason = "L1_TTFA超SLA"
    else:
        ttfa_ok = True
        ttfa_fail_reason = None

    # L3 Barge-in 打断恢复：既要在 250ms 内停播，又要最终工具落库采用新意图
    barge_in_app = bool(session.get("expect_barge_in_stop", False))
    barge_in_rec = True
    if barge_in_app:
        barge_in_rec = (
            trace.barge_in_stopped
            and trace.barge_in_stop_ms is not None
            and trace.barge_in_stop_ms <= BARGE_IN_STOP_SLA_MS
            and tool_exact
        )

    reasons: list[str] = []
    if not ttfa_ok and ttfa_fail_reason:
        reasons.append(ttfa_fail_reason)
    if not tool_exact:
        reasons.append("L2_工具终态不符")
    if barge_in_app and not barge_in_rec:
        reasons.append("L3_打断未停播或未覆盖槽位")
    if trace.premature_cutin:
        reasons.append("L3_长停顿误抢答")
    if trace.false_trigger:
        reasons.append("L3_背景旁人误触发")

    e2e_pass = len(reasons) == 0
```

这段代码里藏着两个非常值得品味的工程细节。其一，L3 的 Barge-in 恢复判定把 `trace.barge_in_stop_ms <= BARGE_IN_STOP_SLA_MS` 与 `tool_exact` 绑在了一起——这意味着“嘴上停播了，但后台依然提交了旧时间”同样不算过关。其二，L1 对 `ttfa_ms is None` 采取了极其审慎的防御性校验：只有明确标记为 `expect_silence` 的纯静默场景才允许没有首音延迟，否则就会报出 `L1_首音延迟缺失`，防止系统彻底“装死”或埋点失效时蒙混过关。稍后在 14.6 节的实际运行输出里，你还会亲眼看到这条防御逻辑如何捕捉到数据集 Schema 与评分器口径之间的细微差异。

---

## 14.5 数据集与沙箱怎么定：毫秒级语音事件流剧本

有了评分卡，接下来要准备考题。[`ch14/tasks_voice_sessions.jsonl`](./ch14/tasks_voice_sessions.jsonl) 收录了 **20 通带毫秒级时间戳的模拟语音事件流剧本**（每通均有独立的 `family_id`，避免样本同源泄露），均匀覆盖 **5 大声学与交互切片**，具体分布如表 14-2 所示。

| 声学/交互切片 (`slice`) | 会话数 | 环境与事件流特征 | 考察重点与验收锚点 |
| :--- | :---: | :--- | :--- |
| `quiet_standard` | 4 通 | 安静环境（SNR 26–30dB），单轮清晰预约、改约或取消 | 验证基础主路径与 L1 TTFA P95 `< 1200ms` 约束 |
| `cafe_noise` | 4 通 | 咖啡馆、地铁、街头强噪声（SNR 4–7dB），注入真实中文同音错词（如“周死/山号/明点/雅科”） | 检验带噪槽位纠偏与噪声掉点 `< 8%` |
| `barge_in_override` | 4 通 | TTS 确认播报进行到 `3.7s–3.85s` 时，主说话人中途打断改时间、换会议室或直接取消 | 检验全双工 `< 250ms` 即时停播与槽位覆盖 |
| `long_pause_hesitation` | 4 通 | 主说话人说完半句后看日历停顿 `720–920ms`（未完句），随后补全核心时间或服务 | 检验语义自适应 VAD，防止固定 500ms 阈值引发误抢答 |
| `background_crosstalk` | 4 通 | 纯旁人或电视广告触发（期望 `action=none`），或主说话人与低声纹旁人（`conf 0.24–0.36`）交错说话 | 检验声纹门控与误触发率 `< 2%` |

这里有一个很值得在团队里推广的工程实践：**为什么我们坚持录制“事件时间轴”，而不是把转写文本直接塞进评测集？**

原因很简单：一旦把真实通话中的 `VAD 静默时长`、`声纹置信度`、`Barge-in 触发时刻` 与 `带噪转写文本` 沉淀为结构化的 JSONL 事件流，持续集成（CI）流水线就能在 **1 秒内确定性重放数百通复杂通话**。当你为了压低延迟而把 VAD 阈值贸然调短 `100ms` 时，这套时间轴回放能立刻把“长停顿切片抢答率飙升”的隐蔽回归抓个正着，而不必等到上线后听用户投诉才后知后觉。

---

## 14.6 标准化执行与评测驱动优化闭环

现在，让我们把前面五步串联起来，运行 [`ch14/run_eval.py`](./ch14/run_eval.py)，亲手走完一次完整的**基线摸底 → 5 切片归因 → 全双工与 VAD/声纹/纠偏改造 → 统计验证与发布门禁**评测驱动优化（EDD）闭环<sup>[4]</sup>。

### 14.6.1 运行命令

在仓库根目录 `ai-eval-cookbook/` 下，你可以先单独回放一通典型的中途打断改口会话（`VOICE-09`），直观感受半双工与全双工的时间轴差异，再运行完整的 20 通会话对比评测：

```bash
# 1. 单独回放 VOICE-09（播报中途用户打断改时间），对比半双工 baseline vs 全双工 optimized
python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant baseline --session-id VOICE-09
python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant optimized --session-id VOICE-09

# 2. 运行 20 通语音事件流 × 5 大声学切片完整对比评测（默认零费用 mock 模式）
python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode mock

# 3. 接入真实 OpenAI-Compatible 模型实测槽位纠偏与真实 LLM 时延（需配置 .env）
# python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode live
```

### 14.6.2 真实运行输出与深度解读

执行第二条完整对比命令后，终端会输出如下评测报告：

```text
==============================================================================================
Ch 14 语音评测报告：实时全双工语音预约助理（L1 时延/WER · L2 工具终态 · L3 打断/抢答/误触发）
==============================================================================================
剧本集路径 : 04-agent-evals-playbook\ch14\tasks_voice_sessions.jsonl (20 通语音事件流 · 5 大声学/交互切片)
执行模式   : mode=mock | variant=compare | TTFA SLA < 1200 ms

[Variant: BASELINE] (共 20 通语音事件流会话 · 模拟时间轴三层评分卡)
  数据口径标注  : TTFA / Barge-in 停播耗时为 [模拟事件时间轴指标]，真实音频端接入后应替换为 [实测音频流指标]
  L1 音频与时延 : TTFA P50 = 1281.7 ms | TTFA P95 = 1394.6 ms (红线 < 1200 ms) | ASR 原始/有效 CER = 5.0% -> 5.0%
  L2 工具与任务 : 工具终态完成率 = 20.0% (95% Wilson CI: [ 8.1%, 41.6%]) | 带噪掉点 = +100.0% (安静 100% -> 噪声 0%)
  L3 全双工体感 : Barge-in 恢复率 =  0.0% (停播均值 N/A (未停播)) | 长停顿抢答率 = 100.0% (4/20) | 旁人误触发率 = 20.0% (4/20)
  综合 SLA 通过 : 1/20 =  5.0%  (95% Wilson CI: [ 0.9%, 23.6%])
  主要失败原因  : {'L1_TTFA超SLA': 15, 'L2_工具终态不符': 16, 'L3_打断未停播或未覆盖槽位': 4, 'L3_长停顿误抢答': 4, 'L3_背景旁人误触发': 4}

[Variant: OPTIMIZED] (共 20 通语音事件流会话 · 模拟时间轴三层评分卡)
  数据口径标注  : TTFA / Barge-in 停播耗时为 [模拟事件时间轴指标]，真实音频端接入后应替换为 [实测音频流指标]
  L1 音频与时延 : TTFA P50 =  798.2 ms | TTFA P95 =  830.9 ms (红线 < 1200 ms) | ASR 原始/有效 CER = 5.0% -> 0.0%
  L2 工具与任务 : 工具终态完成率 = 100.0% (95% Wilson CI: [83.9%, 100.0%]) | 带噪掉点 = +0.0% (安静 100% -> 噪声 100%)
  L3 全双工体感 : Barge-in 恢复率 = 100.0% (停播均值 128 ms) | 长停顿抢答率 =  0.0% (0/20) | 旁人误触发率 =  0.0% (0/20)
  综合 SLA 通过 : 18/20 = 90.0%  (95% Wilson CI: [69.9%, 97.2%])
  主要失败原因  : {'L1_首音延迟缺失(漏响应或探针缺失测量)': 2}

[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异）]
----------------------------------------------------------------------------------------------
  综合 SLA 提升   : 5.0% -> 90.0% (+85.0%, 95% Bootstrap CI: [+70.0%, +100.0%])
  回归差异矩阵    : 已修复(Fixed)=17, 新增退化(Regressed)=0, 持续失败=2
  Exact McNemar p : 0.000015  |  统计学判定: 统计显著提升（p < 0.05，B 显著优于 A）
  关键语音 SLA    : TTFA P95 1395ms -> 831ms | Barge-in 0% -> 100% | 误触发 20.0% -> 0.0%

[5 大声学与交互切片诊断表（Slice Evaluation · E2E SLA 与 L2 工具对比）]
  声学/交互切片                  |   会话 | Base L2 | Base SLA |  Opt SLA |      变化 | McNemar p | 状态
  ------------------------------------------------------------------------------------------
  quiet_standard           |    4 | 100.0% |   25.0% |  100.0% | +75.0% |    0.2500 | ✅ 达标/改善
  cafe_noise               |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  barge_in_override        |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  long_pause_hesitation    |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  background_crosstalk     |    4 |   0.0% |    0.0% |   50.0% | +50.0% |    0.5000 | ✅ 达标/改善
----------------------------------------------------------------------------------------------
最终发布决策 : ✅ 批准发布（TTFA P95 < 1.2s、Barge-in >= 95%、误触发 0%、噪声掉点 < 8%、零新增退化）
==============================================================================================
```

这份输出里有两个特别值得停下来细看的现象：

**第一，观察 `quiet_standard` 这一行：`Base L2 = 100.0%`，而 `Base SLA = 25.0%`。** 这组数字几乎一比一复现了开篇的线上事故——如果只看安静环境下的工具准确率，基线版考出了无可挑剔的满分；可一旦加上 `1200ms` 的 TTFA 时延约束以及其余四大真实声学与交互切片，基线版的综合 SLA 立刻跌至 `5.0%`（1/20）。经过语义自适应 VAD、声纹门控、同音纠偏与全双工打断改造后，TTFA P95 从 `1395ms` 降至 `831ms`，L2 工具完成率从 `20.0%` 升至 `100.0%`，Barge-in 恢复率达到 `100%`（停播均值 `128ms`），旁人误触发率降至 `0.0%`，综合 SLA 跃升至 `90.0%`（`Fixed = 17, Regressed = 0, Exact McNemar p = 0.000015`），以极高的统计显著性通过全部发布门禁。

**第二，留意 `OPTIMIZED` 报告中剩下的 2 条 `L1_首音延迟缺失(漏响应或探针缺失测量)`。** 它们恰好落在 `background_crosstalk` 切片的 `VOICE-17` 与 `VOICE-18` 上——这两通会话是“纯旁人/电视音，主说话人未开口”，优化版通过声纹门控正确地保持了静默（`final_booking` 为 `action: none`、`ttfa_ms` 为 `None`）。之所以在 L1 被记了 2 次缺失，是因为 `grade_session()` 仅在剧本显式提供 `expect_silence: true` 或 `expected_tool is None` 时才豁免 TTFA 校验，而这两条剧本中 `expected_tool` 写的是结构化空对象 `{"action": "none", ...}`。这恰好提醒我们一件在真实评测工程中极其常见却容易被忽视的事：**当评测器引入严格的防漏测规则时，评分逻辑与数据集 Schema 必须保持严丝合缝的口径对齐，否则连“做对了的静默拒触发”都可能被误伤。**

---

## 本章小结

在本章中，我们把 Agent 评测从回合制的文本与界面世界，推进到了毫秒级并发的实时语音与原生多模态领域：

- **看清语音场景的特有盲区**：安静实验室里 100% 的工具准确率，掩盖了首音死寂（High TTFA）、长停顿抢答、打断不停播、带噪同音错词与背景旁人误触发这五类决定线上口碑的核心故障。
- **用事件时间轴替代静态文本**：通过录制包含时间戳、VAD 静默时长、声纹置信度、Barge-in 信号与带噪 ASR 片段的结构化事件流，可以在 CI 中以秒级耗时确定性复现复杂的全双工交互问题。
- **以三层评分卡联合把关**：将 L1（TTFA P95 与有效 CER）、L2（工具终态与带噪掉点）和 L3（Barge-in 恢复率、长停顿抢答率、旁人误触发率）解耦度量、联合门禁，并结合配对统计检验与切片诊断表验证每一次架构改造的真实收益。

语音交互把时间维度压缩到了毫秒级；而在下一章中，我们将把时间轴拉向另一个极端——当一个智能体需要跨越数天甚至数周，在长周期记忆里持续记住你的偏好、更新过时事实并防止记忆污染时，我们又该如何评测它？

---

## 习题

> **提示**：以下习题结合了参数调优实验、门禁压测与工程排查，建议在本地运行脚本后结合输出结果作答。

1. **体验 VAD 延迟与抢答率的工程权衡**：在 [`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) 中，尝试将 `optimized` 配置里的 `incomplete_silence_ms` 从 `1150` 改小为 `700`，重新运行 `python 04-agent-evals-playbook/ch14/run_eval.py --variant compare`，观察 `long_pause_hesitation` 切片的抢答率如何立刻反弹并触发发布阻断。实验结束后请恢复原值，并总结你在设计自适应 VAD 阈值时的取舍思路。
2. **收紧时延门禁压测**：执行 `python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --ttfa-sla-ms 800`，观察当业务将 TTFA P95 门槛收紧至 `800ms` 时，当前 `optimized` 的尾延迟（`830.9ms`）是如何被门禁拦截的。结合 TTFA 的四段构成，提出两项能够把 P95 压进 `800ms` 以内的工程优化手段。
3. **定位并思考 Schema 与评分器口径对齐**：回顾 14.6.2 节中 `VOICE-17` 与 `VOICE-18` 触发 `L1_首音延迟缺失` 的原因，打开 [`ch14/run_eval.py`](./ch14/run_eval.py) 的 `grade_session()` 与 [`ch14/tasks_voice_sessions.jsonl`](./ch14/tasks_voice_sessions.jsonl) 对照检查。如果由你来维护这套评测集，你会选择在数据集里显式补充 `expect_silence: true`，还是在评分器里将 `expected_tool.get("action") == "none"` 纳入静默判定？请说明理由并权衡两种方案对“防止真正漏响应”的影响。
4. **场景迁移设计**：假设你正在为一款“车载语音导航与空调控制 Agent”设计评测集。请仿照表 14-2，设计 4–5 个符合车载声学与驾驶安全特征的评测切片（例如高速胎噪/风噪、副驾/后排儿童插话、连续改目的地打断等），并为每个切片写出 L1/L2/L3 的核心验收锚点。

---

## 参考文献与延伸阅读

仓库中已为以下与本章密切相关的经典文献整理好中文完整精译，推荐结合本章实验进一步精读：

- [1] Yiming Chen et al. *VoiceBench: Benchmarking LLM-Based Voice Assistants* —— [《VoiceBench：大模型语音助手多维评测基准》](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)
- [2] Shunyu Yao et al. *$\tau$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains* —— [《$\tau$-bench：真实业务域工具-智能体-用户交互基准》](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md)
- [3] CLEAR Framework. *Beyond Accuracy: Evaluating Enterprise AI Agents* —— [《CLEAR：超越准确率的企业级智能体五维评测框架（含时延与可靠性）》](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)
- [4] Anthropic Engineering. *Demystifying Evals for AI Agents* —— [《Demystifying Evals for AI Agents》](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
