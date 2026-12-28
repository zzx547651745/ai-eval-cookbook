# 专题一 · 第 S1 章 声学基础、音频表征与语音模型全景图谱

欢迎进入**专题一：音频与语音模型全栈评测专项**！

在前面的二十一章里，我们打交道的对象大多是文字、代码、网页 DOM 或数据库表格。可当你真正走进智能客服热线、车载语音助手、跨国会议同声传译或拟人化语音陪伴产品时，你会发现“声音”带来的世界截然不同——同一句话，换一个带口音的说话人、放到地铁车厢的背景噪声里、或者通过 8kHz 的传统电话线路传过来，在文字层面一字未变，在声学波形上却已经面目全非。

很多做文本大模型评测出身的工程师，刚接手音频模型评测时常会踩一个隐蔽的坑：把音频当成黑盒文件扔进接口，只看最终吐出的文字对不对。结果模型在安静办公室里准确率 98%，一接电话热线就频频把“四”听成“十”、把“退款”听成“推款”，排查了半天 Prompt，最后才发现是采样率截断了高频辅音。

因此，作为音频评测专项的第一章，我们参考经典语音课程（如 ApX Machine Learning 的《语音识别入门》与《应用语音识别》<sup>[1][2]</sup>）的递进思路，把声音从连续空气振动一步步变成神经网络张量与离散 Audio Token 的**底层数学原理与工程实现链路**彻底讲透，再建立起音频模型的五大谱系地图。

---

## S1.1 声音如何被 AI “听懂”：从物理声波到神经 Audio Token

人类说话时，声带振动推动空气形成连续的压力波，经过口腔、鼻腔和舌位（声道共振腔）的调制，形成了不同的**音素（Phoneme）**——例如元音能量集中在较低频率（基频与前三个共振峰 $F_1, F_2, F_3$ 通常在 `100–3,000 Hz`）且周期性强，而像 `s`、`sh`、`f` 这样的清擦辅音，能量则集中在 `4,000–8,000 Hz` 的高频区域。更微妙的是，同一个音素在不同语境下还会呈现发音变异（**同位音，Allophone**），再叠加语速、连读与情感，导致没有任何两段语音的原始波形是完全相同的。

计算机无法直接处理无限连续的模拟声波，必须经过**六个逐级抽象的信号处理与编码阶段**，声音才能变成现代音频模型可计算的张量，如图 S1-1 所示。

<p align="center">
  <img src="./assets/s01/fig_s1_1_waveform_to_tokens.svg" alt="图 S1-1：从声波物理信号到神经音频 Token 的表征演进链条" />
</p>

<div align="center">

*图 S1-1 声音的表征演进链条：从连续声波到 PCM 采样、STFT 频谱、Log-Mel/MFCC，再到语音大模型时代的神经 Audio Token*

</div>

### S1.1.1 采样、量化位深与奈奎斯特定理

把连续声波变成数字序列（PCM），需要同时控制时间与振幅两个维度的离散化：

1. **采样率（Sample Rate, $f_s$）与奈奎斯特定理**：如果采样率为 $f_s$，能无混叠还原的最高物理频率为 $f_{\text{Nyquist}} = f_s / 2$。传统 PSTN 电话线采样率只有 **`8,000 Hz`**（上限仅 `4,000 Hz`），`4–8 kHz` 的高频清擦音（`s / sh / f / x`）在进模型前就已被物理截断；标准 ASR 采用 **`16,000 Hz`**（覆盖到 `8 kHz`），高保真 TTS 与全双工 S2S 则普遍采用 **`24,000 Hz` 或 `48,000 Hz`**。
2. **量化位深（Bit Depth, $B$）与理论信噪比（SQNR）**：每个采样点用 $B$ 比特记录振幅时，均匀量化的理论最大信噪比为：
   $$\text{SQNR} \approx 6.02 B + 1.76\ \text{dB}$$
   因此 `8-bit` 电话音频的动态范围仅约 `50 dB`（底噪明显），而 `16-bit` 宽带 PCM 可达 `98.1 dB`，足以满足几乎所有语音识别与合成评测需求。

> **评测前置自检**：在跑任何音频模型横评前，务必先用 `ffprobe` 或 `soundfile` 统一核查测试集的**真实采样率、声道数（是否已正确下混为单声道 Mono）与响度（LUFS）**；把 8kHz 录音粗暴升采样到 16kHz 并不会凭空恢复丢失的高频信息，只会制造假象。

