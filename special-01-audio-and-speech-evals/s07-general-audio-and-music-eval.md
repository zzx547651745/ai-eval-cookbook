# 专题一 · 第 S7 章 广义音频理解、环境音事件与音乐生成评测专项

在前面六章里，我们的目光一直聚焦在“人类说话的声音（Speech）”上。可现实世界里的声音远比语言更广阔：深夜窗户玻璃突然碎裂的脆响、婴儿在隔壁房间的哭声、工厂电机轴承磨损前发出的细微高频异响、一段混合了雨声与爵士乐的播客声景，以及由 Suno、Udio 或 MusicGen 直接根据提示词创作出的电影配乐与拟音（Foley SFX）。

当评测对象从“语音”扩展到**广义音频（General Audio & Music）**时，基于字词编辑距离的 `WER / CER / BLEU` 全部失去了用武之地——环境音没有“标准字词”，一首电子乐也没有“唯一标准答案”。本章将补齐非纯语音音频 AI 的三大核心赛道：**声音事件检测（SED）、通用音频理解大模型（LALM）以及音乐与音效生成（Music / SFX）**，把 `mAP`、时间区间 `IoU / Event-F1`、`Audio-Off` 去先验盲测、`FAD` 分布距离与 `CLAP Score` 的底层原理与实现方案一次讲清。

---

## S7.1 广义音频三大赛道与典型失效模式

广义音频模型按“判别定位 → 跨模态理解 → 创意生成”可分为三大赛道，如图 S7-1 所示。

<p align="center">
  <img src="./assets/s07/fig_s7_1_general_audio_and_music_eval.svg" alt="图 S7-1：广义音频理解、声音事件检测（SED）与音乐音效生成评测全景" />
</p>

<div align="center">

*图 S7-1 广义音频（非纯语音）三大赛道评测架构：覆盖多标签事件检测（mAP / IoU）、通用音频大模型（MMAU / 去文本先验盲测）与音乐音效生成（FAD / CLAP / 指纹查重）*

</div>

1. **声音事件检测与音频分类（SED / Audio Tagging）**
   - **典型模型与场景**：`BEATs`、`AST`、`PANNs`、`CED`，广泛用于居家安防（玻璃破碎、警笛、烟雾报警）、婴儿看护与工业设备声学异常监测（轴承/风机异响）。
   - **典型故障**：**长尾稀疏事件被高频类淹没**（100 小时背景噪里只有 10 秒玻璃破碎）；**多事件重叠误报**（把电视电影里的警笛声当成真实警情）；以及**时间边界碎裂**（把一段连续 3 秒的警笛切成 5 段零散短片段）。

2. **通用音频理解大模型（LALM：Audio + Text → Text）**
   - **典型模型与场景**：`Qwen2-Audio`、`Audio Flamingo`、`Gemini Audio`，能够联合理解语音、环境音与音乐（例如回答“这段录音里说话人为什么突然停顿了？背景里发生了什么？”）。
   - **典型故障**：**依赖文本先验瞎猜（Language Prior Shortcut）**——根本没听懂音频里的细节，仅凭题干常识就能蒙对答案；以及**跨模态幻觉**（把键盘敲击声脑补成一段根本不存在的对话）。

3. **文本生成音乐与音效（Text-to-Music / Foley SFX）**
   - **典型模型与场景**：`Suno`、`Udio`、`MusicGen`、`AudioLDM`，用于短视频配乐、游戏动态音效与广告编曲。
   - **典型故障**：**模式坍塌与音质金属伪影**（生成的音乐千篇一律、高频刺耳）；**提示词失控**（要求 120 BPM 赛博朋克合成器，结果吐出舒缓钢琴曲）；**节拍漂移与结构断裂**（主副歌衔接生硬）；以及**训练旋律记忆引发的版权抄袭风险**。

---

## S7.2 数据集与基准准备

