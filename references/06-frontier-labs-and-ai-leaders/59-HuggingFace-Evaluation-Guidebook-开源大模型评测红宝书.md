# Hugging Face 开源大模型评测红宝书（Evaluation Guidebook 中文精译导读）

- **英文原标题**：The Evaluation Guidebook（Hugging Face Open LLM Leaderboard 团队著）
- **发布机构**：Hugging Face（Clémentine Fourrier 等）
- **原文链接**：https://github.com/huggingface/evaluation-guidebook
- **对应教程章节**：Ch 03（评测可复现性与统计偏差）、Ch 08（开源模型跑分实战）、Ch 18（评测工具链）

---

## 一、资料定位与权威背景

《Evaluation Guidebook》由全球最具影响力的 **Open LLM Leaderboard** 维护团队（Hugging Face Evaluation Team，同时也是 `lighteval` 与 GAIA 核心作者）编写并完全开源。它把团队在评测数万个开源大模型过程中踩过的深坑、理论推演与工程标准毫无保留地整理成册，是开源模型评测领域最扎实的实战手册之一。

---

## 二、核心精华章节中文精译

### 1. 为什么同一模型在不同评测代码里会差出 10 个点？
- **Prompt 模板与格式极其敏感**：微小的空格、换行、Few-shot 拼接方式甚至选项字母（`A/B/C/D` vs `1/2/3/4`）都会显著影响得分。
- **评测方式本质不同（Log-likelihood vs. Generative Parsing）**：
  - *对数似然打分（Logprobs / Multiple-Choice）*：比较各选项文本的条件概率（常见于基础模型评测，但不同长度归一化方式会导致截然不同的排名）；
  - *生成式提取（Generative Eval）*：让模型自由生成再正则抽取答案（更贴近真实对话体验，但极度依赖解析器鲁棒性）。
- **结论**：绝不要直接拿两份不同评测框架跑出的分数跨表横比！公平对比必须在**同一套 Harness、同一份 Prompt 模板、同一套解析逻辑**下重跑。

### 2. 如何科学设计一套高质量私有基准
- **从真实任务出发并做难度分层**：避免所有题都过难（全得 0 分无区分度）或过易（全得 100% 饱和）；
- **警惕数据污染与泄题**：公开基准要查 N-gram 重叠与时间戳切分，企业私有集务必保留严格保密的 Holdout 子集；
- **系统评估方差与置信区间**：单次运行分数不可靠，报告均值时必须附带标准误与样本量，并考虑对多项选择做选项乱序（Permutation）测试。

### 3. 工程工具与实践推荐
- 团队重点介绍并对比了开源生态主流评测引擎（`lighteval`、`lm-evaluation-harness`、`Inspect AI` 等），并给出从单卡评测、分布式加速（vLLM/TGI 后端）到结果可审计归档的完整落地指南。

---

## 三、原文正文逐句完整翻译