### S1.1.2 预加重、分帧加窗与短时傅里叶变换（STFT）

拿到数字波形 $x[n]$ 后，经典声学前端会按以下三步将其转化为二维时频图：

1. **预加重（Pre-emphasis）**：人类发声时高频能量天然比低频衰减更快（约 `-6 dB/倍频程`）。在分帧前通常先过一个一阶高通滤波器：
   $$y[n] = x[n] - \alpha \cdot x[n-1] \quad (\alpha \approx 0.97)$$
   它的作用是拉平高低频能量谱，让高频辅音特征在后续频谱中更清晰。
2. **分帧与加汉明窗（Framing & Windowing）**：按**帧长 `25 ms`、帧移 `10 ms`** 滑动切分（16kHz 下即每帧 400 点、步进 160 点），确保每帧内声道近似平稳；同时乘以**汉明窗** $w[n] = 0.54 - 0.46\cos\left(\frac{2\pi n}{N-1}\right)$ 使帧两端平滑归零，抑制矩形截断带来的频谱泄漏。
3. **短时傅里叶变换（STFT）与功率谱**：对每帧做 $N_{\text{fft}}$ 点离散傅里叶变换得到复频谱 $X[k]$，取模平方得到功率谱 $P[k] = \frac{1}{N_{\text{fft}}}|X[k]|^2$（由于实信号共轭对称，仅保留前 $N_{\text{fft}}/2 + 1$ 个非负频点）。

### S1.1.3 三角梅尔滤波器组：Log-Mel 频谱与 MFCC 的实现差异

人耳对低频分辨率高、对高频分辨率低。工程上先通过梅尔刻度映射：

$$m = 2595 \cdot \log_{10}\left(1 + \frac{f}{700}\right), \qquad f = 700 \cdot \left(10^{m/2595} - 1\right)$$

再在梅尔轴上均匀划分 $M$ 个中心频率（现代模型常用 `M = 80` 或 `128`），逆映射回 Hz 频点索引，构造出 $M$ 个首尾相连的**三角形带通滤波器组（Mel Filterbank）**。将每帧功率谱 $P[k]$ 与每个三角滤波器加权求和并取对数，就得到 **Log-Mel 频谱**：

$$E_m = \log\left(\max\left(\sum_{k=0}^{N_{\text{fft}}/2} P[k] \cdot H_m[k],\ \epsilon\right)\right)$$

如果再对 $E_m$ 做一次 **II 型离散余弦变换（DCT-II）** 去掉相邻频带的相关性并截取前 13 维，就得到了传统语音识别时代的经典特征 **MFCC**：

$$c_n = \sum_{m=0}^{M-1} E_m \cdot \cos\left(\frac{\pi n (m + 0.5)}{M}\right)$$

**工程分水岭**：早期 HMM-GMM 假设特征各维条件独立，因此必须经 DCT 转成 MFCC；而现代深度学习模型（Conformer / Whisper / SenseVoice）本身就能利用卷积与注意力捕捉相邻频带关联，因此普遍直接输入 **80 维或 128 维 Log-Mel 频谱**（并常做全局或句级均值方差归一化 CMVN）。

### S1.1.4 神经音频编解码器与 RVQ 残差矢量量化原理

进入语音大模型（TTS / 全双工 S2S）时代，为了让 LLM 用统一的“自回归预测 Token”范式直接理解和生成声音，研究者引入了**神经音频编解码器（Neural Audio Codec，如 EnCodec、SoundStream、Mimi、SpeechTokenizer）**。

它的核心算法是**残差矢量量化（Residual Vector Quantization, RVQ）**：
- 编码器先将连续波形降采样为低帧率（如 $f_{\text{token}} = 12.5\text{–}50\text{ Hz}$）的连续隐向量 $z_t$；
- **第 1 层码本（Layer 1）** 在大小为 $K$（如 `1024` 或 `2048`）的聚类中心中找最近邻码字 $q_1$，主要吸收**粗粒度的语义骨架（Semantic Token）**；
- 计算残差 $r_1 = z_t - q_1$，交给 **第 2 层码本** 量化得到 $q_2$，再算新残差 $r_2 = r_1 - q_2$ 交给第 3 层……如此级联 $Q$ 层，逐层逼近原始隐向量（第 2–$Q$ 层主要保留**音色、韵律、呼吸与环境混响等声学细节 Acoustic Tokens**）。