| 赛道 | 业界主流公开基准 | 业务私有评测集构造要点 |
| :--- | :--- | :--- |
| **声音事件检测（SED）** | `AudioSet`（527 类多标签）、`ESC-50`、`DCASE`（含强标注起止时间戳） | 强制包含**高混淆负样本**（如电视播放的警笛/哭声、相近机械噪），并对关键安全事件保留精确到 `0.1s` 的起止时间标注 |
| **通用音频理解（LALM）** | `MMAU`（语音/环境音/音乐三域推理）、`AIR-Bench`（Foundation 判别 + Chat 开放问答）、`Dynamic-SUPERB Phase-2`（180 项零样本指令任务）、`MMSU`（5,000 条 47 项语言学层次“感知 vs 推理”评测）、`AudioBench`、`Clotho` | 为每道音频问答构造**反事实/静音对照题**，验证模型是否真的在“听音频”而不是靠文本背题 |
| **音乐与音效生成** | `MusicCaps`、`SongDescriber`、`AudioCaps` | 覆盖多流派、乐器组合、BPM 速度、情绪与人声/纯音乐控制，并准备 500–2,000 首同风格高质量真实母带作为 `FAD` 参考分布集 |

---

## S7.3 核心指标底层原理与工程实现方案

### S7.3.1 声音事件检测：Clip-level `mAP` 与时间定位 `Event-level F1 / PSDS`

1. **多标签音频分类 `mAP`（Mean Average Precision）实现原理**
   一段 10 秒音频里可能同时存在“人声 + 狗叫 + 警笛”，属于典型的多标签不平衡分类。`AudioSet` 标准的 `mAP` 并不依赖某个固定的概率阈值，而是按如下三步精确计算：
   - 对单个类别 $c$，将所有测试样本按模型预测概率从高到低排序；
   - 每遇到一个真实正样本（排名为 $r_k$，累计命中正样本数为 $k$），记录当前精确率 $P@r_k = k / r_k$；
   - 对该类所有正样本处的精确率求平均，即得该类的 **AP（Average Precision）**；最后对全部 $C$ 个类别取宏观平均：$\text{mAP} = \frac{1}{C}\sum_{c=1}^{C} \text{AP}_c$。
   > **工程提醒**：安防与工业质检场景中，除了看宏观 `mAP`，还必须单独盯着高危类别（如火警/异响）在低误报率下的精确召回率。

2. **时间段事件定位：Temporal `IoU` 与 `Event-level F1` / `PSDS`**
   如果不仅要回答“有没有警笛”，还要定位“警笛从第几秒响到第几秒”，就需要计算预测时间段 $[s_h, e_h]$ 与真实时间段 $[s_r, e_r]$ 的**时间交并比（Temporal IoU）**：
   $$\text{IoU} = \frac{\max(0,\ \min(e_r, e_h) - \max(s_r, s_h))}{\max(e_r, e_h) - \min(s_r, s_h)}$$
   当 $\text{IoU} \ge 0.5$（或 DCASE 竞赛中常用的 `Collar = 200ms` 边界宽容带与更先进的跨阈值指标 **PSDS**）时判为一对一命中，由此计算精确率、召回率与 **Event-F1**，有效惩罚“把完整事件截断或切碎”的预测缺陷。

---

### S7.3.2 通用音频理解大模型：`Audio-Off` 去先验盲测与音频描述指标

评测通用音频大模型最容易踩的坑，是**把语言模型的常识推理错当成音频理解能力**。工程落地必须坚持两条方案：
1. **必跑 `Audio-Off` 盲测基线**：将同一套 `MMAU / AudioBench` 题目里的音频全部替换为**纯静音**再跑一遍模型。如果静音盲测就能拿到 `55%` 的准确率，说明题目存在严重的文本先验捷径——真正衡量音频理解增益的指标应是 **$\Delta\text{Acc} = \text{Acc}_{\text{Audio-On}} - \text{Acc}_{\text{Audio-Off}}$**。
2. **音频描述（Audio Captioning）语义评估**：传统 `CIDEr / SPIDEr` 依赖表层 n-gram 重合，现代评测更推荐使用 **`FENSE`（Fluency Error-based Sentence-BERT Evaluation）**——用句向量语义相似度叠加流畅度错误惩罚，能精准抓出描述语病与跨模态幻觉。

---

### S7.3.3 音乐与音效生成：`FAD`、`CLAP Score`、节拍一致性与旋律查重

