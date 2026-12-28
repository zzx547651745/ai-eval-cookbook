# 专题一 · 第 S3 章 语音翻译（ST）与跨语种同传模型评测专项

掌握了同语种的语音转写（ASR）评测之后，让我们把难度再推进一步：如果发言人说的是中文，而屏幕或耳机里需要实时呈现英文、日文或西班牙文，也就是进入**语音翻译（Speech Translation, ST）与同声传译（Simultaneous Speech Translation, SimulST）**领域，评测方法会发生什么质变？

在跨国视频会议、出海客服和实时翻译耳机等真实产品中，团队最常遇到的困惑有三个：
- 第一，最终译文明显翻错了，研发却互相扯皮——做翻译的说“是前面 ASR 听错了”，做语音的说“是后面翻译模型乱翻”；
- 第二，同一句完全地道正确的英文意译，为什么 `BLEU` 分数只有 `23.5`，而 `chrF++` 和 `COMET` 却给出了完全不同的判断？
- 第三，用于实时同传时，模型 A 翻译极其地道但慢了整整 4 秒，模型 B 反应飞快却语序颠倒，怎么从毫秒级吐词时间戳里精确算出同传滞后延迟（`AL` / `LAAL`）并画出客观的质量–延迟帕累托前沿？

本章继续沿着**模型架构特点 → 数据集准备 → BLEU / chrF++ / COMET / 级联归因 / 同传 AL-LAAL 底层实现原理与方案 → 零依赖实战代码**的闭环，把语音翻译与同声传译评测的每一个技术细节讲透。

---

## S3.1 级联式 vs. 端到端语音翻译：特点与核心难点

今天的语音翻译系统存在两条并行的技术路线，各自有着鲜明的优缺点与评测侧重点，如图 S3-1 所示。

<p align="center">
  <img src="./assets/s03/fig_s3_1_cascade_vs_e2e_st.svg" alt="图 S3-1：级联式语音翻译 vs 端到端语音翻译架构与错误归因对比" />
</p>

<div align="center">

*图 S3-1 语音翻译双路线对照：级联架构（ASR + MT）易于拆解归因但面临误差放大与延迟叠加；端到端架构低延迟、保语气，但属于黑盒需靠多维切片诊断*

</div>

**路线 A 是经典的级联架构（Cascade：ASR → 文本清洗/顺滑 → MT 翻译）。** 优势在于工业生态极度成熟——可以把市面上最强的中文 ASR 与最强的大模型翻译自由拼装，也极其容易挂载企业术语表。但它有两个绕不开的软肋：一是**误差级联放大（Error Propagation）**，一旦前端 ASR 把专有名词“星河科技”听成了“新河客机”，后端 MT 就会忠实地翻译成 `Xinhe Airliner`；二是**韵律与情绪信息在转成纯文本的瞬间全部丢失**，比如口语里的反问语气或重音强调。

**路线 B 是端到端语音翻译（E2E-ST，如 SeamlessM4T、Whisper-ST、Qwen-Audio / 端到端 Audio LLM）。** 它跳过中间转写环节，直接从源语音频编码映射到目标语文本甚至目标语语音（S2ST）。端到端方案天然避免了中间层延迟叠加，能够感知说话人的语气重音，但在小语种和专业垂直领域常受限于“语音→目标语”平行语料稀缺，且因为缺少中间转写文本，出了错就像黑盒一样更难定位根因。

而当业务要求**边说边翻（同声传译 SimulST）**时，还会多出一道跨语种障碍——**语序重排（Word Order Reordering）**。中文和日文/德文/英文的动词位置常常相反（例如日文的否定词在句尾），模型不等说完就抢着翻极易南辕北辙，等整句说完再翻又会让听众干等数秒。

---

## S3.2 如何准备语音翻译评测数据集？

1. **主流公开基准（用于基座初筛）**：
   - **`CoVoST 2`**：基于 Common Voice 构建的多语种语音翻译基准，覆盖 21 种源语言到英文及英文到 15 种目标语言，口音丰富；
   - **`FLEURS`**：Google 开源的 102 语种平行语音集，特别适合做**双向跨语种横向对比**；
   - **`MuST-C`**：基于 TED 演讲的多语种长音频翻译集，天然包含口语停顿、长难句和篇章上下文，是测试会议同传的黄金公开集。