由此可以直接推算出任意神经音频编解码器的**理论比特率（Bitrate）**：

$$\text{Bitrate} = f_{\text{token}} \times Q \times \log_2(K)$$

例如 `50 Hz × 8 层码本 × log2(1024) = 4,000 bps = 4.0 kbps`——仅用 MP3 十分之一的码率就能高保真重建人声！理解了 RVQ 的分层机制，你在评测 TTS 或 S2S 时就能迅速归因：字念错了通常是语义层（Layer 1）建模或文本对齐问题；字对但音色发飘、有金属电音，往往是声学残差层（Layer 2–$Q$）或解码器重建失真。

---

## S1.2 音频与语音模型全景五大谱系与前端基础设施指标

厘清了声学表征与编码原理后，整个音频 AI 领域的模型可以按输入输出形态和实时性清晰划分为**五大谱系**，如图 S1-2 所示。

<p align="center">
  <img src="./assets/s01/fig_s1_2_audio_model_taxonomy.svg" alt="图 S1-2：音频与语音模型全景五大谱系分类" />
</p>

<div align="center">

*图 S1-2 音频与语音模型全景五大谱系及本专题对应的独立专项评测章节*

</div>

1. **语音转写模型（ASR：Audio → Text）**——对应 **第 S2 章**。从 HMM-GMM 演进到流式 CTC / RNN-T / Conformer 与大规模 AED（Whisper / SenseVoice），核心关注远场噪声、口音、热词、中英混说与静音幻觉。
2. **语音翻译模型（ST：Audio(源语) → Text/Audio(目标语)）**——对应 **第 S3 章**。覆盖级联（ASR+MT）、端到端 ST（SeamlessM4T / Whisper-ST）与实时同声传译（SimulST），核心难题是级联误差放大与“质量 × 滞后延迟”权衡。
3. **语音合成与声音克隆模型（TTS：Text + 参考音 → Audio）**——对应 **第 S4 章**。覆盖 FastSpeech/VITS、自回归 Codec LM（CosyVoice / VALL-E）与 Flow Matching（F5-TTS），核心关注回环可懂度、音色相似度、多音字 TN 与双盲听感。
4. **全双工端到端语音大模型（Full-Duplex S2S：双声道 Audio ↔ Audio + Tools）**——对应 **第 S5 章**。以 GPT-4o Realtime、Gemini Live、Moshi、Qwen-Omni 为代表，核心关注毫秒级首音延迟、随时打断（Barge-in）、抗背景误触发与情绪副语言一致。
5. **语音前后端基础设施、端侧与广义音频扩展（贯穿 S1–S8）**：
   - **VAD（语音活动检测）**：能量阈值 VAD 极易被咖啡厅噪声击穿，生产环境普遍使用神经 VAD（如 `Silero VAD`、`WebRTC VAD`），常用指标为**漏检率（Miss Rate）与虚警率（False Alarm Rate）**；
   - **AEC（回声消除）与 SE（语音降噪增强）**：评测时常用**信噪比增益（$\Delta\text{SNR}$）**、有参考感知音质 **PESQ（-0.5–4.5）**、可懂度 **STOI（0–1）** 以及无参考神经音质分 **DNSMOS**；
   - **端侧多设备部署、广义音频/音乐与声纹鉴伪**：面向穿戴/手机/音箱/座舱的端侧音频详见 **第 S6 章**；非纯语音的环境音事件与音乐生成详见 **第 S7 章**；说话人分离详见 **第 S2 章**，声纹确认与联合防伪详见 **第 S8 章**。

### S1.2.1 声学信号处理与质量检测常用开源工具

| 工具名称 | 核心职责 | 评测流水线中的典型用途 |
| :--- | :--- | :--- |
| **`torchaudio` / `librosa`** | 音频加载、重采样、STFT / Log-Mel / MFCC 提取 | 统一音频特征提取与声学切片体检 |
| **`soxr` / `ffmpeg`** | 高质量抗混叠重采样与格式/声道标准化 | 评测集预处理：统一转为 `16kHz / 16-bit / Mono WAV` |
| **`pyloudnorm`** | ITU-R BS.1770 响度（LUFS）计算与归一化 | TTS 与 S2S 主观双盲听测前统一响度至 `-23 LUFS` |
| **`Silero VAD`** | 轻量级高精度神经网络语音活动检测 | 自动化提取长音频有效人声段与起止时间戳 |
| **`pesq` / `pystoi` / `DNSMOS`** | 语音增强与信道退化质量评估 | 验收前端降噪（SE）与回声消除（AEC）是否损伤人声 |