1. **分布保真度：`FAD`（Fréchet Audio Distance）实现原理**
   借鉴图像生成里的 `FID`，`FAD`（Kilgour et al., 2019）不逐条比对单首曲子，而是从整体统计分布衡量“生成音乐听起来像不像真实专业母带”：
   - 用同一个冻结的预训练音频编码器（如 `VGGish`、`CLAP` 或 `MERT` 音乐表征模型）分别提取**真实参考曲库**与**模型生成曲库**的高维特征向量集；
   - 分别计算两者的均值向量与协方差矩阵 $(\mu_r, \Sigma_r)$ 和 $(\mu_g, \Sigma_g)$；
   - 计算两个多元高斯分布之间的 2-Wasserstein（Fréchet）距离：
     $$\text{FAD} = \|\mu_r - \mu_g\|_2^2 + \text{Tr}\!\left(\Sigma_r + \Sigma_g - 2(\Sigma_r \Sigma_g)^{1/2}\right)$$
   - `FAD` 越低越好。**关键防坑**：`FAD` 依赖样本量（通常要求生成集与参考集各 $\ge 500\text{–}1,000$ 首）与所选编码器——跨论文对比 `FAD` 时必须确认底层编码器（`VGGish` vs `CLAP` vs `EnCodec`）与参考曲库完全一致！

2. **文本可控性：`CLAP Score` 实现原理**
   `FAD` 很低只能说明“生成的音乐音质像真歌”，但哪怕你让它写摇滚它全生成了古典钢琴，`FAD` 也可能很低！因此必须配对 **`CLAP Score`**——用对比学习训练的跨模态音频-文本模型（LAION-CLAP）分别编码提示词文本 $e_{\text{text}}$ 与生成音频 $e_{\text{audio}}$，计算余弦相似度 $\cos(e_{\text{text}}, e_{\text{audio}})$，衡量乐器、流派与情绪是否忠实响应 Prompt。

3. **乐理结构、版权安全与双盲终审**：
   - **节拍/BPM 一致性**：用 `librosa.beat.beat_track` 检测生成曲目的实测 BPM 与 Prompt 指定 BPM 的偏差；
   - **旋律指纹查重**：对接音频指纹检索库（如 Chromaprint / AcoustID）筛查是否直接复刻了受版权保护的训练集旋律；
   - **人工双盲 ABX**：与第 S4 章一致，先用 `pyloudnorm` 统一响度至 `-14 LUFS`（音乐流媒体标准），再由乐理/听测员盲选“编曲自然度与听感”。

---

### S7.3.4 广义音频与音乐评测常用开源工具栈

| 工具名称 | 核心能力 | 适用赛道 |
| :--- | :--- | :--- |
| **`sed_eval` / `psds_eval`** | 帧级/事件级 F1、Collar 匹配与 PSDS 指标 | 声音事件检测（SED / DCASE） |
| **`fadtk`**（Microsoft） | 支持 VGGish / CLAP / MERT / EnCodec 多编码器的标准 `FAD` 工具包 | 音乐与音效生成分布保真度评测 |
| **`laion-clap`** | 跨模态文本-音频嵌入提取与 `CLAP Score` 计算 | 音乐/SFX 生成的文本可控性评测 |
| **`MMAU` / `AudioBench`** | 语音+环境音+音乐三域联合推理评测集 | 通用音频理解大模型（LALM） |

---

## S7.4 动手实战：用 `s07_general_audio_and_music_eval.py` 跑通 `mAP`、时间 `IoU`、`FAD` 与 `CLAP`

本章配套脚本 [`s07_general_audio_and_music_eval.py`](./s07_general_audio_and_music_eval.py) 用纯 Python 标准库手写了 **多标签精确 AP/mAP**、**时间区间 `IoU` 一对一事件匹配 F1**、**对角协方差 `FAD` 分布距离**以及 **`CLAP` 跨模态余弦对齐分**。

### S7.4.1 核心代码拆解：`mAP` 排序积分与 `FAD` 分布距离计算

先看多标签 `AP` 的精确排序积分实现：

```python
def compute_average_precision(y_true: list[int], y_score: list[float]) -> float:
    pairs = sorted(zip(y_score, y_true), key=lambda x: x[0], reverse=True)
    total_pos = sum(y_true)
    if total_pos == 0:
        return 0.0
    tp = 0
    ap_sum = 0.0
    for rank, (_, label) in enumerate(pairs, start=1):
        if label == 1:
            tp += 1
            ap_sum += tp / rank
    return ap_sum / total_pos
```

再看 `FAD` 分布距离的核心数学实现（同时惩罚均值偏移与方差坍塌）：

```python
    mean_diff_sq = sum((a - b) ** 2 for a, b in zip(mu_r, mu_g))
    cov_term = sum(vr + vg - 2.0 * math.sqrt(max(0.0, vr * vg)) for vr, vg in zip(var_r, var_g))
    return mean_diff_sq + cov_term
```

### S7.4.2 运行脚本并解读结果