2. **业务私有语音翻译集构造要点**：
   - **三元组存储**：每条样本尽量同时保留 **`(源语音频, 人工校对源语转写 gold_src, 人工参考译文 gold_tgt)`** 三元组——缺少 `gold_src` 就无法做“Oracle-ASR 归因实验”。
   - **覆盖四类高危切片**：专业术语与品牌名、长难句跨语种倒装、带口语重复/犹豫词（“那个、呃、就是说”）的自发口语、以及带背景噪声的跨国会议录音。
   - **同传场景必须保留词级时间戳**：每条待测音频需具备源语语音时长与词级起止时间戳，才能算出每一段译文吐出时的真实滞后延迟。

---

## S3.3 核心原理与实现方案：BLEU、chrF++、COMET、级联归因与同传 AL / LAAL

### S3.3.1 字面匹配指标实现：Clipped N-gram BLEU 与 `chrF++`

#### 1. BLEU-4 的底层实现与 SacreBLEU 冻结签名
很多工程师知道 BLEU 算的是 1–4 元语法重合度，但在自己写评测或对比不同论文数据时常踩两个大坑：**未做截断计数（Clipped Count）** 和 **分词器口径不统一**。

标准 BLEU-4 的严格实现包含三步：
1. **截断 n-gram 精度（Modified / Clipped Precision $p_n$）**：如果参考译文里只出现 1 次 `"the"`，模型输出了 7 次 `"the"`，分子只能按 $\min(\text{count}_{\text{hyp}}, \text{count}_{\text{ref}}) = 1$ 计数，防止模型靠狂吐高频词刷分：
   $$p_n = \frac{\sum_{g \in \text{hyp}} \min\bigl(\text{cnt}_{\text{hyp}}(g),\ \text{cnt}_{\text{ref}}(g)\bigr)}{\sum_{g \in \text{hyp}} \text{cnt}_{\text{hyp}}(g)}$$
2. **长度惩罚（Brevity Penalty, BP）**：防止模型只输出极短的 2 个高把握词拿到 $p_1 = 100\%$。当候选长度 $c < r$（参考长度）时施加指数衰减：
   $$\text{BP} = \begin{cases} 1, & c \ge r \\ \exp(1 - r / c), & c < r \end{cases}$$
3. **几何平均合成**：$\text{BLEU} = \text{BP} \cdot \exp\left(\frac{1}{4}\sum_{n=1}^{4} \ln p_n\right) \times 100$。注意：**语料级 BLEU 必须先累加全语料的截断命中数与总 n-gram 数再算 $p_n$**；单句算 BLEU 时若 4-gram 命中为 0 会导致 $\ln 0$ 整句归零，因此句级需做加一平滑（Add-1 / `exp` smoothing）。

> **工程红线（SacreBLEU 分词冻结）**：如果目标语是中文或日文，直接按空格算 BLEU 会彻底失效！生产环境**严禁自己随意分词后算 BLEU**，必须统一使用 `sacrebleu` 并固定显式分词器签名（英文用 `13a`、中文用 `zh`、日文用 `ja-mecab`），在报告里打印 `sacreBLEU signature`。

#### 2. `chrF++` 的实现原理（为什么它比 BLEU 更稳健）
`chrF++`（Popović, 2017）放弃了脆弱的纯词级匹配，改为同时计算**字符级 1–6 gram** 与 **词级 1–2 gram** 的宏平均精确率 $\text{chrP}$ 和召回率 $\text{chrR}$，再取偏重召回率（$\beta = 2$）的 $F_\beta$ 调和平均：

$$\text{chrF++} = \frac{(1 + \beta^2) \cdot \text{chrP} \cdot \text{chrR}}{\beta^2 \cdot \text{chrP} + \text{chrR}} \times 100 \qquad (\beta = 2)$$

因为它在字符子串层面工作，既不依赖中文/日文分词器，也能对德语/俄语等形态变化丰富的语言给出平滑的部分得分（词根对、词尾微差不会直接判零分）。

---

### S3.3.2 语义评测实现：COMET 与双语 LLM 裁判