---

## S1.3 动手实战：纯标准库跑通预加重、Log-Mel、MFCC 与 RVQ 残差量化

为了把上面的数学公式变成触手可及的工程直觉，本章配套脚本 [`s01_audio_signal_and_features.py`](./s01_audio_signal_and_features.py) 不依赖 `librosa` 或 `numpy`，用纯 Python 标准库手写了完整的 **预加重 → 汉明窗 → DFT 功率谱 → 三角梅尔滤波器组 → Log-Mel → DCT-II MFCC** 链路以及 **4 层 RVQ 残差量化演示**。

### S1.3.1 核心代码拆解：Log-Mel / MFCC 特征链路与 RVQ 残差逼近

先看单帧语音从加窗到 MFCC 的完整实现：

```python
def compute_log_mel_and_mfcc(
    frame: list[float], sample_rate: int = 16000, n_fft: int = 256, n_mels: int = 8, n_mfcc: int = 5
) -> tuple[list[float], list[float]]:
    """完整特征链路：加汉明窗 → DFT 功率谱 → 梅尔三角滤波 → 取对数 Log-Mel → DCT-II 得 MFCC。"""
    n = len(frame)
    windowed = [frame[i] * (0.54 - 0.46 * math.cos(2 * math.pi * i / (n - 1))) for i in range(n)]
    power = dft_power_spectrum(windowed, n_fft=n_fft)
    fbank = build_mel_filterbank(sample_rate, n_fft=n_fft, n_mels=n_mels)

    log_mel: list[float] = []
    for filt in fbank:
        energy = sum(p * w for p, w in zip(power, filt))
        log_mel.append(math.log(max(energy, 1e-12)))

    # DCT-II：去相关并压缩为低维倒谱系数 MFCC
    mfcc: list[float] = []
    for c in range(n_mfcc):
        val = sum(log_mel[m] * math.cos(math.pi * c * (m + 0.5) / n_mels) for m in range(n_mels))
        mfcc.append(val)
    return log_mel, mfcc
```

再看 RVQ 逐层量化残差向量的核心循环——每一层只在上一层留下的 `residual` 上寻找最近码字，持续压低重建均方误差（MSE）：

```python
    for layer in range(n_layers):
        cb = codebooks[layer]
        best_idx = min(range(len(cb)), key=lambda idx: sum((r - c) ** 2 for r, c in zip(residual, cb[idx])))
        chosen = cb[best_idx]
        reconstructed = [rec + c for rec, c in zip(reconstructed, chosen)]
        residual = [r - c for r, c in zip(residual, chosen)]
        mse = sum((t - rec) ** 2 for t, rec in zip(target_vec, reconstructed)) / len(target_vec)
        history.append((best_idx, mse))
```

### S1.3.2 运行脚本并解读输出

在仓库根目录执行：

```bash
python special-01-audio-and-speech-evals/s01_audio_signal_and_features.py
```

实际运行输出如下：

```text
====================================================================================
专题一 · S1 实验报告：数字声学 DSP 全链路（采样/预加重/Log-Mel/MFCC）与 RVQ 量化
====================================================================================

[1. 采样率奈奎斯特边界与 PCM 位深理论信噪比 (SQNR = 6.02B + 1.76 dB)]
   8000Hz /  8-bit (传统电话窄带 (G.711)    ) | 上限   4000Hz | SQNR  49.9 dB | ✗ 混叠/截断 5.5kHz 辅音
  16000Hz / 16-bit (标准 ASR 宽带 PCM     ) | 上限   8000Hz | SQNR  98.1 dB | ✓ 保留 5.5kHz 清擦音
  24000Hz / 16-bit (主流 TTS / 全双工 S2S  ) | 上限  12000Hz | SQNR  98.1 dB | ✓ 保留 5.5kHz 清擦音
  48000Hz / 24-bit (录音棚高清母带           ) | 上限  24000Hz | SQNR 146.2 dB | ✓ 保留 5.5kHz 清擦音

[2. 语音段 vs 底噪段实测信噪比与预加重]
  语音平均功率: 0.16851 | 底噪平均功率: 0.000040 | 实测 SNR = 36.3 dB

[3. 单帧语音真实特征提取：预加重 → 汉明窗 → DFT → 8 维 Log-Mel → 5 维 MFCC]
  8 维 Log-Mel 能量 : -3.08, -4.78, -1.73, -5.63, -1.58, -2.46, -1.73, -0.53
  5 维 MFCC (DCT-II): -21.52, -5.42, +2.44, +0.02, -0.08

[4. 神经音频编解码器 RVQ 逐层残差量化与码率核算]
  Layer 1 (语义骨架 (粗粒度)      ) -> 命中码字 #2 | 重建 MSE = 0.011975
  Layer 2 (残差声学细节 Layer-2  ) -> 命中码字 #2 | 重建 MSE = 0.009975
  Layer 3 (残差声学细节 Layer-3  ) -> 命中码字 #0 | 重建 MSE = 0.004225
  Layer 4 (残差声学细节 Layer-4  ) -> 命中码字 #2 | 重建 MSE = 0.002975
  典型工业码率示例 (50Hz × 8 码本 × log2(1024) bit) = 4.0 kbps
====================================================================================
```

