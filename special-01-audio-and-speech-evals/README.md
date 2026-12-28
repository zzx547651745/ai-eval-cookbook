# 专题一：音频与语音模型全栈评测专项（S1–S8）

> 从声学物理信号与神经网络音频表征出发，系统覆盖 **语音识别（ASR）与说话人分离、语音翻译（ST）、语音合成（TTS）与声音克隆、原生全双工端到端语音大模型（Full-Duplex S2S）、端侧与嵌入式多设备音频模型（On-Device / Edge）、广义音频理解与音乐音效生成（SED / LALM / Music）以及声纹识别与联合防伪（SV / SID / SASV）** 七大核心赛道。每一章均遵循 **「模型特征与典型故障 → 数据集准备与切片 → 底层指标原理与工程实现方案 → 零依赖可运行实验」** 的闭环叙事。

---

## 本专题解决什么问题？

文本大模型的评测方法论无法直接照搬到音频世界：同一句话在不同的采样率、混响、口音、背景电视声和打断抢话节奏下，模型行为可能天差地别；而语音输出除了“内容对不对”，还涉及“像不像真人、有没有吞字复读、音色漂不漂移、打断能不能在 250 ms 内停嘴”等全新的物理与听感维度。

本专题作为主课程的深度垂直扩展模块（与主课 [Ch 14 实时语音与多模态交互 Agent](../04-agent-evals-playbook/ch14-voice-and-multimodal-agents.md) 互为补充），帮助你一次性建立起从底层声学信号到全双工实时语音系统的全栈评测工程能力。

---

## 章节导航与配套实战资源

| 章节 | 主题与核心内容 | 原创动态图解 | 零依赖实战脚本 |
| :--- | :--- | :--- | :--- |
| **[第 S1 章](./s01-acoustics-and-audio-model-taxonomy.md)** | **声学物理基础、音频表征与音频模型全景分类**：奈奎斯特定理与 PCM 理论信噪比 SQNR、预加重/分帧汉明窗/DFT 功率谱、三角梅尔滤波器组与 Log-Mel vs DCT-II MFCC 实现、RVQ 残差量化与码率公式，以及五大音频模型谱系与前端指标 | [图 S1-1](./assets/s01/fig_s1_1_waveform_to_tokens.svg) · [图 S1-2](./assets/s01/fig_s1_2_audio_model_taxonomy.svg) | [`s01_audio_signal_and_features.py`](./s01_audio_signal_and_features.py) |
| **[第 S2 章](./s02-asr-and-diarization-eval.md)** | **语音识别（ASR）与说话人分离模型评测专项**：CTC/Transducer/AED 与流式架构故障、6 步冻结 TN/ITN 归一化、WER/CER/MER/MatchER 切分原理、Wagner-Fischer DP 回溯对齐、Micro vs Macro 聚合、多人会议 cpWER 与 DER 匈牙利映射 | [图 S2-1](./assets/s02/fig_s2_1_asr_eval_pipeline.svg) · [图 S2-2](./assets/s02/fig_s2_2_wer_cer_mer_dp_alignment.svg) | [`s02_asr_wer_cer_eval.py`](./s02_asr_wer_cer_eval.py) |
| **[第 S3 章](./s03-speech-translation-eval.md)** | **语音翻译（ST）与同声传译模型评测专项**：级联（ASR+MT）vs 端到端 ST、Clipped N-gram BLEU-4 与 SacreBLEU 冻结签名、`chrF++`（$F_{\beta=2}$）、COMET 语义评测、Oracle-MT 级联归因与同传 `AL / LAAL` 轨迹计算 | [图 S3-1](./assets/s03/fig_s3_1_cascade_vs_e2e_st.svg) | [`s03_speech_translation_eval.py`](./s03_speech_translation_eval.py) |
| **[第 S4 章](./s04-tts-and-voice-cloning-eval.md)** | **语音合成（TTS）与声音克隆模型评测专项**：FastSpeech/VITS vs Codec LM vs Flow Matching、6 大高危切片、回环 CER + 时长异常守卫、声纹余弦相似度 `SECS`、UTMOS、P95 TTFB/RTF 与 `-23 LUFS` 双盲 CMOS 精确符号检验 | [图 S4-1](./assets/s04/fig_s4_1_tts_subjective_objective_eval.svg) | [`s04_tts_eval_pipeline.py`](./s04_tts_eval_pipeline.py) |
| **[第 S5 章](./s05-full-duplex-s2s-eval.md)** | **全双工端到端语音大模型（Full-Duplex S2S）评测专项**：级联 vs 原生全双工五大故障、10ms 帧级三轨能量事件提取（TTFA/Barge-in/False Barge-in）、AEC 回声隔离、Audio-as-a-Judge 副语言对齐与声纹防伪等错误率 `EER` | [图 S5-1](./assets/s05/fig_s5_1_full_duplex_timeline_eval.svg) | [`s05_full_duplex_eval.py`](./s05_full_duplex_eval.py) |
| **[第 S6 章](./s06-on-device-and-edge-audio-eval.md)** | **端侧与嵌入式音频模型评测专项**：按声学物理场与硬件约束区分五大设备形态（TWS/手表、智能眼镜、手机离线、智能音箱、车载座舱），精讲 KWS DET 曲线（`FRR @ FA/24h`）、FP32→INT8/INT4 量化退化、30 分钟热降频压测与端云协同路由 | [图 S6-1](./assets/s06/fig_s6_1_edge_audio_devices_and_eval.svg) | [`s06_on_device_audio_eval.py`](./s06_on_device_audio_eval.py) |
| **[第 S7 章](./s07-general-audio-and-music-eval.md)** | **广义音频理解、环境音事件与音乐生成评测专项**：声音事件检测（SED 多标签 `mAP` 与时间 `IoU / Event-F1`）、通用音频理解大模型（`MMAU` 与 `Audio-Off` 去先验盲测）、音乐与音效生成（`FAD` 分布距离、`CLAP Score`、BPM 与音频指纹查重） | [图 S7-1](./assets/s07/fig_s7_1_general_audio_and_music_eval.svg) | [`s07_general_audio_and_music_eval.py`](./s07_general_audio_and_music_eval.py) |
| **[第 S8 章](./s08-speaker-verification-and-voiceprint-eval.md)** | **声纹识别、声纹对比与联合防伪评测专项**：1:1 确认（SV）/ 1:N 开放集检索（SID）/ 分离区分、`ECAPA-TDNN / CAM++ / ResNet / WavLM-SV` 与 `AAM-Softmax`、`AS-Norm` 跨信道分数校准、`EER / NIST minDCF / 定点 FRR` 与联合防伪 `SASV-EER` | [图 S8-1](./assets/s08/fig_s8_1_voiceprint_pipeline_and_metrics.svg) | [`s08_speaker_verification_eval.py`](./s08_speaker_verification_eval.py) |

