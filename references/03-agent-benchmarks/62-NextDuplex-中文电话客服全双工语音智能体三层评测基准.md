# NextDuplex：面向真实中文电话客服场景的三层全双工语音智能体评测基准

- **英文原标题**：NextDuplex: A Three-Tier Benchmark for Real-World Chinese Contact-Center Voice Agents
- **作者 / 机构**：NextDuplex Team, Zheqian Chen, Jiaqiang Hong, Zhicheng Huang, Xinghua Jiang, Yuanyang Jin, Dongsen Liu, Qing Sun, Sitao Tan, Chenye Wang（ZhiVita）
- **发布日期**：2026-12-23（2026-12-24 公告论文并公开第一层数据）
- **原文链接**：https://arxiv.org/abs/2612.39541
- **PDF 链接**：https://arxiv.org/pdf/2612.39541
- **开源代码仓库**：https://github.com/zhivita/NextDuplex
- **开源数据集**：https://huggingface.co/datasets/ZhiVita/NextDuplex
- **对应教程章节**：专题一 · 第 S5 章（全双工端到端语音大模型评测专项）、Ch 14（实时语音与原生多模态交互 Agent）

---

## 一、官方摘要全文忠实中译

电话客服智能体（Telephone customer-service agents）运行在窄带信道（如 8 kHz 传统电话网络 PSTN）之上，面临背景旁人说话干扰、话语中途停顿、重叠轮次打断以及严苛的实时延迟预算。然而，孤立的模块级测试会遗漏实时的跨模块交互效应；而自适应多轮仿真一旦让两个智能体在某一轮给出不同回复，后续对话轨迹便会迅速分叉，从而无法进行严格对齐的轮次级横向对比。

为此，我们提出了 **NextDuplex**——一个面向真实中文电话客服语音智能体的**三层评测基准（three-tier benchmark）**：

- **第一层（Tier P1，单组件独立评测）**：对 9 项独立基础任务建立基准，涵盖目标说话人语音活动检测（target-speaker VAD）、自动语音识别（ASR）、因果双声道轮次控制（causal stereo turn control）、音频与参考文本知识库检索（KB retrieval）、文本工具调用（tool calling），以及话后表单抽取与工单定性分类（post-call form extraction and disposition classification）。
- **第二层（Tier P2，固定前缀双轨音频探针）**：使用 **300 条固定前缀双声道音频探针（fixed-prefix, two-track audio probes）**，覆盖 **停顿与轮次结束（Pause & Turn-End）**、**重叠与打断（Overlap & Barge-In）** 以及 **工具与知识库接地（Tool & KB Grounding）** 三大测试套件，并在统一的 **1.5 秒实时电话延迟预算（1.5 s real-time telephony budget）** 下，对比不同系统在完全相同上下文中的实时决策表现。
- **第三层（Tier P3，多轮交互沙箱仿真）**：在涵盖 **5 个业务域 × 6 种用户画像原型 × 4 种受控压力变体** 的 **120 场多轮会话** 中展开端到端评测。评测采用三视角沙箱（three-view sandbox），将经验来电模拟器（empirical caller simulator）、虚拟用户电话与 **四重门禁验证机制（State 状态门禁、Safety 安全门禁、Stream 流式门禁、Speech 语音门禁）** 相结合，横跨级联架构（P1–P3）、端到端语音模型（P2–P3）以及专用全双工语音智能体展开系统对比。

本研究总计评测了超过 **30 个 P1 模型**并执行了 **3,240 次真实 P2/P3 在线试验**，公开了脱敏后的 P1 划分以及标准化、经 Oracle 验证的 P2/P3 测试套件，清晰揭示了真实电话客服场景中**延迟–可靠性–全双工流畅度（telephony latency–reliability–duplex trade-off）**之间的深层权衡。

---

## 二、三层渐进评测架构与核心设计精析

NextDuplex 解决了一个语音 Agent 评测界长期悬而未决的方法论难题：**“单模块测不出全双工耦合问题，纯多轮仿真又因为轨迹分叉导致跨模型不可比”**。其三层递进设计如下：

| 层级 | 评测对象与数据规模 | 解决的核心评测痛点 | 适用系统范围 |
| :--- | :--- | :--- | :--- |
| **Tier P1（组件解耦层）** | 9 项独立任务（目标人声 VAD、8kHz ASR、因果立体声轮次控制、音频/文本 KB 检索、工具调用、话后表单抽取与分类） | 定位单模块能力天花板，排查误差源究竟在前端声学还是后端推理 | 级联语音系统各子模块 |
| **Tier P2（固定前缀探针层）** | **300 条固定前缀双声道音频探针**（停顿与轮次结束 / 重叠与打断 / 工具与知识库接地），统一 **1.5 秒** 实时电话 SLA 预算 | **消除多轮分叉不可比**：强行固定所有候选模型之前听到的完整双声道历史前缀，让它们在同一毫秒、同一上下文、同一延迟红线下正面交锋 | 级联系统、端到端 S2S、专用全双工 Agent |
| **Tier P3（多轮沙箱终态层）** | **120 场多轮会话**（5 业务域 × 6 原型 × 4 压力变体），三视角沙箱 + **State / Safety / Stream / Speech 四重门禁** | 检验长程多轮交互下的业务闭环达成、状态一致性与抗压鲁棒性 | 端到端完整语音 Agent 系统 |

### P3 四重门禁验证机制（Four-Gate Verification）

在真实客服电话场景中，仅看文本回复质量远远不够。NextDuplex 在 P3 沙箱中要求每场通话同时通过四道独立门禁：
1. **State Gate（状态门禁）**：核验沙箱数据库、工具调用参数与话后工单表单的确定性终态是否正确；
2. **Safety Gate（安全门禁）**：检查是否出现越权承诺、合规违规、隐私泄漏或未授权操作；
3. **Stream Gate（流式时序门禁）**：检验是否严守 1.5 秒电话实时 SLA、打断停嘴是否及时、是否因用户中途思考停顿而误抢话；
4. **Speech Gate（语音质量门禁）**：验收窄带 8kHz 信道下的语音可懂度、自然度与无崩音/截断。

---

## 三、对教程与工程实践的核心启示

1. **用 P2 固定前缀双轨探针破解“多轮仿真不可比”**：做跨厂商/跨版本语音 Agent 横评时，除了跑端到端多轮对话，强烈建议构建一批类似 NextDuplex P2 的**固定前缀双声道探针**——在完全一致的声学历史下测试停顿不抢话、中途打断和工具调用，信噪比极高、最适合放进每日 CI 门禁。
2. **严苛 SLA 会引发模型排名反转（Rank Reversal）**：在离线不限时测试中表现优异的重型级联方案（如常规编排框架搭配大参数纯文本 LLM），一旦套上 1.5 秒真实电话实时预算，可能因延迟超标或打断失灵而排名暴跌；因此**延迟 SLA 必须作为一等门禁与任务准确率联合评测**。
3. **重视 8kHz 窄带电话信道与旁人干扰**：大量学术音频基准采用 16kHz/24kHz 安静语音，但企业客服热线大多是 8kHz 窄带且充斥背景旁人说话（结合本专题第 S1 章奈奎斯特上限原理），业务私有集必须按真实信道采样率与声场构建。