在仓库根目录执行：

```bash
python special-01-audio-and-speech-evals/s07_general_audio_and_music_eval.py
```

实际运行输出如下：

```text
======================================================================================
专题一 · S7 实验报告：声音事件检测 (mAP / Event-F1) 与音乐生成 (FAD / CLAP)
======================================================================================

[1. 多标签音频分类 / 事件检测 (Clip-level AP & mAP)]
  警笛声 (Siren)          -> AP = 1.000
  玻璃破碎 (Glass)         -> AP = 0.833
  轴承异响 (Anomaly)       -> AP = 1.000
  全类别宏观 mAP         -> 0.944

[2. 时间段事件定位 (Event-level Temporal IoU >= 0.5)]
  Precision = 66.7% | Recall = 66.7% | Event-F1 = 66.7% (第 2 段因预测过短未达 IoU 门槛)

[3. 音乐与音效生成评测：FAD 分布距离（越低越好）+ CLAP 语义对齐（越高越好）]
  高保真生成模型 A : FAD = 0.0011 | CLAP Score = 1.000  (贴近母带分布且忠实 Prompt)
  失真/跑题模型 B : FAD = 1.0348 | CLAP Score = -0.114  (分布坍塌且风格严重跑偏)
======================================================================================
```

通过这组实跑输出可以直观看出：`mAP` 与时间区间 `Event-F1` 分别把关事件“有没有检出”和“边界准不准”；而音乐生成则必须把 `FAD`（分布保真度）与 `CLAP Score`（文本可控性）放在一起看，才能同时防住音质坍塌与风格跑偏。

---

## 本章小结

1. **声音事件检测（SED）**：Clip 级用不依赖阈值的多标签 **`mAP`**，时间定位用 **`Temporal IoU` Event-F1 / `PSDS`**，并重点防范高频类淹没长尾安全事件。
2. **通用音频理解大模型（LALM）**：必须增加 **`Audio-Off` 静音盲测基线**，剥离语言模型的文本常识捷径，真实度量音频理解增益。
3. **音乐与音效生成**：必须用 **`FAD`（分布保真度，越低越好）+ `CLAP Score`（文本可控性，越高越好）**双指标联动，再辅以 BPM 校验、音频指纹版权查重与 `-14 LUFS` 响度对齐双盲终审。

在前面七章中，无论是多人会议分离、声音克隆相似度还是语音安全核验，都反复依赖同一项底层能力——**判断两段声音是否来自同一个人**。下一章，我们将进入本专题的收官之章——**第 S8 章：声纹识别、声纹对比与联合防伪评测专项**。

---

## 习题

1. **验证 `FAD` 无法单独防范“跑题”**：打开 [`s07_general_audio_and_music_eval.py`](./s07_general_audio_and_music_eval.py)，构造一个特征分布与 `real_music` 完全一致（因此 `FAD ≈ 0`）、但与 `prompt_vec` 余弦相似度为负的“高质量跑题模型 C”，体会为什么音乐生成必须同时盯住 `FAD` 与 `CLAP Score`。
2. **调节事件定位 `IoU` 门槛**：把脚本中第 2 部分的 `iou_threshold` 从 `0.5` 分别改为 `0.3` 和 `0.7`，观察 `Event-F1` 的跳变，思考在安防报警（宁可边界略偏也不漏报）与视频剪辑拟音对齐（边界必须严丝合缝）两种业务中应如何设定 `IoU` 阈值。
3. **设计一条 `Audio-Off` 去先验反例题**：为通用音频大模型设计一道“听声音判断室内/室外场景”的评测题，说明怎样的题干写法会导致模型不听音频也能猜对，以及如何改写才能真正考出声学理解力。

---

## 参考文献与延伸阅读

- [1] Kevin Kilgour et al. *Fréchet Audio Distance: A Metric for Evaluating Music Enhancement Algorithms* (Interspeech, 2019). https://arxiv.org/abs/1812.08466
- [2] Yusong Wu et al. *Large-Scale Contrastive Language-Audio Pretraining with Feature Fusion and Keyword-to-Caption Augmentation (LAION-CLAP)* (ICASSP, 2023). https://arxiv.org/abs/2211.06687
- [3] Sreyan Ghosh et al. *MMAU: A Massive Multi-Task Audio Understanding and Reasoning Benchmark* (2024). https://arxiv.org/abs/2410.19168
- [4] 配套模板：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md)
