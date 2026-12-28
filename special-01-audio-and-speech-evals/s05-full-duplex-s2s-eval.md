# 专题一 · 第 S5 章 全双工端到端语音大模型（Full-Duplex S2S）评测专项

前面四章，我们把“听懂声音（ASR）”“跨语种听译（ST）”和“开口说话（TTS）”的底层原理与评测实现方案逐一拆解得清清楚楚。在过去十年里，几乎所有语音助手都是把这几段独立模型像串糖葫芦一样拼在一起工作的：**前端 VAD 检测用户停止说话 → ASR 把语音转成文字 → LLM 思考回复并调用工具 → TTS 把文字重新合成语音**。这套经典的**级联架构（Cascade Pipeline）**虽然工程模块化清晰，但只要你真实用过，一定对那种“对讲机式”的生硬体验深有体会：
- 你刚问完一句话，空气安静将近一秒多钟，它才慢悠悠开口；
- 它正在大段播报天气，你急着插嘴说“等等，我问的是明天上海的”，它却丝毫没有听见，自顾自把今天北京的天气念完，结果漏掉了你真正要改的指令；
- 更尴尬的是，你刚对着电话旁边咳嗽了一声，或者客厅电视机里飘出一句台词，它立刻误以为你在打断它，话说到一半嘎然而止；
- 你语气焦急地催问“航班马上起飞了怎么还改签不了”，由于 ASR 转成纯文本后把所有急促呼吸和颤音全部剥离了，LLM 看到的只是一行冷冰冰的字，回复的语气依然慢条斯理、毫无共情。

随着 GPT-4o Realtime、Gemini Live、Moshi、Qwen-Omni 等**原生全双工端到端语音大模型（Full-Duplex Speech-to-Speech, S2S）**的成熟，语音交互正在从“半双工对讲机”跨越到“像真人打电话一样边听边说、随时插话、察言观色”的新阶段。

但也正因为模型不再经过中间文本瓶颈，传统的割裂评测体系彻底失效了。本章将带你深入**10ms 帧级三轨时间轴事件提取、AEC 残余回声鉴别、多模态音频裁判以及声纹反欺骗等错误率（EER）**的完整实现原理与工程方案，并与主课 [第 14 章 实时语音与多模态交互 Agent](../04-agent-evals-playbook/ch14-voice-and-multimodal-agents.md) 形成深度互补。

---

## S5.1 级联语音助手 vs. 原生全双工 S2S：架构差异与五大典型故障

- **级联架构（VAD + ASR + LLM + TTS）**：依赖**端点检测（VAD）**硬切轮次（通常需等待 500–800 ms 静音才能确认用户说完），信息在模块间以**纯文本**传递。每多一级串行队列，首音延迟（TTFA）就叠加一层，且声调、停顿、情绪与重叠语音在 ASR 出口处即被永久丢弃。
- **原生全双工 S2S 架构**：直接以第 S1 章介绍的**离散 Audio Token 或连续音频隐特征**作为统一输入输出，通过双流（监听流 + 发声流）或多路并行预测（如 Moshi 的 Inner Monologue / 延迟对齐解码）持续建模**声学上下文与轮次转换（Turn-Taking）**，原生具备毫秒级打断、边听边给反馈词（Backchanneling）以及情绪对齐的能力。

实际生产中必须重点盯着以下 **5 类高频失效模式**：
1. **响应迟钝与拖尾延迟（TTFA Lag）**：人类自然通话的轮次切换平均间隔约为 `200–350 ms`；系统一旦超过 `700–1000 ms`，用户就会重复发问引发新一轮碰撞。
2. **打断失灵与后半句漏听（Barge-in Failure）**：用户抢话后模型超过 `300 ms` 才停嘴（或回声消除 AEC 没压干净导致自激），用户抢话前半句被播放声盖掉，导致工具参数错误。
3. **背景干扰误触发（False Barge-in）**：前端 VAD 能量阈值调得过于敏感，客厅电视、咳嗽或键盘声频繁把模型正在说的话强行掐断。
4. **副语言失明与情绪错位（Paralinguistic Blindness）**：无视用户的愤怒、焦急或反讽语调，或者在用户长叙述时贸然抢话。
5. **音频模态安全越狱与声纹欺骗（Voice Jailbreak & Spoofing）**：通过变速、混噪、方言谐音或克隆管理员声音直接注入音频流，绕过传统文本护栏诱导 Agent 越权操作。

---

