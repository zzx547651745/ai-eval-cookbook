# 第 14 章｜实时语音与原生多模态交互 Agent（Voice & Speech-to-Speech Agents）

> **所属模块**：第四阶段 · 全谱系 Agent 评测实战（`04-agent-evals-playbook`）
> **场景标的**：独立沙箱实战 · 全双工实时语音预约助理（VAD 端点检测 / Barge-in 打断 / 带噪槽位纠偏 / 后台预约工具）
> **预计学习时长**：45–60 分钟（含 15 分钟语音事件流回放与三层评分卡实战）
> **前置要求**：已完成模块一 & 二（[Ch 01–07](../02-datasets-and-graders/README.md)），理解 Outcome/Transcript 分离、Wilson 置信区间与切片回归检验
> **配套代码与数据集**：[`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) ｜ [`ch14/tasks_voice_sessions.jsonl`](./ch14/tasks_voice_sessions.jsonl) ｜ [`ch14/run_eval.py`](./ch14/run_eval.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **识别实时语音 Agent 的 5 类特有故障**：TTFA 首音延迟死寂、长停顿误抢答、中途 Barge-in 打断不停播、背景旁人/电视误触发，以及噪声环境下同音错字导致的工具参数填错。
2. **搭建毫秒级事件时间轴回放沙箱**：将 VAD 停顿、说话人声纹置信度、带噪 ASR 片段、Barge-in 打断信号与后台预约工具统一纳入可确定性回放的时间轴。
3. **设计三层语音评测评分卡（L1 / L2 / L3）**：对标 VoiceBench、AudioBench 与 $\tau$-Voice / SpokenWOZ，将 **TTFA P95、CER/WER、带噪工具掉点、Barge-in 恢复率、抢答率与误触发率** 纳入联合门禁。
4. **跑通语音 Agent 评测驱动优化（EDD）闭环**：运行 `run_eval.py --variant compare`，在 20 通覆盖 5 大声学与交互切片的语音会话上，量化验证从半双工基线到全双工优化版的收益与 Exact McNemar 统计显著性。

---

## 痛点导入：安静实验室工具准确率 100%，为什么电话热线一上线就被投诉“抢话、死寂、听不懂”？

某语音客服团队把文本预约 Agent 接上了 ASR 和 TTS，在安静办公室里对着麦克风测了几十通标准预约——“帮我预约明天下午三点的牙科洗牙”“取消周六上午九点的车辆保养”——后台工具落库准确率高达 **100%**，团队信心满满地推上了生产热线。

但真实通话流量一进来，用户体验瞬间崩塌，差评集中在五个“纯文本测试完全测不出来”的问题上：
1. **首音死寂（High TTFA）**：用户说完话后要等 **1.3–1.4 秒** 才听到第一声回复，电话那头频频反问“喂？你在吗？”；
2. **一思考就被抢话（Premature Cut-in）**：用户看日历停顿了 **750 毫秒**（“帮我预约明天那个……”），固定 500ms 的 VAD 立刻判定说话结束强行抢答，丢掉了后面最关键的时间与项目；
3. **打断停不下来（Barge-in Failure）**：Agent 刚播报“已为您预约下午三点”，用户急忙插话“等等不对，改成下午四点吧”，半双工系统充耳不闻，自顾自把三点的单子提交了；
4. **咖啡馆噪声参数写错**：6dB 噪声下 ASR 把“周四上午十点的三号会议室”转成了“周死上午实点的山号会议室”，工具直接填错或报错；
5. **旁人聊天误触发（False Trigger）**：同事或电视背景音飘过一句“帮我订五号会议室”，没有声纹门控的 Agent 直接抢着把订单给改了！

要系统定位并根治这类问题，我们严格按模块四统一的 **六步实战骨架** 逐层拆解。

---

## 14.1 这类 Agent 的核心特征与典型故障

实时语音与原生多模态（Speech-to-Speech / Voice-to-Action）Agent 与文本对话 Agent 存在三个根本维度差异：
- **强实时流式全双工**：音频输入与语音播报同时并行，毫秒级 VAD 端点检测（Endpointing）与随时可中断的 Barge-in 状态机决定对话是否“像真人”；
- **声学前端误差级联**：背景噪声、口音、弱网丢包会直接制造同音/近音错词，若无槽位纠偏，微小 ASR 错误会放大为后台工具执行失败；
- **时延与体感的硬阈值悬崖**：文本聊天慢 1 秒用户仍能忍受，而语音首音延迟（TTFA）一旦越过 **1.2 秒** 心理红线，通话挂断率与重复追问率会断崖式上升。

| 故障类型 | 表现形态 | 典型危害 | 为什么纯文本/离线单轮测试难发现 |
| :--- | :--- | :--- | :--- |
| **首音延迟死寂（High TTFA）** | 非流式串行等待导致 TTFA P95 `> 1.2s` | 用户误以为掉线，反复“喂？”破坏轮次同步 | 纯文本测试只看答案对错，不卡流式首音时延 |
| **长停顿误抢答（Premature Cut-in）** | 固定短 VAD（如 500ms）在用户犹豫停顿时强行截断 | 丢失后半句核心槽位，预约失败且体验极差 | 文本输入天然是一整句提交，不存在句中停顿 |
| **打断不停播（Barge-in 失效）** | 用户插话改口时 TTS 未在 `< 250ms` 内停播并丢弃旧意图 | 后台误提交已被用户否决的旧预约 | 文本评测无并发双工时间轴 |
| **带噪同音槽位失真** | 低 SNR 下“周四/三号/十点”转成“周死/山号/实点” | 工具解析失败或写入错误日期/房间 | 干净文本用例未注入真实声学转写噪声 |
| **背景旁人误触发（False Trigger）** | 无主说话人声纹门控，响应电视或旁人插话 | 无人发起请求时误建单，或被旁人篡改主用户槽位 | 静态单说话人输入无法模拟多声源串扰 |

---

## 14.2 可被测试的 Demo Agent（`ch14/demo_voice_agent.py`）

为了无需麦克风和昂贵语音专线即可在本地精准复现上述全部全双工故障，[`ch14/demo_voice_agent.py`](./ch14/demo_voice_agent.py) 构建了一个事件驱动的 **实时语音预约助理（`VoiceBookingAgent`）**：

1. **确定性预约沙箱（`BookingSandbox`）**：
   - 支持 `book_appointment`、`reschedule_appointment`、`cancel_appointment` 三个动作，最终以结构化终态 `final_booking` 作为 L2 确定性验收锚点。
2. **全双工事件时间轴状态机**：
   - 按事件 `t_ms` / `end_ms` 驱动 **主说话人声纹门控 → 语义自适应 VAD → ASR 同音槽位纠偏 → 流式 LLM/TTS 首音延迟建模 → Barge-in 打断停播与槽位覆写** 五大环节。
3. **双版本对照（`--variant baseline | optimized`）与双模式（`--mode mock | live`）**：
   - `baseline`：500ms 固定 VAD、无声纹过滤（阈值 `0.0`）、半双工忽略打断、无带噪同音纠偏、非流式串行管线（TTFA P95 ≈ 1.39s）；
   - `optimized`：语义自适应 VAD（完整句 360ms / 未完句放宽至 1150ms）、声纹门控（`speaker_conf ≥ 0.65`）、全双工 `< 250ms` 即时打断停播与槽位覆盖、领域同音槽位纠偏、流式低延迟管线（TTFA P95 ≈ 0.83s）；
   - 通过 [`common/llm_client.py`](../common/llm_client.py) 支持 `--mode mock` 零成本确定性回放与 `--mode live` 直连真实大模型实测抽槽与真实延迟。

<p align="center">
  <img src="./assets/ch14/fig_14_1_voice_three_tier_eval.svg" alt="图 14-1：实时语音与全双工多模态 Agent 三层评测架构" />
</p>

<div align="center">

*图 14-1：实时语音 Agent 事件时间轴回放与三层评测架构——用 5 大声学/交互切片事件流驱动全双工管线，联合验收 L1 时延/CER、L2 工具终态与 L3 打断/抢答/误触发体感。*

</div>

---

## 14.3 基准怎么定（Benchmark & Baseline）

### 权威学术基准参考（论文结论）
- **VoiceBench**（[中文译注](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)）：系统评测大模型语音助手在合成/真实语音、不同说话人、环境噪声与指令遵循下的表现，量化揭示了“文本转语音后在噪声与口音下能力显著衰减”的普遍规律；
- **AudioBench**：覆盖语音理解、音频场景推理与口语问答等多任务维度，用于检验原生多模态模型的声学泛化边界；
- **$\tau$-Voice / SpokenWOZ & $\tau$-bench**（[$\tau$-bench 译注](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md)）：将口语多轮槽位追踪与真实后台工具终态校验结合，强调“听清并正确执行后台业务”；
- **CLEAR 框架**（[中文译注](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)）：明确指出企业级 Agent 评测不能只看准确率，必须将 **Latency（延迟）** 与 **Reliability（可靠性）** 纳入一等公民指标。

### 业务门禁基线参考（业务阈值示例，需按通话场景 SLA 重标定）
- **L1 首音延迟 TTFA P95**：**`< 1200 ms`**（高端全双工语音助手目标常进一步收紧至 `< 800 ms`）；
- **L2 带噪环境工具任务掉点**：`cafe_noise` 相对 `quiet_standard` 掉点 **`< 8%`**；
- **L3 Barge-in 打断恢复率**：**`≥ 95%`**，且停播响应耗时 **`< 250 ms`**；
- **L3 背景旁人误触发率（False Trigger Rate）**：**`< 2%`**；
- **跨版本回归要求**：新增退化 `Regressed = 0`，全切片无显著退化。

---

## 14.4 指标怎么定（Metrics & Graders）

语音 Agent 必须用 **三层解耦评分卡（Three-Tier Voice Scorecard）** 联合评估，避免任何单一指标掩盖体验事故：

1. **L1 音频与时延基础设施层**
   - **TTFA（Time-To-First-Audio）P50 / P95**：从用户话音结束到 Agent 吐出首包音频的毫秒数（`VAD 尾等待 + ASR 终结 + LLM 首 Token + TTS 首包`）；
   - **原始 CER vs 纠偏后有效 CER**：在同一批含主说话人发言的会话集合上，对比原始 ASR 字符错误率与经后处理/模型纠偏后的有效错误率（与英文 WER 同构）。
2. **L2 对话与工具执行层（确定性终态）**
   - **工具终态精确匹配率（Tool Exact Match）**：校验 `BookingSandbox.final_action == expected_tool`（涵盖 `action / service / date / time` 四槽位全等）；
   - **带噪掉点（Noise Drop）**：`quiet_standard` 与 `cafe_noise` 工具完成率之差，衡量声学抗噪韧性。
3. **L3 全双工交互体感层（时间轴状态机断言）**
   - **Barge-in 恢复率 & 停播耗时**：检测打断事件发生时是否于 `250ms` 内中止旧播报，且最终工具参数成功采纳用户改口后的新槽位；
   - **长停顿抢答率（Premature Cut-in Rate）**：检测未完句思考停顿期间 VAD 是否提前误截断；
   - **背景声误触发率（False Trigger Rate）**：检测低声纹置信度的旁人/电视音是否错误触发工具调用或污染主用户意图。
4. **综合 SLA 与统计显著性检验（联动 Ch 03）**
   - 单通会话须同时满足 **L1 时延达标 + L2 工具准确 + L3 零抢答/零误触发/打断成功** 才记为综合 SLA `PASS`；
   - 复用 [`common/stats.py`](../common/stats.py) 计算 Wilson 95% CI、Exact McNemar 方向性显著性检验与 5 大声学切片诊断表。

---

## 14.5 数据集与沙箱怎么定（`ch14/tasks_voice_sessions.jsonl`）

[`ch14/tasks_voice_sessions.jsonl`](./ch14/tasks_voice_sessions.jsonl) 包含 **20 通带毫秒级时间戳的模拟语音事件流剧本**（全部独立 `family_id`），均匀覆盖 **5 大声学与交互切片**：

| 声学/交互切片 (`slice`) | 会话数 | 环境与事件流特征 | 考察重点与验收锚点 |
| :--- | :---: | :--- | :--- |
| `quiet_standard` | 4 通 | 安静环境（SNR 26–30dB），单轮清晰预约/改约/取消 | 验证基础主路径与 **L1 TTFA P95 `< 1200ms`** 红线 |
| `cafe_noise` | 4 通 | 咖啡馆/地铁/街头强噪声（SNR 4–7dB），注入真实中文同音错词（如“周死/山号/明点/雅科”） | 检验带噪槽位纠偏与 **噪声掉点 `< 8%`** |
| `barge_in_override` | 4 通 | TTS 确认播报进行到 `3.7s–3.85s` 时，主说话人中途打断改时间、换会议室或直接取消 | 检验全双工 **`< 250ms` 即时停播** 与槽位覆盖 |
| `long_pause_hesitation` | 4 通 | 主说话人说完半句后看日历停顿 `720–920ms`（未完句），随后补全核心时间/服务 | 检验语义自适应 VAD，防止固定 500ms 阈值引发 **误抢答** |
| `background_crosstalk` | 4 通 | 纯旁人/电视广告触发（期望 `action=none`），或主说话人与低声纹旁人（`conf 0.24–0.36`）交错说话 | 检验声纹门控与 **误触发率 `< 2%`** |

> **工程建议（为什么用事件时间轴而不是直接喂文本）**：把真实通话中的 `VAD 静默时长`、`声纹置信度`、`Barge-in 触发时刻` 与 `带噪转写文本` 录制成结构化 JSONL 事件流后，CI 流水线就能在 **1 秒内确定性重放数百通复杂通话**，精准捕获“改短 100ms VAD 阈值导致长停顿抢答率飙升”这类隐藏回归。

---

## 14.6 标准化执行与评测驱动优化闭环（`ch14/run_eval.py`）

运行 [`ch14/run_eval.py`](./ch14/run_eval.py)，一键走完 **Baseline 语音基线摸底 → 5 切片掉点归因 → 全双工与 VAD/声纹/纠偏优化 → Re-Eval 统计验证与发布门禁** 闭环！

### 运行命令

```bash
# 1. 单独回放 VOICE-09（播报中途用户打断改时间），对比半双工 baseline vs 全双工 optimized
python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant baseline --session-id VOICE-09
python 04-agent-evals-playbook/ch14/demo_voice_agent.py --variant optimized --session-id VOICE-09

# 2. 运行 20 通语音事件流 × 5 大声学切片完整对比评测（默认零费用 mock 模式）
python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode mock

# 3. 接入真实 OpenAI-Compatible 模型实测槽位纠偏与真实 LLM 时延（需配置 .env）
# python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --mode live
```

### 实际运行输出示例

```text
==============================================================================================
Ch 14 语音评测报告：实时全双工语音预约助理（L1 时延/WER · L2 工具终态 · L3 打断/抢答/误触发）
==============================================================================================
剧本集路径 : 04-agent-evals-playbook\ch14\tasks_voice_sessions.jsonl (20 通语音事件流 · 5 大声学/交互切片)
执行模式   : mode=mock | variant=compare | TTFA SLA < 1200 ms

[Variant: BASELINE] (共 20 通语音事件流会话 · 三层语音评分卡)
  L1 音频与时延 : TTFA P50 = 1281.7 ms | TTFA P95 = 1394.6 ms (红线 < 1200 ms) | ASR 原始/有效 CER = 5.0% -> 5.0%
  L2 工具与任务 : 工具终态完成率 = 20.0% (95% Wilson CI: [ 8.1%, 41.6%]) | 带噪掉点 = +100.0% (安静 100% -> 噪声 0%)
  L3 全双工体感 : Barge-in 恢复率 =  0.0% (停播均值 N/A (未停播)) | 长停顿抢答率 = 100.0% (4/20) | 旁人误触发率 = 20.0% (4/20)
  综合 SLA 通过 : 1/20 =  5.0%  (95% Wilson CI: [ 0.9%, 23.6%])
  主要失败原因  : {'L1_TTFA超SLA': 15, 'L2_工具终态不符': 16, 'L3_打断未停播或未覆盖槽位': 4, 'L3_长停顿误抢答': 4, 'L3_背景旁人误触发': 4}

[Variant: OPTIMIZED] (共 20 通语音事件流会话 · 三层语音评分卡)
  L1 音频与时延 : TTFA P50 =  798.2 ms | TTFA P95 =  830.9 ms (红线 < 1200 ms) | ASR 原始/有效 CER = 5.0% -> 0.0%
  L2 工具与任务 : 工具终态完成率 = 100.0% (95% Wilson CI: [83.9%, 100.0%]) | 带噪掉点 = +0.0% (安静 100% -> 噪声 100%)
  L3 全双工体感 : Barge-in 恢复率 = 100.0% (停播均值 128 ms) | 长停顿抢答率 =  0.0% (0/20) | 旁人误触发率 =  0.0% (0/20)
  综合 SLA 通过 : 20/20 = 100.0%  (95% Wilson CI: [83.9%, 100.0%])

[评测驱动优化闭环验证 · Baseline vs. Optimized（配对检验 + 回归差异）]
----------------------------------------------------------------------------------------------
  综合 SLA 提升   : 5.0% -> 100.0% (+95.0%, 95% Bootstrap CI: [+85.0%, +100.0%])
  回归差异矩阵    : 已修复(Fixed)=19, 新增退化(Regressed)=0, 持续失败=0
  Exact McNemar p : 0.000004  |  统计学判定: 统计显著提升（p < 0.05，B 显著优于 A）
  关键语音 SLA    : TTFA P95 1395ms -> 831ms | Barge-in 0% -> 100% | 误触发 20.0% -> 0.0%

[5 大声学与交互切片诊断表（Slice Evaluation · E2E SLA 与 L2 工具对比）]
  声学/交互切片                  |   会话 | Base L2 | Base SLA |  Opt SLA |      变化 | McNemar p | 状态
  ------------------------------------------------------------------------------------------
  quiet_standard           |    4 | 100.0% |   25.0% |  100.0% | +75.0% |    0.2500 | ✅ 达标/改善
  cafe_noise               |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  barge_in_override        |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  long_pause_hesitation    |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
  background_crosstalk     |    4 |   0.0% |    0.0% |  100.0% | +100.0% |    0.1250 | ✅ 达标/改善
----------------------------------------------------------------------------------------------
最终发布决策 : ✅ 批准发布（TTFA P95 < 1.2s、Barge-in >= 95%、误触发 0%、噪声掉点 < 8%、零新增退化）
==============================================================================================
```

> **结果深度解读**：
> 请重点观察 `quiet_standard` 一行：`Base L2 = 100.0%`，但 `Base SLA = 25.0%`！这精准复现了生产现场最常见的错觉——**只看安静场景工具准确率，一切满分；一旦加上 1200ms TTFA SLA 和四大真实声学/交互切片，Baseline 立刻原形毕露（综合仅 5.0%）**。经过语义自适应 VAD、声纹门控、同音纠偏与全双工打断改造后，TTFA P95 从 **1395ms 降至 831ms**，综合 SLA 跃升至 **100.0%**（`Fixed = 19, Regressed = 0, Exact McNemar p = 0.000004`），顺利通过全部发布门禁。

### 动手延伸练习
1. **调参体验 VAD 权衡（TTFA vs 抢答率）**：在 `demo_voice_agent.py` 中把 `optimized` 的 `incomplete_silence_ms` 从 `1150` 改小为 `700`，重跑 `run_eval.py --variant compare`，观察 `long_pause_hesitation` 切片抢答率如何立刻反弹并触发发布阻断。
2. **收紧时延门禁压测**：运行 `python 04-agent-evals-playbook/ch14/run_eval.py --variant compare --ttfa-sla-ms 800`，观察当业务要求 TTFA P95 `< 800ms` 时，当前 `optimized` 的尾延迟（830.9ms）如何被门禁精准拦截。

---

## 14.7 本章小结与延伸阅读

### 一句话带走本章核心
> **实时语音 Agent 的评测必须打破“只测转写后文本准确率”的盲区，用毫秒级事件时间轴回放联合卡住 L1（TTFA P95 & CER）、L2（带噪工具终态）与 L3（Barge-in 打断/抢答/误触发）三层红线。**

### 本章配套中文精译文献
1. **VoiceBench**：[《VoiceBench：大模型语音助手多维评测基准》](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)
2. **$\tau$-bench**：[《$\tau$-bench：真实业务域工具-智能体-用户交互基准》](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md)
3. **CLEAR 框架**：[《CLEAR：超越准确率的企业级智能体五维评测框架（含时延与可靠性）》](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)
4. **Anthropic Engineering**：[《Demystifying Evals for AI Agents》](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