无论是 BLEU 还是 `chrF++`，本质上都只看表层字面重合。只要译文换了同义表达（例如把 `"refund the full amount to the original payment method"` 意译为 `"send all the money back via the original payment channel"`），字面指标就会大幅误杀。

业界当前的黄金补位方案是两类**语义级评测器**：
1. **神经语义模型（`COMET-22` / `XCOMET`）**：基于跨语种预训练编码器（如 XLM-R），同时编码三元组 `(源文 src, 候选译文 mt, 参考译文 ref)`，提取三者的交互表征后回归预测人工 MQM 质量分（范围 `0–1`）。如果手头没有参考译文，也可使用无参考版 **`COMET-QE`** 仅凭 `(src, mt)` 做线上质量巡检。
2. **校准后的双语 LLM-as-a-Judge（结合 Ch 06–07 原子 Rubric）**：按 MQM 错误分类法逐条判定是否存在**漏译（Omission）**、**错译/极性反转（Mistranslation，如漏掉否定词“不”）**、**术语违背（Terminology）**与**不流畅（Fluency）**，再用人工金标集核验裁判一致率。

---

### S3.3.3 级联错误归因方案：Oracle-ASR 剥离法

面对级联式语音翻译（ASR + MT），用同一套 MT 模型跑两次即可彻底终结团队扯皮：
- **实跑路径**：$\text{Audio} \xrightarrow{\text{ASR}} \hat{X} \xrightarrow{\text{MT}} \hat{Y}_{\text{cascade}}$
- **Oracle 路径**：直接将人工校对的完美源语转写 $X^*$ 喂给同一个 MT 模型：$X^* \xrightarrow{\text{MT}} \hat{Y}_{\text{oracle}}$

计算两者的质量差值 $\Delta Q = \text{Score}(\hat{Y}_{\text{oracle}}) - \text{Score}(\hat{Y}_{\text{cascade}})$：
- **$\Delta Q$ 显著为正且 ASR 存在错词** → 误差由前端 ASR 听错引发级联雪崩，优先修 ASR 声学模型或业务热词；
- **$\text{Score}(\hat{Y}_{\text{oracle}})$ 本身很低** → 前端听得再准也没用，问题出在后端 MT 术语词表、语序或顺滑模块。

---

### S3.3.4 同声传译延迟实现原理：Average Lagging (`AL`) 与 Length-Adaptive `LAAL`

在同声传译（SimulST）中，假设一段源语音频总时长为 $T_{\text{src}}$ 秒，模型边听边吐出了 $|Y|$ 个目标词，其中第 $t$ 个词吐出时已经读取的源音频时间戳记为 $d(t)$（单位：秒，$t = 1, \dots, |Y|$）。

如果存在一个“零思考延迟、匀速同步输出”的理想同传系统，它的产出速率是 $\gamma = |Y| / T_{\text{src}}$，第 $t$ 个词的理想吐出时刻为 $(t - 1) / \gamma$。真实系统相对于理想系统的平均滞后（Ma et al., 2019）即定义为 **AL（Average Lagging）**：

$$\text{AL} = \frac{1}{\tau} \sum_{t=1}^{\tau} \left( d(t) - \frac{t - 1}{\gamma} \right), \qquad \tau = \min\bigl\{t \mid d(t) \ge T_{\text{src}}\bigr\}$$

其中 $\tau$ 是模型**首次读完整个源音频时的词索引**（避免把说完后的收尾词反复计入）。

> **为什么论文与 SimulEval 如今更推荐 `LAAL`？**
> 原始 `AL` 用候选译文自身长度 $|Y|$ 计算理想斜率 $\gamma$。如果模型偷懒只吐出一半长度的残缺译文（$|Y| \ll |Y^*|$），$\gamma$ 变小反而会让 `AL` 虚低甚至变成负数！**LAAL（Length-Adaptive AL，Papi et al., 2022）** 将斜率分母修正为 $\max(|Y|, |Y^*|)$（取候选译文与参考译文长度的最大值），彻底堵住了“少翻字降延迟”的作弊漏洞。

---

### S3.3.5 语音翻译评测标准开源工具选型矩阵