> **配套工程模板**：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md) —— 可直接复制到团队评审文档中的音频模型全栈选型与上线门禁模板。

---

## 一键运行本专题全部 8 个零依赖实验

本专题所有实操脚本均仅使用 Python 标准库（无需 GPU、无需安装重型音频依赖或 API Key），在仓库根目录即可直接执行：

```bash
python special-01-audio-and-speech-evals/s01_audio_signal_and_features.py
python special-01-audio-and-speech-evals/s02_asr_wer_cer_eval.py
python special-01-audio-and-speech-evals/s03_speech_translation_eval.py
python special-01-audio-and-speech-evals/s04_tts_eval_pipeline.py
python special-01-audio-and-speech-evals/s05_full_duplex_eval.py
python special-01-audio-and-speech-evals/s06_on_device_audio_eval.py
python special-01-audio-and-speech-evals/s07_general_audio_and_music_eval.py
python special-01-audio-and-speech-evals/s08_speaker_verification_eval.py
```

---

## 核心参考课程、仓库译注与前沿音频评测基准全景索引

- **APXML 语音识别基础与应用专题课程**：
  - [Introduction to Speech Recognition（语音识别导论）](https://apxml.com/zh/courses/introduction-to-speech-recognition)
  - [Applied Speech Recognition（应用语音识别）](https://apxml.com/zh/courses/applied-speech-recognition)
- **本仓库关联章节与中文论文精译**：
  - [Ch 14 · 实时语音与多模态交互 Agent](../04-agent-evals-playbook/ch14-voice-and-multimodal-agents.md)
  - [#25 VoiceBench：大模型语音助手多维评测基准（中文全译）](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md)
  - [#61 HalluFDB：全双工语音对话模型幻觉与交互行为评测基准（中文精译）](../references/03-agent-benchmarks/61-HalluFDB-全双工语音对话模型幻觉与交互行为基准.md)
  - [#62 NextDuplex：中文电话客服全双工语音智能体三层评测基准（中文精译）](../references/03-agent-benchmarks/62-NextDuplex-中文电话客服全双工语音智能体三层评测基准.md)

### 前沿音频评测基准速查表（按赛道归类）

| 赛道 | 基准 / 框架 | 核心特色与方法论 | 直达链接 |
| :--- | :--- | :--- | :--- |
| **全双工 S2S（S5）** | **HalluFDB** (2026) | 中英 2,000 条 Attack–Control 配对；开口时刻证据对齐 + 内容/行为双裁判 + 主动沉默 BCR | [arXiv:2612.08536](https://arxiv.org/abs/2612.08536) · [GitHub](https://github.com/QwenAudio/FunResearch/tree/main/HalluFDB) |
| **全双工 S2S（S5）** | **NextDuplex** (2026) | 8kHz 中文电话客服三层框架：P1 组件 → P2 300 条固定前缀双轨探针（1.5s SLA）→ P3 四重门禁沙箱 | [arXiv:2612.39541](https://arxiv.org/abs/2612.39541) · [GitHub](https://github.com/zhivita/NextDuplex) · [HF Dataset](https://huggingface.co/datasets/ZhiVita/NextDuplex) |
| **全双工 S2S（S5）** | **Full-Duplex-Bench / URO-Bench / SD-Eval** | 重叠交互四场景、WebRTC 实时工具评测、理解/推理/口语三维与副语言评测 | [VoiceBench 译注](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md) |
| **TTS 与克隆（S4）** | **Seed-TTS-Eval / EmergentTTS-Eval / TTS Arena** | 零样本克隆工业标尺（回环 WER+WavLM-SV）、LALM 韵律裁判与 Bradley-Terry Elo 众包双盲 | — |
| **广义音频（S7）** | **MMAU / AIR-Bench / Dynamic-SUPERB-2 / MMSU** | 语音+环境音+音乐三域推理、180 项零样本音频指令与感知/推理语言学分层 | — |
| **声纹与防伪（S8）** | **VoxCeleb / CN-Celeb / 3D-Speaker / SASV** | 跨会话/同性别困难冒充 Trials、中文多场景、多设备方言与联合防伪 `SASV-EER / minDCF` | [WeSpeaker](https://github.com/wenet-e2e/wespeaker) |