观察第 3 和第 4 部分：经过 DCT-II 压缩后，MFCC 能量高度集中在低阶维度（`-21.52, -5.42, +2.44`），高阶迅速衰减至接近零；而在 RVQ 残差量化中，随着层数从 Layer 1 递增到 Layer 4，重建误差 MSE 从 `0.011975` 一路收敛至 `0.002975`——这就是现代神经编解码器能在 `4.0 kbps` 极低码率下同时保留清晰语义和丰富音色的数学本质。

---

## 本章小结

在本章中，我们从物理信号到底层算法为整个音频评测专项打下了坚实底座：

- **完整 DSP 特征链**：掌握了采样率奈奎斯特上限、PCM 位深 SQNR、预加重、分帧汉明窗、STFT 功率谱、三角梅尔滤波器组、Log-Mel 与 DCT-II MFCC 的具体实现步骤。
- **神经 Audio Token 机制**：理解了 RVQ 多层码本逐层逼近残差的原理与码率公式，明确了语义 Token 与声学 Token 在评测归因中的分工。
- **五大模型谱系与前端指标**：建立了 ASR、ST、TTS、全双工 S2S 以及 VAD/AEC/SE/分离/鉴伪的完整评测版图。

有了这套声学底座，下一章我们将正式进入工业界应用最广的专项——**第 S2 章：语音转写（ASR）与说话人分离模型评测专项**，把 `WER / CER / MER / cpWER / DER` 的实现细节彻底拆透。

---

## 习题

> **提示**：以下习题帮助你把声学物理常识与 DSP 原理直接转化为音频评测排障直觉。

1. **排查 8kHz 电话场景翻车**：某团队把在 16kHz 公开集上 CER 仅 `2.1%` 的中文 ASR 模型直接部署到 8kHz 客服电话热线，发现平翘舌音（“十四”与“四十”）错误率暴涨。请结合奈奎斯特定理与 SQNR 分析物理根因，并说明为什么“把 8kHz 音频直接升采样到 16kHz”无法解决问题。
2. **动手验证预加重与 SNR 变化**：打开 [`s01_audio_signal_and_features.py`](./s01_audio_signal_and_features.py)，把底噪正弦波振幅从 `0.008` 提高到 `0.15`（模拟低信噪比地铁环境），重新运行观察实测 SNR 与 `Log-Mel` 能量分布的变化；再对比关闭 `pre_emphasis()` 时高频梅尔能量的衰减幅度。
3. **核算神经编解码器 Token 预算**：若某全双工语音大模型使用 `25 Hz` 帧率、`4` 层码本、每层词表大小 `K = 2048` 的音频编解码器，请计算其音频比特率（kbps），以及 1 分钟对话大约会消耗多少个 Audio Token？

---

## 参考文献与延伸阅读

- [1] ApX Machine Learning. *语音识别入门（Introduction to Speech Recognition）* —— [课程主页](https://apxml.com/zh/courses/introduction-to-speech-recognition)
- [2] ApX Machine Learning. *应用语音识别（Applied Speech Recognition）* —— [课程主页](https://apxml.com/zh/courses/applied-speech-recognition)
- [3] Alexandre Défossez et al. *High Fidelity Neural Audio Compression (EnCodec)* (Meta AI, 2022). https://arxiv.org/abs/2210.13438
- [4] Yiming Chen et al. *VoiceBench: Benchmarking LLM-Based Voice Assistants* —— [中文完整精译](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)
- [5] 配套模板：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md)