| 工具名称 | 核心能力 | 工程落地推荐场景 |
| :--- | :--- | :--- |
| **`sacreBLEU`** | 冻结分词签名的 BLEU / chrF++ / TER | 所有离线与 CI 回归的基础字面门禁（防口径漂移） |
| **`unbabel-comet`** | `COMET-22` / `XCOMET` / `COMET-QE` | 跨语种语义忠实度终审与无参考线上抽检 |
| **`SimulEval`**（Meta） | 流式同传客户端-服务端仿真引擎，自动算 `AL / LAAL / BLEU` | 同声传译（Wait-k / 流式 E2E-ST）质量–延迟帕累托曲线绘制 |
| **`Whisper / SeamlessM4T`** | 端到端多语种 ST 基线模型 | 作为自研或商用语音翻译系统的公开对照基线 |

---

## S3.4 动手实战：用 `s03_speech_translation_eval.py` 跑通 BLEU-4、chrF++、级联归因与 AL/LAAL

本章配套脚本 [`s03_speech_translation_eval.py`](./s03_speech_translation_eval.py) 用纯 Python 标准库完整手写了 **Clipped N-gram BLEU-4**、**`chrF++`**、**Oracle-MT 级联归因**以及基于真实毫秒吐词轨迹的 **`AL` 与 `LAAL` 延迟计算器**。

### S3.4.1 核心代码拆解：`chrF++` 与 `AL / LAAL` 轨迹计算

先看同声传译 `AL` 与 `LAAL` 的核心实现——只需十几行代码就能从任意流式日志的 `emit_delays_sec` 轨迹中算出精确滞后秒数：

```python
def compute_al_and_laal(
    emit_delays_sec: list[float],
    src_duration_sec: float,
    ref_len: int,
) -> tuple[float, float]:
    n_hyp = len(emit_delays_sec)
    if n_hyp == 0 or src_duration_sec <= 0:
        return 0.0, 0.0

    def _calc(denom_len: int) -> float:
        # 找到首次读完整个源音频的词索引 tau（1-indexed）
        tau = next((idx + 1 for idx, d in enumerate(emit_delays_sec) if d >= src_duration_sec), n_hyp)
        rate = denom_len / src_duration_sec  # 理想匀速产出速率 (words / sec)
        lags = [emit_delays_sec[t - 1] - (t - 1) / rate for t in range(1, tau + 1)]
        return sum(lags) / tau

    al = _calc(n_hyp)
    laal = _calc(max(n_hyp, ref_len))
    return al, laal
```

### S3.4.2 运行脚本并解读结果

在仓库根目录执行：

```bash
python special-01-audio-and-speech-evals/s03_speech_translation_eval.py
```

实际运行输出如下：

```text
======================================================================================
专题一 · S3 实验报告：BLEU-4 / chrF++ 实现、级联归因与同传 AL/LAAL 延迟计算
======================================================================================

[1. 级联语音翻译误差归因与 BLEU-4 vs chrF++ 对比]
  ID     |   级联BLEU | OracleBLEU | chrF++ | 归因判定
  ------------------------------------------------------------------------------
  ST-01  |    43.5  |     100.0  |   65.9 | ASR 听错引发级联雪崩（优先修 ASR 热词）
  ST-02  |    21.2  |      21.2  |   35.5 | ASR 听对但 MT 术语直译翻车（优先修 MT 术语表）
  ST-03  |    23.5  |      23.5  |   42.7 | 语义正确但表层意译！BLEU 偏低，需用 COMET/裁判复核

[2. 同声传译（SimulST）真实吐词轨迹的 AL / LAAL 延迟计算（源音频 4.0s，参考 8 词）]
  策略                 |  AL (s) | LAAL (s) |   BLEU |  COMET | 轨迹特征
  ------------------------------------------------------------------------------
  Wait-1 (极速抢翻)      |   0.59s |    0.59s |   24.5 |   0.76 | 首词 0.6s 起翻，末词 4.0s 完成
  Wait-3 (均衡甜点)      |   1.50s |    1.50s |   31.8 |   0.84 | 首词 1.5s 起翻，末词 4.0s 完成
  Wait-5 (偏重准确)      |   2.50s |    2.50s |   34.1 |   0.87 | 首词 2.5s 起翻，末词 4.0s 完成
  Offline (整句精翻)     |   4.00s |    4.00s |   35.6 |   0.89 | 首词 4.0s 起翻，末词 4.0s 完成
======================================================================================
```