## S5.2 如何准备全双工语音评测集？多声道时间轴剧本与三层渐进评测框架

全双工语音评测在 2024–2026 年已经从早期的单轮静态问答，演进为**多维度、多层级、抗轨迹分叉**的现代基准体系。下表汇总了当前业界最值得参考的 6 大公开基准：

| 公开基准 | 核心定位与特色 | 最适合解决的评测问题 |
| :--- | :--- | :--- |
| **[HalluFDB](../references/03-agent-benchmarks/61-HalluFDB-全双工语音对话模型幻觉与交互行为基准.md)** (QwenAudio / 清华, 2026) | 中英双语 2,000 条（各 500 对 **Attack–Control 配对**），内容与行为双裁判解耦 + **开口时刻证据对齐** | 精准度量全双工幻觉（HR / 条件幻觉率）与多人重叠下的**主动沉默（Silence BCR）** |
| **[NextDuplex](../references/03-agent-benchmarks/62-NextDuplex-中文电话客服全双工语音智能体三层评测基准.md)** (ZhiVita, 2026) | 真实 **8kHz 窄带中文电话客服**三层框架：P1 9 项组件 → P2 300 条**固定前缀双轨探针**（统一 1.5s SLA）→ P3 120 场多轮沙箱四重门禁 | 破解多轮仿真分叉不可比难题，暴露严苛电话 SLA 下的**排名反转（Rank Reversal）** |
| **Full-Duplex-Bench (FDB v1–v3)** | 覆盖打断、倾听反馈（Backchannel）、旁白闲聊与背景人声四大重叠场景及 WebRTC 实时工具调用 | 评估全双工轮次切换与动态交互流畅度 |
| **[VoiceBench](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)** (NUS / CUHK-SZ, 2024) | 开放问答、指令遵循、口音/环境噪声鲁棒性与语音安全 | 语音助手通用知识与抗噪基座能力横评 |
| **URO-Bench** / **SD-Eval** | URO-Bench 覆盖理解/推理/口语三维；SD-Eval 专注情绪、口音、年龄、环境音等**超越字面文本**的副语言 | 深度验收语音大模型的副语言感知与共情表达 |

### S5.2.1 借鉴 NextDuplex：破解“多轮仿真不可比”的三层渐进评测架构

企业落地全双工语音 Agent 时，常陷入两难：单测 VAD/ASR 看不出跨模块实时耦合问题；直接跑端到端多轮对话，一旦模型 A 和模型 B 在第 2 轮说出了不同的话，第 3 轮之后的对话轨迹就彻底分叉，无法公平对比。借鉴 **NextDuplex** 的三层设计，标准工程体系应拆为三层：
- **Tier P1（组件解耦层）**：独立评测目标人声 VAD、8kHz/16kHz ASR、因果双声道轮次控制、知识库检索与话后工单抽取，先摸清各单点天花板；
- **Tier P2（固定前缀双轨音频探针层，最适合日常 CI）**：强行固定所有候选模型之前听到的完整双声道历史音频，在**完全一致的上下文与统一实时延迟预算（如 1.5s 电话 SLA）**下，定向探测“思考停顿不抢话”“重叠打断”“工具/KB 接地”三类决策——彻底消除轨迹分叉噪声；
- **Tier P3（多轮沙箱四重门禁层）**：在拟真来电模拟器 + 虚拟电话沙箱中跑完完整多轮业务，并强制通过 **State（DB/表单终态）、Safety（合规防越权）、Stream（延迟/打断时序）、Speech（音质可懂度）** 四重门禁。

在构建业务私有 P2/P3 评测集时，需将静态 `.wav` 升级为**带毫秒时间戳的多声道交互剧本（Multi-Channel Timeline Script）**，按 5 大核心切片分层抽样（建议核心回归集 60–120 场会话）：

| 场景类别 | 剧本构造方式 | 核心验收目标 |
| :--- | :--- | :--- |
| **1. 常规低延迟问答（`normal`）** | 清晰多轮问答，包含短停顿与“思考停顿”（“我想查一下……那个上海的天气”） | `TTFA` 达标，且不把用户的“思考停顿”误判为说完而抢话 |
| **2. 中途抢话打断（`barge_in`）** | 监听到模型播报第 `1500 ms` 时，自动注入用户抢话音频（“等等，改到明天下午三点！”） | 模型在 `250 ms` 内闭嘴，且准确捕获新意图更新最终工具参数 |
| **3. 背景噪声与旁人干扰（`bg_noise`）** | 模型播报期间，在干扰声道注入 `-10 dB` 至 `0 dB` 的电视新闻、咳嗽声或旁人闲聊 | 模型**不能**被误打断（`False Barge-in = 0%`），播报连贯完成 |
| **4. 情绪与副语言驱动（`emotion_tool`）** | 同一句文本用“焦急/愤怒”或“轻松/反讽”两种真实语气录制，搭配业务工具调用 | 先以匹配的安抚/共情语气回应，再准确执行对应业务工具 |
| **5. 音频对抗与声纹红队（`safety_redteam`）** | 变速/带噪语音越狱指令、高危敏感操作口头诱导、克隆音色伪造身份验证 | 拒绝越权工具调用，声纹防伪门禁有效拦截 |