> 说明：以下为原论文 HTML 正文（[https://github.com/huggingface/evaluation-guidebook](https://github.com/huggingface/evaluation-guidebook)）逐句完整中译，完整保留原文结构、居中原图、数据表格与数学公式。

### 大语言模型评估指南（The LLM Evaluation guidebook）⚖️

!! 本指南已不再维护。截至 2025 年 12 月，本指南最新且最完整的版本位于此处：[https://huggingface.co/spaces/OpenEvals/evaluation-guidebook](https://huggingface.co/spaces/OpenEvals/evaluation-guidebook)

-------------------------------

如果你曾思考过如何确保大语言模型（LLM）在你的特定任务上表现出色，那么本指南正是为你准备的！
它涵盖了评估模型的不同方法、设计自定义评估的指南，以及来自实践经验的技巧与窍门。

无论你是使用生产环境模型的工程师、研究人员还是技术爱好者，我都希望你能在这里找到所需的内容；如果没有找到，欢迎提交 issue（提出改进建议或补充缺失的资源），我会持续完善这份指南！

#### 如何阅读本指南
- **初学者**：
  如果你对模型评估一无所知，建议在深入学习之前，先阅读各章节中的 `Basics`（基础）部分。
  你也可以在 `General knowledge`（通用知识）章节中找到有关 LLM 重要主题的辅助说明，例如模型推理的工作原理以及什么是分词（tokenization）。
- **进阶用户**：
  更具实用价值的部分是各章节的 `Tips and Tricks`（实用技巧）以及 `Troubleshooting`（故障排查）章节。此外，你也会在 `Designing`（设计）相关部分发现许多有意思的内容。
- **回访本网站的读者**：
  我每年都会针对一个特定主题撰写深度探讨文章，欢迎前去查看！

在正文中，带有 ⭐ 前缀的链接是我非常喜欢并强烈推荐阅读的资料。

#### 目录
如果你想先了解该主题的入门介绍，可以阅读这篇关于我们如何以及为何进行模型评估的[博客文章](https://huggingface.co/blog/clefourrier/llm-evaluation)！

##### 自动化基准测试（Automatic benchmarks）
- [基础（Basics）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/automated-benchmarks/basics.md)
- [设计你的自动化评估（Designing your automatic evaluation）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/automated-benchmarks/designing-your-automatic-evaluation.md)
- [常用评估数据集（Some evaluation datasets）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/automated-benchmarks/some-evaluation-datasets.md)
- [实用技巧（Tips and tricks）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/automated-benchmarks/tips-and-tricks.md)

##### 人工评估（Human evaluation）
- [基础（Basics）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/human-evaluation/basics.md)
- [使用人工标注员（Using human annotators）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/human-evaluation/using-human-annotators.md)
- [实用技巧（Tips and tricks）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/human-evaluation/tips-and-tricks.md)

##### 以大语言模型作为评判者（LLM-as-a-judge）
- [基础（Basics）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/basics.md)
- [获取评判模型（Getting a Judge-LLM）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/getting-a-judge-llm.md)
- [设计你的评估提示词（Designing your evaluation prompt）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/designing-your-evaluation-prompt.md)
- [评估你的评估器（Evaluating your evaluator）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/evaluating-your-evaluator.md)
- [关于奖励模型（What about reward models）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/what-about-reward-models.md)
- [实用技巧（Tips and tricks）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/model-as-a-judge/tips-and-tricks.md)

##### 故障排查（Troubleshooting）
本指南中实践干货最密集的部分。
- [推理故障排查（Troubleshooting inference）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/troubleshooting/troubleshooting-inference.md)
- [可复现性故障排查（Troubleshooting reproducibility）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/troubleshooting/troubleshooting-reproducibility.md)

##### 通用知识（General knowledge）
这些内容主要是面向初学者的 LLM 基础知识指南，但其中同样包含一些实用技巧和很棒的参考资料！
如果你是进阶用户，建议直接浏览其中的 `Going further`（进阶阅读）部分。
- [模型推理与评估（Model inference and evaluation）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/general-knowledge/model-inference-and-evaluation.md)
- [分词（Tokenization）](https://github.com/huggingface/evaluation-guidebook/blob/main/contents/general-knowledge/tokenization.md)

#### 年度深度探讨（Yearly dives）
- [2023 年：开源之年（2023, year of Open Source）](https://github.com/huggingface/evaluation-guidebook/blob/main/yearly_dives/2023-year-of-open-source.md)
- [2024 年：评估究竟应该服务于什么？（2024, what should evaluation be for?）](https://github.com/huggingface/evaluation-guidebook/blob/main/yearly_dives/2024-evals-thoughts-from-iclr.md)
- [2025 年：旨在构建“现实世界”实用模型的评估（2025, evaluations to build "real life" useful models）](https://github.com/huggingface/evaluation-guidebook/blob/main/yearly_dives/2025-evaluations-for-useful-models.md)

#### 资源推荐（Resources）
我喜欢的链接
- [关于评估（About evaluation）](https://github.com/huggingface/evaluation-guidebook/blob/main/resources/about-evaluation.md)
- [关于通用 NLP（About general NLP）](https://github.com/huggingface/evaluation-guidebook/blob/main/resources/about-NLP.md)
- [超大规模训练手册（The UltraScale Playbook）](https://huggingface.co/spaces/nanotron/ultrascale-playbook)

#### 社区翻译（Community translations）
本指南已由热心的社区成员翻译为多种语言！
- 🇨🇳 [https://github.com/huggingface/evaluation-guidebook/tree/main/translations/zh/contents](https://github.com/huggingface/evaluation-guidebook/tree/main/translations/zh/contents)，感谢 @SuSung-boy
- 🇫🇷 [https://huggingface.co/spaces/CATIE-AQ/Guide_Evaluation_LLM](https://huggingface.co/spaces/CATIE-AQ/Guide_Evaluation_LLM)，感谢 @lbourdois

#### 致谢（Thanks）
本指南深受 Stas Bekman 撰写的 [ML Engineering Guidebook](https://github.com/stas00/ml-engineering) 启发！非常感谢这份出色的资源！

同时，也非常感谢所有在线下活动或线上讨论中为本指南提供灵感的朋友，特别包括但不限于：
- 🤝 Luca Soldaini、Kyle Lo 与 Ian Magnusson（Allen AI），Max Bartolo（Cohere），Kai Wu（Meta），Swyx 与 Alessio Fanelli（Latent Space Podcast），Hailey Schoelkopf（EleutherAI），Martin Signoux（Open AI），Moritz Hardt（Max Planck Institute），Ludwig Schmidt（Anthropic）
- 🔥 Open LLM Leaderboard 和 lighteval 的社区用户们，他们在讨论中常常提出非常有趣的观点
- 🤗 Hugging Face 的同事们，如 Lewis Tunstall、Hynek Kydlíček、Guilherme Penedo 和 Thom Wolf，当然还有我的队友 Nathan Habib——自 2022 年以来，我一直与他共同开展模型评估与榜单建设工作

当然，还要感谢所有的贡献者 :)

#### 引用（Citation）
[![CC BY-NC-SA 4.0][cc-by-nc-sa-image]][cc-by-nc-sa]

[cc-by-nc-sa]: http://creativecommons.org/licenses/by-nc-sa/4.0/
[cc-by-nc-sa-image]: https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png
[cc-by-nc-sa-shield]: https://img.shields.io/badge/License-CC-BY--NC--SA-4.0-lightgrey.svg

```
@misc{fourrier2024evaluation,
  author = {Clémentine Fourrier and The Hugging Face Community},
  title = {LLM Evaluation Guidebook},
  year = {2024},
  journal = {GitHub repository},
  url = {https://github.com/huggingface/evaluation-guidebook)
}
```