请重点体会 `ST-03` 暴露的真相：模型把“请原路退回全部款项”意译为 `"Please send all the money back via the original payment channel"`，人类双语专家会打满分，可纯字面 `BLEU` 却只有 `23.5`（比 `chrF++` 的 `42.7` 更苛刻）——这就是为什么生产级语音翻译评测必须用 **字面快筛（`sacreBLEU / chrF++`）+ 神经语义终审（`COMET` / 校准双语 Judge）** 组合出拳。而在第 2 部分中，随着同传策略从 `Wait-1` 放到 `Wait-3`，`AL` 仅增加了 `0.91s`（`0.59s -> 1.50s`），译文 `COMET` 却大幅跃升 `+0.08`，清晰指出了会议同传的帕累托甜点区。

---

## 本章小结

在本章中，我们从底层算法到工程落地完整拆解了语音翻译与同声传译的评测方案：

- **字面与语义双轨实现**：掌握了 Clipped N-gram + BP 的 BLEU-4、`sacreBLEU` 分词冻结、`chrF++`（$\beta=2$）以及 `COMET / 双语裁判` 的分工与互补关系。
- **级联归因闭环**：用三元组 `(音频, gold_src, gold_tgt)` 与 `Oracle-MT` 对照实验，精准拆分 ASR 与 MT 的责任归属。
- **同传延迟精确度量**：掌握了从毫秒级吐词轨迹计算 `AL` 与防作弊改进版 `LAAL` 的完整公式与质量–延迟帕累托评估法。

至此，我们已经覆盖了所有“把声音变成文字”的理解类任务。接下来，让我们把方向完全反转——当 AI 需要**把文字变成自然、有情感、甚至复刻特定人声的音频**时，如何用严谨的算法与双盲统计实验来评估 **TTS（语音合成）与声音克隆模型**？下一章，我们进入 **第 S4 章：语音合成（TTS）与声音克隆模型评测专项**。

---

## 习题

> **提示**：以下习题聚焦跨语种语音翻译与同声传译中的底层指标验证。

1. **验证 `LAAL` 如何防“偷懒少翻”作弊**：在 [`s03_speech_translation_eval.py`](./s03_speech_translation_eval.py) 中新增一条残缺同传轨迹 `emit_delays_sec = [1.0, 2.0, 3.0, 4.0]`（只翻了 4 个词，而 `ref_len = 8`），运行 `compute_al_and_laal()` 对比 `AL` 与 `LAAL` 的数值差异，直观体会为什么同传评测必须使用 `LAAL`。
2. **检验 Clipped Count 截断防刷分**：用 `bleu4_sentence("the cat sat on the mat", "the the the the the the")` 测试截断计数与普通计数的分差，说明为什么 BLEU 必须做 Clipped Count 与长度惩罚 BP。
3. **排查“否定词翻转”盲区**：在脚本中新增一条 `ST-04`：ASR 把“不要退款”听成了“要退款”，导致译文丢失 `"not"`。对比 `BLEU`、`chrF++` 的扣分幅度，思考为什么高危业务必须在字面指标之外叠加极性/语义裁判。

---

## 参考文献与延伸阅读

- [1] ApX Machine Learning. *应用语音识别（Applied Speech Recognition）* —— [课程主页](https://apxml.com/zh/courses/applied-speech-recognition)
- [2] Matt Post. *A Call for Clarity in Reporting BLEU Scores (SacreBLEU)* (WMT, 2018). https://arxiv.org/abs/1804.08771
- [3] Maja Popović. *chrF++: words helping character n-grams* (WMT, 2017)
- [4] Ricardo Rei et al. *COMET: A Neural Framework for MT Evaluation* (EMNLP, 2020)
- [5] Sara Papi et al. *Over-Generation Cannot Be Rewarded: Length-Adaptive Average Lagging for Simultaneous Speech Translation (LAAL)* (AutoSimTrans, 2022)
- [6] 配套模板：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md)