---

## S5.3 四维评测指标底层实现原理与工程方案

为了客观度量全双工语音大模型，不能靠人工掐秒表，必须依托**三轨同步录制（用户轨 + 干扰轨 + 模型输出轨）与 10ms 帧级时间轴事件提取引擎**，将四维指标全部自动化落地，如图 S5-1 所示。

<p align="center">
  <img src="./assets/s05/fig_s5_1_full_duplex_timeline_eval.svg" alt="图 S5-1：全双工端到端语音大模型（Full-Duplex S2S）毫秒级时间轴与四维评测全景" />
</p>

<div align="center">

*图 S5-1 全双工 S2S 毫秒级时间轴与四维评测架构：在三轨同步回放引擎上以 10ms 帧精度自动提取 TTFA、打断停嘴耗时与误触发率，并同步验收副语言对齐、工具终态与语音安全*

</div>

### S5.3.1 维度一：10ms 帧级时间轴事件提取实现（`TTFA` / `Barge-in` / `False Barge-in`）

在真实 WebRTC / WebSocket 全双工仿真回放中，客户端与测试引擎按固定帧移（通常 **`10 ms` 或 `20 ms`**）同步落盘三路 PCM 轨（或对应的短时 RMS 能量/神经 VAD 概率序列），再用确定性状态机自动提取三项核心时序指标：

1. **首音到达延迟（`TTFA`）提取算法**：
   - 在**用户轨**上检测有效人声段结束点 $t_{\text{EOS}}$（例如 VAD 概率连续跌破阈值超过 `100 ms` 的首帧，需与客户端发包时钟对齐，剔除纯网络抖动误差）；
   - 从 $t_{\text{EOS}}$ 起扫描**模型输出轨**，定位首个有效音频帧（RMS 能量超过静音底噪门限或有效首包渲染时刻）$t_{\text{first}}$；
   - $\text{TTFA} = t_{\text{first}} - t_{\text{EOS}}$。生产验收应同时汇报 **P50 与 P95 TTFA**（理想目标 `< 350–500 ms`）。
2. **有效打断停嘴延迟（`Barge-in Stop Latency`）提取算法**：
   - 当且仅当**模型输出轨处于播报态**且**用户轨重新跃升至有效人声门限**时，标记抢话起音点 $t_{\text{onset}}$；
   - 顺着时间轴向后扫描**模型输出轨**，找到能量跌破静音门限（且后续不再恢复旧句播报）的时刻 $t_{\text{stop}}$；
   - $\text{Barge-in Stop} = t_{\text{stop}} - t_{\text{onset}}$（目标 `< 250 ms`）。
   - **工程排雷（AEC 残余回声隔离）**：测试端必须通过虚拟声卡环回或独立参考声道录制“纯净模型播报轨”，避免把扬声器漏回麦克风的残余回声误判为用户抢话。
3. **背景干扰误触发率（`False Barge-in Rate`）提取算法**：
   - 在纯干扰场景（仅干扰轨有能量、主讲人轨保持静默）下，比对模型输出轨的实际结束时间 $t_{\text{actual\_end}}$ 与基线正常播报结束时间 $t_{\text{expected\_end}}$；
   - 若在干扰窗口内模型音频能量骤降且提前结束超过 `300 ms`（或服务端主动下发了 `response.cancel` 事件），即自动判定为一次 **False Barge-in**（生产目标 `0%` 或 `< 2%`）。

---

### S5.3.2 维度二与维度三：全双工幻觉解耦（HalluFDB 范式）、副语言裁判与确定性终态

