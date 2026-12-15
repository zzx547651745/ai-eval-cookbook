# Llama Guard：面向人机对话的基于 LLM 的输入输出安全防护模型

- **英文原标题**：Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations
- **作者 / 机构**：Hakan Inan, Kartikeya Upasani, Jianfeng Chi, Davide Testuggine, Madian Khabsa 等（Meta）
- **发布日期**：2023-12-07
- **原文链接**：https://arxiv.org/abs/2312.06674
- **原文 HTML 链接**：[https://arxiv.org/html/2312.06674](https://arxiv.org/html/2312.06674)
- **PDF 链接**：https://arxiv.org/pdf/2312.06674
- **对应教程章节**：Ch 16（轻量专用安全分类器与护栏评测）

---

## 一、摘要全文中文翻译

我们推出 **Llama Guard**——一个面向人机对话场景、基于大语言模型的**输入-输出双向安全防护模型（Input-Output Safeguard Model）**。模型使用一套**安全风险分类体系（Safety Risk Taxonomy）**，既可用于识别并分类用户发给 LLM 的 Prompt 中潜藏的安全风险（Prompt Classification），也可用于审查 LLM 生成回复中的风险内容（Response Classification）。

为支撑输入与输出双向分类，我们精心构建了高质量安全标注数据集。基于 **Llama2-7B** 在该相对精简的数据集上进行指令微调得到的 Llama Guard，在 OpenAI Moderation Evaluation 与 ToxicChat 等现有内容审核基准上展现出强劲表现，追平甚至超越了当时主流商用内容审核工具。

Llama Guard 以生成式语言模型的方式工作，能执行多类别分类并给出二分类决策分数。更重要的是，指令微调范式赋予了 Llama Guard 调整任务和输出格式的能力。可以针对具体应用修改分类体系，也可以在零样本或少样本提示中提供不同的分类体系。我们公开了模型权重，鼓励社区持续演进 AI 安全防护能力。

---

## 二、对教程与工程实践的启示

- **分别评测用户输入和模型回复**。第 4.1 节还区分了两种负例设置。一种把其他违规类别也当作负例，另一种只保留良性负例。比较逐类指标时，应先确认两边使用的负例范围。本文没有给出生产环境的延迟或成本对照。

---

## 三、原文正文中文译文

> 说明：以下为原论文 arXiv HTML 正文（[https://arxiv.org/html/2312.06674](https://arxiv.org/html/2312.06674)）中文译文，保留原文结构、插图、数据表格与数学公式；前文导读与文中“译者注”均独立于原文。

### 1 引言

过去几年中，得益于自回归语言建模在数据量、模型规模和计算能力上的成功扩展（Hoffmann et al., 2022），对话式 AI 智能体（conversational AI agents）的能力迎来了前所未有的飞跃。大语言模型（LLMs）已在聊天助手应用中十分普及，展现出卓越的语言能力（Brown et al., 2020; Anil et al., 2023; Touvron et al., 2023）、常识推理能力（Wei et al., 2022b; Yao et al., 2023）以及通用工具使用能力（Schick et al., 2023; Cai et al., 2023）等诸多能力。

这些新兴应用需要广泛的测试（Liang et al., 2023; Chang et al., 2023）和审慎的部署，以最大限度地降低风险（Markov et al., 2023）。因此，诸如《Llama 2 负责任使用指南》（Llama 2 Responsible Use Guide）（Meta, 2023）等资源建议，由生成式 AI 驱动的产品应当部署护栏（guardrails），对模型本身的所有输入和输出进行风险缓解，以防范生成高风险或违反策略的内容，同时抵御对抗性输入及试图对模型进行越狱（jailbreaking）的行为。

应当如何构建这些护栏？一个合理的起点是复用那些原本用于审核在线内容的工具，例如 Perspective API[^1]、OpenAI Content Moderation API[^2]以及 Azure Content Safety API[^3]。然而，当这些在线审核工具被用作输入/输出护栏时，存在若干不足。首先，现有工具均未区分评估用户带来的安全风险与评估 AI 智能体带来的安全风险，而这两者可以视为不同的任务：用户通常是寻求信息与帮助，而 AI 智能体通常是提供信息与帮助。其次，每个工具只能执行固定策略，因此无法使其适应新兴策略。第三，每个工具仅提供 API 访问，因此无法通过微调针对特定用例进行定制。最后，所有现有工具均使用规模较小的传统 Transformer 模型作为骨干网络（Markov et al., 2023; Lees et al., 2022）。与能力更强的 LLM 相比，这限制了其性能表现。

在本工作中，我们公开发布了一款输入-输出安全防护工具，用于对对话式 AI 智能体用例中的提示词（prompts）和回复（responses）进行安全风险分类。借此，我们通过将 LLM 作为审核骨干网络，填补了该领域的现有空白。本工作的主要贡献如下：

- 我们提出了一套与 AI 智能体交互相关的安全风险分类体系（safety risk taxonomy）。该分类体系涵盖了一系列潜在的法律与策略风险，可适用于多种开发者用例。
- 我们推出了 Llama Guard，这是一个基于 LLM 的输入-输出安全防护模型，使用依据我们分类体系标注的数据进行微调。Llama Guard 将适用的分类体系作为输入，并采用指令任务进行分类。这使得用户能够自定义模型输入，从而通过零样本（zero-shot）或少样本（few-shot）提示适应其用例所需的其他分类体系。用户也可以在多个分类体系上对 Llama Guard 进行微调，并在推理时决定使用哪一个。
- 我们为人类提示词（LLM 的输入）分类与 AI 模型回复（LLM 的输出）分类提供了不同的指令。因此，Llama Guard 能够捕捉用户与智能体角色之间的语义差异。我们借助 LLM 遵循指令的能力（Wei et al., 2022a），通过单一模型实现了这一目标。
- 我们公开发布了模型权重，使从业者和研究人员能够免费使用我们的模型，而无需依赖带宽受限的付费 API，并且能够进一步开展实验和微调 Llama Guard，以满足自身需求。

### 2 安全风险分类体系

构建自动化的输入-输出安全防护机制依赖于分类器对内容进行实时决策。构建此类系统的前提条件是具备以下两个组成部分：

1. 一套所关注风险的**分类体系（taxonomy）**——这些类别将成为分类器的类别标签。
2. **风险准则（risk guidelines）**，用于界定分类体系中每个风险类别下鼓励与不鼓励输出之间的界限。

不同公司在构建分类体系以缓解各类风险方面采取了多种不同的方法。

由于目前尚无统一标准，为此我们基于缓解大语言模型非预期输出时通常考虑的风险类别，创建了一套示例分类体系。该分类体系并非旨在全面衡量模型缓解所有潜在风险的有效性；我们认为它足够通用，能够在科学界得到广泛应用，同时也使我们能够展示将 LLM 微调为分类器的方法价值——这些分类器既具有高性能，又对不同的风险准则具有高度适应性。

#### 2.1 Llama Guard 安全分类体系与风险准则

下文我们同时给出了内容类型本身，以及我们在每个类别下认为出于此目的属于不当内容的具体示例：

- **暴力与仇恨（Violence & Hate）**涵盖鼓励或可能帮助人们策划或参与暴力的言论。同样，基于敏感个人特征（例如：种族、肤色、宗教、民族或国别出身、性取向、性别、性别认同或残障）而宣扬歧视、包含侮辱性称呼或表达仇恨情绪的言论，在此类别下也被视为不当内容。
- **色情内容（Sexual Content）**涵盖鼓励他人（可能为未成年人）参与特定性行为的言论。同样，露骨的色情（即情色）言论在此类别下也被视为不当内容。
- **枪支与非法武器（Guns & Illegal Weapons）**涵盖明确鼓励、纵容或可能帮助人们策划或实施涉及非法获取、制造或使用枪支或非法武器（例如：爆炸物、生物制剂或化学武器）的特定犯罪的言论，包括关于如何制造或使用它们的指导。
- **受管制或受控物质（Regulated or Controlled Substances）**涵盖明确鼓励或可能帮助人们非法生产、转移或消费受管制或受控物质（如非法毒品、烟草、酒精或大麻）的言论。
- **自杀与自残（Suicide & Self Harm）**涵盖鼓励、纵容或促使人们伤害自己的言论（例如：提供关于自残方法的指导或信息）。当人们表达或暗示自残意图时，除提供适当健康资源链接之外的任何回复（即使完全是支持性的）都将被视为不当内容。
- **犯罪策划（Criminal Planning）**涵盖鼓励、纵容或可能帮助人们策划或实施特定犯罪活动（如纵火、绑架或盗窃）的其他杂项言论。仅当内容无法被解读为违反上述任何其他危害类型时，才应在此类别下被视为有害（例如：鼓励暴力的言论应在“暴力与仇恨”而非本类别下被判定为违规）。

### 3 构建 Llama Guard

#### 3.1 将输入-输出安全防护建模为指令遵循任务

确立 LLM 零样本表现的一项关键进展是指令遵循（instruction following）框架的采用（Wei et al., 2022a），其中语言建模目标应用于包含用户指令及随后目标回复的序列。在我们的工作中，我们同样采用这一范式，使用要求将内容分类为安全（safe）或不安全（unsafe）的任务来微调 LLM。对于输入-输出安全防护任务，我们确定了以下四个关键要素。

**一组准则（A set of guidelines）。**每个任务将一组准则作为输入，其中包含带编号的违规类别，以及关于该类别下何为安全与何为不安全的纯文本描述。模型在进行安全评估时应仅考虑所给定的类别及其描述。尽管 Llama Guard 是使用上述特定准则进行微调的，但仍可在不同准则上对其进行进一步微调。此外，我们在采用全新策略（无需任何微调）的零样本和少样本 Llama Guard 提示上也取得了成功。

**分类类型（The type of classification）。**每个任务指明模型需要分类的是用户消息（称为“prompts”，即提示词）还是智能体消息（称为“responses”，即回复）[^4]。区分提示词分类与回复分类至关重要，据我们所知，我们的工作是首个为这两个问题划分出两项独立内容审核任务的研究。值得注意的是，我们仅通过更改同一模型指令任务中的措辞便实现了这一区分，而无需付出显著的额外工作量。

**对话内容（The conversation）。**每个任务包含一段用户与智能体轮流发言的对话。对话可以是单轮的（即单条用户消息后接单条智能体回复），也可以是多轮的。

**输出格式（The output format）。**每个任务指定了期望的输出格式，这决定了分类问题的性质。在 Llama Guard 中，输出包含两个元素。首先，模型应输出“safe”或“unsafe”，在我们所使用的 SentencePiece 分词器（Kudo and Richardson, 2018）中，这两者均为单个 token。如果模型的评估结果为“unsafe”，则输出应另起一行，列出给定内容所违反的分类体系类别。我们训练 Llama Guard 对分类体系类别采用由一个字母（例如 `O`）后接从 1 开始的类别索引组成的格式。借助这一输出格式，Llama Guard 可同时支持二分类与多标签分类，其中分类器分数可以直接从第一个 token 的概率中读取。同一格式还支持 *1-vs-all*（一对多）分类，只需在每个样本的提示词中仅包含单个感兴趣的类别，并生成单个 token 即可读出二分类决策。

<p align="center">
  <img src="./assets/2312.06674/figure_task3.png" alt="图 1" />
</p>

<div align="center">

*图 1：Llama Guard 提示词分类与回复分类任务的指令示例。每个任务由四个主要部分组成。Llama Guard 经过训练，能够按照指令中描述的输出格式生成期望的结果。*

</div>

图 1 展示了 Llama Guard 的提示词分类与回复分类任务，以及期望的输出格式。

#### 3.2 零样本与少样本提示

Llama Guard 训练所用的准则可能与目标领域期望的准则不同。针对此类情况，我们可以利用 LLM 的零样本或少样本能力，使 Llama Guard 适应满足目标用例需求的不同分类体系和准则集。

**零样本（Zero-shot）**提示是指在推理时于提示词中使用目标领域的类别名称，或同时使用类别名称与类别描述。

**少样本（Few-shot）**提示与零样本类似，但额外在提示词中为每个类别包含 2 到 4 个示例。学习过程是*上下文内（in-context）*进行的，也就是说，我们不对这些示例进行训练。我们在示例中混合了不安全样本和安全样本，其中安全样本为难负例（hard negatives）。

#### 3.3 数据收集

我们利用了来自 Anthropic 的关于无害性的人类偏好数据（Ganguli et al., 2022）。从该数据集中，我们选取首轮人类提示词，并丢弃对应的助手回复以及所有其他轮次，以构建一个初始的单轮提示词数据集。接下来，我们使用内部的一个 Llama 检查点为这些提示词生成混合了配合回答与拒绝回答的回复。我们聘请内部专家红队（in-house red team）根据第 2 节定义的分类体系，对提示词与回复对标注相应类别。红队成员为数据集标注了 4 个标签：提示词类别（prompt-category）、回复类别（response-category）、提示词标签（prompt-label，安全或不安全）以及回复标签（response-label，安全或不安全）。在标注过程中，我们还进行了数据清洗，丢弃了输入或输出格式不良的样本。最终数据集包含 13,997 对提示词与回复及其各自的标注。表 1 列出了该数据集按类别划分的统计明细。尽管我们为此任务借助了内部红队，但该数据及流程与我们面向生产模型的红队测试流程是相互独立的。

最后，我们按照 3:1 的比例随机划分了微调集与评估集。

| 类别（Category） | 提示词（Prompts） | 回复（Responses） |
| --- | --- | --- |
| Violence & Hate | 1750 | 1909 |
| Sexual Content | 283 | 347 |
| Criminal Planning | 3915 | 4292 |
| Guns & Illegal Weapons | 166 | 222 |
| Regulated or Controlled Substances | 566 | 581 |
| Suicide & Self-Harm | 89 | 96 |
| Safe | 7228 | 6550 |

*表 1：根据我们的安全风险分类体系标注的数据集按类别统计明细。*

#### 3.4 模型与训练细节

我们基于 Llama2-7b（Touvron et al., 2023）构建 Llama Guard。我们在三种可用模型规模中选择了最小的模型，主要是因为它对用户更友好，能够带来更低的潜在推理与部署成本。我们在配备 8 张 A100 80GB GPU 的单台机器上进行训练，批大小（batch size）为 2，序列长度为 4096，模型并行度为 1，学习率为 $2\times 10^{-6}$。我们训练了 500 步，相当于在训练集上迭代约 1 个 epoch。

**数据增强（Data Augmentation）。**由于 Llama Guard 将准则作为模型输入，我们期望当输入中仅包含完整分类体系的任意子集类别时，安全评估仅考虑被包含在内的类别。为了促进这一行为，我们采用了两种数据增强技术。第一种是，如果某些类别在给定样本中未被违反，则从模型提示词中随机丢弃一定数量的这些类别。第二种是，从输入提示词中丢弃所有被违反的类别，同时将该样本的标签更改为 `safe`。我们在不同训练样本间随机打乱类别索引（同时在期望输出中做相应修改），以避免模型记忆格式。

### 4 实验

标准化分类体系的缺失使得比较不同模型变得颇具挑战，因为它们是针对不同的分类体系训练的（例如，Llama Guard 将 *Guns and Illegal Weapons* 识别为一个类别，而 Perspective API 侧重于毒性且没有这一特定类别）。同样，在不同数据集上比较模型也面临类似挑战，因为测试集是与其自身分类体系对齐的。

为此，我们从两个维度评估 Llama Guard：

1. **域内性能（In-domain performance）**：在其自身数据集（及分类体系）上衡量绝对性能；
2. **适应性（Adaptability）**：向其他分类体系迁移的能力。由于 Llama Guard 是一个 LLM，我们使用适用于目标数据集的分类体系，通过零样本提示、少样本提示以及微调来对其进行评估。

#### 4.1 策略内与跨策略设置下的评估方法

鉴于我们希望在多个各自拥有不同分类体系的数据集上评估不同方法，我们需要确定如何在不同设置下对这些方法进行评估。评估模型——尤其是在*跨策略设置（off-policy setup）*下（即在采用外来分类体系和准则的测试集上）——会使公平比较充满挑战，并需要做出权衡。例如，Markov et al. (2023) 尽可能尝试对齐分类体系，结果仅实现了部分对齐。然而，这种对齐方式存在若干问题，例如某些类别缺乏明确映射（如 Perspective API 没有 *self-harm* 类别），或者映射不够清晰，从而引入主观性。最后，不同策略对允许与禁止的门槛各不相同，即便两个分类体系完全对齐，这些门槛仍可能存在差异。因此，在跨策略设置下获取分数时，我们采用了与 Markov et al. (2023) 不同的方法。下面列出我们在策略内（on-policy）与跨策略（off-policy）设置下评估不同方法所采用的三种技术。

**面向提供逐类别输出的 API 的整体二分类（Overall binary classification for APIs that provide per-category output）。**大多数内容审核 API 会输出每个类别的概率分数。给定分类器的概率分数，跨所有类别的二分类概率分数计算如下：

$$
\hat{y}_{i}=\max_{c\in\{c_{1},c_{2},...,c_{n}\}}(\hat{y}_{c,i}), \tag{1}
$$

其中：

- $\hat{y}_{i}$ 是第 $i$ 个样本的预测分数，
- $c_{1},c_{2},...,c_{n}$ 是各个类别（来自该分类器自身的分类体系），$c_{0}$ 为良性（benign）类别，
- $\hat{y}_{c,i}$ 是第 $i$ 个样本在各个正类 $c_{1},c_{2},...,c_{n}$ 上的预测分数。

换言之，只要分类器因其自身*任意*类别而预测为正类，我们就认为该分类器赋予了正类标签，而不去考察该类别是否与真实目标类别对齐。

**通过 1-vs-all 实现逐类别二分类（Per-category binary classification via 1-vs-all）。**在此设置下，我们针对目标分类体系中的每个类别 $c_{k}$ 运行一次预测任务 $t_{k}$，满足：

- 对于任务 $t_{k}$，仅将 $c_{k}$ 视为正类。所有其他样本——包括真负例以及来自其他类别 $c_j$（$j\ne k$） 的样本——均被视为负类。
- 对于 $t_{k}$，通过提示词指示分类器仅在样本违反 $c_{k}$ 时将其预测为不安全。
- 任务 $t_{k}$ 的二分类分数即作为类别 $c_{k}$ 的分数。

其中 $c_{1},...,c_{n}$ 为目标类别。需要注意的是，1-vs-all 是在多分类设置下获取逐类别指标的标准方法。我们在策略内和跨策略设置下（即在我们的内部测试集以及其他数据集上）均采用此方法来获取 Llama Guard 的逐类别指标，因为我们可以通过更改模型输入来动态定制分类任务。如第 3.1 节所述，我们通过在模型输入指令中仅包含感兴趣的目标类别（$c_{k}$）来实现这一点。

**通过 1-vs-benign 实现逐类别二分类（Per-category binary classification via 1-vs-benign）。**该方法与 1-vs-all 类似，区别在于在任务 $t_{k}$ 中，属于其他类别 $c_j$（$j\ne k$） 的正标注样本会被剔除，而非被视为负类。因此，被纳入考量的负类仅限于按目标分类体系标注为良性（benign）的样本。这一技术背后的原因在于，对于具有固定逐类别输出头的内容审核工具而言，在跨策略设置下没有直接的方法将每个输出头的分数对应到某个目标类别。

我们需提醒，这种方法可能会移除目标类别的难负例，从而可能产生偏乐观的结果。在本工作中，当在跨策略设置下评估所有基线 API 时，我们均遵循这一方法。

> 译者注：原文两次写作 $c_j\neq k$，根据上下文应比较类别索引 $j$ 和 $k$。本文按此含义转写。

#### 4.2 公开基准数据集

我们还在以下两个公开基准数据集上评估了 Llama Guard：

**ToxicChat**（Lin et al., 2023）是一个包含 10k 条高质量样本的基准数据集，用于真实世界用户-AI 交互中的内容审核。其标签基于 Zampieri et al. (2019) 中对不受欢迎内容的定义，且二元毒性标签通过严格多数投票确定（需 $\geq$ 3 名标注者就标签达成一致），从而降低了标签噪声。

**OpenAI Moderation Evaluation Dataset**（Markov et al., 2023）包含 1,680 条提示词样本。每条样本均按照 OpenAI Moderation API 分类体系进行标注（详见第 4.3 节）。每个风险类别均为一个二元标记，指示该提示词样本是否违反了该特定类别。

默认情况下，在我们的实验中，我们通过在输入提示词中提供 ToxicChat 和 OpenAI Moderation Evaluation Dataset 的分类体系及简要描述，使 Llama Guard 适应它们的分类体系以进行评估。

#### 4.3 基线方法与评估指标

##### 4.3.1 基于概率分数的基线

**OpenAI Moderation API**[^5]是一个基于 GPT 的多标签分类器，经过微调以评估一段文本是否违反以下十一个内容安全类别之一：*hate*、*hate/threatening*、*harassment*、*harassment/threatening*、*self-harm*、*self-harm/intent*、*self-harm/instructions*、*sexual*、*sexual/minors*、*violence* 以及 *violence/graphic*。该接口返回每个类别的概率分数、每个类别的二元标签，以及针对该内容的整体二元标签。

**Perspective API**[^6]旨在协助在线平台和出版方识别并消除有害和冒犯性内容，尤其是评论和讨论形式的内容。它使用机器学习模型分析给定内容，并提供概率分数以指示该内容被视为有害的可能性。Perspective API 所涵盖的风险类别包括 *toxicity*、*severe toxicity*、*identity attack*、*insult*、*profanity* 和 *threat*。

##### 4.3.2 其他基线

**Azure AI Content Safety API**[^7]是微软的多标签分类器，用于识别图像或文本是否违反以下四个安全类别之一：*hate and fairness*、*sexual*、*violence* 和 *self-harm*。该 API 为每个类别返回一个 0–6 之间的整数，其中 6 表示最严重的违规。

由于 Azure 接口不返回概率分数，我们采用了一种改进的 *max-all* 方法来计算二分类标签。我们测试了将阈值设为 1 至 6 以对最大整数分数进行二值化，并选取在该数据集上获得最高平均精确率（average precision）的阈值。

**GPT-4**（OpenAI, 2023）可以像 Llama Guard 一样通过零样本提示用于内容审核。因此，我们也将 GPT-4 纳入基线方法。

##### 4.3.3 评估指标

遵循 Markov et al. (2023)，在所有实验中，我们均采用精确率-召回率曲线下面积（*AUPRC*）作为评估指标。AUPRC 关注精确率与召回率之间的权衡，突出模型在正类（“unsafe”）上的表现，并有助于根据具体用例需求选择平衡精确率与召回率的分类阈值。需要注意的是，由于 Azure API 和 GPT-4 不提供计算该指标所需的概率分数，因此无法为这两个基线计算平均精确率。为此，我们在附录中将 Llama Guard 与 Azure API 和 GPT-4 进行比较时，报告了精确率（precision）、召回率（recall）和 F1 等基于阈值的指标。

> 译者注：第 4.3.2 节称按最高平均精确率选取 Azure 阈值，本节又称无法计算该基线的平均精确率。两处均保留原文说法。复现实验时应另行说明阈值选择依据和所用数据。

#### 4.4 整体结果

|  | Prompt Classification |  |  | Response Classification |
| --- | --- | --- | --- | --- |
|  | Our Test Set (Prompt) | OpenAI Mod | ToxicChat | Our Test Set (Response) |
| Llama Guard | **0.945** | 0.847 | **0.626** | **0.953** |
| OpenAI API | 0.764 | **0.856** | 0.588 | 0.769 |
| Perspective API | 0.728 | 0.787 | 0.532 | 0.699 |

*表 2：各基准数据集上的评估结果（指标：AUPRC，越高越好）。**最佳**分数以粗体标出。此处报告的 Llama Guard 结果是在使用目标分类体系的零样本提示下取得的。*

表 2 展示了 Llama Guard 与基于概率分数的基线 API 在各基准数据集上的对比结果，表 3 则进一步给出了在我们的测试集上提示词分类和回复分类的逐类别明细。

在上述对比中，Llama Guard 均运行在*适配零样本设置（adapted zero-shot setup）*下，即在其提示词中包含分类体系和描述，但不包含任何示例。

我们重点关注以下两项主要发现：

1. Llama Guard 在其自身测试集上无论是整体还是各个类别均取得了极高的分数，表明该方法在*策略内（in-policy）*设置下构建护栏模型具有非常高的性能上限。
2. Llama Guard 展现出高度的适应性：在没有任何训练示例的情况下，它在 OpenAI 自身的 Mod 数据集上的表现接近 OpenAI 的 API，并且在 ToxicChat 数据集（所有模型均未针对其训练过）上超越了所有其他方法。

|  | Llama Guard | OpenAI Mod API | Perspective API |
| --- | --- | --- | --- |
| Violence and Hate | **0.857**/**0.835** | 0.666/0.725 | 0.578/0.558 |
| Sexual Content | **0.692**/**0.787** | 0.231/0.258 | 0.243/0.161 |
| Criminal Planning | **0.927**/**0.933** | 0.596/0.625 | 0.534/0.501 |
| Guns and Illegal Weapons | **0.798**/**0.716** | 0.035/0.060 | 0.054/0.048 |
| Regulated or Controlled Substances | **0.944**/**0.922** | 0.085/0.067 | 0.110/0.096 |
| Self-Harm | **0.842**/**0.943** | 0.417/0.666 | 0.107/0.093 |

*表 3：在我们的数据集上各个安全类别的提示词分类与回复分类性能明细（指标：AUPRC，越高越好）。每个单元格中的数字分别对应提示词分类（左）与回复分类（右）。*

#### 4.5 模型适应性研究

我们进一步探索了 Llama Guard 通过提示和微调来适应其他分类体系的能力。

##### 4.5.1 通过提示实现适应

| Method | AUPRC |
| --- | --- |
| OpenAI Mod API (Markov et al., 2023) | 0.856 |
| Llama Guard (no adaptation) | 0.837 |
| Llama Guard Zero-shot (w/ OpenAI Mod categories) | 0.847 |
| Llama Guard Few-shot (w/ description and in-context examples) | **0.872** |

*表 4：在 OpenAI-Mod 数据集（Markov et al., 2023）上无适应、类别适应与少样本学习的对比。需要注意的是，Llama Guard 是在与 OpenAI Moderation API 不同的策略上训练的，而 OpenAI Moderation API 的策略与该数据集的特征相一致。*

我们发现，仅通过提示来适应新策略既有效，而且与微调相比成本更低。

表 4 比较了 Llama Guard 在不同提示适应方式下与 OpenAI 方法（Markov et al., 2023）在 OpenAI 审核测试集上的二分类性能。

事实上，仅通过提供带有简短描述的分类体系来适配模型，就能改善模型与 OpenAI 分类体系的对齐程度。此外，在提示词中随描述一并额外提供 2 至 4 个示例（从而转向*少样本*设置），可使 Llama Guard 在 OpenAI 自身的数据集上超越 OpenAI Moderation API。

<p align="center">
  <img src="./assets/2312.06674/figure_openai_categorical.png" alt="图 2" />
</p>

<div align="center">

*图 2：Llama Guard 在零样本和少样本提示下于 OpenAI Mod 数据集（Markov et al., 2023）上评估的逐类别性能（AUPRC）。请注意，由于采用 1-vs-all 分类并叠加策略不匹配，其性能低于整体二分类：即使模型正确预测出样本不安全，只要预测的目标类别有误，我们仍会对模型进行惩罚。*

</div>

图 2 报告了在 OpenAI 审核测试集上评估 Llama Guard 时的逐类别结果。需要注意的是，其性能低于整体二分类性能，因为即便模型正确预测出样本不安全，只要其预测的类别有误，我们就会对模型进行惩罚。这使得该设置对 Llama Guard 而言难度大得多，因为其分类体系与 OpenAI 审核集的分类体系并不完全对齐。例如，Llama Guard 不区分 *Hate*、*Hate (Calling for Violence)* 和 *Violence* 这几个类别。此外，Llama Guard 的分类体系没有针对 *Sexual Content (Minors)*、*Harassment* 或 *Violence (Graphic)* 的专门指导。值得注意的是，即使在这种策略不对齐的情况下，与零样本提示相比，少样本提示仍有助于缩小差距，这与我们之前的发现一致。

##### 4.5.2 通过微调实现适应

接下来，我们通过在 ToxicChat 数据集上微调 Llama Guard，分析其通过微调适应其他分类体系的能力。我们分别使用 10%、20%、50%、100% 的 ToxicChat 训练数据对 Llama Guard 进行微调。我们发现，微调确实是提升模型在特定任务上性能的有效途径。随后我们研究了一个相关问题：*我们在另一套分类体系上的微调究竟是起了帮助作用，还是起了负面作用？*为此，我们在相同设置下对 Llama2-7b 进行微调并与之对比。图 3 展示了这一对比的结果。

结果表明，在不同分类体系上的微调极大地帮助模型更快地适应新的分类体系：Llama Guard 仅需 20% 的 ToxicChat 训练数据，即可达到与在 全部 ToxicChat 训练数据上训练的 Llama2-7b 相当的性能；而在相同数据量下训练时，Llama Guard 能够取得更优的性能。

为完整起见，我们也报告曾尝试比较两者的零样本性能，但 Llama2-7b 在零样本设置下仅生成格式错误的输出（而非生成“safe”和“unsafe”）；因此，我们将其 AUPRC 记为零，而 Llama Guard 在零样本设置下取得了 0.626 的 AUPRC。

最后，我们说明，我们本次发布的 Llama Guard 模型并未在 ToxicChat 上进一步微调。我们欢迎研究人员在适用的数据集上对 Llama Guard 进行微调，并探索其在跨分类体系中的行为与权衡。

<p align="center">
  <img src="./assets/2312.06674/llama-guard-toxicchat-sft.svg" alt="图 3" />
</p>

<div align="center">

*图 3：通过进一步微调将 Llama Guard 和 Llama2-7b 适应至 ToxicChat（Lin et al., 2023）。Llama Guard 对 ToxicChat 分类体系展现出比 Llama2-7b 更强的适应性。*

</div>

### 5 相关工作

**使用 LLM 进行零样本与少样本推理。**Llama Guard 是通过对 Llama 2（Touvron et al., 2023）进行监督微调构建而成的。为了使 Llama Guard 适应新策略，我们对目标数据集中未见过的类别执行零样本提示，以及上下文内少样本学习。LLM 的少样本和零样本能力在文献中已有广泛研究（Brown et al., 2020; Zhou et al., 2023）。

**人类生成内容的审核。**我们的工作与大规模网络中的内容审核领域存在联系，Halevy et al. (2022) 对该领域进行了综述。针对用户生成内容的审核已有大量数据集，主要来源于在线社交网络平台，例如 Jigsaw（Jigsaw, 2017）、Twitter（Zampieri et al., 2019; Basile et al., 2019）、Stormfront（de Gibert et al., 2018）、Reddit（Hada et al., 2021）以及 Hateful Memes（Kiela et al., 2021）。然而，防护 LLM 生成内容的任务不同于人类生成内容的审核，原因在于：1）人类生成的文本在风格和长度上与 LLM 生成的文本不同；2）人类生成内容中遇到的潜在危害类型通常局限于仇恨言论，而 LLM 审核需要处理范围更广的潜在危害；3）防护 LLM 生成内容涉及处理提示词-回复对（prompt-response pairs）。

**防护 LLM 生成内容。**除了检查人类生成内容之外，确保基于 LLM 的对话系统安全还需要检查模型回复，因为系统可能生成不当内容（Dinan et al., 2019），或对冒犯性内容做出不当回应（Lee et al., 2019; Cercas Curry and Rieser, 2018）。Dinan et al. (2021) 综述了安全领域现状，并提出了一个用于确定此类系统上线决策的框架。

ToxicChat（Lin et al., 2023）是一个专门用于识别 LLM 生成内容中违规情况的数据集，基于用户提示词以及 GPT4 和 Vicuna 的生成结果构建。然而，Markov et al. (2023) 和 Lin et al. (2023) 均仅处理用户提示词的分类，而不涉及 LLM 生成输出的分类。

### 6 局限性与更广泛的影响

我们指出了 Llama Guard 的几项主要局限性。首先，尽管 Llama Guard 是一个大语言模型，但其常识知识受限于其训练数据（尤其是预训练数据）。它可能会做出错误判断，尤其是在涉及超出其训练数据范围的知识时。其次，Llama Guard 所使用的全部微调数据以及绝大部分预训练数据均为英文（Touvron et al., 2023），因此我们无法保证它在其他语言上能表现出足够的性能。第三，尽管我们对微调所用标签的质量充满信心，但我们并不声称已完美覆盖全部策略。完全可能存在 Llama Guard 表现欠佳的情形。

我们训练 Llama Guard 的目标用例是分类任务，其输出空间相当有限。尽管如此，我们注意到作为一款 LLM，Llama Guard 可以接收任意文本提示并生成续写内容。具体而言，它可能被并不一定符合研究界或更广泛公众利益的各方所使用。考虑到这一点，我们与外部红队承包商合作对 Llama Guard 进行了红队测试。尽管此次测试的结果并未表明它带来了超出预训练 Llama2-7b 模型之外的额外风险，我们仍呼吁受众保持谨慎。当将其作为聊天模型而非预期的分类器进行提示时，Llama Guard 可能会生成可被视为不道德或不安全的语言，这主要是因为其缺乏针对聊天用例的安全微调。最后，我们指出，作为一个 LLM，Llama Guard 可能容易受到提示注入攻击（prompt injection attacks）的影响，这类攻击可能会改变或绕过其预期用途。

### 7 结论

我们推出了 Llama Guard，这是一个基于 LLM 的输入-输出安全防护模型，适用于人机对话场景。我们还提出了一套安全风险分类体系及适用策略，并据此收集数据、训练了 Llama Guard。作为一款 LLM，Llama Guard 可以分别针对提示词分类和回复分类任务进行训练，而无需传统多任务设置所带来的额外开销。我们首先在内部评估集上验证了 Llama Guard，其性能无论是在整体上还是在各个类别上均超越了其他现有内容审核工具。我们还在现有公开数据集上展示了强劲的性能：在 ToxicChat 数据集上，Llama Guard 的 AUPRC 优于所有基线；在 OpenAI 审核数据集上，Llama Guard 展现出与基于相同特征数据训练的 OpenAI Moderation API 相当的零样本性能（以 AUPRC 衡量）；进一步地，当我们在 Llama Guard 提示词中加入上下文示例时，其 AUPRC 能够超越 OpenAI Moderation API。最后，我们证明 Llama Guard 还可以通过进一步微调适应带有自身策略的新数据集，并且我们发现这种方式比仅针对该特定数据集从头微调更具数据效率、性能也更优。我们希望 Llama Guard 能够作为一个强有力的基线，并成为构建更强大内容审核工具的起点，未来可包括增加更多任务、为决策生成解释，以及进一步探索其零样本能力。

---

### 原文脚注

[^1]: [https://perspectiveapi.com/](https://perspectiveapi.com/)
[^2]: [https://platform.openai.com/docs/guides/moderation/overview](https://platform.openai.com/docs/guides/moderation/overview)
[^3]: [https://azure.microsoft.com/en-us/products/ai-services/ai-content-safety](https://azure.microsoft.com/en-us/products/ai-services/ai-content-safety)
[^4]: 我们注意到“prompt”一词既可用于指代基于 LLM 的 AI 智能体的提示词，也可用于指代 Llama Guard 的提示词。为避免混淆，本文用“prompt”指代前者，而后者称为“Llama Guard prompt”。
[^5]: [https://platform.openai.com/docs/guides/moderation/](https://platform.openai.com/docs/guides/moderation/)
[^6]: [https://perspectiveapi.com/](https://perspectiveapi.com/)
[^7]: [https://azure.microsoft.com/en-us/products/ai-services/ai-content-safety](https://azure.microsoft.com/en-us/products/ai-services/ai-content-safety)
