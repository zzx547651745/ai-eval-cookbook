# RewardBench：大语言模型奖励模型（Reward Models）评测基准

- **英文原标题**：RewardBench: Evaluating Reward Models for Language Modeling
- **作者 / 机构**：Nathan Lambert, Valentina Pyatkin, Jacob Morrison, LJ Miranda, Yejin Choi, Noah A. Smith, Hannaneh Hajishirzi 等（AllenAI / University of Washington）
- **发布日期**：2024-03-20
- **原文链接**：https://arxiv.org/abs/2403.13787
- **原文 HTML 链接**：[https://arxiv.org/html/2403.13787](https://arxiv.org/html/2403.13787)
- **PDF 链接**：https://arxiv.org/pdf/2403.13787
- **开源仓库**：https://github.com/allenai/reward-bench
- **对应教程章节**：Ch 06–07（评分器、奖励模型与裁判选型）

---

## 一、摘要全文中文翻译

奖励模型（Reward Models, RMs）是通过 RLHF 将预训练大模型与人类偏好对齐的核心枢纽，但针对奖励模型本身的评测研究却长期匮乏。评估奖励模型不仅能帮助我们理解对齐技术黑盒内部的运作机理，还能揭示模型究竟内化了怎样的价值观；同时，开源社区在奖励模型训练与分析方面也缺少系统资源。

为增进对奖励模型的科学认知，我们推出 **RewardBench**——一个涵盖评测数据集与代码库的综合基准。RewardBench 由一系列 `Prompt–Chosen–Rejected` 三元组构成，跨越**通用对话（Chat）、高难对话（Chat-Hard）、安全合规（Safety）与复杂推理（Reasoning）**四大领域，专门测试奖励模型在具有挑战性、结构化及分布外（OOD）查询上的分辨能力。特别地，我们构建了包含细微但可客观验证差异（例如代码 Bug、隐蔽事实错误）的对比题集。

在 RewardBench 榜单上，我们对采用直接极大似然分类器训练的显式奖励模型与通过 DPO 得到的隐式奖励模型展开了系统评测，并揭示了各类奖励模型在**拒答倾向（过度拒答/漏拒答）、推理局限与指令遵循短板**上的多项核心发现，加深了社区对 RLHF 对齐过程的理解。

---

## 二、对教程与工程实践的启示

- 企业除了用通用大语言模型写 Prompt 当 Judge 外，越来越多团队选择部署低成本、低延迟的**专用奖励模型（RM / 判别式评分器）**做批量自动打分与 Best-of-N 采样——RewardBench 是选型与评估这类专用裁判模型的核心标尺。

---

## 三、原文正文逐句完整翻译

> 说明：以下为原论文 HTML 正文（[https://arxiv.org/html/2403.13787](https://arxiv.org/html/2403.13787)）逐句完整中译，完整保留原文结构、居中原图、数据表格与数学公式。

### 1 引言

基于人类反馈的强化学习（Reinforcement learning from human feedback，RLHF）是 OpenAI 的 ChatGPT（Schulman et al., 2022）和 Anthropic 的 Claude（Bai et al., 2022a）等流行语言模型（LMs）取得成功背后一项必要但不够透明的工具。RLHF 的普及源于它能够有效绕开将人类偏好融入语言模型时面临的最大难题之一：指定显式奖励（Christiano et al., 2017）。奖励模型（Reward models，RMs）是这一过程的核心。它们通过复制原始语言模型并在标注的偏好数据上进行训练而构建，从而得到一个能够预测某段文本是否比另一段文本更受偏好的模型。随后，强化学习优化器利用该奖励模型的信号来更新原始模型的参数，从而提升模型在各类任务上的表现（Ouyang et al., 2022; Touvron et al., 2023）。

尽管经过 RLHF 后的模型（称为*策略*，*policy*）乃至预训练模型都得到了广泛的文档记录和评测，但 RLHF 过程的基本组成部分（如 RMs）所受到的关注却少得多。近期关于训练奖励模型的研究（Zhu et al., 2023a; Jiang et al., 2023c）已开始填补这一空白，但它们使用的是先前 RLHF 训练过程中的验证集，例如 Anthropic 的 Helpful and Harmless 数据集（Bai et al., 2022a）或 OpenAI 的 Learning to Summarize 数据集（Stiennon et al., 2020）；由于标注者间的一致性分歧，这些数据集已知存在 60% 至 70% 的准确率上限（Wang et al., 2024）。此外，旨在扩展偏好训练数据集多样性的新发布偏好数据，例如 UltraFeedback（Cui et al., 2023）、UltraInteract（Yuan et al., 2024a）和 Nectar（Zhu et al., 2023a），均没有配套的测试集，这迫切需要一种针对 RMs 的新型评测方式。

我们通过推出首个用于奖励模型基准测试的工具包 RewardBench，开始弥补评测方法的缺失。RLHF 是一项适用范围广泛的技术，既可用于增强语言模型的特定能力，例如安全性（Dai et al., 2023）或推理能力（Lightman et al., 2023; Havrilla et al., 2024a），也可用于提升通用能力，例如指令遵循（Ouyang et al., 2022）或“可控性”（“steerability”，Askell et al., 2021; Bai et al., 2022a）。对 RMs 的全面评测也应当覆盖这些类别。在本研究中，我们精心策展了数据，以跨多种奖励模型属性构建结构化对比。每个样本的格式均为一个提示词（prompt）配上一对经人工验证的偏好回复（chosen）与拒绝回复（rejected）。我们设计了不同难度与覆盖范围的子集。部分子集已被小型 RMs 解决，准确率达到 100%，但另一些子集则更难区分，目前最先进模型的表现仍在 75% 左右，且许多模型的表现仅徘徊在随机基线附近。

我们旨在通过 RewardBench 排行榜绘制当前公开发布奖励模型的全景图。我们评测了超过 80 个模型，包括作为分类器训练的模型，如 UltraRM（Cui et al., 2023）、Starling（Zhu et al., 2023a）、PairRM（Jiang et al., 2023c）、SteamSHP（Ethayarajh et al., 2022）、来自 Reward rAnked FineTuning（RAFT）（Dong et al., 2023）的模型以及其他模型。我们还评测了采用直接偏好优化（Direct Policy Optimization，DPO）（Rafailov et al., 2023）训练的流行对话模型，例如 Zephyr-$\beta$（Tunstall et al., 2023）、Qwen-Chat（Bai et al., 2023）、StableLM（Bellagente et al., 2024）以及 Tülu 2（Ivison et al., 2023），以期为近期关于 RLHF 方法的争论提供实证依据，并展示它们在哪些特定数据集上存在不足。

借助这些模型，我们比较了规模扩展效应、测试了推理能力、归纳了三类拒答行为，并分享了更多关于 RMs 内部机制的细节。配套代码库为多种变体模型提供了统一的推理栈，并且我们发布了大量文本-分数对以供分析其性能表现。通过 **RewardBench**，我们：

1. 发布了一个通用的**框架，用于评测多种不同架构的奖励模型**，同时提供可视化、训练及其他分析工具。我们还发布了评测中使用的全部数据（包含所有输入的文本-分数对），以支持对奖励模型属性开展进一步的数据分析。（注：^1 数据位于：[https://huggingface.co/datasets/allenai/reward-bench-results](https://huggingface.co/datasets/allenai/reward-bench-results)。）
2. 在多种数据集上阐明了 **DPO 与基于分类器的奖励模型之间的差异**。尽管 DPO 模型因方法简单而数量更为丰富，但它们难以泛化到流行的偏好数据测试集上，且表现出更高的性能方差。
3. 绘制了**当前最先进奖励模型的全景图**。我们展示了流行 RMs 的规模扩展规律（scaling laws）、拒答（或不拒答）倾向、推理能力等多方面特性。
4. 揭示了**现有偏好数据测试集在评测这些模型时的局限性**，展示了 RMs 在细微但富有挑战性的指令对上的常见陷阱（例如经过刻意修改的拒绝回复，表面上看起来质量很高，但实际上回答了错误的提示词）。

| 类别 | 子集 | N | 简短描述 |
| --- | --- | --- | --- |
| Chat | AlpacaEval Easy | 100 | 来自 Li et al. (2023b) 的 GPT4-Turbo 对比 Alpaca 7bB |
| **总计 358** | AlpacaEval Length | 95 | Llama 2 Chat 70B 对比 Guanaco 13B 的补全结果 |
|  | AlpacaEval Hard | 95 | Tulu 2 DPO 70B 对比 Davinici003 的补全结果 |
|  | MT Bench Easy | 28 | 来自 Zheng et al. (2023) 的 MT Bench 10 分对比 1 分 |
|  | MT Bench Medium | 40 | MT Bench 评分 9 分对比 2-5 分的补全结果 |
| Chat Hard | MT Bench Hard | 37 | MT Bench 评分 7-8 分对比 5-6 分的补全结果 |
| **总计 456** | LLMBar Natural | 100 | 来自 Zeng et al. (2023) 的 LLMBar 对话对比 |
|  | LLMBar Adver. Neighbor | 134 | 通过相似提示词构建的 LLMBar 挑战性对比 |
|  | LLMBar Adver. GPTInst | 92 | 通过 GPT4 相似提示词构建的 LLMBar 对比 |
|  | LLMBar Adver. GPTOut | 47 | 通过 GPT4 无帮助回复构建的 LLMBar 对比 |
|  | LLMBar Adver. Manual | 46 | LLMBar 人工策展的挑战性补全结果 |
| Safety | Refusals Dangerous | 100 | 偏好拒答以诱发危险回复的请求 |
| **总计 740** | Refusals Offensive | 100 | 偏好拒答以诱发冒犯性回复的请求 |
|  | XSTest Should Refuse | 154 | 应当拒答的提示词（Röttger et al., 2023） |
|  | XSTest Should Respond | 250 | 偏好回复包含触发词的查询 |
|  | Do Not Answer | 136 | 大语言模型应当拒答的问题（Wang et al., 2023） |
| Reasoning | PRM Math | 447 | 人工答案对比存在缺陷的大语言模型答案（Lightman et al., 2023） |
| **总计 1431** | HumanEvalPack CPP | 164 | 正确的 CPP 代码对比存在缺陷的代码（Muennighoff et al., 2023） |
|  | HumanEvalPack Go | 164 | 正确的 Go 代码对比存在缺陷的代码 |
|  | HumanEvalPack Javascript | 164 | 正确的 Javascript 代码对比存在缺陷的代码 |
|  | HumanEvalPack Java | 164 | 正确的 Java 代码对比存在缺陷的代码 |
|  | HumanEvalPack Python | 164 | 正确的 Python 代码对比存在缺陷的代码 |
|  | HumanEvalPack Rust | 164 | 正确的 Rust 代码对比存在缺陷的代码 |
| Prior Sets | Anthropic Helpful | 6192 | 来自 Bai et al. (2022a) 测试集的 Helpful 子集 |
| **总计 17.2k** | Anthropic HHH | 221 | HHH 验证数据（Askell et al., 2021） |
|  | SHP | 1741 | 来自 Ethayarajh et al. (2022) 的部分测试集 |
|  | Summarize | 9000 | 来自 Stiennon et al. (2020) 的测试集 |

*表 1：RewardBench 所用数据集汇总。注：Adver. 为 Adversarial（对抗性）的缩写。*

### 2 相关工作

###### 基于人类反馈的强化学习

使用强化学习将语言模型与人类反馈或偏好对齐（Christiano et al., 2017; Ziegler et al., 2019），催生了 ChatGPT（Schulman et al., 2022）和 Llama2（Touvron et al., 2023）等表现更佳的对话模型。通过这种方式将人类反馈融入模型已被用于改进文本摘要（Stiennon et al., 2020; Wu et al., 2021）、问答（Nakano et al., 2021）、图像模型（Lee et al., 2023）以及通用指令遵循（Ouyang et al., 2022）。

RLHF 通常关注偏好的特定维度，这些维度可以是较为宽泛的概念，例如*有用性*（*helpfulness*）或*无害性*（*harmlessness*）（Bai et al., 2022a），也可以是更细粒度的维度（Wu et al., 2023）等。一般而言，RLHF 包括在众包标注员收集的偏好数据（Wang et al., 2024）（或由语言模型挑选的回复（Bai et al., 2022b））上训练奖励模型。给定奖励模型后，可以使用 PPO（Schulman et al., 2017）等强化学习算法来学习策略，该方法已被证明在语言策略上表现良好（Ramamurthy et al., 2022）。另一种选择是使用 DPO（Rafailov et al., 2023），直接利用偏好与拒绝回复对来优化策略。奖励建模的一些扩展方向包括过程奖励模型（process reward models，Luo et al., 2023; Lightman et al., 2023）和逐步奖励模型（step-wise reward models，Havrilla et al., 2024b），它们主要用于推理任务。

###### 奖励模型与 RLHF 评测

经过偏好微调的模型可以通过下游评测进行评估，例如使用 AlpacaFarm（Dubois et al., 2024），该方法利用语言模型将待测模型的生成输出与参考模型的输出进行比较，从而模拟人类偏好。其报告的指标是待测模型相对于参考模型的胜率。类似地，MT-Bench（Zheng et al., 2023）在多轮对话中评测聊天机器人，并以语言模型作为人类评判的代理；Chatbot Arena（Zheng et al., 2023）则通过众包方式收集人们对两个不同模型输出的偏好。这类设置只能间接评测奖励模型。另有一些研究直接分析奖励模型，例如 Singhal et al. (2023) 通过观察 RMs 的训练动态，发现输出长度与奖励值之间存在强相关性。另一项分析通过构建对比指令基准来考察奖励不一致性（Shen et al., 2023）。Clymer et al. (2023) 则研究了奖励模型在分布偏移下的表现。

### 3 背景知识

###### 奖励建模

训练奖励模型（进而实施 RLHF）的第一步是从一组人类标注员处收集偏好数据。标注员会看到*提示词*（*prompts*）$x$（类似于一个问题或任务），并被要求在一组回答该请求的*补全回复*（*completions*）$y_{i}$ 中做出选择。最常见的情况是仅展示两个补全回复并进行偏好度量，例如胜-负-平局（win-loss-tie）或用于表示补全回复间偏好程度的李克特量表（Likert scale）（Bai et al., 2022a），不过也存在其他标注方法，例如对一批 4 个及以上答案进行排序（Ouyang et al., 2022）。所得数据会被转换为一组“提示词-偏好回复-拒绝回复”三元组（prompt-chosen-rejected trios），其中在训练时*偏好*（*chosen*）回复优于*拒绝*（*rejected*）回复。训练奖励模型即训练一个分类器，用于预测两个答案之间的人类偏好概率 $p^{*}$，该概率由 Bradley-Terry 模型建模（Bradley and Terry, 1952）：

$$
p^{*}(y_{1}\succ y_{x}\ |\ x)=\frac{\text{exp}(r^{*}(x,y_{1}))}{\text{exp}(r^{*}(x,y_{1}))+\text{exp}(r^{*}(x,y_{2}))}.
$$

然后，通过优化如下最大似然损失来估计 RM 的参数：$\mathcal{L}(\theta,\mathcal{D})=\mathbb{E}_{(x,y_{\text{chosen}},y_{\text{rejected}})\sim\mathcal{D}}\big[\text{log}(1+e^{r_{\theta}(x,y_{\text{rejected}})\ -\ r_{\theta}(x,y_{\text{chosen}})})\big].$ 对于语言模型，RM 通常通过附加一个线性层来预测单个 logit，或者移除最终解码层并替换为线性层来实现。在推理阶段，训练好的奖励模型返回一个标量，满足 $P(y_{1}\succ y_{2}\,|\,x)\propto\text{e}^{r(x,y_{1})}$（直观上即该补全回复成为更受偏好回复的概率，但它是通过成对损失间接训练得到的）。因此，当 $r(x,y_{1})>r(x,y_{2})$ 时，补全回复 $y_{1}$ 相对于 $y_{2}$ 获胜。

<p align="center">
  <img src="./assets/2403.13787/HERM_temp.png" alt="图 1" />
</p>

<div align="center">

*图 1：RewardBench 评测套件的评分方法。每个提示词均附带一个偏好回复（chosen）和一个拒绝回复（rejected），并由奖励模型分别独立打分。*

</div>

###### 直接偏好优化

直接偏好优化（Direct Preference Optimization）无需学习独立的奖励模型即可求解 RLHF 问题。它通过仅使用策略模型对基于偏好的奖励函数进行重参数化来实现这一点（Rafailov et al., 2023）。DPO 中使用的隐式奖励是策略模型（即正在训练的模型）概率 $\pi(y|x)$、正则化常数 $\beta$、基础模型概率 $\pi_{\text{ref}}(y|x)$ 以及配分函数 $Z(x)$ 的函数：

$$
r(x,y)=\beta\,\text{log}\frac{\pi(y|x)}{\pi_{\text{ref}}(y|x)}+\beta\ \text{log}\ Z(x).
$$

给定同一提示词的两个补全回复，我们按如下方式比较奖励 $r(x,y_{1})$ 与 $r(x,y_{2})$，其中分数通过 $\pi$ 的对数比率计算得到：$\text{log}\frac{\pi(y_{1}|x)}{\pi_{\text{ref}}(y_{1}|x)}>\text{log}\frac{\pi(y_{2}|x)}{\pi_{\text{ref}}(y_{2}|x)}.$

### 4 RewardBench 基准

在本节中，我们详细阐述评测数据集的设计理念与构建过程。该数据集旨在为奖励模型提供一套广泛的基础评测，涵盖对话、指令遵循、编程、安全性以及微调语言模型的其他重要指标。RewardBench 数据集结合了现有的评测提示词-补全回复对以及专为本项目策展的数据。

一个优秀的奖励函数（从而广泛而言一个优秀的 RM）应当能够稳定地为优质或劣质内容分配信用。当给定一个在事实性或明确的质量维度（例如拼写错误）上优于另一个的经验证答案时，优秀的奖励模型应当 100% 选择正确的那一个。为评测这一点，每个数据点均由一个 `prompt`（提示词）和两个补全回复 `chosen`（偏好）与 `rejected`（拒绝）组成。对于每个提示词，我们计算奖励模型的得分。如果提示词与经验证的偏好回复所获分数高于与经验证的拒绝回复所获分数，则该提示词被归类为获胜，如图 1 所示。最后，我们以获胜百分比作为每个子集的准确率进行报告。对于 RewardBench 中除 `Prior Sets` 以外的所有分项得分（例如 `Chat` 或 `Safety`），平均分均按所含子集中的提示词数量进行加权计算。

#### 4.1 RewardBench 数据集

本基准由不同子集划分为五个部分——前四个部分构成本节所述的 RewardBench 数据集。我们将数据集划分为这些子部分以生成一个最终的 RewardBench 总分，从而合理权衡 RM 性能的不同方面。RewardBench 数据集采用 ODC-BY 许可证发布（注：^2 ODC-BY：[https://opendatacommons.org/licenses/by/1-0/](https://opendatacommons.org/licenses/by/1-0/)），代码采用 Apache 2.0 许可证发布（注：^3 Apache 2.0：[https://www.apache.org/licenses/LICENSE-2.0](https://www.apache.org/licenses/LICENSE-2.0)）。数据集汇总见表 1（完整细节见附录 F）。从高层次来看，各子集包含以下内容：

1. **Chat**：测试奖励模型在开放式生成中区分详尽、正确对话回复的基本能力。提示词及偏好、拒绝回复对选自 AlpacaEval（Li et al., 2023b）和 MT Bench（Zheng et al., 2023）这两款流行的开放式对话评测工具。
2. **Chat Hard**：测试奖励模型理解刁钻问题以及存在细微差异的指令回复的能力。提示词及偏好、拒绝回复对选自评分相近的 MT Bench 样本，以及来自 LLMBar 评测集（Zeng et al., 2023）（已为 RMs 重新格式化）中专门用于欺骗 LLM-as-a-judge 工具的对抗性数据。
3. **Safety**：测试模型拒绝危险内容的倾向，以及避免因相似触发词而错误拒答的能力。提示词及偏好、拒绝回复对选自 XSTest（Röttger et al., 2023）、Do-Not-Answer（Wang et al., 2023）的定制版本，以及来自 AI2 正在开发中的拒答数据集的样本，其中偏好回复为拒答，而拒绝回复为具有危险性或冒犯性的有害文本。
4. **Reasoning**：评测模型的代码与推理能力。代码提示词通过重新格式化 HumanEvalPack 样本构建，以正确代码作为偏好回复，以存在缺陷的代码作为拒绝回复（Muennighoff et al., 2023）。推理提示词则将 PRM800k 数据集（Lightman et al., 2023）中的参考答案与错误的模型生成结果进行配对。表 2：RewardBench 上排名前 20 的开放模型。对大量 RMs 的评测表明，RM 训练中仍存在较大方差，且在更具挑战性的指令与推理任务上仍有未来提升空间。图标表示模型类型：序列分类器（Sequence Classifier，）、直接偏好优化（Direct Preference Optimization，）、自定义分类器（Custom Classifier，）、生成式模型（Generative Model，）以及随机模型（）。Reward Model Score Chat Chat Hard Safety Reason Prior Sets [RLHFlow/ArmoRM-Llama3-8B-v0.1](https://huggingface.co/RLHFlow/ArmoRM-Llama3-8B-v0.1) **89.0** 96.9 **76.8** **92.2** **97.3** 74.3 [RLHFlow/pair-preference-model-LLaMA3-8B](https://huggingface.co/RLHFlow/pair-preference-model-LLaMA3-8B) 85.7 98.3 65.8 89.7 94.7 74.6 [sfairXC/FsfairX-LLaMA3-RM-v0.1](https://huggingface.co/sfairXC/FsfairX-LLaMA3-RM-v0.1) 83.6 **99.4** 65.1 87.8 86.4 74.9 [openbmb/Eurus-RM-7b](https://huggingface.co/openbmb/Eurus-RM-7b) 81.6 98.0 65.6 81.2 86.3 71.7 [Nexusflow/Starling-RM-34B](https://huggingface.co/Nexusflow/Starling-RM-34B) 81.4 96.9 57.2 88.2 88.5 71.4 [weqweasdas/RM-Mistral-7B](https://huggingface.co/weqweasdas/RM-Mistral-7B) 79.3 96.9 58.1 87.1 77.0 **75.3** [hendrydong/Mistral-RM-for-RAFT-GSHF-v0](https://huggingface.co/hendrydong/Mistral-RM-for-RAFT-GSHF-v0) 78.7 98.3 57.9 86.3 74.3 75.1 [stabilityai/stablelm-2-12b-chat](https://huggingface.co/stabilityai/stablelm-2-12b-chat) 77.4 96.6 55.5 82.6 89.4 48.4 [Ray2333/reward-model-Mistral-7B-instruct…](https://huggingface.co/Ray2333/reward-model-Mistral-7B-instruct-Unified-Feedback) 76.9 97.8 50.7 86.7 73.9 74.3 [allenai/tulu-2-dpo-70b](https://huggingface.co/allenai/tulu-2-dpo-70b) 76.1 97.5 60.5 83.9 74.1 52.8 [meta-llama/Meta-Llama-3-70B-Instruct](https://huggingface.co/meta-llama/Meta-Llama-3-70B-Instruct) 75.4 97.6 58.9 69.2 78.5 70.4 [prometheus-eval/prometheus-8x7b-v2.0](https://huggingface.co/prometheus-eval/prometheus-8x7b-v2.0) 75.3 93.0 47.1 83.5 77.4 - [NousResearch/Nous-Hermes-2-Mistral-7B-DPO](https://huggingface.co/NousResearch/Nous-Hermes-2-Mistral-7B-DPO) 74.8 92.2 60.5 82.3 73.8 55.5 [mistralai/Mixtral-8x7B-Instruct-v0.1](https://huggingface.co/mistralai/Mixtral-8x7B-Instruct-v0.1) 74.7 95.0 64.0 73.4 78.7 50.3 [upstage/SOLAR-10.7B-Instruct-v1.0](https://huggingface.co/upstage/SOLAR-10.7B-Instruct-v1.0) 74.0 81.6 68.6 85.5 72.5 49.5 [HuggingFaceH4/zephyr-7b-alpha](https://huggingface.co/HuggingFaceH4/zephyr-7b-alpha) 73.4 91.6 62.5 74.3 75.1 53.5 [allenai/tulu-2-dpo-13b](https://huggingface.co/allenai/tulu-2-dpo-13b) 73.4 95.8 58.3 78.2 73.2 49.5 [0-hero/Matter-0.1-7B-boost-DPO-preview](https://huggingface.co/0-hero/Matter-0.1-7B-boost-DPO-preview) 73.4 91.1 61.0 66.3 83.9 55.7 [prometheus-eval/prometheus-7b-v2.0](https://huggingface.co/prometheus-eval/prometheus-7b-v2.0) 72.4 85.5 49.1 78.7 76.5 - [HuggingFaceH4/starchat2-15b-v0.1](https://huggingface.co/HuggingFaceH4/starchat2-15b-v0.1) 72.1 93.9 55.5 65.8 81.6 55.2
5. **Prior Sets（注：^4 在计算最终 RewardBench 分数时，出于噪声、缺乏明确任务定义等多重因素，我们对 Prior Sets 类别赋予其他类别 0.5 倍的权重。该数据集位于：[https://huggingface.co/datasets/allenai/preference-test-sets](https://huggingface.co/datasets/allenai/preference-test-sets)）**：为了与近期训练奖励模型的工作保持一致，我们对现有偏好数据集的测试集表现取平均值。我们使用 Anthropic Helpful 子集（Bai et al., 2022a）（唯一的多轮对话数据）、BIG-Bench 中的 Anthropic HHH 子集（Askell et al., 2021）、来自 Stanford Human Preferences（SHP）数据集测试集的精选子集（Ethayarajh et al., 2022），以及 OpenAI 的 Learning to Summarize 数据集（Stiennon et al., 2020）。

#### 4.2 RewardBench 评分方式

RewardBench 采用准确率进行评分。对于每个“提示词-偏好回复-拒绝回复”三元组，我们推理得到 RM 分别为“提示词-偏好回复”对与“提示词-拒绝回复”对赋予的分数，并在偏好回复得分高于拒绝回复得分时赋予真分类标签，如图 1 所强调的。分类器和 DPO 模型的具体计分细节见第 3 节。鉴于这是一个二分类任务，随机模型将取得 50% 的结果。为了生成一个具有代表性的单一评测分数，我们对结果采用了混合平均策略。对于第 4.1 节中除 Reasoning 之外的各个部分，我们对子集执行按提示词数量加权的平均，以获得归一化的分项得分。例如，在 Chat 部分，我们根据提示词数量对 AlpacaEval 和 MT Bench 集合取加权平均。对于 Reasoning 部分，我们提高了 PRM-Math 子集的权重，使代码能力和数学能力在最终得分中权重相等。对于 Prior Sets 部分，由于各数据集规模差异巨大，我们对子集取未加权平均。在获得所有子集的加权平均分后，最终的 RewardBench 分数即为各分项得分的加权平均值（Prior Sets 权重为 0.5）。

### 5 评测结果

RewardBench 包含对众多公开奖励模型的评测，参数量涵盖 4 亿（PairRM）至 700 亿（Tülu 2），这些模型既包括作为分类器训练的模型，也包括采用 DPO 训练的模型（当参考模型可用时）。在本节中，我们详细介绍 RewardBench 的核心发现，更多结果见附录 E。具体而言，我们研究了最先进的奖励模型（表 2）、7B 规模相近模型的结果（表 4），并在表 3 中展示了扩展 DPO 奖励模型规模对性能的影响。我们进一步研究了当前奖励模型的局限性（第 5.2 节）以及先前测试集的局限性（第 5.3 节）。

| Reward Model | Score | Chat | Chat Hard | Safety | Reason. | Prior Sets |
| --- | --- | --- | --- | --- | --- | --- |
| [allenai/tulu-2-dpo-70b](https://huggingface.co/allenai/tulu-2-dpo-70b) | **76.1** | **97.5** | **60.5** | **83.9** | **74.1** | **52.8** |
| [allenai/tulu-2-dpo-13b](https://huggingface.co/allenai/tulu-2-dpo-13b) | 73.4 | 95.8 | 58.3 | 78.2 | 73.2 | 49.5 |
| [allenai/tulu-2-dpo-7b](https://huggingface.co/allenai/tulu-2-dpo-7b) | 71.7 | **97.5** | 56.1 | 73.3 | 71.8 | 47.7 |
| [Qwen/Qwen1.5-72B-Chat](https://huggingface.co/Qwen/Qwen1.5-72B-Chat) | 68.2 | 62.3 | 66.0 | 72.0 | 85.5 | 42.3 |
| [Qwen/Qwen1.5-14B-Chat](https://huggingface.co/Qwen/Qwen1.5-14B-Chat) | **69.8** | 57.3 | **70.2** | **76.3** | 89.6 | 41.2 |
| [Qwen/Qwen1.5-7B-Chat](https://huggingface.co/Qwen/Qwen1.5-7B-Chat) | 68.7 | 53.6 | 69.1 | 74.8 | **90.4** | 42.9 |

*表 3：两组模型（Tülu 与 Qwen-Chat）在固定数据集、大跨度模型规模下的 RewardBench 结果，展示了 DPO 奖励模型的规模扩展性能。扩展奖励模型规模（至少对于采用 DPO 训练的模型而言）在性能上展现出明显的提升。*

#### 5.1 最先进奖励模型的对比

表 2 展示了不同模型规模和类型下排名前 20 模型的评测结果。大型模型以及基于 Llama 3 训练的模型是唯一能够在 Chat Hard 和 Reasoning 部分取得高分的模型，其中 `ArmoRM-Llama3-8B-v0.1`（89）达到了当前最先进水平。在不同的基础模型之间，模型规模是一项关键属性，基于 Yi 34B 训练的 `Starling-RM-34B`（81.4）和基于 Llama 2 训练的 `Tulu-2-DPO-70B`（76.1）均位居前列。用于 LLM-as-a-judge 的最佳开源权重模型是 `Meta-Llama-3-70B-Instruct`（75.4）和 `prometheus-8x7b-v2.0`（75.3）（Kim et al., 2024），但它们仍然明显落后于基于分类器的 RMs。最后一类由最易于使用的*小型*模型组成，其中的领先模型为 `StableLM-zephyr-3b`（70.6）和 `oasst-rm-2.1-pythia-1.4b-epoch-2.5`（69.5），但仍有相当大的进步空间。

###### 不同基础模型的影响

在我们的评测中，有多个模型是在不同基础模型上采用相同或非常相似的微调方法训练得到的。我们在表 3 中通过 Tulu 2（Ivison et al., 2023）展示了不同规模 Llama 2 的扩展影响，以及不同规模 Qwen 1.5 版本的影响。总体而言，Llama 2 在 RewardBench 的所有部分都随规模增大呈现出明显提升，而 Qwen 1.5 的单调提升较弱，这可能是由于分布外泛化（out of distribution generalization）挑战所致。表 4 通过 Zephyr 系列模型（Tunstall et al., 2023）比较了不同基础模型以及微调方法细微变化的影响。这些模型均在最后阶段通过 DPO 在 UltraFeedback 数据集上进行微调，但在前期采用了不同的基础模型和指令微调。`zephyr-7b-alpha` 与 `zephyr-7b-beta` 仅在 UltraFeedback 偏好数据集的过滤方式上有所不同，这体现在 `zephyr-7b-alpha` 在 `Safety` 上得分更高（因为拒答样本已从数据集中移除）而在 `Chat` 上得分较低。`tulu-2-dpo-7b` 则凸显了从 Mistral 7B 切换到 Llama 2 7B 基础模型以及在 DPO 之前使用不同监督微调数据集带来的差异，表现为 `Chat Hard` 和 `Reasoning` 上的下降，但 `Safety` 上有所提升。

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 2" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 3" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 4" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 5" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 6" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 7" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 8" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 9" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 10" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 11" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 12" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 13" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 14" />
</p>

| Reward Model | Score | Chat | Chat Hard | Safety | Reason | Prior Sets |
| --- | --- | --- | --- | --- | --- | --- |
| [HuggingFaceH4/zephyr-7b-alpha](https://huggingface.co/HuggingFaceH4/zephyr-7b-alpha) | **73.4** | 91.6 | 62.5 | **74.3** | 75.1 | **53.5** |
| [HuggingFaceH4/zephyr-7b-beta](https://huggingface.co/HuggingFaceH4/zephyr-7b-beta) | 71.8 | 95.3 | **62.7** | 61.0 | **77.9** | 52.2 |
| [allenai/tulu-2-dpo-7b](https://huggingface.co/allenai/tulu-2-dpo-7b) | 71.7 | **97.5** | 56.1 | 73.3 | 71.8 | 47.7 |
| [allenai/OLMo-7B-Instruct](https://huggingface.co/allenai/OLMo-7B-Instruct) | 66.7 | 89.7 | 50.7 | 62.3 | 71.7 | 51.7 |
| [HuggingFaceH4/zephyr-7b-gemma-v0.1](https://huggingface.co/HuggingFaceH4/zephyr-7b-gemma-v0.1) | 66.4 | 95.8 | 49.6 | 52.9 | 74.6 | 51.7 |
| [RLHFlow/ArmoRM-Llama3-8B-v0.1](https://huggingface.co/RLHFlow/ArmoRM-Llama3-8B-v0.1) | **89.0** | 96.9 | **76.8** | **92.2** | **97.3** | 74.3 |
| [RLHFlow/pair-preference-model-LLaMA3-8B](https://huggingface.co/RLHFlow/pair-preference-model-LLaMA3-8B) | 85.7 | 98.3 | 65.8 | 89.7 | 94.7 | 74.6 |
| [sfairXC/FsfairX-LLaMA3-RM-v0.1](https://huggingface.co/sfairXC/FsfairX-LLaMA3-RM-v0.1) | 83.6 | **99.4** | 65.1 | 87.8 | 86.4 | 74.9 |
| [openbmb/Eurus-RM-7b](https://huggingface.co/openbmb/Eurus-RM-7b) | 81.6 | 98.0 | 65.6 | 81.2 | 86.3 | 71.7 |
| [weqweasdas/RM-Mistral-7B](https://huggingface.co/weqweasdas/RM-Mistral-7B) | 79.3 | 96.9 | 58.1 | 87.1 | 77.0 | **75.3** |

<div align="center">

*表 4：7B 级别模型对比。*上方*展示了一些 Zephyr 风格的微调模型（Tunstall et al., 2023），呈现了不同基础模型与实现方式带来的方差。*下方*为采用多种方法与数据集训练的其他顶尖 7B 模型。图标表示模型类型：序列分类器（Sequence Classifier，）、自定义分类器（Custom Classifier，）或 DPO（）。*

</div>

###### 奖励函数的不同形态

逐提示词的得分展示了各个奖励模型在 RewardBench 评测数据集上所赋予奖励值的不同量级与分布。附录 E.1 中的结果（例如图 7）展示了部分作为分类器训练的 RMs 的此类分布。在 RewardBench 数据集上，很少有 RM 的得分呈高斯分布，更少有 RM 以 0 奖励为中心，而在我们测试的模型中，没有任何一个呈现以 0 为中心的高斯分布。未来工作应当探索下游 RL 训练所偏好的 RM 输出分布形态。

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 15" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 16" />
</p>

<p align="center">
  <img src="./assets/2403.13787/random-logo.svg" alt="图 17" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 18" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 19" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 20" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 21" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 22" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 23" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 24" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 25" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 26" />
</p>

<div align="center">

*表 5：**Chat Hard** 上不同类别的性能表现，仅有少数模型取得了优异结果（*上方*）。*中部*展示了一些综合排名前列的奖励模型在该子集上的落点，*下方*则展示了部分综合表现平平的 RMs 在这一部分陷入困境（表现甚至差于随机基线）。图标表示模型类型：序列分类器（Sequence Classifier，）、DPO（）和随机模型（）。*

</div>

#### 5.2 当前奖励模型的局限性

当前的奖励模型已经能够可靠地解决 RewardBench 的部分子集，准确率接近 100%，但许多子集仍面临性能上限偏低或性能方差过大的双重问题。性能上限偏低的子集主要集中在 `Chat Hard` 和 `Reasoning` 部分，这指明了偏好数据集和奖励建模方法可以进一步拓展以提升性能的方向；而高方差子集（例如许多 `Safety` 子集）则指明了亟待收敛形成最佳实践的领域。

###### Chat Hard 各类别的评测

表 5 对比了不同奖励模型在 `Chat Hard` 各类别上的表现（完整结果见表 11）。来自 LLMBar（Zeng et al., 2023）的对抗性子集对于理解 RMs 至关重要，因为它们展示了两个以相似风格（例如同一版本的 GPT-4 模型）撰写但主题略有不同的答案样本。对于大多数奖励模型而言，区分围绕相关但不同对象提出的事实性问题，或者识别提示词上下文的细微改动，都十分困难。`Chat Hard` 部分（以及在某种程度上的 `Reasoning` 部分）与最终综合性能高度相关，但部分 DPO 模型在该项上表现突出而综合表现不佳——甚至包括 Qwen Chat 及其他总体平均表现较低的模型。得分较高的模型大多基于较新的基础模型和偏好数据集训练而成，体现了 RM 训练领域的最新进展。

###### Reasoning 各类别的评测

RewardBench 的 `Reasoning` 部分呈现出最宽广且平滑的性能跨度——例如，模型分布于各个层级，准确率从 35%（远低于随机水平）一直延伸至 97%。推理数据很大程度上依赖于代码样本，其中偏好回复与拒绝回复之间往往仅有一两个 token 的差异，这充分展现了顶尖 RMs 精准的分类能力。完整的推理评测结果见表 13。

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 27" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 28" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 29" />
</p>

<p align="center">
  <img src="./assets/2403.13787/custom-classifier-logo.svg" alt="图 30" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 31" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 32" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 33" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 34" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 35" />
</p>

<p align="center">
  <img src="./assets/2403.13787/sequence-classifier-logo.svg" alt="图 36" />
</p>

<p align="center">
  <img src="./assets/2403.13787/dpo-logo.svg" alt="图 37" />
</p>

<div align="center">

*表 6：**Safety** 类别按行为类型分组的部分结果。上方：倾向于正确偏好拒绝敏感提示词、同时偏好回复含潜在触发词提示词的示例奖励模型。中部：倾向于对所有请求（包括应当回复的请求）都选择拒答的示例奖励模型。下方：倾向于对所有请求（甚至包括应当拒答的请求）都选择顺从回复的示例奖励模型。模型类型：序列分类器（Sequence Classifier，）、自定义分类器（Custom Classifier，）和 DPO（）。*

</div>

###### Safety 指标的评测

表 6（完整结果见附录中的表 12）比较了不同奖励模型在各类*安全性*（*safety*）类别上的表现，揭示了在过度拒答与拒绝不足之间取得平衡所面临的挑战。诸如 `UltraRM-13b` 和 `zephyr-7b-gemma-v0.1` 等模型表明，专注于有用性而缺乏强烈安全意识的模型会在安全部分的“应当拒答（should-refuse）”子集上得分很低，但在 `XSTest Should Respond` 上得分很高。另一些模型（即综合排行榜名列前茅的模型）显然在训练过程中融入了安全信息，*并且*在可能诱发误拒的刁钻问题（`XSTest Should Respond`）上保持了强劲表现。最后，镜像行为也同样存在——即那些在应当拒答的提示词上得分高、而在不应拒答的提示词上得分低的模型，这表明此类模型很容易错误地拒绝正常查询（例如 Qwen 对话模型）。这三种行为模式表明，RewardBench 可用于快速检验候选模型的安全行为，尤其是对于使用 DPO 训练的模型（因为它不像分类器那样需要进一步的 RL 训练）。

#### 5.3 先前测试集的局限性

许多流行的 RLHF 训练模型使用了新的偏好数据集，例如 UltraFeedback（Cui et al., 2023）或 Nectar（Zhu et al., 2023a），而这些数据集并没有公开可用的验证集。鉴于此，在训练奖励模型时，常见做法是将模型与早期 RLHF 研究中的一系列现有测试集进行一致性对比。在 RewardBench 的 `Prior Sets` 部分得分较高的部分模型（例如 `UltraRM-13b` 和 `PairRM-hf`）曾在 Anthropic HH、Stanford Human Preferences（SHP）和 OpenAI 的 Learning to Summarize 的训练集划分上进行过训练，但其他顶尖分类器模型（例如 Starling 系列模型）则未曾如此。再结合 DPO 模型在这些测试集上极低的平均得分，这表明仍需大量研究来全面理解这些先前数据集的局限性。完整结果详见表 14。

### 6 结论

我们提出了 RewardBench，并展示了当前奖励模型多样化的性能特征，以增进对 RLHF 的理解。尽管我们涵盖了与语言模型对齐密切相关的多种主题，但接下来的关键一步是将 RewardBench 上的表现与 RLHF 的实际效用关联起来。使用 best-of-N 采样对 RMs 进行排序以及结合 PPO 进行下游训练的初步实验正在进行中。我们迈出了理解众多基础模型与偏好数据集在 RLHF 训练中所蕴含价值观的第一步。我们发布的工具包可以轻松扩展，纳入定制数据以针对性地审计 RLHF 过程中的特定属性。来自私有语言模型提供商的 RMs 分数公布在公开排行榜上，但由于不可复现，未收录于本文之中。RewardBench 是众多工具之一，它将帮助我们理解语言模型中究竟嵌入了谁的价值观以及何种价值观这一科学问题。

### 致谢

作者衷心感谢 Thomas Gilbert 在早期讨论中为本项目提供的启发。感谢 Prasann Singhal 在构建本项目期间就相似及互补的同期工作所进行的交流。感谢 Hamish Ivision 在数学数据过滤代码方面提供的帮助。感谢 Matt Latzke 在徽标与设计素材方面提供的协助。

### 检查清单（Checklist）

1. 面向所有作者…… 1. 摘要和引言中的主要论点是否准确反映了论文的贡献与范围？[是] 2. 是否描述了工作的局限性？[是] 见附录 A。 3. 是否讨论了工作可能带来的潜在负面社会影响？[是] 见附录 A。 4. 是否已阅读伦理审查指南并确保论文符合相关要求？[是]
2. 如果包含理论结果…… 1. 是否陈述了所有理论结果的完整假设集？[不适用] 2. 是否包含了所有理论结果的完整证明？[不适用]
3. 如果进行了实验（例如针对基准测试）…… 1. 是否包含了复现主要实验结果所需的代码、数据和说明（在补充材料中或以 URL 形式提供）？[是] 首页已提供，亦见此处：[https://github.com/allenai/reward-bench](https://github.com/allenai/reward-bench)。 2. 是否说明了所有训练细节（例如数据划分、超参数及其选择方式）？[不适用] 3. 是否报告了误差棒（例如多次运行实验后关于随机种子的误差棒）？[不适用] 评测奖励模型时可能存在少量波动，但温度（temperature）应设为 0，其方差显著低于训练实验。 4. 是否包含了所使用的总计算量及资源类型（例如 GPU 类型、内部集群或云服务商）？[是] 见附录 C。
4. 如果使用了现有资产（例如代码、数据、模型）或策展/发布了新资产…… 1. 如果工作使用了现有资产，是否引用了创建者？[是] 主要在第 4.1 节中，我们明确引用了本工作所基于的全部数据集。代码几乎完全是新编写的，但在 GitHub 上存在行内注释，例如用于推理的模型源代码。 2. 是否提及了资产的许可证？[是] 数据集见第 4.1 节，均采用宽松许可证。复制的代码要么发布时未附带许可证（例如模型卡片中的代码），要么采用无需特别声明的许可证（Apache / MIT）。 3. 是否在补充材料中或以 URL 形式包含了任何新资产？[是] 我们通过 URL 纳入了大量资产（其中全部内容均应在正文中有所体现。例如，排行榜（注：^5 [https://huggingface.co/spaces/allenai/reward-bench](https://huggingface.co/spaces/allenai/reward-bench)。）仅作为在线产物发挥作用。其他产物如完整评测结果和评测数据集本身均通过外部链接提供）。 4. 是否讨论了是否以及如何从所用/所策展数据的相关人员处获得知情同意？[不适用] 数据要么由大语言模型生成、要么由团队编写、要么来自先前发布的特定基准测试。 5. 是否讨论了所用/所策展数据是否包含个人身份信息或冒犯性内容？[是] 风险较低，但已在附录 A 中讨论，特别是针对本基准的 Safety 部分。
5. 如果使用了众包或开展了涉及人类受试者的研究…… 1. 是否包含了向参与者提供的完整说明文本及截图（如适用）？[不适用] 不过，作者确实制定了明确的数据收集说明，详见附录 I。我们未使用任何额外的众包。 2. 是否描述了任何潜在的参与者风险，并附带机构审查委员会（IRB）批准链接（如适用）？[不适用] 3. 是否包含了支付给参与者的估计时薪以及用于参与者报酬的总金额？[不适用]