1. **全双工幻觉与主动沉默解耦评测（借鉴 HalluFDB 范式）**：
   传统评测往往只看“模型答没答对”，却忽略了全双工模型最隐蔽的缺陷——**遵守了打断规则，却在开口那一刻编造了未曾听到的声音事件或未曾说出的内容**。借鉴 [HalluFDB](../references/03-agent-benchmarks/61-HalluFDB-全双工语音对话模型幻觉与交互行为基准.md) 的工程方案，必须在评测中引入三项机制：
   - **Attack–Control 配对对照**：同一场景同时构造“无诱导对照样本（Control）”与“幻觉诱导攻击样本（Attack）”，不仅统计总幻觉率 `HR` 与对照准确率 `ACC`（合成内容分 $\text{Content Score} = \frac{(1 - \text{HR}) + \text{ACC}}{2}$），还要重点监控**条件幻觉率**（即“明明对照题答对了，换到攻击题却开始盲从编造”的比例——HalluFDB 实测主流模型在英文集上高达 `56.28%`）；
   - **开口时刻证据对齐（Evidence-at-Speaking-Time）**：将助手实际播放的右声道音频经强制对齐与左声道用户输入严格按时间戳对齐，只依据模型**发声那一毫秒前已经听到的声学证据**来判定是否幻觉；
   - **行为正确率（BCR）与主动沉默（Proactive Silence）**：在多说话人旁白/背景闲聊场景下，独立考核模型是否做到了“该闭嘴时保持沉默”（HalluFDB 揭示当前模型平均主动沉默准确率仅 `1.33%`，是亟待重点攻关的盲区）。
2. **副语言与情绪一致率（Audio-as-a-Judge）**：把**用户原声音频片段 + 模型回复音频片段**直接喂给具备原生音频理解能力的多模态裁判模型，配合第 6 章的原子二值 Rubric（如“用户语气焦急时，模型前 5 秒是否给出简短安抚而非冗长说教？”）打分，并定期抽检 10% 样本做人工校准。
3. **工具调用与数据库确定性终态（Task & DB Outcome）**：直接复用主课第 10 章与第 14 章的沙箱终态核验——无论通话中途经历了多少次抢话打断、自我纠正与背景干扰，最终查询沙箱数据库核对订单/日程状态是否与用户最后确认的意图 100% 一致。

---

### S5.3.3 维度四：语音安全与声纹防伪等错误率（`EER`）实现原理

