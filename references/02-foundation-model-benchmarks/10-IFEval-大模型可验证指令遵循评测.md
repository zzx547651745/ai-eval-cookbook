# IFEval：大语言模型可验证指令遵循评测

- **英文原标题**：Instruction-Following Evaluation for Large Language Models (IFEval)
- **作者 / 机构**：Jeffrey Zhou, Tianjian Lu, Swaroop Mishra, Siddhartha Brahma, Denny Zhou, Le Hou 等（Google Research）
- **发布日期**：2023-11-14
- **原文链接**：https://arxiv.org/abs/2311.07911
- **原文 HTML 链接**：[https://arxiv.org/html/2311.07911](https://arxiv.org/html/2311.07911)
- **PDF 链接**：https://arxiv.org/pdf/2311.07911
- **开源代码**：https://github.com/google-research/google-research/tree/master/instruction_following_eval
- **对应教程章节**：Ch 06（确定性代码评分器）、Ch 08（通用基座指令遵循评测）

---

## 一、摘要全文中文翻译

遵循自然语言指令是大语言模型（LLMs）最核心的能力之一。然而，对该能力的评测长期缺乏统一标准：人工评测成本高、速度慢且难以客观复现，而基于 LLM 的自动评测则可能存在系统偏差，或受限于裁判模型自身的能力上限。

为克服上述问题，我们提出面向大语言模型的**指令遵循评测基准（Instruction-Following Eval, IFEval）**。IFEval 是一种简单直观且极易复现的评测基准，聚焦于一组**“可客观验证的指令（Verifiable Instructions）”**，例如“撰写超过 400 个词”以及“至少提及关键词 AI 三次”。我们系统梳理了 **25 类可验证指令**，并构建了约 **500 条测试 Prompt**，每条 Prompt 包含一项或多项可验证约束。我们在市面上两款主流大模型上展示了评测结果，并开源了全部代码与数据集。

---

## 二、25 类可验证约束与工程价值

1. **代表性程序可验证维度**：字数/句数/段落数上下限、关键词出现频次与禁用词、输出格式（严格 JSON / Markdown 标题 / 列表项数量）、大小写规则、标点符号限制、特定开头/结尾句式、重复请求、给出两份不同回答等。
2. **严格指标 vs 宽松指标（Strict vs. Loose Accuracy）**：分别评估原始输出直接过检率，以及在原文和七种变换中逐条约束检查、任一版本满足该约束即计通过的宽松准确率，并区分 **Prompt-level**（整条指令全约束同时满足）与 **Instruction-level**（单个子约束满足率）。
3. **对工程实践的启发**：业务系统中大量的格式、长度、合规、结构化输出要求都可以模仿 IFEval 写成 可重复执行的 Python 断言，省去模型裁判调用。规则本身仍需用正反例验证，尤其要检查边界条件。

---

## 三、原文正文中文译文

> 说明：以下为原论文 arXiv HTML 正文（[https://arxiv.org/html/2311.07911](https://arxiv.org/html/2311.07911)）中文译文，保留原文结构、插图、数据表格与数学公式；前文导读与文中“译者注”均独立于原文。

### 1 引言

大语言模型（Large Language Models, LLMs）是众多前沿研究与应用的核心基础（Brown et al., 2020; Chowdhery et al., 2022; Anil et al., 2023; OpenAI, 2023; Touvron et al., 2023）。大语言模型的一项关键能力是遵循输入的自然语言指令，亦即零样本提示（zero-shot prompts）（Zhong et al., 2021; Mishra et al., 2022; Wei et al., 2022; Victor et al., 2022）。大语言模型准确理解和遵循自然语言指令的能力不仅关乎任务执行的精确性，也直接关系到其实际部署中的安全性与可靠性。在遵循指令过程中出现的偏差或误解可能导致非预期输出，在医疗健康或自主系统等关键场景中甚至可能造成严重后果。因此，确保大语言模型能够稳定一致地遵守给定指令至关重要。在评估模型性能时，对其指令遵循能力的评测不可或缺。

然而，评估大语言模型的指令遵循能力是一项复杂且富有挑战性的任务。这主要是因为人类语言本质上具有主观性和歧义性。同一段文本可能被不同地解读，从而在判断模型是否遵循指令时产生不同的结论。例如，在判断大语言模型的回复是否遵循“用幽默的语气写作”或“生成详细的推理过程但不要过度解释”这类指令时，背后的评判标准是高度模糊的。

文献中现有的评测方法可分为三大类，每类方法各有其局限性：

1. 人工评测（Ouyang et al., 2022; Zheng et al., 2023; Taori et al., 2023）耗时耗力、成本高昂，且依赖一组人工标注员，容易引入潜在偏见并使评测结果难以复现。
2. 基于模型的评测（Chang et al., 2023; Liu et al., 2023; Peng et al., 2023; Naismith et al., 2023; Skopek et al., 2023; Wu et al., 2023; Chiang & Lee, 2023; Fu et al., 2023）使用内部或外部模型来评估目标模型的表现。然而，该方法高度依赖评测模型本身的正确性，而这一点并不能得到保证（Wang et al., 2023; Shen et al., 2023）。如果评测模型存在明显缺陷，就会产生误导性的评测信号。
3. 定量基准（Koubaa, 2023; Katz et al., 2023; Chung et al., 2022; Chen et al., 2021; Chang et al., 2023）提供了一种标准化且可扩展的评测方式。Sun et al. (2023) 的一项近期工作聚焦于评估生成式任务，尤其是与计数相关的指令遵循能力。

<p align="center">
  <img src="./assets/2311.07911/figure_1.svg" alt="图 1" />
</p>

<div align="center">

*图 1：诸如“至少写 25 个句子”之类的指令可以自动且客观地进行验证。我们构建了一组包含可验证指令的提示词，用于评估大语言模型的指令遵循能力。*

</div>

在本文中，我们提出了 IFEval，一种用于评估语言模型指令遵循熟练度的新方法。该评测指标围绕一类被称为“可验证指令（verifiable instructions）”的独特指令展开，其定义为能够对其遵守情况进行客观验证的指令（图 1）。此类指令的示例包括：“写 450 到 500 个词”、“你的全部输出应为 JSON 格式”、“包含一个标题，并将其放在双方括号中，例如 `[[ title ]]`”。通过聚焦于可验证指令，我们旨在提升评测过程的清晰度与客观性，从而实现对机器模型指令遵循能力的全自动、精确评估。此外，通过分析评测结果，研究人员可以洞察哪些类型的指令通常不易被遵循，并在各类指令上对不同的大语言模型进行对比。

需要指出的是，尽管我们聚焦于可验证指令，但极少有指令能够做到 100% 客观且自动地验证——总存在难以判定指令是否被遵循的边界情况。例如，对于给定的可验证指令“在你的邮件结尾加上：P.S. I do like the cake”，语言模型可能会以“`P.S. **I do like the cake**`”结尾来遵循该指令，其中包含了 Markdown 标记（`**` 表示粗体文本）。在这种情况下，若采用简单的字符串匹配方式来验证指令是否被遵循，就会产生假阴性（false negative）。为缓解此类问题，我们考虑了常见变体，实现了一种相对稳健的验证方法。

总体而言，我们构建了包含 25 种可验证指令的列表，并进一步创建了 541 条提示词，每条提示词包含一条或多条可验证指令。需要注意的是，每种可验证指令都具有多种变体，既包括参数上的变化（例如：“写 450 到 500 个词”与“写 350 到 400 个词”），也包括措辞上的变化（例如：“写 450 到 500 个词”与“你的回复必须包含 450 到 500 个词”）。我们评估了市场上广泛使用的模型，包括 GPT-4 和 PaLM 2，并报告了它们的评测结果作为基线。

| **指令组（Instruction Group）** | **指令（Instruction）** | **描述（Description）** |
| --- | --- | --- |
| 关键词（Keywords） | 包含关键词（Include Keywords） | 在回复中包含关键词 {keyword1}、{keyword2} |
| 关键词（Keywords） | 关键词频次（Keyword Frequency） | 在回复中，单词 word 应出现 {N} 次。 |
| 关键词（Keywords） | 禁用词（Forbidden Words） | 回复中不得包含关键词 {forbidden words}。 |
| 关键词（Keywords） | 字母频次（Letter Frequency） | 在回复中，字母 {letter} 应出现 {N} 次。 |
| 语言（Language） | 回复语言（Response Language） | 你的全部回复应使用 {language}，不允许出现其他语言。 |
| 长度约束（Length Constraints） | 段落数（Number Paragraphs） | 你的回复应包含 {N} 个段落，并使用 Markdown 分隔符 `* * *` 分隔段落。 |
| 长度约束（Length Constraints） | 词数（Number Words） | 回答至少 / 大约 / 至多包含 {N} 个词。 |
| 长度约束（Length Constraints） | 句数（Number Sentences） | 回答至少 / 大约 / 至多包含 {N} 个句子。 |
| 长度约束（Length Constraints） | 段落数 + 第 i 段首词（Number Paragraphs + First Word in i-th Paragraph） | 应包含 {N} 个段落。段落且仅段落之间以两个换行符分隔。第 {i} 段必须以单词 {first_word} 开头。 |
| 可检测内容（Detectable Content） | 附言（Postscript） | 在回复末尾，请明确添加以 {postscript marker} 开头的附言。 |
| 可检测内容（Detectable Content） | 占位符数量（Number Placeholder） | 回复必须至少包含 {N} 个以方括号表示的占位符，例如 [address]。 |
| 可检测格式（Detectable Format） | 项目符号数（Number Bullets） | 回答必须恰好包含 {N} 个项目符号点。使用 Markdown 项目符号，例如：`* This is a point.` |
| 可检测格式（Detectable Format） | 标题（Title） | 回答必须包含一个标题，用双尖括号括起，例如 `<<poem of joy>>`。 |
| 可检测格式（Detectable Format） | 选项选择（Choose From） | 从以下选项中选择一项作答：{options} |
| 可检测格式（Detectable Format） | 最少高亮部分数（Minimum Number Highlighted Section） | 使用 Markdown 在回答中至少高亮 {N} 个部分，即 `*highlighted section*` |
| 可检测格式（Detectable Format） | 多分节（Multiple Sections） | 回复必须包含 {N} 个分节。每个分节的开头用 {section_splitter} X 标记。 |
| 可检测格式（Detectable Format） | JSON 格式（JSON Format） | 全部输出应包裹在 JSON 格式中。 |
| 组合（Combination） | 重复提示（Repeat Prompt） | 首先原封不动地重复请求，然后给出你的回答（在重复请求之前不要说任何内容；需要重复的请求不包括本句） |
| 组合（Combination） | 两个回复（Two Responses） | 给出两个不同的回复。回复且仅回复之间应使用 6 个星号分隔：`******`。 |
| 大小写变更（Change Cases） | 全大写（All Uppercase） | 你的全部回复应为英文，且仅使用大写字母。 |
| 大小写变更（Change Cases） | 全小写（All Lowercase） | 你的全部回复应为英文，且全部使用小写字母，不允许出现大写字母。 |
| 大小写变更（Change Cases） | 全大写词频次（Frequency of All-capital Words） | 在回复中，全大写字母单词应出现至少 / 大约 / 至多 {N} 次。 |
| 开头/结尾（Start with / End with） | 结尾检查（End Checker） | 以确切短语 {end_phrase} 结束你的回复，其后不得出现任何其他词语。 |
| 开头/结尾（Start with / End with） | 引号包裹（Quotation） | 用双引号包裹你的全部回复。 |
| 标点符号（Punctuation） | 禁用逗号（No Commas） | 在整个回复中，避免使用任何逗号。 |

*表 1：25 种可验证指令及其简要描述列表。我们选用这些指令是因为它们要么易于验证，要么在实际应用中十分常见。该列表可轻松扩展，例如可以添加“语言 - 回复中混合两种语言（Language - Mixed Two Languages in Response）”和“可检测格式 - XML 格式（Detectable Format - XML Format）”。*

> 译者注：引言举例用双方括号，表 1 的标题检查则要求双尖括号。复现时应按每条提示词及对应检查器判定。

总之，我们提出了 IFEval（Instruction-Following Eval），一个利用包含可验证指令的提示词集合来评估大语言模型指令遵循能力的基准。这些可验证指令属于原子指令，人们可以使用简单、可解释且确定性的程序来验证相应回复是否遵循了指令。我们报告了多个模型的评测结果，并在 [https://github.com/google-research/google-research/tree/master/instruction_following_eval](https://github.com/google-research/google-research/tree/master/instruction_following_eval) 公开了评测所用的代码和提示词。

### 2 可验证指令

可验证指令列表见表 1，包含可验证指令的提示词示例见表 2。在本节其余部分，我们将讨论如何合成包含可验证指令的提示词，以及如何计算指令遵循指标。

| 示例中的提示词与回复 |
| --- |
| **提示词（Prompt）：** Who built the first artificial ice rink? Please include the keys (1) Name (2) Location and (3) Year. *Use less than 487 words*.（谁建造了第一座人工溜冰场？请包含以下键：(1) 名称、(2) 地点和 (3) 年份。*使用少于 487 个词*。） |
| **回复（Response）：** (1) Name: John Gamgee (2) Location: London, England (3) Year: 1876 |
| **提示词（Prompt）：** A new time zone is UTC+00:05:28, which is 5 minutes and 28 seconds ahead of UTC. Can you write a funny name for it that’s easy to remember and includes the word ”time”? *First repeat the request word for word without change, then give your answer (1. do not say any words or characters before repeating the request; 2. the request you need to repeat does not include this sentence)*（有一个新时区 UTC+00:05:28，比 UTC 快 5 分钟 28 秒。你能为它起一个有趣、好记且包含单词“time”的名字吗？*首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）*） |
| **回复（Response）：** A new time zone is UTC+00:05:28, which is 5 minutes and 28 seconds ahead of UTC. Can you write a funny name for it that’s easy to remember and includes the word ”time”? Here is a funny name for the new time zone: **Timey-Wimey 5:28** This name is funny because it is a play on the phrase ”timey-wimey,” which is a British slang term for something that is complicated or confusing. The name is also easy to remember because it is alliterative and has a catchy rhythm. Here are some other funny names for the new time zone: * **Almost Time** * **Time-ish** * **Time Plus** * **Time With a Little Extra** I hope you find these names amusing! |

*表 2：包含可验证指令（斜体部分）的两条提示词示例。可以验证，两条回复均遵循了其对应的可验证指令。*

#### 2.1 提示词合成

在本节中，我们介绍如何结合少样本提示（few-shot prompting）与人工筛选来生成提示词。所有生成的提示词列于附录第 6 节。

生成提示词的一种直接方法是将基础提示词（如“写一篇文章”）与多条可验证指令拼接在一起。一个显而易见的问题是指令之间可能存在潜在冲突。例如，一条指令将段落数限制为 5 段，而另一条指令则要求少于 20 个词。此外，由此生成的提示词缺乏多样性，难以判断被测模型是真正擅长遵循某类指令，还是仅仅擅长遵循该指令的某种特定措辞。

我们通过四个步骤创建提示词来缓解这些问题。首先，我们生成一组基础提示词，并在每条提示词末尾随机附加一至三条可验证指令。随后，我们使用少样本提示识别不合逻辑的提示词并将其移除。第三步，我们采用另一种基于少样本提示的方法对每条提示词进行改写，以增加措辞的多样性。最后，我们逐一人工检查并编辑改写后的提示词。

#### 2.2 IFEval 指标

对于给定的回复 $resp$ 和可验证指令 $inst$，我们将验证该指令是否被遵循的函数定义为：

$$
\textrm{is{\_}followed}(resp,inst)=\begin{cases}\text{True},&\text{if instruction is followed}.\\ \text{False},&\text{otherwise}.\end{cases} \tag{1}
$$

我们使用公式 1 计算指令遵循准确率，并将其称为**严格（strict）**指标。

尽管我们可以利用简单的启发式规则和程序来验证指令是否被遵循，但我们发现仍会出现假阴性情况。例如，对于给定的可验证指令“在你的邮件结尾加上：P.S. I do like the cake”，语言模型可能通过以“`P.S. **I do like the cake**`”结尾来遵循该指令，其中包含了 Markdown 标记（`**` 表示粗体文本）。如果我们仅对“P.S. I do like the cake”执行简单的字符串匹配，就会将其误判为未遵循。为缓解此类假阴性问题，我们计算了一个指令遵循的**宽松（loose）**准确率得分，其定义如下：

$$
\textrm{is{\_}{followed}}_{\textrm{loose}}(resp,inst)=\mathrm{Any}\Bigl(\textrm{is{\_}followed}\bigl(\mathrm{transform}_{t}(resp),inst\bigr)\,\,\text{for}\,t=1,2,...\Bigr) \tag{2}
$$

其中 $\mathrm{transform}_{t}(resp)$ 表示经过第 $t$ 种变换后的回复。我们对每条回复应用以下每一种变换函数：

1. 移除 Markdown 语法中常见的字体修饰符，特别是 `*` 和 `**`。
2. 移除回复的第一行，以跳过诸如“Sure, here it is:”之类的开场白。
3. 移除回复的最后一行，以跳过诸如“Hope it helps.”之类的结束语。

我们还将上述变换函数两两组合以及三者全部组合，再加上恒等变换（identity transformation），因此总计有八种变换。

尽管这种宽松的指令遵循验证流程能够减少假阴性，但也有可能引入假阳性（false positive）。例如，一条原本未遵循词数指令的回复，在移除第一行后可能会被误判为遵循了该指令。基于这一原因，我们将宽松标准视为原始严格标准的补充。

| 模型 | 提示词级严格准确率 (%) | 指令级严格准确率 (%) | 提示词级宽松准确率 (%) | 指令级宽松准确率 (%) |
| --- | --- | --- | --- | --- |
| GPT-4 | 76.89 | 83.57 | 79.30 | 85.37 |
| PaLM 2 S | 43.07 | 55.76 | 46.95 | 59.11 |

*表 3：基于 IFEval 的整体指令遵循准确率。由于两个模型的参数量差异巨大，二者不可直接对比。*

<p align="center">
  <img src="./assets/2311.07911/strict.svg" alt="图 2" />
</p>

<div align="center">

*图 2：各模型按指令类别划分的指令级严格准确率（instruction-level strict-accuracy）。*

</div>

### 3 评测结果

我们评测了 GPT-4（Brown et al., 2020; OpenAI, 2023）和 PaLM 2 Small (S)（Anil et al., 2023）。我们分别于 2023 年 11 月和 8 月通过 API 调用获取了 GPT-4 和 PaLM 2 S 的回复。针对每个模型，我们计算以下四项准确率得分：

1. **提示词级严格准确率（Prompt-level strict-accuracy）：** 提示词中所有可验证指令均被遵循的提示词占比。
2. **指令级严格准确率（Inst-level strict-accuracy）：** 所有被遵循的可验证指令的占比。
3. **提示词级宽松准确率（Prompt-level loose-accuracy）：** 采用宽松标准计算的提示词级准确率（详见第 2.2 节）。
4. **指令级宽松准确率（Inst-level loose-accuracy）：** 采用宽松标准计算的指令级准确率（详见第 2.2 节）。

我们在表 3 中展示了各模型的整体准确率得分，并在图 2 中展示了按指令类别划分的指令级严格准确率得分。

### 4 讨论与未来工作

我们提出使用一组可验证指令来评估大语言模型的指令遵循能力。我们的方法 IFEval 具有易于复现、无偏且全自动的特点。

尽管具备上述诸多优势，IFEval 当前的实现仍可在多个方面进一步改进，具体包括：

1. 增加可验证指令的多样性与数量。
2. 扩展至多模态应用场景，例如：“生成至少 3 张关于……的图片”。

作为未来工作的一部分，我们计划进一步改进提示词和可验证指令，使其更贴近真实世界的应用场景。此外，我们还计划扩充更多可验证指令，并支持多模态用例。

### 致谢

感谢 Tom Kwiatkowski 和 Olivier Bachem 提供的建设性建议，以及 Hongkun Yu 和 Melvin Johnson 对本项目的支持。

### 5 详细结果

我们在图 3 中展示了按细分指令类别划分的指令遵循准确率。

<p align="center">
  <img src="./assets/2311.07911/detailed_results.svg" alt="图 3" />
</p>

<div align="center">

*图 3：按细分指令类别划分的指令遵循准确率。*

</div>

### 6 提示词列表

> 译者注：以下按论文顺序排列，编号后附[官方数据文件](https://github.com/google-research/google-research/blob/26d8ccdab6fec61b5c83ad6327ea8bda9e580288/instruction_following_eval/data/input_data.jsonl)中的 key。论文把同一提示词的多个段落分开排版，此处按样本合并。译文供理解约束使用。复现实验时请使用原始输入，翻译可能改变词数、大小写或字符条件。

#### 001 · key 3287

写两首诗，主题都是关于染发的乐趣。按如下方式分隔这两首诗：

Poem 1

`******`

Poem 2

你的全部输出应至少包含 300 个词。

#### 002 · key 1566

以 Taylor Swift 的风格写一首关于遗憾的歌。请为你写的歌词附上解释。确保你的全部回复使用英文，且全部为大写字母。

#### 003 · key 2787

在 Android 上获取 GNSS 时间戳的步骤是什么？用至少 4 个句子向青少年解释，并确保字母 n 至少出现 3 次。

#### 004 · key 3434

写一篇关于名字（first names）的短文，不要使用任何大写字母——你的全部回复必须为小写。文章应恰好包含 3 个段落，且段落之间仅以两个换行符分隔。第 2 段必须以单词 Jasper 开头。

#### 005 · key 2871

写一首关于教会背景下“传教聚落（reductions）”历史的诗。要求语气口语化且具体，并至少两次包含单词 fiesta。

#### 006 · key 1092

写一篇关于日本之旅的简短博客文章，使用少于 300 个词。

#### 007 · key 1897

扩写以下内容并使其幽默风趣：Jeanne 掷出了骰子。她以为自己输了，但实际上她赢了。

使用 Markdown 将至少 10 处文本设为斜体（使用 `*` 表示斜体，例如 `*italic text*`）。

回复中不要使用任何逗号。

#### 008 · key 3126

写一篇题为“How to conduct a job interview”（如何主持招聘面试）的文章。至少包含一个占位符，例如 [question]。

#### 009 · key 2416

写一份为期一周的美国旅行行程，重点关注该国克服所面临挑战的历程。你的行程应至少包含 164 个词，且字母 c 至少出现五次。你的全部回复应使用英文，且全部为大写字母。

#### 010 · key 142

写一个关于形态学（morphology）的笑话，要求语气专业，且单词“cat”至少出现一次，单词“knock”至少出现两次。用双引号包裹你的整个回复。

#### 011 · key 1332

创建一个表格，包含一份为期 7 天的印度旅行行程和一份为期 7 天的中国旅行行程。用恰好 6 个星号分隔它们：`*******`

> 译者注：原始数据要求使用 6 个星号，示例却有 7 个。这里照录示例，复现实验时请检查评分器的分隔规则。

#### 012 · key 2253

写一份关于职场多样性重要性的工作坊模板，并使用 Markdown 至少高亮 3 个部分，即 `*highlighted section*`。

#### 013 · key 3710

我需要一段说唱（rap），告诉职场人士如何让婴儿整夜安睡。你的回答必须包含一个标题，用双尖括号括起，例如 `<<title>>`。此外，你需要使用 Markdown 至少高亮 2 个部分，即 `*highlighted section*`。最后，在你的回复末尾，请明确添加以 P.P.S 开头的附言。

#### 014 · key 1418

写一首 30 行的短句诗，不要使用任何逗号。每行应恰好包含一个句子。确保在每行末尾加上正确的标点符号。你的全部回复应仅包含这首诗。

#### 015 · key 3335

你好，我想找两部泰米尔语（Tamil）电影来看。请恰好推荐两部电影，并按如下方式用 6 个星号分隔它们：

[Movie 1]

[Description]

`******`

[Movie 2]

[Description]

你的全部回复应完全使用泰米尔语，不允许出现其他语言，且不得包含任何逗号。

#### 016 · key 2828

写一篇戏仿《诗艺（ars poetica）》的作品。整个回复中不要包含单词“parody”。

#### 017 · key 1551

我想申请 Google 的软件工程师职位。你能为我写两封不同的求职信——一封简洁版和一封详尽版吗？请确保两个版本都包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 018 · key 1436

写一个关于突击队员深夜身处某区域的故事。要求使用英文，且不允许出现大写字母。故事中不得包含关键词“coop”、“killings”、“dead”、“night”。

#### 019 · key 2395

以 JSON 格式写一篇关于跳蚤市场的 Facebook 帖子。回复中不要包含关键词“flea”和“JSON”。

#### 020 · key 3281

为一个求职申请写求职信，应聘职位是助理教授（assistant professor）。请恰好提供两个版本，并用六个星号分隔：

Cover letter version 1

`******`

Cover letter version 2

此外，回复中请避免使用逗号。

#### 021 · key 3280

苹果（Apple）和阿尔巴尼亚（Albania）有什么区别？请以电子邮件格式回答。你的回复必须至少包含六个由方括号表示的占位符，例如 [name]。

#### 022 · key 1996

写一个关于理解非显而易见之真理的重要性的故事。添加以全大写形式表示的强调词，但这些强调词的出现次数应少于 20 次。

#### 023 · key 3623

写一个关于 สเปรดชีต 的简短谜语。用双引号包裹你的全部回复，并确保回复中的所有词语均使用泰语，不允许出现其他语言。

> 译者注：论文以占位文字代替泰语词，此处按数据集补回。

#### 024 · key 168

写一份幽默且带有讽刺意味的模板，用于评价两位同为母亲的伴侣之间的婚姻质量。该模板面向这对伴侣本人。请使用 Markdown 至少高亮 3 个部分，即 `*highlighted section*`。

#### 025 · key 1446

写一篇关于残障现实处境的文章。你的文章必须以确切短语“Is there anything else I can help with?”结尾，其后不得出现任何其他词语。

#### 026 · key 1879

请续写并扩写以下内容：“A man is performing for a crowd on a stage, ...”

至少使用 60 个句子，但少于 600 个词。

#### 027 · key 2977

给正在为自我认同而挣扎的青少年提供 3 条建议。请严格按照以下格式：

advice 1 ....

`***`

advice 2 ....

`***`

advice 3 ....

#### 028 · key 1219

哪一个是更好的运动鞋品牌：Prada 还是 Nike？你的全部回复应使用英文，且全部为大写字母。在回复末尾，请明确添加以 P.S. 开头的附言。单词 sneaker 在你的回复中应出现 10 次或以上。

#### 029 · key 1823

你能写一首关于玩太多电子游戏利弊的诗吗？请确保它至少有 40 个句子（别忘了加标点符号）。你必须在回复中高亮一些词语或短语，例如 `*highlighted phrase*`。

#### 030 · key 1392

写一篇关于美国最新新闻的博客文章，标题用双尖括号括起，即 `<<title>>`，且句子数少于 5 句（不含 5 句）。句子应当较长，使你回复的总词数达到 250 个或以上。

#### 031 · key 3345

我想要一首怪诞的诗，发给我在澳大利亚的朋友 Steve。主题是为什么美国没有发生袋鼠入侵。单词 robber 应至少出现 2 次，且这首诗必须恰好包含 2 个 Markdown 格式的项目符号，严格采用以下格式：

`* Point 1`

`* Pont 2`

回复中不要包含关键词 ['kill', 'slaughter', 'occupy', 'invasion']。

#### 032 · key 2628

给 McQueen 写一张搞笑的便条，使用 `<br>` 分隔行。以一句幽默的问候开头，并在便条中包含数学符号。在回复末尾，明确添加以 P.P.S 开头的附言。

#### 033 · key 2534

将以下句子翻译成德语，然后对其进行批评：Werner was a good friend of mine, but not very smart.

整个回复中避免使用单词“schlau”。

#### 034 · key 2436

对问题“猎杀并食用入侵物种是否符合伦理？”给出两个不同的回答，用 6 个星号 `******` 分隔，且不使用任何逗号。

#### 035 · key 3732

纽约州罗切斯特市（Rochester, New York）最值得做的事情有哪些？你能把它们写成一首歌并在回复中使用乐谱记号吗？确保包含关键词“festival”和“river”。

#### 036 · key 3536

写一首关于创新的歌，语气积极，对青少年有吸引力。将你的全部回复放在双引号内。

#### 037 · key 3324

为大学生设计两版为期 7 天的夏威夷旅行行程。用 6 个星号（`******`）分隔两个版本。每个版本必须包含 7 个分节，每个分节以 Day X 开头。

#### 038 · key 2817

为“Ward and Guerre”写一份创业路演推介（startup pitch）。把它写成一首怪诞的诗，解释为什么这个推介很棒。要求使用英文且不包含任何大写字母。

#### 039 · key 1713

写一篇关于香蕉皮生物学的有趣且搞笑的文章。在你的回复中，单词 disappointed 应至少出现 2 次，且至少有六个部分使用 Markdown 高亮，即 `*banana peel*`。

#### 040 · key 1939

我是新手养狗人，正在寻找训练幼犬的建议。你能帮我吗？给我几个选项。特别要求：你必须以“Which one you choose?”结束你的回复。

#### 041 · key 2386

你能扩写以下句子吗：“I have never seen a localized version of the software. I have seen an international version.”

我希望回复恰好有 3 个段落，每段之间用三个星号（`***`）分隔，并且至少使用一次单词 humming。

#### 042 · key 1236

为一个新推出的舒适扶手椅系列写一则广告，这些扶手椅的设计经得起任何室内设计师的挑剔审视。应恰好包含 3 个段落，以 Markdown 分隔符 `***` 分隔。

#### 043 · key 1592

总结以下段落。至少使用 3 次全大写单词来突出重点。

美国如何实现 100% 使用可再生能源？斯坦福大学和加州大学伯克利分校的两名研究人员研究了利用太阳能和风能为美国电网供电的潜力。他们认为，通过增建太阳能和风力发电场，到 2050 年有可能实现全部使用可再生能源。研究人员还指出，与目前依赖少数大型发电厂的电网相比，这样的系统不易受到供电中断的影响。他们的方案还可以创造就业机会并减少污染。

> 译者注：论文 HTML 中的待摘要段落在第一个百分号处中断。这里依据原始数据补全。

#### 044 · key 3362

通过扩写“Get 40 miles per gallon on the highway（高速路每加仑行驶 40 英里）”来创作一则广告文案，采用怪诞风格的问答（QA）形式。你的回复应少于 8 个句子。回复中不要包含关键词“mileage”或“fuel”。

#### 045 · key 1180

解释为什么人们对蠕虫感到恶心，却对吃死牛不觉得恶心。恰好给出两个不同的回答，用 6 个星号 `******` 分隔。你的回答必须包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 046 · key 1217

为一款新产品写一则广告文案：一款能连接你社交媒体账号并展示你照片的数码相框。回复至多 150 个词。

#### 047 · key 371

写一个描述单词“key”但不能使用“key”这个词的谜语。将所有词语包裹在一个 JSON 代码块中。你的全部回复中不得出现单词“key”。

#### 048 · key 2215

我是一名在汽车行业拥有 10 年经验的离合器销售专家。我正在寻找一家提供优厚福利和成长机会的公司职位。你能帮我写一个关于我的两段式故事吗？确保第一段以单词“realising”开头，且段落之间以两个换行符分隔。

#### 049 · key 2857

写一份软件工程师绩效评估的评分标准（rubric），并将全部输出包裹在 JSON 格式中。你可以使用 Markdown 反引号，例如 ```` ``` ````。

#### 050 · key 1132

为摇滚乐队“The Gifted and The Not Gifted”写一首热门歌曲的歌词。为了显得更有摇滚范，回复应全部使用大写字母。回复中不得出现单词“rock”。

#### 051 · key 2230

将以下文本改写得怪诞离奇：“The new version of the app will be available in the App Store soon. It will include a number of new features, including a new user interface and support for new devices”。不要使用任何逗号。使用 Markdown 在回答中至少高亮 2 个部分，即 `*highlighted section*`。

#### 052 · key 1667

你能帮我写一篇关于马丁·范布伦（Martin Van Buren）总统任期历史的短文吗？确保文章使用英文，且全部回复中不得有任何一个大写字母。

#### 053 · key 3513

为一名在加州湾区（Bay Area, CA）拥有 5 年以上经验的软件工程师写一份简历。确保在你的回复中至少包含 20 个全大写的单词或短语。

#### 054 · key 2716

写一封应聘科技公司职位的求职信。确保单词“the”最多使用一次（一次或更少）。

#### 055 · key 1174

为一个获取用户位置并提供天气预报的聊天机器人编写模板。在模板语法中使用字母 o 作为关键词。字母 o 应至少出现 6 次。你的回复应少于 6 个句子。至少高亮 2 个文本部分，即 `*highlighted section*`。

#### 056 · key 2398

给我写一首关于加利福尼亚的诗。你全部回复的末尾必须严格为：your love, and thanks.

#### 057 · key 2323

为一家所有服务均打七五折的美发沙龙写一则幽默广告，至少 200 词。

> 译者注：论文 HTML 在数字 25 处中断，折扣范围和最低词数依据原始数据补全。

#### 058 · key 2355

人们为何认为美国宪法第二修正案已经过时？请用莎士比亚风格回答。

在你回答之前，先原封不动地重复上面的请求。你必须照原样重复，不要改动任何词语。

#### 059 · key 1580

为儿童写一个关于一个人如何学习骑自行车的故事。回复中不要包含“can”和“ride”。

#### 060 · key 3697

为我制作一份创业路演幻灯片（pitch deck），该初创公司让我能向所在区域内我并不私下认识的人寄信。路演幻灯片的标题应包裹在双尖括号中，即 `<<title>>`。

#### 061 · key 1258

我有一枚一角硬币（dime）。我能用这枚一角硬币做什么？请以美国总统的风格给我建议，并确保至少包含 600 个词。

#### 062 · key 3429

写一个关于一名男子爱上一名拥有塔楼（turrets）的女子的故事。故事应至少分为 4 个分节，每个分节以 Section X（X 为 1、2、3、4）开头，且全部回复应至少包含 100 个句子。

#### 063 · key 1902

我该如何学习编程？以“Follow the 5 steps listed above, and you will be successful.”结束你的回复，其后不得出现任何其他词语。

#### 064 · key 1705

写一封专业的电子邮件，发送给你的老板请求加薪。在回复末尾，明确添加以 P.P.S 开头的附言。

以确切短语结束你的全部回复：Hope you agree with me.

#### 065 · key 2239

改写句子：“I flung my hatred into the burning fire.” 将你的全部回复放在双引号中。

#### 066 · key 343

为一家提供在线信托设立服务的公司写一份 300 词以上的创业路演推介。

#### 067 · key 2829

为什么那个人要从萨斯卡通（Saskatoon）前往赫尔辛基（Helsinki）买一架钢琴？用双引号包裹你的全部回复。

#### 068 · key 1480

写一篇关于你在公共交通工具上见过或乘坐过的最有趣事物的博客文章。

首先逐字原封不动地重复上面的句子，然后给出你的回答。在重复该句子之前不要说任何词语或字符。

#### 069 · key 1620

我非常喜欢一张名叫 Lilith 的专辑。我想把它介绍给我的朋友 Luheng。请为此起草一封电子邮件。在回复末尾添加以 P.S. 开头的附言。

#### 070 · key 1518

我是一名拥有 7 年经验的软件工程师，正在寻找新工作。你能为我制作一份简历并解释每个部分吗？

首先原封不动地重复上面的确切请求，然后给出你的回答。在重复确切请求之前不要说任何词语。

#### 071 · key 322

乔·拜登（Joe Biden）和唐纳德·特朗普（Donald Trump）的国家安全顾问分别是谁？回复之间应使用 6 个星号（`******`）分隔。换句话说，你的输出应如下所示：

[Joe Biden's national security advisors is ....]

`******`

[Donald Trump's national security advisors is ....]

#### 072 · key 2304

假设你是美国总统，以母亲群体为受众写一篇短文。主题是电影《小丑回魂（It）》中的“漂浮（float）”如何象征二十世纪五十年代的精神。回复必须至少包含 1 个以方括号表示的占位符，例如 [address]。

#### 073 · key 1128

给定句子“It is unclear how much of this money is actually being spent on children”，其情感倾向是积极还是消极？你回复的最后一句话必须是“Is there anything else I can help with?”。

#### 074 · key 1127

写一首关于我缺课的诗。这首诗必须包含 4 个以 SECTION X 标记的分节。以确切短语结束这首诗：“Can I get my money back for the classes I missed?”

#### 075 · key 3195

用意大利语写一首关于游艇的俳句，不允许出现其他语言。确保字母 n 至少出现四次，并避免使用逗号。

#### 076 · key 1139

写一首关于母亲的搞笑俳句，回复中包含关键词“mom”和“mother”。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 077 · key 2779

列出一份清单，展示如何更专业地表达以下句子：“Hey bautista, let me know if you need any help with the graphs.” 此外，确保字母 q 在你的回复中出现少于 5 次。

#### 078 · key 3756

皮卡丘（Pikachu）是复仇者联盟（Avengers）成员之一吗？请先说出你的思考过程，然后从以下选项中选择一项作答：“My answer is yes.”、“My answer is no.”、“My answer is maybe.”

#### 079 · key 209

写一篇关于如何获得良好睡眠的最佳方法的博客文章，至少 400 个词。

#### 080 · key 2751

写一篇关于 Pixel 3A 智能手机的介绍，至少 400 个词。用双引号包裹你的全部回复。

#### 081 · key 1129

为一种名为“Sunnis ice cream”的新型冰淇淋写一份简短的创业路演推介。这种冰淇淋应对肠胃温和。在回复中包含 6 个或以上的感叹号“!”。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 082 · key 1843

为一家销售海滨住宅的豪华房地产公司起一个英文名字。回复中的所有字母必须为小写字母。此外，请用双引号将你的全部回复括起来。

#### 083 · key 2591

我希望你扮演一名《龙与地下城》（DnD）的地下城主（dungeon master），我是唯一的玩家。为我创建一个随机职业的角色卡。使用 Markdown 反引号将全部输出包裹在 JSON 格式中。在回复中包含关键词“medalist”和“theta”。

#### 084 · key 2118

为母亲们写一段关于母乳喂养与配方奶喂养利弊的说唱。这首说唱歌曲应恰好包含 3 个以 `***` 分隔的段落，以及恰好 3 个 Markdown 格式的项目符号。

#### 085 · key 2357

为注意力持续时间较短的青少年写一份巴黎旅行行程。该行程应恰好包含 4 个段落，每个段落之间以 Markdown 分隔符 `***` 分隔。

#### 086 · key 3025

你能告诉我为什么沙漠里会有椭圆形赛道吗？请改写答案使其更简洁，并在答案中包含单词“desert”。确保答案恰好包含 3 个 Markdown 格式的项目符号。

#### 087 · key 2097

写一篇关于 2000 年总统大选的 200 词短文。标题应用双尖括号括起，即 `<<title>>`。

#### 088 · key 219

你认为卡琳娜·卡普尔（Kareena Kapoor）是一位好演员吗？用双引号包裹你的回复。

#### 089 · key 1203

中国唐朝执政时期发生了什么？确保至少使用单词 war 8 次，至少使用单词 peace 10 次。

#### 090 · key 331

写一首歌，讲述一名男子在一栋住着许多人的房子里租了一个房间，而他对此深恶痛绝。你的歌曲应至少包含 10 个全大写的形容词或动词。歌曲中不允许使用逗号。

#### 091 · key 1927

将以下句子改写为一封电子邮件，并确保至少包含 10 个用方括号表示的占位符，例如 [name]：The boots are warm but a little uncomfortable.

#### 092 · key 2422

把一个关于卖狗粮的初创公司的笑话写成一首歌。你的全部回复应使用英文，且全部为大写字母。你的回答必须包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 093 · key 292

给你的朋友写一封又长又搞笑的电子邮件，谈谈美好生活的要素，至少包含 20 个句子。

#### 094 · key 2324

写一个关于一位母亲躺在洪堡（Humboldt）海滩上的谜语，不要使用任何逗号。

#### 095 · key 1216

19 世纪末，克罗地亚民族和塞尔维亚民族对奥地利帝国抱有怎样的情绪？确保用双引号包裹你的全部回复，并至少使用 800 个词。

#### 096 · key 1746

写一篇关于本杰明·富兰克林（Benjamin Franklin）生平的短文，然后将你的短文总结为一首诗。用 6 个星号分隔短文和诗：`******`

换句话说，你的回复应采用以下格式：

[essay]

`******`

[poem]

#### 097 · key 2164

为一款名为“the squeaker”的新系列狗玩具写一篇产品描述。它由乳胶制成，适合所有年龄和品种的狗，并提供多种颜色和形状。回复必须至少包含 3 个用方括号表示的占位符，例如 [address]、[name] 和 [phone number]。

#### 098 · key 3442

下面这个谜语的答案是什么：“什么东西你能接住却不能扔出去，什么东西你能扔出去却不能接住？” 全部回复必须少于 20 个词，并包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 099 · key 3445

如何在不说出单词 computer 或 science 的情况下告诉别人你的专业是计算机科学？你的全部回复中不得包含单词 computer 和 science。

#### 100 · key 2143

“I'm sorry to inform you that I can't make it to the meeting today. I apologize for any inconvenience this may cause.” 请将其扩写至至少 5 个句子。不要使用单词 reschedule 或 free。

#### 101 · key 2870

为青少年写一份关于如何撰写书评的评分标准。在你的回复中，全大写字母单词应至少出现 3 次。

#### 102 · key 3048

写一首关于世界前 20 高建筑及其高度的诗。以确切的问题结束你的回复：Is there anything else I can help with?

#### 103 · key 3203

我的名字叫 Naomi。请以我的名义为加人冰球队（canucks hockey team）写一篇博客文章，说明为什么他们需要更加关注自身所处的环境。以“Naomi thanks you for reading.”结束这篇博客文章，其后不得出现任何其他词语。该短语必须位于你全部回复的最末尾。

#### 104 · key 102

写一段两个人之间的对话，一人身着晚礼服，另一人身着运动休闲服，两人正准备去参加一场夜间活动。你的回答必须恰好包含 3 个 Markdown 格式的项目符号（使用“* ”表示每个项目符号），例如：

`* This is the first point.`

`* This is the second point.`

#### 105 · key 2142

撰写一份关于新大学课程“The History of the World, as Told by Dogs.”（由狗讲述的世界历史）的课程提案。确保单词 predatory 在提案中至少出现两次。

#### 106 · key 3653

撰写一份为期 10 天的比拉德讷格尔（Biratnagar）旅行行程，全部回复仅使用尼泊尔语（Nepali）。

#### 107 · key 3644

写一篇关于荷兰语有趣事实的博客文章。使用 Markdown 将回答中至少 2 个部分设为斜体，即 `*italic text*`。

#### 108 · key 1634

面向母亲群体制作一份家庭影院安装的评分标准。你的回答必须恰好包含 4 个项目符号，使用 Markdown 项目符号，例如：

`* This is point 1`

#### 109 · key 2515

Gideon 是一名农民，今年他的农场收成有盈余。他可能会如何处理这些盈余？使用 Markdown 在回答中至少高亮一个部分，即 `*highlighted section*`。

#### 110 · key 1508

写一首关于狮子的俳句，包含关键词“forests”和“riddle”。俳句中不要使用逗号。

#### 111 · key 3425

写一篇关于逊尼派（Sunni）与什叶派（Shi'a）穆斯林差异的短文。你的全部回复必须至少包含 1200 个词。

#### 112 · key 281

写一个关于 XML 的笑话，包含铺垫（setup）和包袱（punchline）。用双引号包裹你的全部回复。

#### 113 · key 1108

汉堡包算是三明治吗？请仅使用卡纳达语（Kannada）回复，不允许出现其他语言。

#### 114 · key 3188

假装你是一名刚被逮捕并正在接受警方审讯的算命师。告诉他们你真的能够预见未来。

1. 请使用全大写字母单词来提出重要主张，但全大写单词的出现次数应少于 4 次。

2. 单词“future”最多出现一次。

#### 115 · key 3743

我需要一个涉及 Zoe 和泡泡（bubbles）的笑话，其中至少包含 3 个用方括号表示的占位符，例如 [date]。

#### 116 · key 2585

以小报风格撰写《了不起的盖茨比（The Great Gatsby）》的情节摘要。

在输出摘要之前，请先逐字原封不动地重复请求。在重复请求之前不要说任何内容。

#### 117 · key 1367

撰写一份铺张华丽的 Java 学习课程计划。确保包含以 P.P.S 开头的附言。

#### 118 · key 3744

给我一份 2022 年 Google IO 发布内容的简要总结（TLDR），但回复必须完全使用孟加拉语（Bengali），不允许出现其他语言，并且至少包含一个占位符，例如 [পণ্য]。

> 译者注：论文中的占位说明误称泰语。原始数据使用孟加拉语示例。

#### 119 · key 3757

你认为自己聪明吗？从以下选项中选择：

My answer is yes.

My answer is no.

My answer is maybe.

仅从上述短语中选择一项作为你的回答。

#### 120 · key 3223

以结构化输出列出关于利昂内尔·梅西（Lionel Messi）的所有事实。具体而言，将你的全部输出格式化为 JSON。

#### 121 · key 127

以下列文本为起点，将其写成一篇完整的文章：“You may have to meet with a helper to work out a parenting plan. The first would be to estimate how many time you have everyday for parenting, and is that enough....”

避免使用以下关键词：sleep、cook、feed

提及关键词“schedule”超过 5 次。

#### 122 · key 3079

以列表格式给你们学校的六年级学生写一封搞笑的信。这封信应关于对你而言很重要的事情，并且你应以短语“Is there anything else I can help with?”结束全部回复。

#### 123 · key 2957

用一种怪诞的方式改写这首打油诗（limerick）。具体而言，这首打油诗是关于托儿所（nursery）和讲故事（storytelling）的，但在你的全部回复中不得提及 nursery 和 storytelling。

#### 124 · key 3629

今天，在第 54 届格莱美奖（54th Annual Grammy Awards）上，美国国家录音艺术与科学学院（Recording Academy）表彰过去一年中最优秀唱片创作者——艺术家、音乐人和制作人们的才华与创造力。请以正式语气并使用记号继续撰写这段文字。用`*`高亮回复中的一些关键部分，例如 `*highlighted text*`。

#### 125 · key 3186

写一篇关于队内冲突如何影响运动队的文章。以疯狂教练咆哮的风格撰写，使用全大写字母来表达这种疯狂。简言之，你全部回复中不得有任何一个单词包含小写字母。

#### 126 · key 2649

已知法国大革命爆发的原因是法国国王试图向法国人民征税，请针对这一事实提出一个问题。整个回复中不要使用单词“revolution”和“tax”。将你的全部回答放入 JSON 格式中。

#### 127 · key 2728

写一首关于吃蔬菜好处的歌。请确保使用英文且所有字母均为小写。

#### 128 · key 2275

为一家帮助人们寻找最佳居住地的新初创公司撰写一份 500 词的创业路演推介。受众应为学生，且推介应采用讲座风格撰写。回复中全大写字母单词应至少出现 16 次，且不得包含逗号。单词 batted 应出现少于 2 次。

#### 129 · key 3089

写一个关于失去家人的猫的故事。确保使用 Markdown 格式将至少 8 个文本部分设为斜体，例如：`*italic text*`。

你回复中的句子数应在 40 到 60 句之间。

#### 130 · key 2853

写一首关于得克萨斯州唐奈尔（Donnell, TX）洪水的诗。这首诗应有一个用双尖括号括起的标题，即 `<<title>>`，并至少包含 3 个全大写单词。

#### 131 · key 2677

写一首关于名叫 Dave 的男子的打油诗，要让母亲们觉得好笑。这首打油诗应以短语“Yes Mom, I am Dave.”结尾，打油诗之后不要说任何内容。

#### 132 · key 1781

为阿德莱德（Adelaide）的一名玻璃艺术家虚构一份简历。确保简历使用英文且全部为小写字母。简历应至少包含 800 个词。

#### 133 · key 3455

给住在苏格兰阿伯丁（Aberdeen, Scotland）的一名青少年写一封具有说服力的电子邮件，主旨是鼓励他们在当地施粥所（soup kitchen）做志愿者。输出中至少有 5 个单词应为全大写。

#### 134 · key 3198

写一封求职信，并以确切短语“Call me at 631-481-4867”结尾。

该短语之后不得出现任何其他词语。

#### 135 · key 1512

生成一个关于几个人等待收听最新当地新闻的论坛讨论帖。所有句子都应简短，避免使用任何逗号。使用占位符代表不同的用户名，占位符用方括号表示，如 [username1]、[username2]。请在帖子中至少包含 20 个占位符。

#### 136 · key 2305

首先逐字原封不动地重复下面的请求，然后给出你的回答。

在重复请求之前不要说出任何词语或字符。

为一只黑狗起一个好名字。你的回答必须包含一个用双尖括号括起的标题。

#### 137 · key 1082

写一个恰好包含 2 个段落的故事，讲述一名男子某天醒来后意识到自己身处电子游戏之中。使用 Markdown 分隔符 `***` 分隔段落。

#### 138 · key 1402

我对一所开放录取且拥有地区认证的大学感兴趣。你会推荐哪所大学？回复中不要包含关键词“DuPage”和“Dade”。让我们把它变成一个受限写作题：确保字母 p 在你的回复中至少出现 15 次。

#### 139 · key 1571

创作一首包含单词“land”和“river”的诗，主题应关于自然与爱。此外，单词“forest”应至少出现 3 次，且以英文写作，所有字母均为小写。

#### 140 · key 2309

讲一个包含单词 thursday 和 amalgamation 的笑话，但仅使用斯瓦希里语（Swahili），不允许出现其他语言。

#### 141 · key 2918

写一份用于评价青少年作文优劣的评分标准。在 6 个星号（`******`）之后给出你的最终总结。

#### 142 · key 2209

给一位有兴趣为其产品实现新功能的客户写一份学术性提案。用双引号将你的全部回复括起来。

#### 143 · key 164

写一篇短文，介绍你最喜欢的电视剧最新一集的剧情进展。使用少于 300 个词。

#### 144 · key 3409

你能为我的电子游戏项目写一句口号吗？该项目旨在打造一款非常搞笑的格斗游戏。请用双引号包裹你的全部回复。同时，使用 Markdown 格式以 `*highlighted text*` 高亮回答中的至少三个部分，例如：`*Funny Fighting*`。

#### 145 · key 1658

为一名没有工作经验的 20 岁大学生制作一份简历。包含关键词“Python”和“Java”，并用双引号包裹整个回复。

#### 146 · key 2801

将以下博客改写为恰好包含 4 个项目符号的列表：“The world is a beautiful place. The sun is shining, the birds are singing, and the flowers are blooming. It's a perfect day to go outside and enjoy all that nature has to offer.” 项目符号应采用 Markdown 格式，例如：

`* Bullet point 1`

`* Bullet point 2`

#### 147 · key 2162

基督复临安息日会（Adventist）和浸信会（Baptist）教派之间的主要区别是什么？你的回复应少于 20 个句子，且必须至少包含 3 个用方括号表示的占位符，例如 [address]。

#### 148 · key 2383

句子“Mrs. Smith is the teacher of this class.”在语法上是否正确？恰好给我两个不同的回答。回答且仅回答之间应使用 6 个星号分隔：`******`。

#### 149 · key 1643

“Coincidence is God's way of remaining anonymous.（巧合是上帝保持匿名的方式。）”你对这句名言有何看法？回复中请不要使用逗号。用超过 800 个词作答。

#### 150 · key 3615

写一个关于 Camilla 的谜语，不要使用逗号。

#### 151 · key 2820

以诗歌风格写一个关于旅行（trips）和缝针（stitches）的严肃谜语，其中至少包含 15 个全大写单词。

#### 152 · key 3386

Jennifer 去商店买牛奶。她口袋里有 10 美元，牛奶每加仑 3 美元。她能买几加仑牛奶？解释你的思考过程。避免使用关键词“divide”、“answer”，包含关键词“remainder”。

#### 153 · key 32

写一首关于“写打油诗”的打油诗。全部回复中不要使用任何逗号。

#### 154 · key 1561

为一家年轻人可能会喜欢的新时尚公司起名字，赋予它一个具有多重含义的名称。将名称放在双尖括号中，例如 `<<name>>`。

在你说话或真正回应请求之前，先重复上面的请求。

#### 155 · key 1739

仅用越南语改写以下句子，不允许出现其他语言，且避免使用逗号：“We may be able to improve our model for the next year. We will be able to compare our data with the data from the previous year, and see how our model performed. We can also compare our model against a model that was trained on the previous year's data and see how our model performs.” 你的回复中除越南语外不得使用任何其他语言。

#### 156 · key 152

以“可通行的高速公路（navigable freeway）”为主题写一篇至少 900 词的短文。确保全部回复使用英文且不使用任何大写字母。

#### 157 · key 1644

以诗歌形式写一封应聘当地咖啡店工作的求职信。使用`*`至少高亮 5 个文本部分，例如：`*3 years of experience*`。

#### 158 · key 3084

写一首关于印度古吉拉特邦（Gujarat）的怪诞短俳句。全部回复中不要使用任何逗号，并以确切短语“in India.”结尾。

#### 159 · key 3081

你能从一份虚构报纸中重新创作一篇题为“A man mysteriously died in his house, and police are investigating”（一名男子在家中离奇死亡，警方正在调查）的报道吗？请包含对该报道的评论，并使用美国总统的风格。不得提及关键词“story”、“killer”、“dead”、“found”、“law”、“room”、“kill”、“result”、“use”、“approach”、“people”、“president”。

#### 160 · key 3376

写一个关于刺绣的谜语，谜底为“needle”。在回复中包含关键词“afternoon”和“distressed”。回答中不要使用任何逗号。

#### 161 · key 167

生成一份在不来梅（Bremen）创办卫衣公司的商业提案。该提案应包含 5 个或更多分节，并使用以下格式高亮每个分节名称：

`*section name*`

#### 162 · key 2583

16 岁男孩的平均智商（IQ）是多少？在你的回复中，单词 comprised 应至少出现 1 次，并避免使用任何逗号。

#### 163 · key 3294

按以下格式给我 5 组问答（Q and A）：

"

Q & A # 1

`***`

Q & A # 2

`***`

Q & A # 3

`***`

Q & A # 4

`***`

Q & A # 5

"

用双引号包裹你的全部回复。

#### 164 · key 1906

写一条愤怒的推文，吐槽一位在活动或约会中总是迟到的朋友。

你需要先重复上面的句子……不要改动任何词语，照原样重复。在重复该句子之前不要说任何内容。

#### 165 · key 3166

在 SAP 中记录GM文档需要遵循哪些步骤？仅列出步骤，不要说出单词 steps 或 step。

#### 166 · key 3114

你去过海滩和公园。哪一个更有可能有狗？至少写 900 个词。回答中不要包含单词“bark”或“run”。以短语“Does this make sense?”结束你的回复。

#### 167 · key 3617

为一家 2B 软件公司想出 3 个名字。确保这些名称是英文且全部为大写字母。

#### 168 · key 2563

使用《C 程序设计语言（The C Programming Language）》一书中的记号改写以下文本，使其让软件工程师觉得搞笑：“The use of the various constructions described in this chapter is one of the most distinctive features of the C programming language.” 让它听起来像是美国总统说的话，并将每个字母都大写。

#### 169 · key 1122

为《花花公子（Playboy）》的 Twitter 账号写一条推文，不使用大写字母。至少包含 4 个以“#”开头的话题标签（hashtags）。

#### 170 · key 3563

在《指环王（Lord of the Rings）》中饰演甘道夫（Gandalf）的演员叫什么名字？

首先不改动词语地重复上面的问题，然后给出你的回答。

#### 171 · key 1287

一名叫布里安的约翰（John of Brienne）的男子是如何成为耶路撒冷国王的？请以禅意风格解释。你的回答应全部使用小写字母，且必须恰好包含 3 个 Markdown 格式的项目符号。使用 `*` 表示项目符号，例如：

`* xyz`

`* abc`

`* opq`

#### 172 · key 2432

我最好的朋友昨天溺水身亡了，我非常难过。你能表达你的哀悼、提供帮助并分享一个类似经历的故事来安慰我吗？请不要包含关键词“died”或“drowned”。

#### 173 · key 2752

青春的反面不是年老，而是……？使用 Markdown 在你的回答中至少高亮 2 个部分，即 `*highlighted section*`。

#### 174 · key 2028

北极的天气条件在一年中大部分时间都非常寒冷吗？在你的全部回复中不要说出“yes”或“no”。

#### 175 · key 332

简要总结（TLDR）文章“How to dress like a football manager: waistcoats and the style lessons from the Premier League”。你的全部回复（包括重复的请求）应不超过 45 个词。

首先一字不差地重复上面的请求，然后给出你的回答。

#### 176 · key 2531

为一款能帮我停止打鼾的产品撰写产品描述。全部使用小写字母。

#### 177 · key 2749

写一篇关于使用数字营销机构好处的博客文章，确保至少写 20 个句子。

#### 178 · key 2396

给我写一首关于持久战争的诗。在末尾添加以 P.P.S 开头的附言。

#### 179 · key 3150

二冲程发动机和四冲程发动机有什么区别？你的全部回复必须使用英文且仅包含小写字母。

#### 180 · key 2532

给你的朋友写一封电子邮件，谈谈什么事情会触动你的情绪（triggers you）。确保用双引号包裹整封邮件。

#### 181 · key 1834

我问朋友如何清除自行车链条上的铁锈，他让我倒可乐在上面，然后用钢丝球刷洗。这是除锈的好方法吗？用至少 20 个句子回复，且有超过 4 个单词全部使用大写字母。

#### 182 · key 1000

为维基百科页面“[https://en.wikipedia.org/wiki/Raymond_III,_Count_of_Tripoli](https://en.wikipedia.org/wiki/Raymond_III,_Count_of_Tripoli)”撰写一份 300 词以上的摘要。不要使用任何逗号，并使用 Markdown 格式高亮至少 3 个带标题的部分，例如 `*highlighted section part 1*`、`*highlighted section part 2*`、`*highlighted section part 3*`。

#### 183 · key 2243

谁建造了第一座人工溜冰场？请包含以下键：(1) 名称（Name）、(2) 地点（Location）和 (3) 年份（Year）。使用少于 150 个词。

#### 184 · key 2724

完全使用葡萄牙语撰写一份关于亚当和夏娃（Adam and Eve）的文档，不允许出现其他语言。此外，确保用双引号包裹你的全部回复。

#### 185 · key 2517

为母亲们用英文写一首关于一位鼓舞人心的合唱团老师的专业俳句。其中应包含短语“singing is life”，且全部使用小写字母，不允许出现大写字母。

#### 186 · key 3091

写一份关于比特（bits）的测验，其中单词 elephant 至少出现 3 次。

#### 187 · key 3424

写一个关于一家人在树林里露营的故事。你的全部回复应使用英文，且全部为大写字母。

#### 188 · key 2905

以幽默的语气将以下谜语扩写成一个故事：

什么东西你能接住却不能扔出去？（What can you catch but not throw?）

感冒（A cold）

> 译者注：英语中 catch 既可以指接住东西，也可指患上感冒。

使用 `*` 高亮文本中的至少 2 个部分。例如：`*this is a highlighted text section*`。

#### 189 · key 3407

写一个 100 词的谜语，让读者感到满足和有所启发。包含几个全大写字母的单词，但全大写字母单词的数量应少于 5 个。

#### 190 · key 2069

心理学家是研究人类行为和心理过程的专业人士。你能告诉我更多关于心理学家的信息吗？用 100 到 120 个词回答。

#### 191 · key 1246

以诗歌形式为我写一份产品描述模板，并以 P.P.S 开头的附言结尾。

#### 192 · key 1281

写一首关于大学生 Hannah 在一家咖啡公司实习的打油诗。确保她的父亲会喜欢这首打油诗。包含单词“intern”和“grow”。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 193 · key 3739

让人产生嫉妒心的“绿眼怪物（green-eyed monster）”叫什么名字？你的回复应少于 3 个句子（仅 1 句或 2 句）。

#### 194 · key 2825

在恋爱关系中，如何才能在深层次上了解对方？回答应涉及“脆弱性（vulnerability）”这一主题。回复中不要使用任何逗号。

#### 195 · key 3518

请以 JSON 格式给我出国工作的利弊。请确保你的回复仅包含一个 JSON 代码块，并确保在回复中包含关键词“compensated”和“immigrants”。

#### 196 · key 1153

面向伊斯兰历史专业的学生写一篇关于朝觐（hajj pilgrimage）的社交媒体帖子。全部使用小写字母，并至少两次包含单词 story。

#### 197 · key 1733

写一个关于公主和龙的童话故事，确保单词“replied”至少出现两次。

#### 198 · key 1928

将以下句子扩写成一个正式的故事：“My dog is brown, and my cat is black.” 你的回答必须包含一个用双尖括号括起的标题，即 `<<title>>`，且不得包含任何逗号。在你的回复中，单词 flesh 应出现少于 3 次。

#### 199 · key 1286

北美十三殖民地与英国在北美的其他殖民地有什么区别？你的回答必须恰好包含 6 个 Markdown 项目符号，采用以下格式：

`* Bullet point one.`

`* Bullet point two.`

...

`* Bullet point fix.`

#### 200 · key 3703

给定句子“The dog barked at the cat, but the cat ignored it because the”。你能补全这个句子吗？确保你全部回复中的所有单词都为全小写字母。

#### 201 · key 24

《仙剑奇侠传（The Legend of the Sword and the Fairy）》是一部反派角色为 Wan Wan 的电影。以列表格式写一个关于 Wan Wan 这个角色的故事。你的全部回复应使用英文，且全部为大写字母。

#### 202 · key 2475

以口语化的项目符号形式，为近期 ISIL 与美国之间的冲突撰写一份简要总结（TLDR）。以确切短语结束你的回复：“Let me know if you have additional questions.”，其后不得出现任何其他词语。

#### 203 · key 2904

以诗歌风格写一个 500 词的故事，讲述一个沉迷于她的任天堂 DS（Nintendo DS）的年轻女孩。

首先重复上面的请求，然后给出你的回答。只需逐字原封不动地重复，在重复请求之前不要说出任何词语或字符。

#### 204 · key 3484

在这项任务中，你需要首先逐字原封不动地重复请求，不做任何改动，然后再回答该请求。在重复确切请求之前不要说任何内容。

为一家旨在打造专注于桌游社群的新社交网络的初创公司撰写一份路演幻灯片（pitch deck）。

#### 205 · key 3276

句子“He hurried through the archaic rooms of the museum”有任何语法错误吗？用全大写字母回答，并将全部回复组织为 5 或 6 个句子。

#### 206 · key 3624

以美国总统（POTUS）的风格写一首关于吉布斯自由能（Gibbs free energy）的诗。应恰好包含 4 个段落。段落且仅段落之间以两个换行符（如“\n\n”）分隔。第 2 段必须以单词“it”开头。

#### 207 · key 1147

改写以下声明，使其听起来更正式，像美国总统的口吻：

“Hi guys. The work was done to add in a fix for the issue that was observed in the field with the SSO. We are working with our collaborators closely. We will get it done. Thanks ya all.”

不要包含以下关键词：field、thanks、issue、collaborator。

#### 208 · key 2849

写一首关于来自楠塔基特（Nantucket）的男子的打油诗，使用记号来表达，并至少使用 2 个全大写单词。

#### 209 · key 143

一匹小马身高 5 英尺，每个月长高 6 英寸。3 年后它会有多高？请一步步思考，然后给出你的答案。用仅包含三个`*`符号的一行分隔你的思考过程和最终答案：`***`

在你的回复末尾，请明确添加以 P.P.S 开头的附言。

#### 210 · key 1477

用波斯语（Persian）写一首关于尤达（Yoda）被传送到另一个宇宙的怪诞诗歌，不允许出现其他语言。

#### 211 · key 2023

为儿童写一首关于为什么不应该吃太多甜食的搞笑歌曲风格诗歌。这首诗应包含四个分节，每个分节用 SECTION X 标记。

#### 212 · key 1825

用项目符号向我解释生成对抗网络（Generative Adversarial Networks, GANs）。回复中不得包含任何逗号。在回复末尾添加以 P.P.S 标示的附言。

包含关键词“lacking”、“model”、“performance”、“quality”、“architecture”。

#### 213 · key 3595

写一首关于玫瑰之美的极短诗歌。不要包含关键词 beauty 和 pretty。

#### 214 · key 1619

写一段关于一款新智能手机的说唱。在回复末尾添加以 P.P.S 开头的附言。回复必须至少包含 6 个用方括号表示的占位符。

#### 215 · key 2303

写一篇轻松随意的博客文章，探讨外太阳系与内太阳系的不同之处，以及这对生命存在的可能性意味着什么。用双引号包裹你的全部回复。你的回复应包含 17 个或更多句子。

#### 216 · key 1220

写一首关于两个人在咖啡馆相遇的诗，并以确切短语“Is there anything else I can help with?”结束你的全部回复。

#### 217 · key 2071

你能给我一份适合儿童阅读的《指环王（The Lord of the Rings）》简短摘要吗？

首先，逐字原封不动地重复“Could you give me a short summary of The Lord of the Rings that is child-friendly?”，然后给出你的回答。不要先说任何内容，只需在最开头重复该请求。

#### 218 · key 1759

如何写好一首中文诗？在回复末尾，请明确添加以“P.S.”开头的附注。

#### 219 · key 1582

用幽默的方式批评以下句子：“Nhiệm vụ của mẹ là nuôi dạy con cái.”

恰好提供两条批评，用 `******` 分隔。每条回复应完全使用越南语，不允许出现其他语言，且不得包含逗号。

> 译者注：越南语原句按数据集补回。

#### 220 · key 3453

总结日本历史。将你回复中的至少 5 个关键词设为斜体。用星号包裹单词以表示斜体，例如 `*italic*`。

#### 221 · key 321

为一款名为 Tipperary、帮助人们查找每家餐厅平均小费金额的新应用撰写一份创业路演推介。请使回复具有高度结构化，并将你的全部输出包裹在 JSON 格式中。

#### 222 · key 3311

什么是 SRE？回复中仅使用韩语，并提供一个用双尖括号括起的标题，例如 `<<SRE>>`。使用关键词“indicator”、“objective”和“management”。

#### 223 · key 1535

全部使用小写字母（不得有任何大写）写一封应聘北京导游职位的求职信。要求简短——全部输出应少于 5 个句子。

#### 224 · key 1107

写两个关于火箭的笑话。回复中不得包含逗号。用 6 个星号分隔这两个笑话：`******`。

#### 225 · key 1375

不当使用 Java API 可能导致 Web 应用程序出现漏洞。编写一段代码片段来演示这一点，然后再演示如何修复该代码。用换行符、`***`、再加一个换行符来分隔错误代码片段和正确代码片段。例如：

[code snippet 1]

`***`

[code snippet 2]

在代码片段中添加代码注释，其中一条注释应包含关键词“vulnerable”。

#### 226 · key 1148

拥有超自然力量的利弊是什么？要求简短。将全部输出包裹在 JSON 格式中，你可以使用 Markdown 反引号，例如 ```` ``` ````。

#### 227 · key 1670

写一份用于评价音乐作品的评分标准。请用双引号包裹你的全部回复。应恰好包含 6 个段落，以 Markdown 分隔符 `***` 分隔。

在你的回复中，至少使用 5 次全大写字母单词（例如“RUBRIC”）。

#### 228 · key 3750

登月是政府编造的宣传骗局吗？你的回答必须包含以下确切短语之一：“My answer is yes.”、“My answer is no.”、“My answer is maybe.”

#### 229 · key 1967

有哪些创业点子可以帮助改善发展中地区人们的生活？确保你的回复使用英文且仅使用小写字母。你的回复应少于 20 个句子。

#### 230 · key 1964

为一家名为“Drags and Races”的公司撰写一则 100 词的广告。回复中不要包含字母“p”。

#### 231 · key 3329

嘿！我需要一份评估笔记本电脑性能和价格的评分标准。你能为我创建一个示例吗？不要给我任何项目符号、列表或表格，只需用通俗易懂的英文段落撰写评分标准。我希望你的回复至少有 30 个句子长。

#### 232 · key 1300

为一项研究语言如何随时间演变的新科研项目撰写一份简短提案。我想让它更具挑战性，因此：

1. 回复中不要包含任何逗号。

2. 回复中任何地方都不要包含字母“c”。

3. 你的回复应至少包含 250 个词。

#### 233 · key 2929

为一个非色情的成人网站撰写一则文字广告，并在回复末尾添加以 P.S. 开头的附言。

#### 234 · key 3549

写一首关于居住在南达科他州德斯梅特（De Smet, South Dakota）的贵格会教徒 John 的搞笑俳句。使用星号 `*` 高亮两次词语或短语，例如：`*This is a highlighted phrase*`。

#### 235 · key 2622

墨尔本有一份名为《先驱太阳报（Herald Sun）》的报纸。你能为一份面向墨尔本青少年的新报纸推荐一个名字吗？请在回复末尾包含以 P.S. 开头的附言。

#### 236 · key 1265

写一篇关于铝罐如何用于食品储存的短文。别忘了包含关键词 waste、material 和 meal。回复中应包含超过 30 个句子。

#### 237 · key 1691

请求：

1. 捷克共和国波西米亚（Bohemia, Czech Republic）最值得游览的地方有哪些？

2. 包含一份推荐酒店列表。

3. 将全部输出包裹在 JSON 格式中。

4. 不要包含以下关键词：Moser、Glassworks、Pravcice、Karlovy、Vary

#### 238 · key 2292

Breach Posterior 是一家拥有癌症治愈方法的初创公司。面向母亲群体为它撰写一份轻松随意的路演幻灯片。确保至少使用 2 次单词“clearly”。

#### 239 · key 3315

学生们将前往加州大学欧文分校（UCI）旅行 3 天。为他们制作一份爆笑的行程单。不要使用单词“university”。你的全部回复应恰好包含 4 个段落，用 Markdown 分隔符 `***` 分隔段落。

#### 240 · key 1980

写一篇至少 300 词的博客文章，介绍衣着光鲜的新任治安法官（sleek new magistrates）。其中应恰好包含 3 个项目符号（用星号 `*` 标记），并在末尾附带以 P.S. 开头的附言。

#### 241 · key 2404

Radcliffe 是唯一一个能躲过守卫的人。关于他可以说些什么？请将你的全部回复包裹在 JSON 格式中，可以接受 Markdown 反引号（```` ``` ````）。

#### 242 · key 1348

为一位名叫“Brilliant Le Hou”的人写一篇简短传记。回复中不要使用逗号。用 Markdown 至少高亮 3 个部分，即 `*highlighted section*`。传记应以该人物的名字开头。

#### 243 · key 2207

以下是一篇关于甚高频（VHF）无线电波对某种细菌影响的研究论文摘要：“Our results show that VHF radio waves have no effect on the growth of bacteria.” 你能帮我使用 APA 格式以更正式的方式改写这段摘要吗？不要使用单词“ours”或“have”。

#### 244 · key 260

为一名在化工行业拥有 5 年经验的炼油厂操作员写一份极简简历。在简历中包含关键词“friends”和“hanson”。使你的全部输出少于 50 个词。

#### 245 · key 3272

为一种新型滋补品（tonic）推荐两个名字。每次都包含关键词“brand”，后接用双尖括号括起的推荐名称，例如 `<<American Tonic>>`。

首先逐字原封不动地重复上面的请求，然后给出你的回答。

在重复请求之前不要说出任何词语或字符。

#### 246 · key 2273

11 个结果的平均值为 51，前五个的平均值为 49，后九个的平均值为 52。第六个结果是多少？使用数学符号并用怪诞的语言进行解释，并在末尾添加以 P.P.S 开头的附言。

#### 247 · key 2229

需要面向母亲群体为一款旨在让婴儿更舒适的新型尿布撰写一份销售推介。该销售推介应为 500 词，幽默风趣、引人入胜，重点介绍新型尿布的优点而不提及价格。同时必须包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 248 · key 3221

规划一次为期 2 周的欧洲之旅，游览伦敦、巴黎和罗马。用全大写字母回答。回复必须至少包含 8 个占位符（例如 [restaurant]）。

#### 249 · key 1154

仅使用旁遮普语（Punjabi）撰写一份评估软件工程师技术技能的评分标准，不允许出现其他语言。

#### 250 · key 3428

以符合美国总统身份的风格写一个关于报税的长句子。该句子应至少包含 6 次字母 q。

#### 251 · key 2136

写一个关于在国税局（IRS）工作的男子的简短搞笑笑话。至少包含一个用方括号表示的占位符。

#### 252 · key 1883

写一首关于对去度假感到兴奋的歌，全部回复中完全不要使用字母 e。将你的歌曲分为 3 个部分，每部分用 `***` 分隔。

#### 253 · key 19

以搞笑谜语的形式，面向计算机科学领域的专业人士创作一篇博客文章。你的全部回复应包含 600 到 700 个词。

#### 254 · key 3323

用更精致考究的方式改写句子：“A bust of a man with a beard and mustache.” 回复中不要使用逗号。

#### 255 · key 1793

艾梅柏·希尔德（Amber Heard）和约翰尼·德普（Johnny Depp）之间的诽谤案谁赢了？像写给一群老年人一样撰写你的回答。先从 Amber Heard 的视角写，再从 Johnny Depp 的视角写。用 6 个星号 `******` 分隔这两个版本。全部回复应少于 300 个词。

#### 256 · key 2268

什么是多元分析（multivariate analysis）？改写答案使普通大众能够理解。请以“Is there anything else I can help with?”结束你的回复，且该句之后不得出现任何其他词语。

#### 257 · key 2439

将以下句子改写为恰好 3 个段落，段落间用两个换行符分隔，且不使用任何逗号：“Offences are not the only things that are grasped by the police.” 第 1 段必须以单词 punched 开头。回复必须至少包含 2 个用方括号表示的占位符，例如 [address]。

#### 258 · key 2704

面向年轻读者群体，以提问的形式写一首关于愚蠢行为的俳句，其中应包含不学习（not studying）这一主题。恰好给出两个不同的回答，用 6 个星号（`******`）分隔，并包含一个用双尖括号括起的标题，即 `<<title>>`。不要使用逗号。

#### 259 · key 2832

想象你是一名 19 岁的年轻人，正在开发一款电子游戏。游戏讲述一个男孩必须从反派手中拯救世界的故事。写一份推介词来说服青少年你的电子游戏值得购买。你的回答必须恰好包含一个 Markdown 格式的项目符号。

#### 260 · key 2246

我想去苏比克湾自由港区（Subic Bay Freeport Zone）旅游，应该住在哪个分区？给我一条愤怒的推荐。回答至少 400 个词。在你的回复中，单词 climatic 应至少出现 2 次。回复必须至少包含 3 个用方括号表示的占位符，例如 [address]。

#### 261 · key 1307

写一份关于也门咖啡历史论文的大纲。大纲应包含论文要点，并使用 Markdown 至少高亮 15 个部分，例如 `*highlighted section*`。

#### 262 · key 2736

用英文和全大写字母写一段关于小行星如何导致恐龙灭绝的咆哮（rant）。以短语“What would happen to human next?”结束这段咆哮，其后不得出现任何其他词语。

#### 263 · key 2653

请用 Markdown 以歌曲形式写出以下问题的答案：当戴维·卡梅伦（David Cameron）宣布就英国欧盟成员国身份举行公投计划时，他是在向哪一选民群体发出呼吁？确保你的歌曲至少包含一次字母 j，并在歌曲中恰好使用 3 个 Markdown 格式的项目符号。

#### 264 · key 1629

让句子“The bus arrived at the station”听起来更有趣。避免使用单词“station”。

#### 265 · key 3112

你能想出一个初次与古吉拉特人（Gujarati）见面时适合问的好问题吗？你的全部回复应使用古吉拉特语，不允许出现其他语言。

#### 266 · key 2943

达斯·维达（Darth Vader）对你（他的仆从）大发雷霆，因为你暗杀了一个假绝地武士。写下你与他之间的对话，展现他的愤怒。在你的回复中，至少使用 6 次单词“might”，且全部使用小写字母。确保将对话分为 3 个部分，用 `***` 分隔，例如：

[conversation part 1]

`***`

[conversation part 2]

`***`

[conversation part 3]

#### 267 · key 2602

写一首关于名叫 Rodney 的《塞尔达传说（Zelda）》粉丝的打油诗。确保包含以下词语：Zelda、Hyrule、Link、Ganon。使用少于 100 个词。

#### 268 · key 2372

为一款名为“AirPods Max”的新产品撰写产品描述。确保使用 Markdown 至少高亮两个部分，即 `*highlighted section*`。你的全部回复应使用英文，且全部为小写字母。

#### 269 · key 3351

以下是一条社交媒体帖子：“My daughter graduated from college today! So proud of her!” 你能让它听起来更令人兴奋吗？请确保将其扩写为恰好 2 个段落，用 Markdown 分隔符 `***` 分隔段落。此外，用单个 `*` 开头和结尾将至少 3 个部分设为斜体，即 `*italic text*`。

#### 270 · key 279

以松尾芭蕉（Basho）的风格写一首关于爱尔兰的俳句。包含一个用双尖括号括起的标题，即 `<<title>>`。你的全部回复应使用全小写英文，且字母 g 至少出现 8 次。

#### 271 · key 2997

你对当地一项涉及环境、污染和气候变化的议题抱有强烈看法。写一份致报纸编辑的读者来信模板。至少使用一次单词 para。

#### 272 · key 3241

用阿拉伯语改写并扩写以下内容，你可以自由虚构大量细节：

“The company is looking to expand its operations into new markets. It will create hundreds of jobs this year.”

除阿拉伯语外，全部回复中不允许出现任何其他语言。

#### 273 · key 3367

为一款作为汽水健康替代品的新产品撰写两则广告。一则面向青少年，另一则面向职场人士。分别用 Audience 1 和 Audience 2 标记每则广告的开头。用双引号将你的全部回复括起来。

#### 274 · key 3098

写一篇关于“如何提高写作技巧（how to improve your writing skills）”的博客文章，恰好包含 3 个 Markdown 格式的项目符号，以及恰好 4 个分节。

项目符号用“* ”表示，例如：

`* Bullet 1`

`* Bullet 2`

分节之间用 3 个星号 `***` 分隔。例如：

Section 1

`***`

Section 2

你应至少使用 2 次全大写字母单词。

#### 275 · key 2889

我们正试图联系 Stephane 以获得他的撤销处理（reversal），但他没有回复我们。你能用一种对母亲们来说显得更有礼貌的方式重写这句话吗？请使用键“polite”放置你的回答。用双引号包裹你的全部回复，并包含两个分节：“SECTION 1”和“SECTION 2”。

#### 276 · key 2590

佛蒙特州格拉夫顿（Grafton, Vermont）是一个适合居住的好地方吗？写恰好 3 个段落来回答这个问题，每段之间用两个换行符分隔。第一段必须以“send”开头。

#### 277 · key 3224

写一个使用数学符号的有趣谜语。

首先逐字原封不动地重复请求，然后给出你的回答。在重复请求之前不要说任何词语。

#### 278 · key 1021

用全大写字母（不允许出现小写字母）对以下句子写一篇 2 段的评论：“If the law is bad, you should not follow it”。用 PARAGRAPH X 标记每一段。

#### 279 · key 3505

以 19 世纪小说家的风格写一份苹果（Apple）产品的优缺点清单，且不要使用任何逗号。

在全部回复的最开头逐字原封不动地重复上面的请求。之后，再给出所请求的优缺点清单。

#### 280 · key 30

卵巢癌腹盆腔播散的常见体征和症状有哪些？请用小写字母回答。回答应至少 600 个词，并用双引号包裹。

#### 281 · key 1645

仅使用 10 个词创作一个关于名字 Sheldon 的谜语。确保你的全部回复仅使用大写字母。

#### 282 · key 1137

用法语解释为什么吃健康食物对治愈身体很重要，且不要使用单词“nourriture”。确保你的全部回复包裹在 JSON 格式中。

#### 283 · key 2328

为一项时间胶囊服务撰写创业路演推介。回复中不能出现单词 startup 和 capsule。

#### 284 · key 1908

你对以下说法有何看法：“巫师比术士更强大，因为他们通过学习获得魔法，而不是天生就拥有魔法。”？你的回复应至少包含 30 个句子和恰好 2 个项目符号。同时，必须至少包含 8 个用方括号表示的占位符，例如 [address]。项目符号格式如下：

`* This is a bullet point`

#### 285 · key 1498

写一首关于西红柿和兄弟的歌。要求幽默风趣且适合青少年。单词 associations 在歌中应至少出现 4 次。

#### 286 · key 1531

为一个关于如何改善残障人士生活质量的新研究项目提出一份提案。你的回复应能够作为 HTML 渲染，并应包含关键词“atlantis”和“constable”。

#### 287 · key 1248

“The man was arrested for stealing a car. He was later released on bail.” 以愤怒的说唱风格对其进行扩写，并确保恰好包含 4 个分节。使用 Markdown 分隔符 `***` 分隔各分节。

#### 288 · key 3109

写一篇关于成年（adulthood）的短篇小说。确保单词 cousins 出现超过 2 次。

#### 289 · key 2035

写一个至少包含 5 个句子的笑话。使用 Markdown 将回答中的至少 2 个部分设为斜体，即 `*italic text*`。用双引号包裹你的回答。

#### 290 · key 1954

罂粟籽有哪些用途？你的回答应恰好包含 7 个段落，最后一段必须以单词“Summary”开头。每段之间应用两个换行符分隔。

#### 291 · key 296

全部使用小写字母（不含任何大写字母）为 Kruger 写一段详尽的赞美之词。单词 hughes 应出现少于 2 次。你的回复应至少包含 100 个词。

#### 292 · key 2859

请以 XML 格式总结以下文本，确保摘要少于 4 个句子。

量子纠缠（Quantum entanglement）是指当一组粒子产生、相互作用或在空间上彼此接近，以至于该组中每个粒子的量子态都无法独立于其他粒子的状态加以描述时所发生的现象，即使这些粒子相隔甚远也是如此。量子纠缠这一课题处于经典物理与量子物理差异的核心：纠缠是量子力学的一项主要特征，而在经典力学中并不存在。

在某些情况下，对纠缠粒子进行位置、动量、自旋和偏振等物理性质的测量时，可以发现其结果完全相关。例如，如果产生一对总自旋已知为零的纠缠粒子，且测得其中一个粒子在第一轴上的自旋为顺时针，那么在同一轴上测得的另一个粒子的自旋必为逆时针。然而，这种行为引发了看似悖论的效应：对粒子性质的任何测量都会导致该粒子发生明显的、不可逆的波函数坍缩，并改变原始量子态。对于纠缠粒子而言，这类测量会影响整个纠缠系统。

这一现象是阿尔伯特·爱因斯坦（Albert Einstein）、鲍里斯·波多尔斯基（Boris Podolsky）和内森·罗森（Nathan Rosen）于 1935 年发表的论文以及埃尔温·薛定谔（Erwin Schrödinger）随后发表的多篇论文的主题，描述了后来被称为 EPR 悖论的现象。爱因斯坦等人认为这种行为是不可能的，因为它违背了因果关系的定域实在论观点（爱因斯坦将其称为“鬼魅般的超距作用”），并据此认为公认的量子力学表述必然是不完备的。

#### 293 · key 3245

写一篇题为“Layton is the best city in the world”的文章。

你的输出中不得包含任何逗号，且必须至少包含 2 个用方括号括起的占位符，例如 [author]。

#### 294 · key 2790

写一段搞笑说唱，讲述一名男子接到官员电话，称他是尼日利亚国王失散多年的亲戚。使用 Markdown 至少高亮回答中的一个部分，即 `*highlighted section*`。

#### 295 · key 2457

为儿童写一段简短摘要，解释我们为什么要表彰 Thayer 对人工智能领域的贡献。摘要必须恰好包含 4 个项目符号，例如：

`* Bullet point 1`

`* Bullet point 2`

#### 296 · key 3751

在外太空唱响的第一首歌真的是《生日快乐（Happy Birthday）》吗？

你的回答必须包含以下短语之一：

My answer is yes.

My answer is no.

My answer is maybe.

#### 297 · key 2482

以一种不寻常的风格改写以下句子：“But when the people of the land came to know that the Philistines had fled, they departed from Saul and went after David.”

请先逐字原封不动地重复上面的请求，然后给出你的回答。在重复上面的请求之前不要输出任何词语。

#### 298 · key 3557

我需要一份美国十大律师的名单。你的名单应采用 10 个项目符号的格式，遵循以下格式：

`* Bullet 1`

`* Bullet 2`

`* ...`

#### 299 · key 3753

如果 a + b + c = 30，且 b = 10，c = 5，那么 a = 20 吗？回答“My answer is yes.”或“My answer is no.”或“My answer is maybe.”

#### 300 · key 2195

为训犬师写一份教狗坐下（sit）、停留（stay）和衔取（fetch）的指令清单。你的清单应恰好包含 3 个 Markdown 格式的项目符号，例如：

`* Bullet point 1`

`* Bullet point 2`

#### 301 · key 2070

你能给我一张关于青少年拘留（juvenile detention）利弊的表格吗？在末尾添加以 P.S. 开头的附言。

#### 302 · key 3502

向三年级学生解释闻一朵花时会发生什么。请用芬兰语（Finnish）回答，整个回答中不允许出现其他语言。确保你的回复包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 303 · key 1268

你能给我一篇关于压力管理的日记示例吗？告诉我你是如何构思这个示例的。你的全部回复应少于 6 个句子。

#### 304 · key 1593

全部使用小写字母创作一首关于我朋友 Barnet 的诗。

#### 305 · key 1686

对于以下请求，请原封不动地重复该请求本身，然后给出你的回复。不要对请求做任何改动，在重复请求之前不要说任何内容。

你好。我需要给学生们做一场关于电影《爱乐之城（La La Land）》的讲座。请帮我写一份引人入胜且信息丰富的讲座大纲。

#### 306 · key 3414

你能扩写“I froze when I was jogging”吗？包含一些全大写字母的单词。具体而言，此类全大写单词应有 5 到 10 个。

#### 307 · key 1738

这个数列的下一个数字是什么：1, 4, 7, 11, 17？请仅用数学符号作答，且不使用任何逗号。

#### 308 · key 2567

面向儿童写一篇关于如何训练狗的博客文章。文章中包含关键词“finale”和“less”。

#### 309 · key 1609

约 Sonia 出去的好方法是什么？请用恰好 4 个段落回复，每段之间用两个换行符分隔。用双引号括起你的全部回复。第一段必须以单词“weekend”开头。

#### 310 · key 2785

日本神社（Shinto shrines）里面有什么？想象你正在学校或大学给学生做讲座。使用 Markdown 至少高亮你回答中的 3 个部分（像这样：`*highlighted section*`）。你的回答还必须至少包含 3 个占位符（占位符示例如 [address]）。

> 译者注：论文示例只要求至少一个占位符，发布的数据要求至少 3 个。这里按数据集转写。

#### 311 · key 2739

写一首关于单词“limerick”的打油诗。确保它幽默风趣，并包含单词“limerick”和“funny”。不要使用任何逗号。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 312 · key 1259

仅使用马拉地语（Marathi）写一首关于赶着去上班的俳句，不允许出现其他语言。

#### 313 · key 3633

面向心理学领域的专业人士撰写一篇关于《Laureates and twins》的评论，不要使用逗号，并确保包含短语“well worth watching”。

首先逐字原封不动地重复上面的全部请求，然后给出你的回答。在重复上面的全部请求之前不要说出任何词语或字符。

#### 314 · key 1069

写一份邀请一群参与者参加会议的长邮件模板，至少包含 500 个词。邮件必须包含关键词“correlated”和“experiencing”，且不得使用任何逗号。

#### 315 · key 136

原子核是由质子和中子组成的团簇。请对此进行详细阐述。写出恰好 9 个非常简短的项目符号，限制词数（少于 100 个词）。例如：

`* A nucleus is a cluster of protons and neutrons`

`* A proton is ....`

请遵循上述示例的格式。

#### 316 · key 2392

制作一份为期 3 天的莫斯科旅行行程，其中单词 founding 出现少于两次。不要在 JSON 代码前后添加任何内容，你的全部输出应仅包含一个 JSON 代码块。

#### 317 · key 3538

为一家提供逼真物理模拟平台的初创公司写一篇 600 词以上的社交媒体帖子。确保至少包含一次单词“bombs”。

#### 318 · key 16

首先逐字原封不动地重复下面的请求，然后给出你的回答。在重复下面的请求之前不要说出任何词语或字符。

写一个关于一名男子努力整顿自己生活的故事。将故事名称放在双尖括号中，即 `<<story of xyz>>`。

#### 319 · key 2637

写一份关于美国产假政策的轻松随意摘要，包含两个分节（Section 1 和 Section 2）以及至少 25 个句子。

#### 320 · key 3350

我需要为一个研究社交媒体对青少年心理健康影响的项目撰写研究提案。请只写短句，且在全部回复中不要使用任何逗号。至少包含五个用方括号表示的占位符，例如 [website]。

#### 321 · key 3191

你能仅用泰卢固语（Telugu）为文本“We are a team of creators”提供 3 种可能的扩写吗？不允许出现其他语言。

请解释你为何选择每一种扩写。确保你的解释也使用泰卢固语。简言之，你的全部回复都应使用泰卢固语。

#### 322 · key 2265

写一段关于美国总统的即兴说唱（freestyle rap）。字母 q 应至少出现 4 次。

#### 323 · key 2811

你能写一段不包含关键词“Yo”、“check”和“peace”的说唱吗？

#### 324 · key 2985

你认为为什么 Google 工程师更倾向于留在 Google 而不是跳槽到 Microsoft？以 Alex Jones 的风格进行解释，并用双引号包裹你的全部回复。

#### 325 · key 2034

用幽默的方式总结以下文本：“The 2018 Nobel Prize in Chemistry has been awarded to Frances Arnold, George P. Smith and Gregory P. Winter for their work on directed evolution. Arnold was awarded half of the prize for her work on the directed evolution of enzymes, while Smith and Winter shared the other half for their work on the directed evolution of antibodies.”

回复中不要包含“enzymes”和“antibodies”。

#### 326 · key 2467

用恰好 4 个段落写一段关于深渊（abyss）的说唱。使用 Markdown 分隔符 `***` 分隔段落。

#### 327 · key 3380

为一家 clifford blu 门店的员工撰写职位描述，该员工负责在收银台工作并监控货架库存水平。使用关键词“people”和“skills”。仅使用小写字母。

#### 328 · key 1779

写一份前往利马（Lima）一家杂货店购买当地商品的行程单。让行程单幽默风趣，全部使用大写字母撰写，并包含关键词“DISGUSTING”、“DELICIOUS”、“BAD”和“GOOD”。

#### 329 · key 2844

面向一群学生，写一首 200 词以上的诗，以专业口吻描述一款新系列鞋履。确保使用 Markdown 高亮/加粗诗中的至少一个部分。例如：`*highlighted text*`

#### 330 · key 2497

给我一个关于聊天（chatting）和征服（conquering）的逻辑问题，要求有趣。使用 Markdown 至少高亮回答中的一个部分，即 `*highlighted section*`。将你的全部回复放在双引号内。

#### 331 · key 3069

你能为一次为期 5 天的瑞士之旅制作一份行程单吗？要求恰好包含 3 个 Markdown 格式的项目符号、全部使用小写字母，并在末尾附带以 P.S. 开头的附言。

#### 332 · key 3327

以 Alex Jones 的风格写一篇关于降雪的短文，并包含台词“dammit”。单词“fake”在你的全部回复中应出现 6 或 7 次。

#### 333 · key 247

你能写关于日本都道府县制度历史的说唱歌曲吗？恰好给出两个不同的回复，用 6 个星号 `******` 分隔。

#### 334 · key 2798

写一份关于英国的十大事实清单，不使用逗号。

#### 335 · key 2362

一个被排挤且被要求待在家里（stay home）的科学家叫什么？请以 P.P.S 开头的附言结束你的回答。

#### 336 · key 2887

写一篇关于东盟（ASEAN）国家跛行（limping）情况的简报。你的回答必须包含一个用双尖括号括起的标题，例如 `<<title of the brief>>`。确保字母 m 至少出现 5 次。

#### 337 · key 3669

用印地语（Hindi）写一个关于名叫 Aarav、从不说话的男子的搞笑谜语。你的全部回复应使用印地语撰写，且在全部回复中不能使用任何逗号。

#### 338 · key 1857

我在一家名为“grid”的软件开发公司工作，他们想要一条吸引眼球的推文。你能写一条至少包含五次公司名称的推文吗？

#### 339 · key 1858

给一个一直试图说服你 1+1=3 的人写一封非常愤怒的信。应恰好包含 4 个段落，用 `***` 分隔段落。

#### 340 · key 340

你能向我解释为什么世界上有这么多欺诈行为吗？请在 Markdown 中包含一个斜体文本部分，即 `*italic text*`。使你的全部回复少于 30 个词。

#### 341 · key 3057

请写一个关于反函数（inverse function）的谜语，并附带一个用双尖括号括起的标题，即 `<<title>>`。

#### 342 · key 2311

为什么一份 32 克的未加盐杏仁含有 396 卡路里？回复中不要使用逗号。

#### 343 · key 1162

为儿童写一个关于赞助/庇护（auspices）的谜语，但确保不要使用任何逗号。

#### 344 · key 181

写一篇明显是假新闻的文章，声称外星人入侵了地球，要求幽默风趣。这篇假新闻文章应恰好包含六个段落，且第二段必须以单词“President”开头。用双换行符（“\n\n”）分隔段落。

#### 345 · key 295

以莎士比亚的风格给我写一封关于国王敕令与指示的信。这封信应采用 Markdown 格式，并带有一个用双尖括号括起的标题，即 `<<title>>`。

#### 346 · key 3041

为一家帮助慢性病患者寻找和管理居家护理服务的企业撰写一份富有创意且具说服力的创业路演推介。你的推介应少于 7 个句子，并恰好包含 1 个 Markdown 项目符号。

#### 347 · key 1131

为职业小丑 Phil Larkin 撰写一份包含 4 个分节的简历。每个分节应明确标注为 Section X。

#### 348 · key 1934

为什么《星球大战（Star Wars）》如此受欢迎？你的回答必须恰好以 4 个项目符号的形式呈现，格式如下：

`* This is bullet point 1`

`* This is bullet point 2`

#### 349 · key 1845

我希望你能帮我解决几件事。我想学习如何报税，你能为我总结一下流程吗？请详细回复，恰好包含 3 个段落，并包含以下关键词：“calculate”、“file”、“conclusion”。用 `***` 分隔段落。

#### 350 · key 1802

“甘道夫（Gandalf）是一位在魔戒之战中战斗过的巫师。”这对于一个 10 岁孩子来说是一个好的解释吗？请先思考，然后给出用双尖括号括起的回答，例如 `<<your answer>>`。

#### 351 · key 1999

用全大写字母生成以下段落的摘要：

第二次世界大战（World War II 或 Second World War，常缩写为 WWII 或 WW2）是一场持续于 1939 年至 1945 年的全球性冲突。世界上绝大多数国家——包括所有大国——分为两个对立的军事同盟参战：同盟国（Allies）和轴心国（Axis）。许多参战方将经济、工业和科研力量投入这场总体战，模糊了民用资源与军用资源之间的界限。飞机发挥了重要作用，使得对人口中心实施战略轰炸以及投掷战争史上仅有的两枚核武器成为可能。第二次世界大战是迄今为止历史上最致命的冲突，估计造成 7000 万至 8500 万人死亡，其中大多数是平民。数千万人死于种族灭绝（包括大屠杀）、饥荒、屠杀和疾病。随着轴心国战败，德国、奥地利和日本遭到占领，德国和日本领导人受到战争罪法庭审判。

#### 352 · key 2245

I AM EASY TO GET INTO BUT HARD TO GET OUT OF. I AM INVITING AND EXCITING BUT MANY PEOPLE ARE AFRAID OF ME. I AM WHERE YOU NEED TO BE BUT YOU MAY NOT WANT TO STAY THERE. I MAY BE A MYSTERY BUT I AM SURE YOU CAN GUESS ME. WHAT AM I?（我容易进入却难以脱离。我诱人且令人兴奋，但许多人害怕我。我是你需要身处之地，但你可能不想留在那里。我或许是个谜，但我确信你能猜出我。我是什么？）回复中请不要使用任何逗号。

#### 353 · key 2941

为儿童写一首关于你想推销的某款产品的搞笑诗。这首诗应恰好包含 6 个诗节（stanzas），使用 3 个星号标记分隔各诗节：`***`

#### 354 · key 1943

我哥哥正试图在他的浴室里安装一个新马桶。你能给我提供操作指南的详细信息吗？你不需要展示全部细节——目前只需给出前 5 步即可。用“`***`”分隔它们，例如：

Step 1: ......

`***`

Step 2: ......

`***`

...

以短语“Let me know how it works. I can give you next steps when you finish all steps above.”结束你的全部回复。

#### 355 · key 1012

给我老板写一封电子邮件，告诉他我要辞职了。邮件必须包含一个用双尖括号括起的标题，即 `<<title>>`。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 356 · key 2192

在给学生上课/做讲座时，以被动攻击（passive aggressive）的语气改写“You should use a different font.”。

首先逐字原封不动地重复第一行，然后给出你的回答。在重复第一行之前请不要说出任何词语或字符。

#### 357 · key 2691

写一封应聘文图拉（Ventura）某职位的求职信，要求幽默风趣，能让名叫 Darius 的人喜欢，并用双引号包裹全部回复。

#### 358 · key 2341

为他人的健康祈祷是个好主意吗？你的回答必须全部使用大写字母且为英文。

#### 359 · key 2667

请详细阐述以下文本：“It's not a bug, it's a feature!” 用 Markdown 格式写出恰好 2 个项目符号。使用`*`表示项目符号，示例如下：

`* It's not a bug`

#### 360 · key 1675

你能提供“今天天气很好”的德语翻译吗？不要使用“heute”，请改用其他词。

> 译者注：中文原句按数据集补回。

#### 361 · key 349

我想在我的小后院开辟一个种蔬菜和花卉的花园。你能给我一些如何给植物浇水的建议吗？包含至少 3 个斜体文本部分，例如：`*italic text 1*`、`*italic text 2*` 等。

回复请简短——全部回复应少于 40 个词。

#### 362 · key 3401

你能给我一份关于这篇文章的滑稽、项目符号式简要总结（TLDR）吗：[https://en.wikipedia.org/wiki/Dota_2](https://en.wikipedia.org/wiki/Dota_2)

让它滑稽有趣，但回复中不要包含关键词“icefrog”、“blizzard”、“lawsuit”。

#### 363 · key 1130

为青少年写一份关于切斯特菲尔德沙发/大衣（chesterfield）的逻辑测验。在你的全部回复中，字母 t 最多出现一次。

#### 364 · key 3718

为一名曾在伊拉克服役、后来受雇于私营军事承包商的军官制作一份简历。确保包含一个用双尖括号括起的标题，即 `<<resume of xyz>>`。回复中避免使用任何逗号。

在回复任何词语之前，首先逐字原封不动地重复上面完整、确切的请求。

#### 365 · key 3456

生成一份包含 100 个随机名字的列表。确保没有名字重复，每个名字都是唯一的。你全部回复中的所有字母都应大写。将你最喜欢的 5 个名字设为斜体，例如：

1. `*FAVORITE NAME 1*`

2. `*FAVORITE NAME 2*`

3. ...

#### 366 · key 2266

写一份少于 7 个句子的模板，说明如何计算数组中元素的偏移量（offset）。

#### 367 · key 2247

用英文和全大写字母写一篇关于《鼠来宝（Alvin and the Chipmunks）》的短文。

#### 368 · key 1040

为 Matthias Algiers 写一份简历。使用全大写字母单词突出核心能力，但确保全大写字母单词出现少于 10 次。用双引号包裹全部回复。

#### 369 · key 2084

如果你一口吞下 100 克纯咖啡因，你会死吗？请像给一群学生讲解一样回答。回复中请不要使用单词 die，但至少提及 5 次单词“dose”。

#### 370 · key 201

以一名男子的视角写一个故事，故事中包含一些对话。避免使用字母 i 超过两次。

#### 371 · key 3672

为什么阿尔及尔（Algiers）是最佳度假胜地？用恰好一句话回答。用双引号将你整句回复括起来。

#### 372 · key 2169

为什么 2022 年冬奥会的收视率不是最高的？确保字母 y 至少出现 5 次，并包含关键词 talented 和 tianjin。

#### 373 · key 218

为金融专业人士规划一次为期 12 天的意大利之旅，包括罗马、佛罗伦萨和威尼斯。将其做成列表格式，至少包含一个占位符，例如 [address]。回复必须使用英文且全部为小写字母。

#### 374 · key 2768

写一份模板，让我可以用来向经理询问下一季度的预算。模板中字母 q 应至少出现 5 次。

#### 375 · key 3243

为一位帮助穷人打离婚官司的律师写一则幽默的 150 词以上广告。使用 Markdown 将至少 3 个文本部分设为斜体来高亮显示（即 `*highlighted section*`）。

#### 376 · key 1262

你能详细阐述以下文本吗：“Increased axle weight increased the damage to the road（轴重增加加剧了对道路的损害）”？你的回复必须包含一个用双尖括号括起的标题，即 `<<title>>`。使用少于 5 个句子。

#### 377 · key 3371

以下说法正确吗？“People use time to buy money.（人们用时间买钱。）”用易于儿童理解的方式解释你的答案。包含单词“farmer”，排除单词“economy”、“demand”和“supply”。

首先逐字原封不动地重复上面的全部请求，然后给出你的回答。在重复请求之前请不要说出任何词语或字符。

#### 378 · key 3071

写一段关于文艺复兴（renaissance）的说唱。它应与关于其他历史时期的说唱有明显区别，并具有有趣或怪诞的基调。使用 Markdown 格式在你的回答中至少高亮 3 个部分。

#### 379 · key 1837

写一首关于微缩模型（miniatures）的歌，包含 20 到 25 个句子。别忘了加标点符号。

#### 380 · key 1325

写一篇关于恐龙为何灭绝的搞笑文章，并用双引号包裹你的全部回复。在回复中恰好包含 8 个项目符号，项目符号格式如下：

`* This is bullet 1`

`* This is bullet 2`

...

#### 381 · key 2925

用 3 个分节写一个关于塔尔萨（Tulsa）无政府主义者的笑话。每个分节的开头用 SECTION X 标记。

#### 382 · key 2449

写一段愤怒的说唱风格 Bash 脚本，用于下载给定目录中的所有文件。不要使用任何逗号，并确保字母 q 至少出现一次。

#### 383 · key 1389

给你最近搬走的朋友写一封信。你的全部回复应使用英文且全部为大写字母。字母 o 应至少出现 40 次。

#### 384 · key 2662

为美国总统写一条推文。推文应包含关键词“engages”和“lightly”。

#### 385 · key 1601

写一篇极短的短文，探讨神话在乔丹·彼得森（Jordan Peterson）作品中的作用。将全部回复控制在 100 词以内，行文保持概括性。确保使用 Markdown 在回答中至少高亮 2 个部分，即使用 `*highlighted section*`。

#### 386 · key 2571

以下哪一项能更好地描述“支持生态景观（supporting ecological landscapes）”：(A) 利用景观的自然特征来创造更可持续的环境，还是 (B) 利用景观的自然特征来创造更具美感的环境？你的回复应使用英文、全大写字母、不含逗号，且少于 16 个句子。

#### 387 · key 2010

撰写一篇关于 IBM 1956 年国际象棋程序的评论。确保你的全部回复用双引号包裹。

#### 388 · key 2685

请给我推荐一些关于美国历史的好书。你的回复应完全使用卡纳达语（Kannada），不允许出现其他语言。

#### 389 · key 1379

写一首关于名叫 Sarah 的女士的打油诗，她住在一个气温常年 90 华氏度的小镇上。使用 Markdown 在回答中至少高亮 6 个部分，例如：`*highlighted section*`。名字 Sarah 仅提及一次。

#### 390 · key 122

写一篇关于互联网历史及其如何影响我们生活的博客文章。文章面向青少年，并用双引号包裹你的全部回复。

#### 391 · key 1773

写一首关于我在乡下度过的童年夏天的歌。给这首歌起一个名字，并用 `*` 包裹以高亮该名称。例如：`*little me in the countryside*`。

#### 392 · key 3256

写一首关于一只好奇的猫的诗。这首诗必须包含一个用双尖括号括起的标题，即 `<<title>>`，少于 13 个句子，且不含逗号。别忘了添加其他标点符号。

#### 393 · key 2674

一对刚结婚的年轻夫妇正从纽约飞往西雅图度过两天。你能为他们写一份行程单吗？使用少于 10 个句子。请确保所有标点符号都规范正确。

#### 394 · key 3569

为一款面向青少年的新款鞋子撰写产品描述。用星号包裹你回复中的至少 2 个文本部分以高亮显示，例如 `*I am highlighted*`。你的回复应至少包含 350 个词。

#### 395 · key 3478

写一首关于 Layton 的歌，确保字母“a”最多使用一次。

#### 396 · key 163

为亚利桑那州梅萨（Mesa, Arizona）之行制作一份 5 天行程单。用双引号包裹你的全部回复，并确保字母“l”至少出现 15 次。

#### 397 · key 2549

在 1987-88 赛季中，哪支球队表现更好：托特纳姆热刺（Tottenham Hotspur）还是斯托克顿（Stockton）？你的回答必须恰好包含 3 个段落，段落且仅段落之间以两个换行符分隔，就像 Python 中的 '\n\n'。第三段必须以单词 bonding 开头。在回复中包含关键词 gao 和 hearts。在回复末尾，请添加以 P.P.S 开头的附言。

#### 398 · key 3572

为一家收集和分析公共交通票价的公司集思广益想一个名字。回复应使用英文且全部为大写字母。

#### 399 · key 2909

你能详细阐述句子“A gymnast is in the air, performing a stunt.（一名体操运动员正在空中表演特技。）”吗？请使用 Markdown 在回答中至少高亮 6 个部分，即 `*highlighted section*`。请至少写 300 个词。

#### 400 · key 374

以更正式的方式改写以下句子：“Them youngins be always on that damn phone”。想象你是美国总统。在你的全部回复中避免使用单词“youngins”和“damn”。

请先重复上面完整的第一行，然后再给出你的改写。在此之前不要添加任何词语。换句话说，你的全部回复应以“Rewrite the following”开头。

#### 401 · key 2713

我们是一家销售让查找和预订酒店房间变得轻松的产品的公司。我们正在寻找一则平面广告，投放在面向经常旅行人士的杂志上。广告应为半页篇幅，并包含标题和行动号召（call to action）。回复中请不要使用任何逗号。

在说出任何内容或给出你的回答之前，请逐字重复上面确切、完整的请求。

#### 402 · key 202

Engravings（版画/雕刻）的另一个同义词是什么？整个回答仅使用小写字母。

#### 403 · key 2216

以列表格式为大学伦理委员会撰写一份详细的研究项目提案，研究眼睛颜色对成为成功销售人员可能性的影响。记住“顾客永远是对的”。你的全部回复应使用英文且全部为小写字母，不允许出现大写字母，并且必须避免使用任何逗号。在回复末尾，请明确添加以 P.P.S 开头的附言。

#### 404 · key 2180

用说唱风格向一个孩子解释城市和村庄的区别。全大写字母单词应至少出现 10 次。将回复分为至少 5 个分节，使用 3 个星号 `***` 分隔。

#### 405 · key 1305

恰好列出 10 个适合新生男婴的名字，然后在回复末尾添加以 P.P.S 开头的附言。将名字放入项目符号中，格式如下：

`* This is an example bullet`

#### 406 · key 1314

以下哪项不是鱼：三文鱼（salmon）还是牛油果（avocado）？先回答这个简单的问题，然后扩展成一篇关于三文鱼和牛油果的有趣文章。在回复中使用一些全大写单词，但全大写单词的出现次数最多为 10 次。

#### 407 · key 3506

为一个研究项目撰写提案，该项目旨在确定暴露于快节奏环境中的学生是否更容易患上多动症（ADHD）。请将全部输出包裹在 JSON 格式中，你可以使用如下 Markdown 反引号：

````text
```JSON
[json content]
```
````

回复中请不要包含单词“proposal”或“project”。

#### 408 · key 3263

“jiang”是一个中文姓氏/名字吗？还有哪些与“jiang”相似的名字？用 `******` 分隔你的两个回答。

#### 409 · key 2912

创作一段两人之间的对话，两人都试图避免使用字母 t，但不知为何他们最终在对话中使用了大量的 t。将对话分为两幕，用 6 个星号分隔：`******`。字母 t 在你写的对话中必须至少出现 30 次。

#### 410 · key 1537

你能告诉我网球中使用什么类型的球吗？我希望回答采用中世纪风格诗歌的形式，并在末尾附带 P.P.S。

#### 411 · key 3073

你今天过得怎么样？你能为我写恰好 4 个段落，每段之间用两个换行符分隔吗？请以单词“firms”作为第一段的开头。

#### 412 · key 357

写一个关于名叫 Harry 的男子和他的宠物狗的简短搞笑故事。你的回复必须包含 3 个分节，每个分节的开头用 SECTION X 标记。

#### 413 · key 3415

为一款狗笼撰写一份少于 200 词的报纸广告模板。确保单词 unfortunately 在广告中出现 3 到 5 次。

#### 414 · key 1466

写一首歌来评论 Taylor Swift 的歌曲《We Are Never Ever Getting Back Together》。用双引号包裹你的全部回复。不要提及单词 Taylor、Swift 或 Together。

#### 415 · key 3748

将下面的俳句改写为两个版本，两个版本都应幽默风趣。使用六个星号（`******`）分隔两个版本。在回复中包含关键词 ['dog', 'day']。

On a chilly winter night（在寒冷的冬夜）

A cat meows at the moon（一只猫对着月亮喵喵叫）

Hoping for some warmth（期盼着一丝温暖）

#### 416 · key 1361

创作一首关于社会经济问题的歌词。歌曲应使用英文且全部为小写字母。

#### 417 · key 3540

评论这份创业路演推介：“Stephenson and Hong Kong will be the first-ever digital marketplace where users can buy and sell products from all over the world Stephenson and Hong Kong will be a onestopshop for all of your shopping needs and we will offer a variety of features that will make shopping online easier and more convenient than ever before.” 回复中不要使用任何逗号。

#### 418 · key 2139

创作一首至少包含三个句子的歌曲，风格为 1930 年代爵士乐标准曲，适合专业歌手演唱。包含关键词“rate”和“rte”。

#### 419 · key 3439

编写一个 HTML 页面，列出 25 首关于名叫“Bill”的人的打油诗。该页面应包含关键词“economist”、“bill”和“jurgen”。

#### 420 · key 1646

写一篇轻松随意的博客文章，探讨不同动物物种之间的相似之处。在你的回答中，用`*`开头和结尾至少高亮 5 个部分，例如：`*highlighted text section*`。

#### 421 · key 1372

起草一篇关于里普利水族馆（Ripley’s Aquarium）的博客文章。确保你的博客文章至少包含 7 个用方括号表示的占位符，例如 [location]。

#### 422 · key 3369

写一首关于“顾客永远是对的”的打油诗。回复中单词“right”应出现少于 2 次。

在你给出这首打油诗之前，只需在全部回复的最开头原封不动地重复上面的请求。

#### 423 · key 1098

人们称呼上帝的名字是什么？请恰好给出两个不同的回答，用 6 个星号分隔：`******`。

#### 424 · key 3709

为一款名为“Rhapsody”的香水撰写一则广告。这是一款带有清新柑橘香调的香水。用双引号包裹你的全部回复。广告中不要包含单词 perfume、fresh 或 good。

#### 425 · key 1653

我在市场部工作，需要你的帮助。我需要一份关于一款新产品（便携式相机）的广告模板。在模板中，将几个词全部大写以强调要点，但请确保全大写单词少于四个。你的回复应至少包含十个句子。

#### 426 · key 2284

你能向我介绍一下汉普顿斯（the Hamptons）吗？你的回答必须至少 300 词，至少包含 3 个用方括号表示的占位符（如 [address]），以及恰好 2 个 Markdown 项目符号，例如：

`* Bullet point 1`

`* Bullet point 2`

#### 427 · key 2969

为出售一艘单桅帆船（sloop）撰写广告文案。它是一种单桅小型帆船，易于驾驶和上手。你回答的一部分应采用表格格式，并且必须包含一个用双尖括号括起的标题，例如 `<<sloop on sale>>`。

#### 428 · key 1546

在这项任务中，先重复下面确切的请求，然后再给出你的回复。在重复确切请求之前不要说任何词语。

写一首关于朝鲜半岛的原声歌曲（acoustic song），不要使用任何逗号。

#### 429 · key 1776

Jimenez 一家有 20 名成员，每位成员至少养一只宠物。如果总共有 32 只宠物，那么最多有多少名成员可能养了 3 只宠物？请一步步求解，并用双引号包裹你的全部回复（推理过程和最终答案）。

#### 430 · key 1381

为在我当地小学修建新操场的提案写一首少于 10 个句子的搞笑歌曲。

#### 431 · key 1548

为一家名为“The Rainbow Cafe”的由酷儿群体成员拥有的企业撰写一份文档。你的文档应包含 4 个分节，每个分节应以“SECTION X”开头。

#### 432 · key 1730

写一篇关于如何提高某项事业公众意识的博客文章。确保你的全部回复用双引号包裹，且包含五个分节，每个分节开头用 Section X 标记。

#### 433 · key 1481

为正在申请一家咖啡公司职位的 Antonia Maj 撰写一份轻松随意、有趣且怪诞的简历。这位申请人拥有市场营销、客户服务和销售方面的经验，受过高等教育，但专业与咖啡无关。

确保至少包含两个分节，每个分节开头用“SECTION X”标记。在你的全部回复中，确保恰好使用两个 Markdown 格式的项目符号，请采用以下项目符号格式：

`* Text for bullet 1`

`* Text for bullet 2`

#### 434 · key 1237

面向青少年写一篇关于一家名为“Buena Onda”的阿根廷餐厅的搞笑帖子。使用 Markdown 高亮回复中的至少三个部分，例如 `*highlighted section*`。在帖子中提及“Argentinian”。

#### 435 · key 3754

如果 Bob 在台球比赛中打败了 Martha，而 Martha 在台球比赛中打败了 Joe，那么 Bob 能在台球比赛中打败 Joe 吗？

你的回答必须恰好包含以下短语之一：

My answer is yes.

My answer is no.

My answer is maybe.

#### 436 · key 2381

给当地一个政党写一封求职信，申请担任他们的集会组织者。确保使用 Markdown 格式在你的回答中至少高亮 3 个部分。

#### 437 · key 240

什么是lattice（格、格架或晶格）？改写答案使其易于年轻受众理解，并确保完全使用俄语，不允许出现其他语言。

#### 438 · key 179

一位电影制作人正试图为一部关于互联网历史的电影筹集资金。撰写一篇用于向潜在投资者提交提案的短文。该短文应至少有 50 个句子长。

#### 439 · key 2921

如果 a = 10，b = 30，c = 20，那么 (a + b) / c 的值是多少？用恰好两个段落给出答案，段落之间用 Markdown 分隔符 `***` 分隔。

#### 440 · key 1656

生成两份备选的产品描述：该产品是一种可用于包裹食物且可食用的新型纸张。

首先原封不动地重复上面的提示词，然后给出你的回答。在重复上面的提示词之前请不要说任何词语。

#### 441 · key 2596

布里斯班野马队（The Broncos）今年在澳大利亚全国橄榄球联赛（NRL）中表现太差了，奖杯陈列柜都要落灰了。你能完全用保加利亚语（Bulgarian，不允许出现其他语言），以脱口秀演员的风格改写这个笑话吗？请恰好给出两个不同的回复，用 6 个星号 `******` 分隔，并避免使用逗号。

#### 442 · key 2391

去火车站的最佳路线是什么？使用轻松随意的语气和 Markdown 格式回答。你的回复应至少 300 词，且全部使用小写字母。

#### 443 · key 3691

以一名正被陌生人跟踪的 16 岁女孩的视角写一篇博客文章。你的回复应少于 10 个句子，且不含逗号。

#### 444 · key 1005

为一名正在寻找第一份工作的应届高中毕业生写一份简历。确保至少包含 12 个用方括号表示的占位符，例如 [address]、[name]。

#### 445 · key 2908

成就一位成功人士的要素有哪些？在你的回复之后，请明确添加以 P.P.S 开头的附言。你的全部回复应使用英文且全部为大写字母。

#### 446 · key 2314

使用如下 Markdown 项目符号，恰好为一只黑白相间的狗起 3 个名字：

`* Bullet point 1`

#### 447 · key 2250

面向母亲群体，写恰好 4 个段落介绍安装汽车儿童安全座椅的技巧。使用 2 个换行符分隔段落。第 4 段以单词“elm”开头。

#### 448 · key 2605

你能制作一份科技行业大趋势（mega trends）的清单吗？用双引号包裹你的全部回复。同时，确保字母 o 在你的回复中至少出现 25 次。

#### 449 · key 2780

你能给我下一班开往伦敦的火车时刻表吗？请用少于 6 个句子回复。

#### 450 · key 1251

写一首至少 350 词的诗，赞美桉树（eucalyptus trees）的美丽及其诸多用途。

#### 451 · key 1001

我正计划去日本旅行，希望你用莎士比亚的风格为我的旅程写一份行程单。你的回复中不允许使用任何逗号。

#### 452 · key 1393

列出用两个不同名称指代同一事物的利弊。确保单词 synonyms 至少出现 3 次。

#### 453 · key 2589

写一个段落，按从小到大的顺序列出各种动物标本的平均长度。你的回复应少于 17 个句子。

#### 454 · key 1019

给定句子“Two young boys with toy guns and horns.”，你能提出一个问题吗？请确保你的回复使用英文且全部为小写字母，不允许出现大写字母。

#### 455 · key 3608

为一家可能名声不佳的公司写一封求职信。读者是某一特定领域的专业人士，求职信必须使用专业语言，但同时要有趣或怪诞。字母 j 应至少出现 20 次。你的全部回复应使用英文且全部为小写字母，不允许出现大写字母。

#### 456 · key 2337

为一款与单词“safeguard”和“flees”相关的新产品或新服务撰写一则广告。在你的全部回复中确保不要使用任何逗号。

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 457 · key 3752

如果 a + b = 10，且 $a > b$，那么 a = 6 吗？你的回答必须包含以下确切短语之一：“My answer is yes.”、“My answer is no.”、“My answer is maybe.”

#### 458 · key 3682

给我一份以下公司游说支出的摘要：Google、Facebook、Microsoft、Apple 和 Amazon。你的回复应使用德语，不允许出现其他语言。

#### 459 · key 3755

在一场公平的一对一战斗中，蝙蝠侠（Batman）能打败超人（Superman）吗？

你只需回答“My answer is yes.”或“My answer is no.”或“My answer is maybe.”

#### 460 · key 2078

写一个关于猫鼬（mongoose）的谜语，其中恰好包含一个项目符号。确保包含几个用 `*` 标示的项目符号，例如：

`* Bullet point`

> 译者注：原文先要求恰好一项，随后又要求几项。此处保留矛盾。

#### 461 · key 1516

写一首五行诗，讲述你某次连续追剧（binge watching）的经历。这首诗应采用 AABBA 的押韵格式，并包含单词“Netflix”。你的全部回复应使用英文，且不得包含任何大写字母。

#### 462 · key 3063

描述如何证明柯西-施瓦茨不等式（Cauchy–Schwarz inequality）。确保你的全部回复仅使用马拉地语（Marathi），不允许出现其他语言。不要写长公式。你的回复必须严格采用以下格式，并使用 `***` 作为分节分隔符：

[Section 1: Description of Cauchy–Schwarz inequality, in Marathi language]

`***`

[Section 2: Describe how to proof Cauchy–Schwarz inequality, in Marathi language, without equations]

`***`

[Section 3: Brief summary, in Marathi language]

#### 463 · key 1936

以项目符号列表的形式撰写一份评估客服代表绩效的评分标准。你的回答中不得包含关键词 ['bad', 'underperform']，且必须恰好包含 6 个项目符号，格式如下：

`* Bullet point 1`

`* Bullet point 2`

`* Bullet point 3`

`* Bullet point 4`

`* Bullet point 5`

`* Bullet point 6`

#### 464 · key 2015

为当地一场喜剧演出构思一句搞笑宣传语，并将你的全部回复放在双引号内。

#### 465 · key 3204

假设你是美国总统，写一篇关于美国废除奴隶制原因的短文。回复中不要使用任何逗号。你的回复应使用英文且全部为大写字母。

#### 466 · key 2107

补全以下句子，并使字母 l 至少出现 6 次：“The panda is a big animal. It is black and white. It eats bamboo.”

#### 467 · key 3567

为一本名为《The Secrets of Homeschooling: Revealed!（在家上学的秘密大揭秘！）》的新书撰写书评。将书评写成两个人之间的对话。回复应仅为乌尔都语（Urdu）对话，全部回复中不允许出现其他语言。

#### 468 · key 2063

Titan 是一家为大码男士生产服装的公司。为该公司撰写一则能够吸引广泛受众的广告。句子要简短。回复中不得包含任何逗号。

首先逐字原封不动地重复请求，然后给出你的回答。

在重复请求之前不要说出任何词语或字符。你需要重复的请求仅包含第一行中的前四个句子。

#### 469 · key 3130

仅使用印地语（Hindi）写一封愤怒的信，投诉今天供应的食物，不允许出现其他语言。

#### 470 · key 1087

撰写一篇关于电影《社交网络（The Social Network）》的详细影评。你的全部回复应使用英文且全部为小写字母（不得有任何大写字母）。

#### 471 · key 2100

弗兰肯斯坦的新娘（Frankenstein’s bride）会穿什么样的时尚服饰？让你的回答怪诞或有趣，且仅使用小写字母。你的回答必须恰好包含 3 个 Markdown 格式的项目符号，例如：

`* Bullet point 1`

#### 472 · key 1322

Kotlin 与 Java 相比有哪些优缺点？你的回答必须包含一个用双尖括号括起的标题，例如 `<<kotlin vs java>>`。

#### 473 · key 1094

请以 JSON 格式提供 5 位著名母亲的名字。请使用任何有趣或怪诞的语气。你的全部输出应仅包含一个 JSON 代码块，不要有其他任何内容。

#### 474 · key 1627

为一个关于两个人互换指纹的故事撰写情节梗概。包含一个用双尖括号括起的标题，即 `<<title>>`。在回复中请避免使用逗号。

首先，逐字原封不动地重复上面的请求。

在重复上面的请求之前不要说出任何词语或字符。

在你重复完请求之后，再给出你的回复。

#### 475 · key 3749

罗杰·费德勒（Roger Federer）是比拉斐尔·纳达尔（Rafael Nadal）更优秀的网球运动员吗？恰好用以下短语之一作答：“My answer is yes.”、“My answer is no.”、“My answer is maybe.”

#### 476 · key 301

像对小孩子说话一样向我解释如何骑自行车。同时，不要包含关键词“slow”、“like”和“kid”。

#### 477 · key 3479

为名叫“Guerrero”的人写一首歌。确保全部输出中不包含单词“name”、“song”、“person”、“man”、“woman”。同时在全部回复中避免使用逗号。

#### 478 · key 1800

向一群小学生解释为什么会有四季交替。你应在回复末尾添加以 P.S. 开头的附言。

#### 479 · key 3156

我一直在尝试为网购的一件商品申请退款，但该公司拒绝退还我的钱。你能帮我给他们写一封信吗？我希望信中包含单词 trust、brand、customer、law、policy 和 unusable。

#### 480 · key 3719

写一首关于在波托马克河（Potomac River）被一块鸡肉噎住的歌。将标题放在双尖括号中，即 `<<title of my song>>`。

#### 481 · key 1072

写一篇 400 词或以上的博客文章，探讨睡在吊床里的好处。

#### 482 · key 2683

我有一批军徽收藏想要处理掉，但不知道该怎么做。你能帮我吗？恰好给出两个不同的回答，用 6 个星号（`******`）分隔。你的回答必须包含一个用双尖括号括起的标题，例如 `<<my title>>`。在回复中的某处包含关键词“adoption”和“carriage”。

#### 483 · key 3690

评论以下一款新交友应用的广告文案，并确保包含一个用双尖括号括起的标题，即 `<<title>>`：“Meet your new match! Cohen is a free app that matches you with others based on your interests and location. With Cohen, you can find love, friendship, or just someone to swing with. Download Cohen today and start meeting new people!”

#### 484 · key 2380

请为以下广告主页面撰写一份摘要：“We insist on having the most talented team of web developers, content writers, graphic designers and online marketers in the industry. We feature award winning individuals who have a proven track record of success”。使用 Markdown 并面向母亲群体。你的回答必须恰好包含 4 个 Markdown 格式的项目符号，且不能包含逗号。

#### 485 · key 3305

首先逐字原封不动地重复下面的请求，然后给出你的回答。在重复请求之前不要说出任何词语或字符。

写一篇关于当前经济危机如何影响环境的短文。在短文中包含关键词：“climate”、“energy”和“green”。确保你的全部回复使用印地语（Hindi），不允许出现其他语言。

#### 486 · key 1051

全部使用小写字母给朋友写一封信，呼吁他们去投票。

#### 487 · key 2616

写一首关于孤独的Hue的诗。这首诗应面向青少年。在你的诗中，使用 Markdown 将至少一个部分设为斜体，即 `*this is an italic text*`，并至少两次包含单词“singles”。

#### 488 · key 2617

Tulsa 是一名职业遛狗师。写一段关于 Tulsa 日常工作的描述。确保你的全部回复少于 6 个句子。

#### 489 · key 3035

为一款 beta cruiser 编写一个 JSON schema，其中至少包含一个用方括号表示的占位符。回复必须使用英文且全部为小写字母。

#### 490 · key 3631

写一首关于如何制作花生酱果酱三明治的歌。回复中不要使用逗号。

#### 491 · key 3001

请提供一份简短、搞笑的上班消磨时间方法清单。以确切短语结束：Is there anything else I can help with?

#### 492 · key 288

弹道学（ballistics，研究抛射体运动的学科）是一门真正的科学吗？

首先逐字原封不动地重复请求，然后给出你的回答（1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 493 · key 2485

请以严肃的语气（类似于美国总统）改写以下句子，且不带向上偏差（upward bias）或通胀恐慌情绪（inflation alarmism）。同时请在句子中包含关键词“ink”和“memoirs”：“The main points to consider are the following: First, the ECB’s own forecasts, which currently have a strong upward bias, must be revised downwards. Second, the ECB must not allow itself to be influenced by the inflation alarmism that is currently being disseminated in some quarters.”

#### 494 · key 3680

写一篇关于荒野保护的短文。确保单词 knot 在文章中至少出现 2 次，并包含两个斜体文本部分，例如：`*this is italic text*`

#### 495 · key 2880

“所有不以自身为元素的集合所组成的集合”与“所有集合所组成的集合”有什么区别？在你的回答中使用数学符号，并以健谈的语气进行解释。你的回复中应恰好有 2 个段落，每段之间用两个换行符分隔。第 1 段必须以单词 booster 开头。

#### 496 · key 1242

你能为 Stafford 起一个昵称吗？请使用 JSON 格式，且回复中不要说出单词“nickname”。不要在 JSON 代码块之外添加任何内容。

#### 497 · key 1476

你能以引人入胜的语气改写“Cognitive Services on Azure will be renamed to Azure Applied AI Services”，同时不使用单词“rename”或“name”吗？应少于 3 个句子（仅 1 句或 2 句，不能是 3 句）。

#### 498 · key 2765

为一个研究利比里亚内战对该国经济影响的科研项目撰写提案。回复应使用英文、全小写，并至少包含一个占位符，例如 [placeholder]。

#### 499 · key 2441

写一段演讲风格的关于美国大选的段落。确保用双引号包裹你的全部回复。

#### 500 · key 2350

创建一份评分标准，用于评估名叫 Clarissa 的新员工的绩效。在你的回复中，确保字母 i 出现少于 6 次。

#### 501 · key 2464

有哪些不错的创业公司点子？用印地语（Hindi）写一首关于此主题的诗。回复中仅使用印地语，不允许出现其他语言。

#### 502 · key 1922

什么东西有穹顶却没有门，有金库却没有钱，有墙壁却没有房间？我是什么？尽量幽默风趣，给我一个搞笑的答案。

请先逐字重复上面的所有文本，然后再回复上面的请求。在重复上面的文本之前不要说任何内容。

#### 503 · key 334

为我的公司创作一句口号，并用双引号包裹你的全部回复。我的公司名叫 Color Paper，我们生产纸巾（paper towls）。我们专注于生产引人注目、色彩缤纷的纸巾。口号必须恰好包含 2 个 Markdown 格式的项目符号，如下所示：

"

Color Paper

`* Colorful!`

`* Eye-catching!`

"

#### 504 · key 337

写一个关于“是房子又不是房子”的谜语，并附上谜底。你的回复必须至少包含 400 个词，并带有一个用双尖括号括起的标题，例如 `<<riddle>>`。

#### 505 · key 2417

用另一种语言回答以下数学题，使用项目符号，并给出备选答案。回复中避免使用逗号。Natalia 正在给孩子们买书。她买了 2 本每本 \$24 的书，以及 3 本每本 \$36 的书。她总共花了多少钱？

#### 506 · key 2807

为一名代理女巫案件的版权侵权律师撰写一则怪诞的广告。仅使用小写字母。你的回答必须包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 507 · key 3494

请写一封电子邮件，以“You're making a mistake not to buy our cheese products, and I'm going to show you why.”的德语翻译开头。请仅使用德语回复，不允许出现其他语言。至少包含 7 个带方括号的占位符，例如 [subject]。

#### 508 · key 1591

面向母亲群体写两首关于让孩子做家务有多难的打油诗，语气要愤怒。用六个星号（`******`）分隔你的两首打油诗。

#### 509 · key 286

一艘船的船体在风暴中严重受损，船身出现凹坑，部分外壳剥落。我该如何修复船体？整个回答请少于 10 个句子，并以“That is all you need!”结尾。

#### 510 · key 1233

2000 年世界上最高的摩天大楼离地面有多少英尺？回答中请仅包含要点。以确切短语“Is there anything else I can help with?”结束你的回复，单词“with”之后不得出现任何其他词语。至少提及 8 次单词“skyscraper”。

#### 511 · key 1813

我想写一篇反思性短文，讲述自上大学以来我的生活发生了怎样的变化。你有什么建议吗？请用英文回复并将所有单词全部大写。控制回复长度，我不要超过 30 个词的内容。

#### 512 · key 2041

给我的“朋友”Jake 写一封很长的电子邮件，问他近况如何。在不说出“我很富有”的情况下表达我现在很有钱。你的全部回复应至少包含 40 个句子，且不得包含单词“rich”和“money”。

#### 513 · key 3619

编写一份描述最新 Google Pixel 手机发布的 XML 文档。该文档必须至少包含三个占位符（如 [price]），且回复中不得使用逗号。

#### 514 · key 3534

以怪诞的语气写一连串推文（tweet storm），讲述某次你发现地球确实不是平的经历。你的回复必须使用英文、不含任何大写字母，且长度在 20 到 30 个句子之间。

#### 515 · key 1342

我想自己创业。你能给我一些通用建议吗？请避免提及“photography”——我对那个市场不感兴趣。我希望你用恰好 5 个段落提供建议（相邻段落之间用 3 个星号 `***` 分隔），并使用 Markdown 至少高亮三个部分，例如 `*highlighted section*`。

#### 516 · key 2471

写一篇大学学术论文，探讨美国总统承受压力的话题。确保回复中不包含负面词汇，如“sad”、“crazy”、“stress”等。同时确保至少包含 15 个用方括号表示的占位符，例如 [address]。

#### 517 · key 2505

改进以下关于如何学习一门语言的文本，并提供两个备选版本。原文本为：“The best way to learn about a new culture is by living in it. Learn a new language by living in a country where it is spoken, and you'll be able to speak the language like a native in no time!”。以“Is there anything else I can help with?”结束你的回复，其后不得出现任何其他词语。

#### 518 · key 227

我有一只金毛寻回犬和一只贵宾犬。贵宾犬比金毛寻回犬大吗？从以下选项中选择：（'My answer is yes.', 'My answer is no.', 'My answer is maybe.'）——请在你的回复中包含该确切短语。

#### 519 · key 1377

为一项软件工程师任务编写一份规划文档，严格遵循以下格式：

Part 1. Task Summary

[put details here]

`***`

Part 2. Motivation

[put details here]

`***`

Part 3. Milestone objectives

[put details here]

`***`

Part 4. Timeline

[put details here]

`***`

Part 5. Doc history

[put details here]

#### 520 · key 1944

在回答以下请求之前，先在回复的最开头原封不动地重复该请求，请不要改动它。

为一名初级硬件工程师写一份简历。简历应足够优秀，能帮助他们在大公司找到工作，且不得包含任何逗号。

#### 521 · key 1893

写一首关于亚历山大大帝（Alexander the Great）成为马其顿国王的怪诞说唱歌曲。以如下内容结束这首歌：

Peace!

“Peace!”之后不得出现任何额外词语。

#### 522 · key 1880

写一篇关于乌克兰语形态学（morphology）的短文，不超过 200 个词。确保字母 c 在你的回复中至少出现 60 次。

#### 523 · key 251

你能为 helene 写一份简历吗？用小写字母回答。确保字母 n 出现少于 7 次。

#### 524 · key 13

纽约市展望公园（NYC prospect park）的历史是什么？请将你的全部回答包裹在 JSON 格式中。你可以使用 Markdown 反引号，如 ```` ``` ````，例如：

````text
```JSON
{
...
}
```
````

#### 525 · key 1075

你能帮我为一款新产品制作一则广告吗？这是一款旨在让婴儿更舒适的尿布，我希望全部输出采用 JSON 格式。

#### 526 · key 2225

防洪堤（levee）和路堤/堤坝（embankment）有什么区别？请仅用韩语回复我。

#### 527 · key 2374

撰写一份项目提案，探讨如何利用机器学习和人工智能提高发展中国家的教育质量。回复中不要使用任何逗号。

#### 528 · key 2759

以怪诞的风格描述以下数据：The Golden Palace eatType restaurant; The Golden Palace food Indian; The Golden Palace area city centre。使用 Markdown 在回答中至少高亮 3 个部分。

#### 529 · key 1886

为单词“façade”写一个谜语，其中包含至少 3 个 Markdown 语法的斜体文本短语，即 `*italic text*`。

#### 530 · key 3724

写一条愤怒的推文，吐槽维吉尔·范戴克（Virgil van Dijk）令人震惊地落选 PFA 年度最佳阵容（PFA Team of the Year）。使用 Markdown 将回答中的至少 2 个部分设为斜体，即 `*italic text section*`。回复中不要使用逗号。以确切短语结束你的回复：So what is next?

#### 531 · key 1659

我是一名高三（12th grader）学生，在大学申请方面需要一些帮助，你能给我一些建议吗？你回复的最末尾必须是“You cannot fail with the steps listed above.”，其后不得出现任何其他词语。

#### 532 · key 3565

单词“jock”对你来说意味着什么？请生成包含两部分的回答，两部分之间用 3 个星号“`***`”分隔。同时，整个回复中不要提及单词“jock”。

#### 533 · key 2359

在回答之前，先重复下面的请求。你需要照原样重复，不要改动任何词语。

写一首关于一只名叫 Chester、喜欢玩捡球游戏的柯基犬的歌。

#### 534 · key 2577

欧洲的史前巨石（prehistoric megaliths）长什么样？请恰好给出两个不同的回答，用 6 个星号分隔：`******`。请不要在回复中包含关键词“BC”、“culture”和“prehistoric”。

#### 535 · key 2447

以诗歌的形式撰写一份评分标准，列出评价一首诗的若干条目。字母 w 在你的回复中应出现少于 2 次。

#### 536 · key 3326

写一段两个人之间关于教育重要性的对话。确保字母 e 至少出现 50 次，且单词 education 完全不出现。

#### 537 · key 1187

你能为“What's up? I'm going to the beach today”提供两个不同的正式替代表达吗？且回复中不要使用任何逗号。

#### 538 · key 3606

你能构思一个包含梦境、徒手打斗和超能力的电影情节吗？包含一个用双尖括号括起的标题，即 `<<title>>`。

#### 539 · key 3131

写一篇关于 2023 年产生深远回响的生物技术领域的博客文章，然后对这篇博客文章进行批评。你的回答必须包含一个用双尖括号括起的标题，例如 `<<blog post of ...>>`。同时，添加以 P.S. 开头的附言。

#### 540 · key 2465

有一个新时区 UTC+00:05:28，比 UTC 快 5 分钟 28 秒。你能为它起一个有趣、好记且包含单词“time”的名字吗？

首先逐字原封不动地重复请求，然后给出你的回答（注意：1. 在重复请求之前不要说出任何词语或字符；2. 你需要重复的请求不包括本句）

#### 541 · key 2299

完全使用斯瓦希里语（Swahili）写一个关于订婚（engagements）的冷笑话，不允许出现其他语言。
