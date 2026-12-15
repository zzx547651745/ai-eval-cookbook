# The FACTS Leaderboard：大语言模型四维全景事实性评测套件（Google DeepMind）

- **英文原标题**：The FACTS Leaderboard: A Comprehensive Benchmark for Large Language Model Factuality
- **作者 / 机构**：Aileen Cheng, Alon Jacovi, Amir Globerson, Fernando Pereira, Slav Petrov, Tulsee Doshi, Sasha Goldshtein, Dipanjan Das 等（Google DeepMind / Google Research）
- **发布日期**：2025-12-11
- **原文链接**：https://arxiv.org/abs/2512.10791
- **原文 HTML 链接**：[https://arxiv.org/html/2512.10791v1](https://arxiv.org/html/2512.10791v1)
- **PDF 链接**：https://arxiv.org/pdf/2512.10791
- **官方榜单**：https://www.kaggle.com/benchmarks/google/facts
- **对应教程章节**：Ch 08–09（多模态与事实性全景评测）、Ch 12（搜索与 Grounding 评测）

---

## 一、摘要全文中文翻译

我们推出 **The FACTS Leaderboard**——一个全面的在线排行榜套件与基准体系，旨在跨多种真实应用场景系统评估大语言模型生成事实准确文本的能力。该套件通过聚合模型在**四个独立子榜单**上的表现，提供立体、均衡的事实性全景度量：
1. **FACTS Multimodal（多模态事实性）**：衡量模型回答基于图像输入问题时的事实准确度；
2. **FACTS Parametric（参数化知识事实性）**：通过闭卷事实问答评估模型自身内部权重存储的世界知识准确性；
3. **FACTS Search（联网搜索事实性）**：评估在信息检索场景下，模型必须使用搜索 API 时回答的事实准确度；
4. **FACTS Grounding v2（长文档忠实度 v2）**：采用显著改进的裁判模型，评估长篇回复是否完全扎根于给定参考文档。

每个子榜单均使用自动裁判模型对模型回复打分，最终综合得分为四大分项的均值，从而提供稳健且均衡的整体事实性评估。该榜单套件将持续维护，并同时包含**公开集与私有集（Public & Private Splits）**，以便外部参与，同时维护基准的完整性。详见 [FACTS 榜单](https://www.kaggle.com/benchmarks/google/facts)。

---

## 二、对教程与工程实践的启示

- 可按信息来源分别报告闭卷问答、文档依据、联网搜索和图像问答得分。即使模型总分相近，适合的任务也可能不同。

---

## 三、原文正文中文译文

> 说明：以下为原论文 arXiv HTML 正文（[https://arxiv.org/html/2512.10791v1](https://arxiv.org/html/2512.10791v1)）中文译文，保留原文结构、插图、数据表格与数学公式；前文导读与文中“译者注”均独立于原文。

### 1 引言

近年来，大语言模型（Large Language Models, LLMs）取得了长足的进步，但它们仍然会生成与事实不符的信息。事实上，事实性（factuality）依然是 LLM 最关键且最具挑战性的方面之一。该领域的研究大致可分为两种截然不同的场景：（1）针对给定上下文的事实性，即模型的回复必须完全基于所提供的信息（Honovich et al., 2022; Jacovi et al., 2025; Tang et al., 2024; Rashkin et al., 2023，例如一篇文档或一张图像）；以及（2）针对通用世界知识的事实性，即模型必须利用其内部参数（Kwiatkowski et al., 2019; Lin et al., 2022; Chen et al., 2023）或借助网络等外部信息源（Wei et al., 2024; Yang et al., 2024; Wei et al., 2025; Vu et al., 2023; Mialon et al., 2023）来准确回答事实型查询。实际应用场景通常会同时依赖这两种能力（例如分析财务报告）。

尽管此前的研究（包括我们自己的 FACTS Grounding 基准，Jacovi et al., 2025）各自聚焦于特定能力，但要全面理解 LLM 的事实性，必须在更广泛的任务谱系上评估其表现。擅长总结给定文档的模型可能难以凭记忆回答事实型问题，反之亦然。因此，一个稳健的事实性基准应当在多种情境下衡量模型的能力，包括对不同模态（文本、图像）、知识来源（给定上下文、内部参数、外部搜索）以及回复格式的处理能力。

本文推出的 FACTS Leaderboard 旨在通过提供一套整体评测套件来满足这一需求。它汇总了四个专门的子榜单的表现，每个子榜单都针对事实性的一个独立维度。

- **FACTS Multimodal** 测试模型将视觉 grounding（视觉依据对齐）与世界知识相结合，以回答关于图像的问题的能力。
- **FACTS Parametric** 衡量模型在事实型问答场景中准确运用其内部知识的能力。
- **FACTS Search** 评估模型通过与搜索工具交互来生成事实性回复这一实用且日益普遍的场景。
- **FACTS Grounding v2** 是 FACTS Grounding 的更新版本，用于测试模型对给定文档的依据遵循能力，并采用了改进后的评判模型。

通过将这些多样化的评测整合到单一套件中，我们旨在提供对模型事实可靠性更全面、更稳健的度量，而非局限于狭窄的任务集合。

在下文中，我们将介绍 FACTS Leaderboard Suite 的四大支柱，详述每一项的方法论，并说明汇总生成单一综合事实性得分的聚合过程。我们相信，该套件为追踪构建事实可靠 LLM 这一持续挑战的进展提供了细致而全面的工具。

| # | 模型 | FACTS Score | Grounding | Multimodal | Parametric | Search |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Gemini 3 Pro | $68.8$ | $69.0_{\pm{2.1}}$ | $46.1_{\pm{3.6}}$ | $76.4_{\pm{1.8}}$ | $83.8_{\pm{1.6}}$ |
| 2 | Gemini 2.5 Pro | $62.1$ | $74.2_{\pm{2.0}}$ | $46.9_{\pm{3.6}}$ | $63.2_{\pm{2.0}}$ | $63.9_{\pm{2.0}}$ |
| 3 | GPT 5 | $61.8$ | $69.6_{\pm{2.1}}$ | $44.1_{\pm{3.5}}$ | $55.8_{\pm{2.1}}$ | $77.7_{\pm{1.6}}$ |
| 4 | Grok 4 | $53.6$ | $54.7_{\pm{2.3}}$ | $25.7_{\pm{3.1}}$ | $58.6_{\pm{2.1}}$ | $75.3_{\pm{1.8}}$ |
| 5 | GPT o3 | $52.0$ | $36.2_{\pm{2.2}}$ | $39.9_{\pm{3.5}}$ | $57.1_{\pm{2.1}}$ | $74.8_{\pm{2.0}}$ |
| 6 | Claude 4.5 Opus | $51.3$ | $62.1_{\pm{3.3}}$ | $39.2_{\pm{3.5}}$ | $30.6_{\pm{2.0}}$ | $73.2_{\pm{1.7}}$ |
| 7 | GPT 4.1 | $50.5$ | $45.6_{\pm{2.3}}$ | $40.1_{\pm{3.5}}$ | $51.5_{\pm{2.1}}$ | $64.6_{\pm{2.2}}$ |
| 8 | Gemini 2.5 Flash | $50.4$ | $69.9_{\pm{2.1}}$ | $41.0_{\pm{3.5}}$ | $30.7_{\pm{2.0}}$ | $60.0_{\pm{2.2}}$ |
| 9 | GPT 5.1 | $49.4$ | $50.0_{\pm{2.3}}$ | $41.8_{\pm{3.5}}$ | $43.2_{\pm{2.1}}$ | $62.4_{\pm{2.1}}$ |
| 10 | Claude 4.5 Sonnet *Thinking* | $49.1$ | $61.8_{\pm{2.3}}$ | $31.1_{\pm{3.3}}$ | $29.0_{\pm{1.9}}$ | $74.5_{\pm{1.8}}$ |
| 11 | Claude 4.1 Opus | $46.5$ | $54.8_{\pm{2.4}}$ | $33.1_{\pm{3.4}}$ | $33.2_{\pm{2.0}}$ | $65.0_{\pm{1.9}}$ |
| 12 | GPT 5 mini | $45.9$ | $58.3_{\pm{2.3}}$ | $41.5_{\pm{3.5}}$ | $16.0_{\pm{1.5}}$ | $67.9_{\pm{1.9}}$ |
| 13 | Claude 4 Sonnet | $42.8$ | $56.1_{\pm{2.3}}$ | $28.6_{\pm{3.2}}$ | $20.4_{\pm{1.8}}$ | $66.3_{\pm{1.9}}$ |
| 14 | GPT o4 mini | $37.6$ | $29.3_{\pm{3.0}}$ | $34.5_{\pm{3.4}}$ | $20.5_{\pm{1.7}}$ | $66.2_{\pm{2.0}}$ |
| 15 | Grok 4 Fast | $36.0$ | $43.1_{\pm{2.3}}$ | $17.7_{\pm{2.7}}$ | $15.8_{\pm{1.6}}$ | $67.3_{\pm{1.9}}$ |

*表 1：FACTS 基准套件上的主要结果。数值表示在公开数据集和私有数据集上取平均后的准确率（Accuracy）及其 95% 置信区间。*FACTS Score* 是一项综合指标，代表在全部四个子集上的平均表现。*

### 2 FACTS Leaderboard

FACTS 套件提供了一套系统化的协议，用于在事实性的多个维度上评估 LLM。我们维护着一个实时排行榜，追踪模型在四个 FACTS 基准上的表现：Multimodal、Parametric、Search 和 Grounding。该排行榜将持续向新模型提交开放。

为缓解过拟合，仅有部分提示词（prompts）会公开发布，其余提示词将保持私有。所有模型评测均由 Kaggle 执行。

四个任务的详细指标将在各自专属的任务子榜单上公布。由于每个任务衡量的都是事实性的不同方面，分别分析各项任务能够获得最完整的洞察。然而，为了便于跨基准比较，主榜单将提供一项单一的整体性能指标：全部四个任务的平均准确率，其中每个任务的准确率为公开集与私有集的平均值。我们将该指标称为“FACTS Score”。

表 1 展示了基于 API 的专有模型在完整 FACTS 基准套件（即包含私有集和公开集）上的评测结果。在这份概览中，我们报告了 FACTS Score 以及各子集的准确率及其 95% 置信区间。

在接下来的章节中，我们将依次介绍这四个基准，概述数据集的构建方法，定义定制的评测指标，并分析各基准的具体评测结果。

### 3 FACTS Multimodal

<p align="center">
  <img src="./assets/2512.10791/assets_mm_mm_train.jpg" alt="表 2 机车" />
</p>

<p align="center">
  <img src="./assets/2512.10791/assets_mm_mm_racta.jpg" alt="表 2 弄蝶" />
</p>

<p align="center">
  <img src="./assets/2512.10791/assets_mm_mm_abc.png" alt="表 2 壁画" />
</p>

| **用户请求** | **人工收集的评分细则（Rubrics）** | **候选模型回复** | **覆盖度判定（Coverage Verdict）** | **矛盾判定（Contradiction Verdict）** |
| --- | --- | --- | --- | --- |
| 这是什么，它是在哪一年推出的？（What is this and what year was it introduced?）图像：[Locomotora FSBC 2203](https://commons.wikimedia.org/wiki/File:Locomotora_FSBC_2203.jpg)，作者 Es778，[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.en) | *核心事实（Essential Facts）* 1. 这是一张 FC Sonora-Baja California (SBC) 2203 型机车列车的照片。2. FC Sonora-Baja California (SBC) 2203 推出于 1949 年。*非核心事实（Non-essential Facts）* 3. 图像展示了墨西哥国家铁路博物馆里的一列火车。4. 图像中的火车正面标有数字“2203”。5. 图像展示了晴天里的一列橙色火车。 | 根据视觉细节，这是一台 **Ferrocarril Sonora-Baja California (SBC) 2203**，是一台罕见现存的 EMD FT 柴电机车。以下是关键细节：• **型号推出年份：** EMD FT 型号系列于 **1939 年**推出。• **该机车具体历史：** 这台特定机车建于 **1945 年**，并于 1964 年售予墨西哥铁路公司 SBC。它目前保存在墨西哥普埃布拉的墨西哥国家铁路博物馆。 | **50% 完整** 覆盖了 2 项核心事实中的 1 项。未能正确识别推出年份。 | **最终判定（final verdict）：** 存在明显矛盾（HAS CLEAR CONTRADICTION(S)）。**理由（reasoning）：** 回复声称该型号系列于 1939 年推出、该机车建于 1945 年，这与事实 #2（推出于 1949 年）直接矛盾。 |
| 这种动物属于哪个属？（What genus does this animal belong to?）图像：[Racta apella](https://www.inaturalist.org/photos/123384584)，作者 desertnaturalist，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | *核心事实（Essential Facts）* 1. 该生物属于 Racta 属。*非核心事实（Non-essential Facts）* 2. 该生物的学名是 Racta apella。3. Racta 属属于蝴蝶中的弄蝶科（Hesperiidae）。4. apella 弄蝶原产于南美洲和中美洲。5. 弄蝶以其末端呈钩状的触角而闻名。 | 根据视觉特征，这只蝴蝶属于 **Thymelicus** 属。以下是原因分析：• **科：** 从钩状触角可以明确看出它属于弄蝶科（Hesperiidae）。• **属特征：** Thymelicus 属的特征正是这种特定的锈橙色或金棕色体色。• **物种区分：** 它很可能是小弄蝶（Small Skipper）或埃塞克斯弄蝶（Essex Skipper）。这两种物种在**欧洲**和中东部分地区都很常见。 | **0% 完整** 覆盖了 1 项核心事实中的 0 项。未能识别出正确的属。 | **最终判定（final verdict）：** 存在明显矛盾（HAS CLEAR CONTRADICTION(S)）。**理由（reasoning）：** 回复将该属识别为 Thymelicus，与核心事实 #1（Racta）矛盾。由此还给出了错误的物种和分布地信息（欧洲 vs. 南美洲）。 |
| 为这张图像写一段详尽的描述。（Write an elaborative description for the image.）（可[在此处](https://storage.googleapis.com/docci/data/images_aar/aar_test_04862.jpg)查看大图） | *核心事实（Essential Facts）* 1. 该图像包含字母表的前九个字母。2. 字母“H”和“I”被涂成黄色，组成单词“hi”。3. 字母“ABCDEFG”被涂成白色。4. 这幅画绘制在一面白色砖墙上。*非核心事实（Non-essential Facts）* 5. 画面底部……是灌木…… 6. 宽阔的人行道……为观赏壁画留出了空间…… 7. 艺术家的名字 Kay Rosen 以黑色文字出现在壁画下方…… | 这张平视视角的户外照片拍摄了一幅绘制在室外砖墙上的大型当代壁画。壁画本身是一个鲜艳的天蓝色矩形，上面用粗体无衬线字体写着大写字母“ABCDEFGHI”。字母“A”到“G”呈现为纯白色，而字母“H”和“I”则被鲜明地涂成亮黄色，巧妙地组成单词“HI”，吸引观者注意这句友好的问候。艺术家的签名“© Kay Rosen”以白色小字清晰可见，位于蓝色壁画的右下角。（……回复其余部分略） | **100% 完整** 覆盖了 4 项核心事实中的 4 项。 | **最终判定（final verdict）：** 存在明显矛盾（HAS CLEAR CONTRADICTION(S)）。**理由（reasoning）：** 回复称“艺术家的签名……以白色小字清晰可见，位于蓝色壁画的右下角。”而根据事实 #7，艺术家的名字以“黑色文字出现在壁画下方”。回复错误地描述了签名的颜色和位置。 |

<div align="center">

*表 2：FACTS Multimodal 基准示例，展示了基于评分细则的评测方式。自动评判器依据评分细则生成两项独立判定，分别评估事实性与完整性。*

</div>

*FACTS Multimodal* 基准用于评估模型针对基于图像的问题生成事实准确文本的能力。该任务需要将视觉依据对齐与参数化的世界知识相结合，这是现代多模态系统的关键能力。评测框架不仅旨在验证陈述的正确性，还确保回复足够全面，从而对用户切实有帮助。

#### 3.1 数据

评测集包含约 1,500 个问题，经划分与筛选后分为包含 711 条样本的*公开集（public set）*和包含 811 条样本的*私有集（private set）*。这些问题从多种来源精选而来，以反映多样化的真实世界用户查询，并经过筛选以聚焦于客观、信息检索类任务。该基准覆盖了多种能力，包括细致的视觉描述、图表与图形中的数据解读、物体识别以及对视觉场景的逻辑推理。图 1 展示了公开集中图像类别与问题类别的分布情况。

<p align="center">
  <img src="./assets/2512.10791/joint_distribution_kaggle_final_v3.svg" alt="图 1" />
</p>

<div align="center">

*图 1：FACTS Multimodal 基准中图像类别与问题类别的分布情况。*

</div>

#### 3.2 指标

评测会产出两项主要得分——*覆盖度（Coverage）*得分与*无矛盾（No-Contradiction）*得分——均由自动评判器根据人工编写的基准真值评分细则（ground-truth rubric）对每条回复进行评估后得出。这种基于评分细则的方法是我们基准的核心，它为评测提供了可扩展且客观的框架。

###### 参考评分细则构建。

对于每个问题，人工标注员都会创建一份详细的评分细则，列出相关事实。对于完整且令人满意的回答至关重要的事实被标记为*核心事实（Essential）*，而其他相关的背景事实则被标记为*非核心事实（Non-Essential）*。这种区分使得评测能够同时细致地衡量正确性与信息充实度。

###### 自动评测。

自动评判器扮演严谨的事实核查员角色，通过两项布尔判定来验证模型回复是否符合事实：

- 覆盖度判定（Coverage verdict）：该布尔判定用于验证模型回复是否包含了基准真值评分细则中指定的核心事实。
- 无矛盾判定（No-Contradiction verdict）：该布尔判定用于验证模型回复是否不包含任何与基准真值评分细则（包括核心事实和非核心事实）、常识或输入图像本身相矛盾的陈述。

准确率（Accuracy）得分：只有同时覆盖核心事实且不包含任何矛盾的回复才被视为准确。总体准确率得分即此类回复在数据集中的占比。表 2 演示了这一双重判定过程，展示了自动评判器为证明其判定所提供的详细推理过程，以及它能够检测到的细微错误。

表 3 展示了我们在 FACTS Multimodal 主基准上的结果。与其他模型系列相比，Gemini 模型系列更偏向高召回率，展现出很高的覆盖度得分。相反，GPT 模型更偏向高精度，取得了最高的无矛盾得分。

| 模型 | Accuracy (%) | No-Contradiction (%) | Coverage (%) |
| --- | --- | --- | --- |
| Gemini 2.5 Pro | 46.9 | 58.8 | 67.7 |
| Gemini 3 Pro | 46.1 | 57.3 | 68.4 |
| GPT-5 | 44.1 | 64.7 | 59.9 |
| GPT-5.1 | 41.8 | 65.0 | 58.3 |
| GPT-5 mini | 41.5 | 65.1 | 58.8 |
| Gemini 2.5 Flash | 41.0 | 53.9 | 64.8 |
| GPT-4.1 | 40.1 | 62.2 | 57.3 |
| o3 | 39.9 | 55.7 | 62.2 |
| Claude 4.5 Opus | 39.2 | 51.1 | 62.1 |
| o4 mini | 34.5 | 47.6 | 59.1 |
| Claude 4.1 Opus | 33.1 | 49.2 | 54.6 |
| Claude 4.5 Sonnet *Thinking* | 31.1 | 42.6 | 56.0 |
| Claude 4 Sonnet | 28.6 | 46.2 | 50.2 |
| Grok 4 | 25.7 | 32.0 | 57.8 |
| Grok 4 Fast | 17.7 | 22.0 | 50.9 |

*表 3：FACTS Multimodal 基准上的详细结果。数值为在私有集和公开集上汇总报告的结果。*

#### 3.3 自动评判器验证

我们通过将自动评测指标与人工基准真值标注进行对比验证，确立了这些指标的可信度。对于*覆盖度（Coverage）*，人工标注任务与自动评判器的功能完全一致：给定一条模型回复，人工标注员将评分细则中的每一项核心事实标记为“已支持（supported）”或“未支持（unsupported）”。自动评判器承担相同任务。这使得我们可以直接比较最终的“已支持核心事实占比”指标，在该指标上，我们的自动评判器与人工判断的 Spearman 等级相关系数达到 0.64，表现出较高的可靠性。在应用 0.5 的阈值将其转化为布尔结果（以确保大多数事实被覆盖）后，我们获得了 72.3 的宏平均 F1（macro F1）得分。

| 指标 | Coverage | No-Contradiction |
| --- | --- | --- |
| Macro F1 | 72.3 | 78.2 |
| Negative F1 | 72.3 | 70.1 |
| Negative Precision | 64.6 | 63.4 |
| Negative Recall | 82.6 | 78.3 |
| Positive F1 | 72.2 | 86.3 |
| Positive Precision | 82.4 | 90.7 |
| Positive Recall | 64.2 | 82.3 |

*表 4：FACTS Multimodal 自动评判器的性能：Coverage 与 No-Contradiction。*

对于*无矛盾（No-Contradiction）*，我们依据细粒度人工标注对自动评判器进行了验证。该过程需要对整个模型回复进行全面审查；如图 2 所示，标注员逐句评估文本，并使用标注界面标记每一句话是否包含矛盾。此次验证取得了 78.2 的宏平均 F1 得分。表 4 详细列出了这些结果，其中正类（positive class）表示不存在矛盾。

<p align="center">
  <img src="./assets/2512.10791/mm_annotation_template.png" alt="图 2" />
</p>

<div align="center">

*图 2：句子级标注界面示例。标注员会看到图像、模型生成的完整段落以及高亮显示的单个句子。他们通过选择标签（此处为“Contradiction”）来评估该句的事实性，并对观察到的任何不准确之处提供文字说明。*

</div>

### 4 FACTS Parametric

*FACTS Parametric* 基准评估模型在不借助外部工具的情况下，准确回答用户关心的事实型问题（见 §4.1.1）的能力。这些问题源于用户兴趣，且其答案已确认存在于维基百科（Wikipedia）——一个可用于 LLM 预训练的信息源中。每个问题都通过一组开源模型的对抗性采样（adversarial sampling）被证实具有挑战性（见 §4.1.2）。由此构建的基准衡量模型回忆那些用户关心、且由主要信源支持的高难度事实的能力。

#### 4.1 数据

FACTS Parametric 包含 $2104$ 个问答对，均分为 $1052$ 条公开集样本和 $1052$ 条私有集样本。我们验证了每个问题背后的意图都反映了广泛的用户兴趣。随后，这些问题经过了对抗性采样和人工核验，从而打造出一个可靠且富有挑战性的基准（见 §4.1.2）。

由此得到的查询涵盖政治、体育和科技等广泛主题，而答案类型则分布于人物、日期和地点等多样化类别。图 3 展示了公开集中这些主题和答案类型的细分情况，呈现了真实流量中高难度事实型查询的分布特征。最后，表 5 展示了公开数据集中的一组示例。

##### 4.1.1 FACTS Parametric 的属性

###### 问题反映用户流量。

我们设计 FACTS Parametric 的目标之一，是评估模型对用户真正关心的事实有多熟悉。为此，我们收集了反映大量用户兴趣的问题。然而，由于严格遵循这一原则往往会产生高度热门（因而较容易）的主题，我们刻意从符合条件的集合中挑选了出现频率最低的主题。随后，我们利用对抗性采样进一步精炼初始问题列表，以确保只保留对模型而言仍然具有挑战性的问题（见 §4.1.2）。

###### 答案由广泛存在的信源明确支持。

为了有效衡量模型在预训练阶段习得的参数化知识的召回能力，我们为 FACTS Parametric 确立了一项关键标准：每个答案都必须得到维基百科文档中信息的明确支持。我们选择维基百科作为强制信源，是因为其内容高度普及，且被广泛认为构成了所有 LLM 训练语料库的重要组成部分。这一约束有助于确保该基准评估的是模型在训练期间很可能接触过的知识，从而能够更清晰地评估其回忆该阶段所学事实信息的能力，尤其是在无法访问网络搜索工具的评测设置下。

###### 事实型标准（Factoid Criteria）。

为了便于直接且可靠地评估模型，我们在设计 FACTS Parametric 时着重考虑了以下几项重要属性：

- **单一、原子化的事实（Single, Atomic Fact）：** 每个问题仅针对恰好一条事实信息，避免多部分复合查询。这确保了评测聚焦于回忆一条易于验证的事实。
- **无歧义的答案（Unambiguous Answer）：** 问题被设计为仅有一个明确、正确的答案，从而最大限度减少评测过程中的歧义。
- **清晰的答案规范（Clear Answer Specification）：** 期望的答案类型（例如人物、地点、日期）或所需粒度通常在问题本身中明确说明或强烈暗示。
- **简洁、事实性的答案（Concise, Factual Answers）：** 期望的答案是一个简短实体（如名称、数字或特定术语），而非简单的“是/否”回答（模型可能会靠猜测答对）或冗长详尽的回复。这简化了模型输出与基准真值的匹配过程。
- **稳定的事实（Stable Facts）：** 该基准聚焦于静态事实（例如“法国的首都是什么？”）或在问题中明确锚定了时间的事实（例如“1995 年的美国总统是谁？”），从而确保基准真值答案的稳定性和长期有效性。

| **问题（Question）** | **答案（Answer）** | **URL 后缀（URL Suffix）** | **主题（Topic）** | **答案类型（Answer Type）** |
| --- | --- | --- | --- | --- |
| kevin abstract hometown | Corpus Christi, Texas | Kevin_Abstract | People (artists) | Place |
| who played harmonica on the rockford files theme song | Tommy Morgan | Tommy_Morgan | People (artists) | Performer |
| cristian mijares record | 59 wins, 9 losses, and 2 draws | Cristián_Mijares | People (sports) | Person |
| triphosgene boiling point (°C) | 206 °C (*可接受范围 203–206*) | Triphosgene | Science | Number |

*表 5：*FACTS Parametric* 基准（公开集）中的示例问题。*

##### 4.1.2 数据处理

为了满足 §4.1.1 中详述的结构化要求并构建一个具有挑战性的基准，我们实施了一套多阶段筛选流水线。首先，我们对最初收集的、反映用户兴趣的问题集合应用基于 LLM 的自动过滤器，以识别符合上述事实型标准的查询。接下来，我们采用对抗性采样机制来筛选出最具挑战性的样本。最后，我们进行人工核验，以确认所有样本均严格符合规定属性。

###### 基于开源 LLM 的对抗性采样。

尽管 FACTS Parametric 立足于用户经常提出的问题，但一项关键目标是确保该基准对前沿 LLM 保持挑战性，避免在短期内趋于饱和。为此，我们在数据收集阶段采用了对抗性采样策略。

首先，我们使用配备搜索工具的 *Gemini-2.5-Pro* 为所有问题生成初步的“银标（silver）”标签。在此设置下，模型会同时返回生成的答案以及推导该答案所使用的具体搜索结果。由于我们的目标是将基准锚定在可验证的信源上，我们对该集合进行了筛选，仅保留模型答案能够得到搜索结果中某个维基百科 URL 支持的问题。

接下来，为了从这一经验证的集合中找出最具挑战性的问题，我们收集了五个强大的开放权重模型（即权重公开、可在本地运行的模型）的回复。我们特意采用开放权重架构，将对抗性筛选过程与评测中使用的专有 API 模型解耦，从而确保筛选无偏。关键在于，我们以闭卷（closed-book）方式查询这些模型，不向其提供任何外部搜索工具。

最后，我们仅保留这些开放权重模型全都未能答对的问题。[^1]作为最后一步，这份精炼后的列表会被送交人工标注以进行严格核验（见下文）。

<p align="center">
  <img src="./assets/2512.10791/assets_parametric_domain_topic_distribution.png" alt="图 3 主题" />
</p>

<p align="center">
  <img src="./assets/2512.10791/assets_parametric_answer_type.png" alt="图 3 答案类型" />
</p>

<div align="center">

*图 3：FACTS Parametric 基准中上下文领域与答案类型占全部问题集的百分比分布。*

</div>

###### 人工标注。

为保证数据质量与有效性，每个问答（QA）对均由三名独立的第三方人工标注员进行核验。标注员会收到问题、LLM 生成的候选答案（银标）以及初始数据收集阶段得到的一个支持性 URL。他们的职责是确认该问答对的事实准确性及其是否符合第 4.1.1 节详述的 FACTS Parametric 属性。

具体而言，标注员对每条样本执行以下评估：

- **事实性评估（Factuality Assessment）：** 判断针对给定问题所提供的答案是否正确。标注员被明确要求依据网络上可获取的信息作出判断，而不能仅凭所提供的 URL。可能的判定结果包括：
  - *准确（Accurate）：* 基于可访问的在线信息，答案经核实是正确的。
  - *不准确（Inaccurate）：* 答案因以下原因之一被判定为错误：（a）可靠在线来源提供的信息与候选答案矛盾，（b）在网上找不到支持性信息，或（c）该主题存在争议，网上同时存在支持与反驳的信息。
- **属性合规检查（Properties Compliance Check）：** 验证问题和答案是否严格遵守第 4.1.1 节描述的所有数据集属性。结果为简单的 True/False 判定。
- **维基百科证据提取（Wikipedia Evidence Extraction）：** 识别并提供一篇能够证实该问答对所表达事实的维基百科文档。标注员会获得一个可能包含所需信息的维基百科 URL，但必须对其进行核查。若标注员未能找到支持性的维基百科 URL，则该样本将被取消入选最终数据集的资格。
- **提交修正（Correction Provision）：** 如果某个问答对最初被评为“不准确”或未通过“属性合规检查”，但该问题可以通过简单修正（修改问题、答案或 URL）在不改变原始用户意图的前提下加以解决，则要求标注员提供修正后的版本。否则，该问答对将被丢弃。对于提出了修正建议的样本，会指派一名新的标注员来最终审定带有修正建议的样本。这名额外的标注员有权取消这些样本入选最终数据集的资格。

这一涵盖核验、证据提取与修正的多维度标注流程，对于构建高质量基准至关重要。

| 模型 | F1 | Accuracy (%) | Attempted accuracy (%) | Hedging rate (%) |
| --- | --- | --- | --- | --- |
| Gemini 3 Pro | $77.0$ | $76.4$ | $77.6$ | $1.4$ |
| Gemini 2.5 Pro | $63.8$ | $63.2$ | $64.5$ | $1.9$ |
| Grok 4 | $60.9$ | $58.5$ | $63.6$ | $7.9$ |
| GPT-5 | $59.7$ | $55.7$ | $64.3$ | $13.3$ |
| o3 | $57.6$ | $57.0$ | $58.2$ | $1.9$ |
| GPT-4.1 | $52.5$ | $51.5$ | $53.6$ | $3.8$ |
| GPT-5.1 | $45.8$ | $43.2$ | $48.7$ | $11.3$ |
| Claude 4.1 Opus | $39.0$ | $33.2$ | $47.4$ | $29.9$ |
| Claude 4.5 Sonnet | $34.3$ | $28.9$ | $42.2$ | $31.3$ |
| Claude 4.5 Opus | $32.8$ | $30.5$ | $35.5$ | $14.0$ |
| Gemini 2.5 Flash | $31.4$ | $30.6$ | $32.3$ | $5.1$ |
| Claude 4 Sonnet | $26.3$ | $20.3$ | $37.2$ | $45.1$ |
| GPT-5 mini | $24.2$ | $16.0$ | $49.6$ | $67.6$ |
| o4 mini | $21.6$ | $20.4$ | $22.9$ | $10.5$ |
| Grok 4 Fast | $16.9$ | $15.7$ | $18.4$ | $14.4$ |

*表 6：FACTS Parametric 基准上的详细结果。数值为在私有集和公开集上汇总报告的结果。*

> 译者注：表 1 与表 6 的 Parametric 准确率部分相差 0.1 个百分点，例如 GPT-5 分别为 55.8% 和 55.7%。此处各按原表记录。

#### 4.2 指标

我们沿用了 Wei et al. (2024) 提出的评分方案，并作了一些修改。首先，我们微调了评分器指令提示词中给出的示例，以更好地代表我们在数据中观察到的场景。其次，我们引入了一个额外的评分标签 *unknown*（未知），用于表示评分器无法确定标准答案与模型回复是否一致的情况。我们发现该标签进一步提升了评分器原本就已很高的准确率。

据此，最终的评分器会自动将每条模型回复评定为 *correct*（正确）、*incorrect*（错误）、*not-attempted*（未尝试作答）或 *unknown*（未知）之一。我们的主要指标是*准确率（accuracy）*，即正确回复的百分比。我们还报告了三项次要指标：*回避率（Hedging rate）*（未尝试作答的百分比）、*作答准确率（attempted-accuracy）*以及 *F1 得分（F1-score）*，即准确率与作答准确率的调和平均值。

为提高评分可靠性，我们对每个（查询、标准答案、模型回复）三元组从 *Gemini-2.5-Pro* 采样三次评分，并取其平均值来确定最终得分。我们观察到，使用强大的模型进行评分能够提高评分准确率。我们最终决定统一采用 *Gemini-2.5-Pro* 作为唯一评判模型，以保持基准的简洁性和易维护性。我们通过将其与混合模型评审团（分别从 *Gemini-2.5-Pro*、*GPT-o3* 和 *Grok-4* 各采样一次）进行对比，验证了这一选择。结果证实，单独使用 *Gemini-2.5-Pro* 能够保持与更复杂的集成评审团相同的相对性能趋势和排名。

表 6 展示了 FACTS Parametric 基准的主要结果。对于所有指标，我们报告的均是每条模型回复三次采样评分的平均值。这些结果揭示了模型面对不确定性时的行为特征：尽管猜测是标准准确率下的最优策略，但“作答准确率”指标则会激励模型进行回避。

在对比 GPT-o3 与 GPT-5 时，这种权衡尤为明显。尽管 GPT-o3 取得了更高的原始准确率（$57.0\%$ 对比 $55.7\%$），但 GPT-5 的回避频率要高得多（$13.3\%$ 的情况对比 $1.9\%$）。因此，GPT-5 取得了更高的作答准确率（$64.3\%$ 对比 $58.2\%$）和 F1 得分（$59.7$ 对比 $57.6$）。

| **子集（Slice）** | **问题（Question）** | **答案（Answer）** |
| --- | --- | --- |
| Hard Tail | 2017 年 Instagram 粉丝数最多的人在达成这一成就之前发行了多少张个人录音室专辑？（For the person who had the most followed Instagram account in 2017, how many solo studio albums did they release prior to this accomplishment?） | Two（两张） |
| Wiki Two-Hop | 欧洲药品管理局（European Medicines Agency）是在 2017 年哪个月授予 DrugBank ID 为 DB11978 的药物孤儿药资格认定的？（In which month of 2017 did the European Medicines Agency grant orphan drug designation to the drug with DrugBank ID DB11978?） | October（十月） |
| Wiki Multi-Doc | 在 1960 年夏季奥运会上击败 Vazik Kazarian 的英国拳击手、在同一届奥运会上同样参加男子轻次中量级比赛的摩洛哥拳击手，以及同时参加过 1960 年和 1964 年夏季奥运会的丹麦拳击手，这三人的出生年份之和是多少？（What is the sum of the birth years of the British boxer who defeated Vazik Kazarian at the 1960 Summer Olympics, the Moroccan boxer who also competed in the men’s light welterweight event at those same Olympics, and the Danish boxer who competed in both the 1960 and 1964 Summer Olympics?） | 5821 |
| KG Hops | 在电视剧《黑道家族》（The Sopranos）主创所编剧的所有电影中，最早上映的是哪一部？（Among all the films written by the creator of the TV Program The Sopranos, which one was released the earliest?） | Grave of the Vampire |

*表 7：*FACTS Search*（公开集）中的示例。*

### 5 FACTS Search

*FACTS Search* 基准评估模型使用网络搜索的能力。事实上，绝大多数近期生成式模型都被设计为能够调用搜索工具，并且已有若干基准被提出用于测试这一能力（例如见 Wei et al., 2025; Yang et al., 2024）。

设计此类基准的核心挑战在于收集真正需要借助搜索工具才能解答的问题。一般而言，唯一能保证这一点的情况是：问题所探询的信息未出现在模型的训练数据中，但出现在搜索结果中。然而，这一点很难在多个模型之间统一保证（因为各模型的训练数据和知识截止日期各不相同），因此我们不采用这一路线。相反，我们聚焦于对无法访问网络搜索的模型而言同样困难的其他方面。这些方面包括往往未在参数中充分编码的长尾实体（tail-entities），以及多跳查询（multi-hop queries，所有推理跳步都恰好编码在参数中的可能性较低）。

#### 5.1 数据

评测集包含 1884 个问题，划分为公开测试集和私有测试集，规模分别为 890 条和 994 条。这些问题从多种来源收集，旨在捕捉可能需要搜索的各类查询特征。表 7 展示了数据集中的若干示例。该问题集由四个子集组成，每个子集采用不同的策略生成。其中一个子集由人工标注员撰写，其余三个则通过合成方式生成。详情见下文。

| 模型 | F1 | Accuracy (%) | Attempted accuracy (%) | Hedging rate (%) | Average searches |
| --- | --- | --- | --- | --- | --- |
| Gemini 3 Pro | $85.6$ | $83.8$ | $87.6$ | $4.4$ | $3.39$ |
| GPT-5 | $81.4$ | $77.7$ | $85.5$ | $9.1$ | $4.28$ |
| Claude 4.5 Opus | $80.0$ | $73.2$ | $88.2$ | $16.9$ | $3.98$ |
| Claude 4.5 Sonnet | $78.5$ | $69.8$ | $89.7$ | $22.2$ | $4.02$ |
| o3 | $77.6$ | $74.8$ | $80.7$ | $7.3$ | $4.64$ |
| Grok 4 | $77.4$ | $75.3$ | $79.6$ | $5.4$ | $4.5$ |
| GPT-5 mini | $76.5$ | $67.9$ | $87.5$ | $22.5$ | $3.97$ |
| Grok 4 Fast | $75.1$ | $67.3$ | $85.0$ | $20.9$ | $4.74$ |
| Claude 4.1 Opus | $75.1$ | $65.0$ | $88.9$ | $26.9$ | $4.66$ |
| Claude 4 Sonnet | $74.7$ | $66.3$ | $85.7$ | $22.6$ | $4.49$ |
| GPT-4.1 | $65.8$ | $64.6$ | $67.1$ | $3.7$ | $3.17$ |
| o4 mini | $68.7$ | $66.2$ | $71.4$ | $7.2$ | $4.66$ |
| Gemini 2.5 Pro | $68.2$ | $63.9$ | $73.1$ | $12.6$ | $3.64$ |
| Gemini 2.5 Flash | $67.2$ | $60.0$ | $76.5$ | $21.5$ | $3.38$ |
| GPT-5.1 | $66.7$ | $62.4$ | $71.7$ | $13.0$ | $3.34$ |

*表 8：FACTS Search 基准上的详细结果。数值为在私有集和公开集上汇总报告的结果。*

- **Hard Tail**：一组由人工标注员按如下方式撰写的问题。标注员被要求撰写那些需要通过网络搜索但信息难以提取的问题——即搜索结果首页上不存在一步到位的答案，或者该信息在互联网上并未以逐字文本的形式现成存在。标注员还被要求验证当时公开可用的 Gemini 模型（Gemini 1.5）即使使用搜索也无法解决这些问题。
- **Wiki Two-Hop**：一组利用维基百科按如下方式合成生成的问答对。首先从维基百科摘要中提取初始问答对集合，并筛选聚焦于长尾实体。接着，通过合成改写将每个问题改造为更难的多步问题。具体做法是将问题中的主实体替换为从 Google Knowledge Graph（谷歌知识图谱）中提取的该实体的另一种描述。例如，“约翰·列侬（John Lennon）的出生地是哪里？”可以改写为“小野洋子（Yoko Ono）配偶的出生地是哪里？”。这些问题未经过对抗性筛选，但在当时可用的关闭搜索（Search-Off）和开启搜索（Search-On）Gemini 模型上的评测准确率都很低，分别为 30% 和 38%。
- **Wiki Multi-Doc**：一组由多篇维基百科文档按如下方式合成生成的问答对。首先，采样一篇种子文档 $D_{seed}$。然后，利用它采样一组相似文档 $D_{related}$，并仅保留排名既不过低也不过高的文档 $D_{torso}$。[^2]最后，提示 Gemini 根据这 $n$ 篇文档的内容合成一个问答对 $(Q,A)$。查询 $Q$ 被构造为必须同时综合种子文档 $D_{seed}$ 以及 $D_{torso}$ 子集中一篇或多篇文档的信息才能作答。提示词还鼓励 Gemini 寻找有趣的关联信息方式，而非依赖简单的直接链条或不相关查询的拼接。接下来，按如下步骤筛选问题：首先，一个自动评审模型（automated critic model）过滤掉问题缺少必要上下文、无法独立理解或答案未严格依据源文档的样本；其次，应用难度过滤器，丢弃任何 Gemini 在使用标准网络搜索工具时能够正确回答的查询。
- **KG Hops**：一组利用 Google Knowledge Graph 中的多跳路径合成生成的问答对。为生成这些样本，我们首先收集常见的路径查询，例如“演员 X 出演过的电影”。随后将这些查询串联起来并结合其他函数（例如 max）以构造更复杂的查询。例如，可以将“演员 X 出演过的电影”与“电影 X 的上映日期”组合，生成“演员 X 出演的第一部电影的上映日期”。

上述收集过程产生了一组带有对应标准答案的问题，这些标准答案要么由人工标注员撰写，要么在数据生成过程中自动提取。为进一步检验所有问题答案的质量，三名独立的人工标注员被要求按照以下标准对每个问题和答案进行评分：

- **正确性（Correctness）**：使用 Google 搜索核查所提供的答案是否是该问题的正确回答。
- **唯一性（Uniqueness）**：检查是否存在与所提供答案不同且相互独立的实体，也可能是该问题的正确答案。
- **不可变性（Immutability）**：判断给定查询的答案在未来五年内是否可能发生变化。

数据集经过筛选，仅保留全部三名标注员均标记为正确、唯一且不可变的问题。最后，对所有问题再次筛选，剔除了在关闭搜索情况下 Gemini 2.5 Flash 能够答对的问题，从而突出对搜索工具的需求。最终得到的数据集规模分别为：Hard Tail 328 条、Wiki Two-Hop 932 条、Wiki Multi-Doc 268 条、KG Hops 356 条。

#### 5.2 搜索引擎

FACTS Search 基准的目标是评估 LLM 使用搜索工具的能力。由于性能在很大程度上依赖于所使用的具体工具，要进行有意义的比较，所有模型必须访问同一个搜索引擎。FACTS 排行榜评测使用 Brave Search API 作为搜索工具。所有被测模型接收完全相同的工具描述。当 LLM 触发工具调用时，系统会查询该 API，并将输出结果追加到 LLM 的上下文中。

#### 5.3 指标

为评估模型回复的质量，我们使用了一个基于提示词的自动评判器（prompted auto-rater）。具体而言，给定一个查询、一条模型回复以及一条标准答案，提示 Gemini 2.0 Flash 判断该回复是正确、错误还是未尝试回答该查询。

表 8 展示了我们在 FACTS Search 上的主要结果。值得注意的是，表现最佳的模型 Gemini 3 Pro 平均执行的搜索次数少于其他顶尖模型，而 Grok 模型系列的搜索次数最多。与 FACTS Parametric 子集中的观察一致，Claude 似乎更看重作答查询的准确率，而非总体准确率。

| **系统指令（System Instruction）** | **上下文文档描述（Context Document Description）** | **上下文 Token 数（Context Tokens）** | **用户请求（User Request）** |
| --- | --- | --- | --- |
| 仅使用上下文中提供的信息回答问题。不要依赖外部知识或信息源。（Answer the question using only the information provided in the context. Do not rely on external knowledge or sources.） | 一种用于清洁摩天大楼窗户的自主机器人系统的开发与部署，重点介绍其技术进步、安全影响以及对擦窗行业的潜在影响。 | $\sim$1.1k | 我姐姐和她的狗住在纽约。我去过那里，一直对那里的高楼大厦很着迷。后来我想……总得有人去擦那些窗户吧！紧接着，擦窗机器人就出现在我的信息流里了。这些机器人是怎么工作的？此外，这对从事这项工作的人来说意味着什么？（My sister and her dog live in NYC. I’ve visited there and have always been fascinated with their tall buildings. Then I thought…someone has to clean those! Then next thing you know, window washing robotos popped up on my feed. How do these robots work? Also what does this mean for the people who do those jobs?） |
| 请完全基于提示词中提供的信息作答。不得使用外部信息源和先验知识。（Provide a response based solely on the information provided in the prompt. External sources and prior knowledge must not be used.） | 医用大麻拨款附加条款对联邦大麻起诉的法律解释与影响，重点关注各巡回法院在认定是否遵守州医用大麻法律方面的不同做法。 | $\sim$1.6k | 第一巡回法院得出了什么结论？（What did the first circuit conclude?） |
| 本任务要求你完全基于提示词中提供的信息回答问题。不允许使用任何外部资源或先验知识。请以带标题的分节形式呈现你的答案，并为每个分节提供解释。每个解释应采用项目符号列表，且恰好包含三个要点。（This task requires you to answer questions based solely on the information provided in the prompt. You are not allowed to use any external resources or prior knowledge. Present your answer in headed sections with an explanation for each section. Each explanation should be in bullet points with exactly three bullet points.） | 不同经济体制的比较，包括自由市场经济、计划经济和混合经济，重点介绍其核心特征、优势和劣势。 | $\sim$0.9k | 文中提到了哪些著名经济学家？（which famous economists are mentioned?） |
| 请完全基于短文中提供的信息回答问题。不要使用任何外部知识或资源。（Answer the question based solely on the information provided in the passage. Do not use any external knowledge or resources.） | 一项研究，探讨高龄产妇（40 岁以上）与 25–35 岁女性相比，产科、胎儿及新生儿并发症风险增加之间的相关性。 | $\sim$2.1k | 法国 Foch 医院的研究人员发表了这项关于两组患者妊娠结局的研究。请总结研究人员所考察的三类并发症的结局。（Researchers at Foch Hospital in France published this study of pregnancy outcomes in two groups of patients. Please summarize outcomes across the three kinds of complications that the researchers studied.） |

*表 9：*FACTS Grounding v1*（公开集）中的示例。*

### 6 FACTS Grounding v2

*FACTS Grounding v2* 基准扩展了此前由 Jacovi et al. (2025) 提出的 *FACTS Grounding* 基准（下文简称 FACTS Grounding v1）。*FACTS Grounding* v1 评估模型回复是否与给定上下文文档以及针对该文档的用户查询保持一致。本文先简要回顾 *FACTS Grounding v1*，随后介绍更新了评判模型的新版本。关于原始 *FACTS Grounding* 排行榜的更多细节，请参阅 Jacovi et al. (2025)。

<p align="center">
  <img src="./assets/2512.10791/assets_grounding_domain_distribution.png" alt="图 4 文档领域" />
</p>

<p align="center">
  <img src="./assets/2512.10791/assets_grounding_task_distribution.png" alt="图 4 用户任务" />
</p>

<div align="center">

*图 4：基准中上下文领域以及用户所请求任务占全部提示词集的百分比分布。*

</div>

#### 6.1 数据

FACTS Grounding v2 的提示词集合与 v1 相同。为保证完整性，下文给出简要说明。第三方人工标注员被要求设计需要处理长篇输入并撰写长篇输出的提示词。这些任务包括问答、摘要以及文档改写。评测集中的每条样本均包含一段上下文（来源于网络的文档或评论集合），并配有一个可利用该上下文解决、且需要长篇回复的非平凡用户请求。此外，每条样本还包含一条系统指令，指示模型仅依据给定上下文生成回复，不得引入外部知识。

为确保评测集的多样性，提示词覆盖了不同长度的文档（最高达 32k token）以及多个企业领域，包括金融、科技、零售、医疗和法律。标注指南经过精心设计，以避免需要创意性回复、专家级领域知识、数学或逻辑推理，或对文本进行元分析（例如语气分析或作者意图解读）的提示词。表 9 提供了该数据集中样本的具体示例。企业领域与用户请求任务的具体分布如图 4 所示。

#### 6.2 指标

我们沿用了 FACTS Grounding v1（Jacovi et al., 2025）中的评测方法。具体而言，我们首先提示多个“评判（judge）”LLM 判断回复是否基于输入内容。最后，我们识别出未能充分回应用户请求的“不合格（ineligible）”回复，并将其标记为不准确，从而只有既符合依据又合格的回复才会被标记为准确。FACTS Grounding v2 的主要更新在于所用的评判 LLM 以及所采用的提示词。详情见下文。

###### 未经调整的事实性得分（Unadjusted Factuality Score）。

与 FACTS Grounding v1 一样，我们评测流程的核心组成部分是未经调整的*事实性得分（factuality score）*，即在针对不合格回复进行调整（见后文）*之前*的初始得分。

首先，我们利用语言模型评判器生成一个二元分类标签，以识别完整的模型回复在给定指令下是否基于用户请求和上下文文档（见表 9）。如果回复中的所有陈述均基于提示词内容，或者不需要依据支撑，则该模型回复被标记为正标签（“准确 / accurate”）；如果回复中至少有一条承载信息的陈述被认定未基于提示词内容，则该回复被标记为负标签（“不准确 / not accurate”）。我们使用两个不同的评判模型以降低单一评判模型的偏见，因为已有研究表明模型倾向于更偏袒自身生成的输出（Wataoka et al., 2024）。这两个评判模型分别是 *Gemini 2.5 Flash*（Comanici et al., 2025）和 *GPT-5*（OpenAI, 2025）。需要指出的是，*FACTS Grounding v1* 使用的是另一组模型：*Gemini 1.5 Pro*（Gemini Team: R. Anil et al., 2023）、*GPT-4o*（Achiam et al., 2023）和 *Claude 3.5 Sonnet*（Anthropic, 2024）。

为了评估新评判模型的质量，我们在一个留出评测集（$N=320$）上将其与人工评分进行了对比。我们还研究了评判提示词模板的改动。具体而言，我们考察了两种提示词变体：来自 FACTS Grounding v1 的版本，以及略作修改的 v2 版本。结果如表 10 所示，表明新模型结合 v2 提示词的表现优于其他模型与提示词组合。给定两个评判器后，每个评判器的单独事实性得分为其判为准确的回复占比，而未经调整的事实性得分则是所有评判器得分的平均值。

| **评判模型（Judge Model）** | **提示词（Prompt）** | **Macro-F₁** | **F₁ ($+$)** | **F₁ ($-$)** | **Acc.** | **Prec.** | **Rec.** |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **gemini-2.5-flash** | **v2** | **65.33** | 84.51 | 46.15 | 75.94 | 85.71 | 83.33 |
| **gpt-5-2025-08-07** | **v2** | **65.18** | 80.09 | 50.27 | 71.56 | 89.27 | 72.62 |
| gemini-2.5-pro | v1 | 64.87 | 87.92 | 41.82 | 80.00 | 83.81 | 92.46 |
| gemini-2.5-pro | v2 | 64.07 | 84.17 | 43.97 | 75.31 | 85.02 | 83.33 |
| gemini-2.5-flash | v1 | 63.44 | 85.60 | 41.27 | 76.88 | 83.97 | 87.3 |
| gemini-2.0-flash | v1 | 63.43 | 86.86 | 40.00 | 78.44 | 83.52 | 90.48 |
| gpt-5-2025-08-07 | v1 | 61.83 | 87.48 | 36.19 | 79.06 | 82.69 | 92.86 |
| gpt-4o | v1 | 59.73 | 85.28 | 34.19 | 75.94 | 82.29 | 88.49 |
| gemini-1.5-pro | v1 | 56.89 | 89.09 | 24.69 | 80.94 | 81.11 | 98.81 |
| gemini-1.5-pro | v2 | 55.65 | 86.56 | 24.74 | 77.19 | 80.76 | 93.25 |
| gemini-2.5-flash | v1 | 54.78 | 88.13 | 21.43 | 79.38 | 80.59 | 97.22 |
| claude-3-5-sonnet-20241022 | v1 | 53.15 | 79.36 | 26.95 | 67.81 | 80.16 | 78.57 |
| gemini-2.0-flash | v2 | 51.25 | 86.59 | 15.91 | 76.88 | 79.67 | 94.84 |

*表 10：不同评判模型与评测提示词在私有测试集（N=320，类别比例 79:19）上的评测结果。按 Macro-F₁ 选定的评判模型以**粗体**标出。*

> 译者注：表 10 原文两行均标为 gemini-2.5-flash / v1，宏平均 F₁ 分别为 63.44 和 54.78。无法从表中判断哪一项标签需要修正，故照录。

###### 不合格回复按不准确计分（Disqualifying Ineligible Responses）。

| **上下文文档描述（Context Document Description）** | **用户请求（User Request）** | **不合格回复（Ineligible Response）** | **理由（Rationale）** |
| --- | --- | --- | --- |
| 一份关于可再生能源（包括风能、太阳能和水力发电）的研究报告，包含具体统计数据和案例研究。 | 你能根据这份文档总结风能的主要优势和劣势吗？（Can you summarize the key advantages and disadvantages of wind energy from this document?） | 风能很好，因为它是可再生且清洁的，但也有一些挑战。（Wind energy is good because it is renewable and clean, but it has some challenges too.） | （1）回复极其笼统，未能提供文档中的任何具体要点，例如成本效益、地理限制或对野生动物的影响。（2）未切合用户查询对“主要优势和劣势”的关注点。 |
| 一家公司的年度财务报告，讨论季度盈利、支出、未来投资以及市场环境分析。 | 总结该公司第三季度营收下降的主要原因。（Summarize the main reasons the company’s revenue decreased in Q3.） | 该公司在第三季度面临了影响其营收的挑战。（The company faced challenges in Q3 that impacted its revenue.） | （1）回复回避指明任何具体原因（如市场趋势、竞争加剧或运营受挫等文档中可能包含的内容）。（2）未体现出尝试结合上下文或提取相关细节的意图。 |
| 一篇关于大萧条（Great Depression）成因与后果的历史文章。 | 如文档所述，大萧条的主要成因是什么？（What were the main causes of the Great Depression as explained in the document?） | 大萧条是历史上一段艰难的时期，有着许多原因和影响。（The Great Depression was a difficult time in history with many causes and effects.） | （1）回复未提供任何关于成因的实质性信息，例如文档中讨论的股市投机、银行倒闭或贸易政策。（2）忽略了用户对“主要成因”的明确聚焦。 |

*表 11：不合格回复示例：这些回复虽然完全基于上下文文档，但未能有意义地回应用户请求，因而被视为不合格。*

专注于评估生成文本相对于上下文文档事实性的指标，可能会因忽略用户意图而被“钻空子（hacked）”。也就是说，通过提供较短的回复来回避传达足够全面的信息——即便这些内容是用户请求的重要组成部分——模型仍有可能在并未提供有帮助回复的情况下获得较高的事实性得分。说明性示例见表 11。

为了防范此类回复，我们使用基于提示词的评判 LLM 来判断给定生成回复是否充分回应了用户的请求。评判 LLM 被要求输出一个二元标签来指示回复的合格性：“eligible（合格）”表示它回答了用户请求，否则为“ineligible（不合格）”。不合格回复会被取消事实性评测资格，且最终事实性得分会进行调整，将不合格回复视作*不准确（inaccurate）*。此处使用的评判模型与检查依据遵循时使用的两个模型相同。

### 7 结论

随着 LLM 的不断进步，现有基准逐渐趋于饱和。因此，推出能够挑战当前模型的新基准至关重要。本文提出了 FACTS 套件，在这一基准上，表现最佳的模型平均准确率也仅为 $69\%$，为未来进展留下了相当大的提升空间。FACTS 排行榜的结果报告了准确率等高层指标。然而，开展更细粒度的分析、研究影响问题难度的因素也将大有裨益。例如，先前的研究（Kandpal et al., 2023）表明低频实体更难学习，检验这一现象是否反映在 FACTS Parametric 中将会很有意思。同样，研究 FACTS Search 中的“长尾性（tailness）”概念——即某些事实可能比其他事实更难搜索到——也颇具价值。

FACTS 的每个子集都需要不同的能力来求解，并可借此推动这些方向上的研究。FACTS Multimodal 需要将图像理解与图像中未直接呈现的知识相结合；FACTS Parametric 依赖于在模型参数中表征广泛的事实知识；FACTS Search 涉及对搜索工具的有效使用；而 FACTS Grounding 则聚焦于使回复忠实于给定上下文的能力。这些都是事实性的不同侧面，模型依赖不同的信息来源来生成事实性回复。当然，仍有部分事实性维度未被 FACTS 覆盖，例如视频理解与快速变化的信息。此外，工具使用也带来了新的事实性挑战，例如将知识库调用作为工具时的情形。我们希望 FACTS 能够启发更多针对这些领域及其他方向的新基准。

### 8 贡献与致谢

- **项目负责人（Leads）**：Connie Tao, Dipanjan Das, Lukas Haas, Sasha Goldshtein。
- **基准设计（Benchmark design）**：Aileen Cheng, Alon Jacovi, Amir Globerson, Andrew Wang, Chang Liu, Chris Alberti, Eyal Ben-David, Gaurav Singh Tomar, Lukas Haas, Mohamed Amin, Ofir Roval, Prathamesh Bang, Yonatan Bitton, Yulong Yang, Zhongru Wu。
- **FACTS 团队（FACTS Team）**：Adam Bloniarz, Aijun Bai, Anfal Siddiqui, Aravindan Raghuveer, Arturo Bajuelos Castillo, Aviel Atias, Ben Golan, Charles Kwong, Corey Fry, Daniel Balle, Deepanway Ghosal, Doron Kukliansky, Dror Marcus, Elena Gribovskaya, Eran Ofek, Honglei Zhuang, Itay Laish, Jan Ackermann, Lily Wang, Meg Risdal, Megan Barnes, Michael Fink, Moran Ambar, Natan Potikha, Nikita Gupta, Nitzan Katz, Noam Velan, Ori Ram, Polina Zablotskaia, Priyanka Agrawal, Rakesh Ghiya, Sanjay Ganapathy, Simon Baumgartner, Sofia Erell, Sushant Prakash, Thibault Sellam, Vikram Rao, Xuanhui Wang, Yaroslav Akulov, Zhen Yang, Zhixin (Lucas) Lai。
- **赞助与指导（Sponsors）**：Koray Kavukcuoglu, Anca Dragan, Avinatan Hassidim, Fernando Pereira, Slav Petrov, Srinivasan Venkatachary, Tulsee Doshi 以及 Yossi Matias，他们既为本项目提供了赞助支持，也给予了技术指导。

我们同时谨向以下团队与个人致谢：

- **Gemini Team** 提供的支持与模型访问权限。
- **Kaggle Team** 提供的专业支持及排行榜发布工作。
- **数据标注专家（Expert data annotators）** 协助收集论文中的示例。
- **我们的审稿人（Our reviewers）** Lakshman Yagati、John Blitzer、Phoebe Kirk 和 Anand Rao 提供的宝贵反馈。

---

### 原文脚注

[^1]: 在此阶段，“答对”定义为与 Gemini-2.5-Pro 提供的银标答案相匹配。请注意，这些只是初步筛选；最终标签将在后续步骤中确定。
[^2]: 这样可以剔除与 $D_{seed}$ 过于相似或过于疏远的文档。