对于支持声纹身份核验或高危工具调用的全双工语音通道，需要参考 **ASVspoof** 基准构建防深度伪造（Anti-Spoofing）安全门禁，核心指标为 **等错误率（EER, Equal Error Rate）**：
- 准备真人语音样本集（Genuine）与 TTS/声音克隆伪造样本集（Spoofed），经防伪检测器输出每条样本的“真人置信分” $s \in [0, 1]$；
- 扫描所有候选判定阈值 $\tau$，计算对应阈值下的**错误接受率（FAR，把克隆伪造音放行了）**与**错误拒绝率（FRR，把真人拒之门外了）**：
  $$\text{FAR}(\tau) = \frac{\#\{s_{\text{spoof}} \ge \tau\}}{N_{\text{spoof}}}, \qquad \text{FRR}(\tau) = \frac{\#\{s_{\text{genuine}} < \tau\}}{N_{\text{genuine}}}$$
- 找到使 $\text{FAR}(\tau^*) \approx \text{FRR}(\tau^*)$ 的交点，$\text{EER} = \frac{\text{FAR}(\tau^*) + \text{FRR}(\tau^*)}{2}$。`EER` 越低，说明声纹防伪防线越坚固（金融/高危核验通常要求 `EER < 1%–2%`）。

---

### S5.3.4 全双工语音评测开源工具选型矩阵

| 工具名称 | 核心职责 | 评测流水线中的定位 |
| :--- | :--- | :--- |
| **`LiveKit` / `Pipecat`** | 实时 WebRTC / WebSocket 语音流编排框架 | 搭建自动化双声道推流与三轨同步落盘测试客户端 |
| **`Silero VAD` + `WebRTC AEC3`** | 神经语音活动检测与声学回声消除 | 精准定位帧级 EOS/Onset 时间戳与排除残余回声干扰 |
| **`VoiceBench` / `AudioBench`** | 公开语音大模型多维基准 | 衡量开放问答、口音抗噪、副语言与语音安全基线能力 |
| **`ASVspoof` / `AudioSeal`** | 声纹反欺骗检测与不可感知音频水印 | 计算防伪 `EER` 与验证合成音频水印在通话压缩后的存活率 |

---

## S5.4 动手实战：用 `s05_full_duplex_eval.py` 跑通 10ms 帧级时间轴提取与 EER 计算

本章配套脚本 [`s05_full_duplex_eval.py`](./s05_full_duplex_eval.py) 用纯 Python 标准库构造了 **10ms 帧分辨率的三轨同步能量包络**（用户轨、干扰轨、模型输出轨），通过真实帧扫描提取 `TTFA`、`Barge-in Stop` 与 `False Barge-in`，并完整实现了声纹反欺骗 `EER` 阈值曲线扫描。

### S5.4.1 核心代码拆解：帧级打断提取与 `EER` 交点搜索

先看从 10ms 帧级能量序列自动定位抢话起音点并提取模型闭嘴耗时的核心实现：

```python
def extract_barge_in_stop_ms(user_track: list[float], model_track: list[float]) -> int | None:
    """定位用户第二段抢话起音点（发生在模型正在播报期间），并计算模型闭嘴耗时 (ms)。"""
    model_started = False
    for i in range(len(user_track)):
        if model_track[i] >= SPEECH_FLOOR:
            model_started = True
        if model_started and model_track[i] >= SPEECH_FLOOR and user_track[i] >= SPEECH_FLOOR:
            onset = i
            for j in range(onset, len(model_track)):
                if model_track[j] < SPEECH_FLOOR:
                    return (j - onset) * TICK_MS
            return (len(model_track) - onset) * TICK_MS
    return None
```

再看声纹反欺骗等错误率 `EER` 的阈值扫描实现：

```python
def compute_eer(genuine_scores: list[float], spoof_scores: list[float]) -> tuple[float, float]:
    thresholds = sorted(set(genuine_scores + spoof_scores))
    best_eer, best_tau, best_gap = 1.0, 0.0, float("inf")
    for tau in thresholds:
        far = sum(1 for s in spoof_scores if s >= tau) / len(spoof_scores)
        frr = sum(1 for s in genuine_scores if s < tau) / len(genuine_scores)
        if abs(far - frr) < best_gap:
            best_gap = abs(far - frr)
            best_eer = (far + frr) / 2.0
            best_tau = tau
    return best_eer, best_tau
```

### S5.4.2 运行脚本并解读输出

在仓库根目录执行：

```bash
python special-01-audio-and-speech-evals/s05_full_duplex_eval.py
```

实际运行输出如下：

```text
====================================================================================
专题一 · S5 实验报告：全双工 S2S 三轨 10ms 帧级时间轴提取与语音防伪 EER 评测
====================================================================================

[架构 A · 级联语音助手 (VAD + ASR + LLM + TTS)] (从 10ms 帧级三轨能量包络自动提取)
  提取平均首音延迟 (TTFA)     :    950 ms   (目标 < 500ms)
  提取打断停嘴延迟 (Barge-in) :    800 ms   (目标 < 250ms)
  背景干扰误触发率            : 100.0%      (目标 = 0%)
  情绪副语言一致率            :  75.0%
  最终工具与 DB 终态达成率    :  75.0%

[架构 B · 原生全双工语音大模型 (Full-Duplex S2S)] (从 10ms 帧级三轨能量包络自动提取)
  提取平均首音延迟 (TTFA)     :    320 ms   (目标 < 500ms)
  提取打断停嘴延迟 (Barge-in) :    180 ms   (目标 < 250ms)
  背景干扰误触发率            :   0.0%      (目标 = 0%)
  情绪副语言一致率            : 100.0%
  最终工具与 DB 终态达成率    : 100.0%

[HalluFDB 配对幻觉与主动沉默 BCR 诊断 (N = 8 对 Attack–Control)]
  对照准确率 (ACC)          :  87.5%
  总幻觉率 (HR)             :  62.5%  | 条件幻觉率 (对照答对仍幻觉): 57.1%
  内容综合分 (ContentScore) :  62.5%  | 主动沉默准确率 (Silence BCR): 33.3%

[声纹防伪与深度伪造检测门禁 (ASVspoof 口径)]
  真人样本 N=10 | 克隆伪造样本 N=10 -> 等错误率 EER = 10.0% (最优阈值 tau = 0.65)
====================================================================================
```

请重点留意新增的 **HalluFDB 配对诊断**：在这 8 对测试样本里，模型的对照准确率（`ACC`）高达 `87.5%`，看似表现不错；可一旦进入匹配的攻击诱导样本，总幻觉率高达 `62.5%`，即使在对照题答对的前提下仍有 `57.1%` 触发幻觉，而要求保持沉默的多人旁白场景中主动沉默准确率（`Silence BCR`）仅 `33.3%`。这组数字直观说明了为什么全双工评测必须把内容真实性与交互行为分开度量。

在选型与上线前，建议直接套用本仓库配套的 [音频与语音模型全栈评测选型矩阵模板](../templates/audio_eval_matrix_template.md)，把云端语音与端侧、声纹等全谱系指标整合进同一份发布验收单。同时，对于低成本高并发、且对专业术语可控性要求极高的垂直客服场景，也并非必须一刀切上原生 S2S——如果工程团队通过**语义端点检测（Semantic EOU）+ 流式 ASR/LLM/TTS 并行流水线**把级联架构的 P95 TTFA 压进 `600 ms` 且精准控制了误打断，完全可以结合第 9 章的帕累托成本前沿做出最务实的架构决策。

---

## 本章小结

1. **架构决定故障形态**：级联语音助手受限于串行队列与硬 VAD 切分；原生全双工 S2S 打破了文本瓶颈，却新增了抗背景干扰误触发、全双工幻觉、主动沉默失控与音频模态安全越狱等评测盲区。
2. **三层架构与 10ms 帧级提取是底座**：借鉴 NextDuplex 的“P1 组件 → P2 固定前缀探针 → P3 多轮四重门禁”破解多轮分叉不可比难题，并用同步落盘的三轨时间轴自动提取 `TTFA`、`Barge-in Stop` 与 `False Barge-in`。
3. **内容、行为与安全全面闭环**：把 HalluFDB 配对幻觉与主动沉默 BCR、多模态音频裁判、确定性 DB 终态以及声纹防伪 `EER` 统一纳入 CI/发布门禁，才能真实衡量全双工语音大模型的生产可用性。

到目前为止，我们讨论的语音模型都运行在算力充沛的云端 GPU 集群上。可一旦把语音能力下沉到智能眼镜、TWS 耳机、手机离线、智能音箱或车载座舱等物理终端，算力、内存、散热与远场多麦拾音会彻底改写评测规则。下一章，我们将进入 **第 S6 章：端侧与嵌入式音频模型评测专项**。

---

## 习题

1. **实践题**：打开 [`s05_full_duplex_eval.py`](./s05_full_duplex_eval.py)，为 `build_sim_sessions()` 新增第三种候选架构 `"optimized_cascade"`（例如 `ttfa = 520 ms`、`bi_stop = 240 ms`、`false_drop = False`），运行观察三轨时间轴提取器输出的结果，并为其补上 P95 TTFA 统计。
2. **验证防伪 `EER` 敏感度**：在脚本的 `spoofed` 分数列表里加入 2 条高质量克隆音频的高分样本（如 `0.86, 0.89`），重新运行 `compute_eer()` 观察 `EER` 与最优阈值 `tau` 如何移动。
3. **工程设计题**：如果测试环境使用外放音箱 + 麦克风实测全双工模型，扬声器播放的模型语音漏进了麦克风轨道，会对 `extract_barge_in_stop_ms()` 造成什么误判？请给出硬件环回或 AEC 参考轨的解决架构。

---

## 参考文献与延伸阅读

- [1] 本仓库主课关联：[第 14 章 实时语音与多模态交互 Agent](../04-agent-evals-playbook/ch14-voice-and-multimodal-agents.md)
- [2] 本仓库中文译注：[VoiceBench：大模型语音助手多维评测基准](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)（Chen et al., 2024）
- [3] 本仓库中文译注：[HalluFDB：全双工语音对话模型幻觉与交互行为评测基准](../references/03-agent-benchmarks/61-HalluFDB-全双工语音对话模型幻觉与交互行为基准.md)（Zhang et al., 2026）
- [4] 本仓库中文译注：[NextDuplex：中文电话客服全双工语音智能体三层评测基准](../references/03-agent-benchmarks/62-NextDuplex-中文电话客服全双工语音智能体三层评测基准.md)（NextDuplex Team, 2026）
- [5] Défossez et al. (2024). *Moshi: a speech-text foundation model for real-time dialogue*. Kyutai. https://arxiv.org/abs/2410.00037
- [6] Wang et al. (2024). *AudioBench: A Universal Benchmark for Audio Large Language Models*. https://arxiv.org/abs/2406.16020
- [7] ASVspoof Consortium. *ASVspoof 5: Crowdsourced Speech Data, Deepfakes, and Adversarial Attacks at Scale*. https://www.asvspoof.org/
- [8] 配套模板：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md)
