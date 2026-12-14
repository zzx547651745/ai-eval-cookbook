# 你的 AI 产品需要评测体系（Hamel Husain 实战指南中文精译）

- **英文原标题**：Your AI Product Needs Evals
- **作者**：Hamel Husain（知名 AI 工程顾问，与 Shreya Shankar 联合开设行业标杆 AI Evals 课程）
- **原文链接**：https://hamel.dev/blog/posts/evals/
- **对应教程章节**：Ch 05（Error Analysis 与黄金集）、Ch 06–07（Judge 校准与三层评测闭环）

---

## 一、核心论断：为什么绝大多数 AI 产品折戟于缺乏评测

Hamel Husain 基于大量企业级 LLM 项目咨询经验指出：**未能建立贴合业务的评测体系，是 LLM 产品从惊艳 Demo 走向生产失败的头号根因**。AI 产品的核心竞争力本质上是**迭代速度**，而快速高质量迭代的唯一引擎就是：

> **评测（发现问题）→ 查日志排障（定位根因）→ 改进系统（改 Prompt/检索/工具/微调）→ 再次评测验证**

许多团队之所以反复原地打转，是因为沉迷于“改两句 Prompt、手动问三五个问题看一眼觉得不错（Vibe Check）”，或者盲目迷信通用第三方评分工具给出的“黑盒 0–1 分数”。

---

## 二、核心实战方法论（中文精译）

### 1. 第一步永远是“看数据”与错误分析（Error Analysis）
- **拒绝拍脑袋造测试题**：不要凭空幻想用户会怎么问，直接打开早期日志/Trace，亲自逐条阅读 30–100 条真实交互记录。
- **Open Coding → Axial Coding**：先逐条随手写下失败原因，再归类合并成清晰的失败模式分类表，用最朴素的频次统计找出占 80% 痛点的 Top 3 问题。

### 2. 三层评测漏斗（Level 1 / Level 2 / Level 3）
- **Level 1：单元测试断言（Unit Tests / Code Assertions）**
  - 像写 `pytest` 一样，针对每个业务特性与核心场景编写快速、便宜的确定性断言，每次代码或 Prompt 变更即刻在 CI 中运行。
- **Level 2：经人工校准的自动化评测（Human + Model Eval）**
  - 针对无法用规则穷举的语义问题，采用 **二分类（Pass / Fail）+ 强制文字理由（Critique）**，避免 1–5 分制带来的尺度混乱；
  - 必须拿 50–100 条由领域专家（或首席产品负责人，“Benevolent Dictator”确保口径一致）标注的样本反复校准 LLM Judge，直到其真阳性率/真阴性率与人类专家高度对齐。
- **Level 3：线上 A/B 测试与业务指标（Online A/B Testing）**
  - 在离线 L1/L2 过关后，最终通过线上真实用户的行为与商业指标完成终极检验。

### 3. 警惕“开箱即用通用评分器”的虚假安全感
- 市面上的通用幻觉分、通用相关性分往往与你企业的具体业务逻辑脱节，容易营造“分数一片飘绿、用户疯狂吐槽”的假象。**好的评测集和评分器一定是领域高度定制化的**。

---

## 三、对教程的直接价值

- Hamel Husain 的三步闭环（Error Analysis → 二分类 Critique Judge 校准 → 持续数据飞轮）是本教程 **模块二（Ch 05–Ch 07）** 工程实操的核心骨架。

---

## 四、原文正文逐句完整翻译

> 说明：以下为原论文 HTML 正文（[https://hamel.dev/blog/posts/evals/](https://hamel.dev/blog/posts/evals/)）逐句完整中译，完整保留原文结构、居中原图、数据表格与数学公式。

#### 动机

多年前，当我带领团队创建 [CodeSearchNet](https://github.com/github/CodeSearchNet)（GitHub CoPilot 的前身）时，我就开始与语言模型打交道了。从那以后，我见过许多构建 LLM 产品的成功与失败案例。我发现，失败的产品几乎总是有一个共同的根本原因：**未能建立稳健的评测（evaluation）体系。**

要知道你的 AI 产品是否有效，你需要一种超越“凭感觉检查”（vibe checks，虽然有用，但远远不够）的衡量成功的方法。这就需要[针对用户任务量身定制的产品评测](https://hamel.dev/blog/posts/evals-faq/what-are-llm-evals.html)，它所衡量的内容与通用模型基准测试（general model benchmarks）截然不同。

本文将阐述我对优秀 AI 产品评测体系的思考。

### 快速迭代 == 成功

就像软件工程一样，AI 产品的成功取决于你能以多快的速度迭代。你必须拥有以下三方面的流程和工具：

1. 评估质量（例如：测试）。
2. 调试问题（例如：日志记录与数据检查）。
3. 改变系统行为（提示词工程 prompt engineering、微调 fine-tuning、编写代码）。

**许多人只专注于上面的第 3 点，这使他们的 LLM 产品始终停留在 Demo 阶段，无法更进一步。**[1] 只有把这三项工作都做好，才能形成良性循环，将卓越的 AI 产品与平庸的 AI 产品区分开来（见下方的循环示意图）。

如果你理顺了评测流程，其他所有工作都会变得轻而易举。这与软件工程中的测试非常相似——尽管需要前期投入，但从长远来看会带来巨大的回报。

为了让本文立足于真实场景，我将通过一个案例研究，介绍我们是如何构建一套快速改进系统的。我将重点聚焦于评测，因为它是整个体系中最关键的组成部分。

### 案例研究：Lucy，一款房地产 AI 助手

[Rechat](https://Rechat.com/) 是一款面向房地产专业人士的 SaaS 应用，帮助他们完成各种任务，如管理合同、搜索房源、制作创意物料、管理预约等。Rechat 的核心理念是让你在一个地方完成所有工作，而无需在众多不同工具之间频繁切换上下文。

[Rechat 的 AI 助手 Lucy](https://Rechat.com/ai/) 是一款典型的 AI 产品：它提供一个对话式界面，免去了点击、输入和在软件中层层导航的繁琐。在 Lucy 的早期阶段，通过提示词工程取得了飞速进展。然而，随着 Lucy 覆盖的功能面不断扩大，AI 的性能陷入了平台期。具体表现为：

1. 修复一个失败模式往往会引发其他问题，就像玩打地鼠游戏一样。
2. 除了“凭感觉检查”之外，几乎无法看清 AI 系统在各项任务上的实际表现。
3. 提示词不断膨胀，变得冗长而笨重，试图覆盖数不清的边缘情况和示例。

#### 问题：如何系统性地改进 AI？

为了突破这一平台期，我们建立了一套**以评测为核心**的系统化方法来改进 Lucy。我们的方法如下图所示。

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_01_076c7312.png" alt="图 1" />
</p>

这张图是我尽最大努力描绘的改进 AI 系统的心智模型。在现实中，这个过程是非线性的，可能会呈现出许多不同的形态，未必与这张图完全一致。

下面我将在评测的语境下，逐一探讨这套系统的各个组成部分。

### 评测的类型

严谨且系统化的评测是整个系统中最重要的部分。这就是为什么“Eval and Curation”（评测与数据整理）在图中正中央以黄色高亮显示。你应该把大部分时间花在让评测变得更加稳健和顺畅上。

需要考虑三个层次的评测：

- Level 1：单元测试（Unit Tests）
- Level 2：模型与人工评测（Model & Human Eval，包含调试）
- Level 3：A/B 测试（A/B testing）

成本上满足 Level 3 > Level 2 > Level 1。这决定了你执行它们的频率和方式。例如，我通常在每次代码变更时运行 Level 1 评测，按固定周期运行 Level 2 评测，并且只在重大产品变更后才运行 Level 3 评测。在进入基于模型的测试之前，先攻克相当一部分 Level 1 测试也很有帮助，因为前者需要更多的工作量和执行时间。

何时引入每一层测试并没有死板的公式。你需要在快速获取用户反馈、管理用户预期以及 AI 产品目标之间取得平衡。这与你在更广泛的产品开发中必须做的权衡并无太大区别。

#### Level 1：单元测试

LLM 的单元测试本质上就是断言（assertions，就像你在 [pytest](https://docs.pytest.org/en/8.0.x/) 中编写的那样）。与传统单元测试不同的是，你会希望把这些断言组织起来，以便在单元测试之外的场景中复用，例如数据清洗，以及在模型推理期间的自动重试（利用断言错误信息进行纠偏）。关键在于，这些断言在开发应用时必须运行得既快又便宜，这样你才能在每次代码改动时都运行它们。如果你一时想不出该写什么断言，就应该仔细审视你的轨迹（traces）和失败模式。此外，也别不好意思让 LLM 帮你头脑风暴断言！

##### 第 1 步：编写有明确范围的测试

构思单元测试最有效的方法，是将你的 LLM 能力拆解为具体的功能（features）和场景（scenarios）。例如，Lucy 的一项功能是查找房地产房源，我们可以将其拆解为如下场景：

**功能：房源查找器（Listing Finder）**

待测功能是一个函数调用（function call），用于响应用户查找房地产房源的请求。例如：“Please find listings with more than 3 bedrooms less than $2M in San Jose, CA”（请帮我找加州圣何塞市 3 间以上卧室、价格低于 200 万美元的房源）。

LLM 会将这句话转换为一条在 CRM 中执行的查询。随后，断言会验证返回的结果数量是否符合预期。在我们的测试套件中，有三条用户输入分别触发下表中的各个场景，并执行对应的断言（为了便于说明，这是一个高度简化的示例）：

| Scenario | Assertions |
| --- | --- |
| 只有一条房源匹配用户查询 | len(listing_array) == 1 |
| 有多条房源匹配用户查询 | len(listing_array) > 1 |
| 没有房源匹配用户查询 | len(listing_array) == 0 |

此外还有一些不针对特定功能的通用测试。例如，下面这段代码就是一个通用测试，用于确保输出中不会暴露 UUID：

```
const noExposedUUID = message => {
  // Remove all text within double curly braces
  const sanitizedComment = message.comment.replace(/\{\{.*?\}\}/g, '')

  // Search for exposed UUIDs
  const regexp = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/ig
  const matches = Array.from(sanitizedComment.matchAll(regexp))
  expect(matches.length, 'Exposed UUIDs').to.equal(0, 'Exposed UUIDs found')
}
```

CRM 返回给 LLM 的结果包含一些不应展示给用户的字段，例如每条记录关联的 UUID。我们的提示词要求 LLM 不要在回复中包含 UUID，而我们则用一个简单的正则表达式来断言 LLM 的回复确实没有包含 UUID。

**Rechat 拥有数百个这样的单元测试。随着用户不断挑战 AI 或产品持续演进，我们会根据在数据中观察到的新失败案例不断更新这些测试。** 在你迭代 AI 系统（提示词工程、改进 RAG 等）时，这些单元测试对于快速获取反馈至关重要。随着产品成熟，许多人最终会超越单元测试阶段，转向其他层次的评测，但绝对不能跳过这一步！

##### 第 2 步：创建测试用例

要测试这些断言，你必须生成能够触发所有待测场景的测试用例或输入。我经常利用 LLM 来合成这些输入；例如，下面是 Rechat 用来为“创建和检索联系人”功能生成合成输入的一条提示词：

```
Write 50 different instructions that a real estate agent can give to his assistant to create contacts on his CRM. The contact details can include name, phone, email, partner name, birthday, tags, company, address and job.

For each of the instructions, you need to generate a second instruction which can be used to look up the created contact.

. The results should be a JSON code block with only one string as the instruction like the following:

[
  ["Create a contact for John (johndoe@apple.com)", 
  "What's the email address of John Smith?"]
]
```

使用上述提示词，我们可以生成如下所示的测试用例：

```
[ 
    [
        'Create a contact for John Smith (johndoe@apple.com) with phone number 123-456-7890 and address 123 Apple St.', 
        'What\'s the email address of John Smith?'
    ],
    [
        'Add Emily Johnson with phone 987-654-3210, email emilyj@email.com, and company ABC Inc.', 
        'What\'s the phone number for Emily Johnson?'
    ],
    [
        'Create a contact for Tom Williams with birthday 10/20/1985, company XYZ Ltd, and job title Manager.', 
        'What\'s Tom Williams\' job title?'
    ],
    [
        'Add a contact for Susan Brown with partner name James Brown, and email susanb@email.com.', 
    'What\'s the partner name of Susan Brown?'
    ],
…
]
```

对于每个测试用例，我们首先执行第一条用户输入来创建联系人，然后再执行第二条查询来检索该联系人。如果 CRM 返回的结果数量不恰好等于 1，我们就知道在创建或检索联系人的环节出了问题。同时，我们还可以运行通用断言，比如验证回复中不包含 UUID。在通过人工评测和调试观察数据的过程中，你必须不断更新这些测试。关键在于，在真实代表用户与系统交互方式的前提下，让这些测试尽可能具有挑战性。

你不需要等到有了生产数据才开始测试系统。你可以先对用户将如何使用你的产品做出有根据的推测，并生成合成数据。你也可以先让一小批用户使用产品，再用他们的实际使用情况来反哺和优化你的合成数据生成策略。判断你的测试和断言写得是否到位的一个重要信号，是模型很难通过它们——这些暴露出来的失败模式，正是你日后可以用微调等技术去攻克的问题。

顺便一提，与传统单元测试不同，你并不一定需要 100% 的通过率。通过率本质上是一个产品决策，取决于你愿意容忍多大程度的失败。

##### 第 3 步：定期运行并追踪你的测试

编排 Level 1 测试的方法有很多。Rechat 一直利用 CI 基础设施（如 GitHub Actions、GitLab Pipelines 等）来执行这些测试。不过，这一工作流环节的工具链尚处于早期阶段，正在快速演进。

我的建议是选择在你的技术栈中阻力最小的测试编排方式。除了追踪测试本身，你还需要持续追踪测试结果随时间的变化，这样才能看出自己是否在取得进展。如果你使用 CI，应该将指标以及对应的测试/提示词版本收集到 CI 系统之外，以便于分析和追踪。

我建议从简单开始，直接利用你现有的数据分析系统来可视化测试结果。例如，Rechat 使用 Metabase 来追踪其 LLM 测试结果随时间的变化。下图是 Rechat 用 [Metabase](https://www.metabase.com/) 搭建的仪表盘截图：

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_02_eceef048.png" alt="图 2" />
</p>

这张截图展示了我们在修复 Lucy 的某个特定错误（黄色部分）之前（左）与之后（右）该错误的出现频率。

#### Level 2：人工与模型评测

当你打下扎实的 Level 1 测试基础后，就可以转向那些单靠断言无法测试的验证方式。进行人工评测和基于模型的评测的前提，是记录你的轨迹（traces）。

##### 记录轨迹（Logging Traces）

Trace（轨迹）是软件工程中早已存在的概念，它记录了一连串事件，例如用户会话或请求在分布式系统中的流转路径。换句话说，tracing 是日志的逻辑分组。在 LLM 的语境下，trace 通常指你与 LLM 之间的对话。例如，一条用户消息，紧接着一条 AI 回复，再紧接着另一条用户消息，就构成了一个 trace。

目前用于记录 LLM trace 的解决方案越来越多。[2] Rechat 使用的是 [LangSmith](https://www.langchain.com/langsmith)，它既能记录 trace，又能让你以人类易读的方式查看它们，并提供一个交互式 playground 来迭代提示词。有时记录 trace 需要你对代码进行埋点；在这个案例中，Rechat 使用了 [LangChain](https://www.langchain.com/)，它会自动将 trace 事件记录到 LangSmith 中。下面是一张效果截图：

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_03_1f70ffe9.png" alt="图 3" />
</p>

我喜欢 LangSmith——它并不强制要求你使用 LangChain，而且直观易用。无论你选择哪种工具，搜索、过滤和阅读 trace 都是必不可少的核心功能。我发现有些工具甚至连这些基本功能都没有正确实现！

##### 审视你的轨迹（Looking At Your Traces）

**你必须彻底消除查看数据过程中的一切阻力。** 这意味着要以贴合业务领域的方式来渲染你的 trace。我经常发现，[自己搭建一个数据查看与标注工具往往更好](https://hamel.dev/notes/llm/finetuning/04_data_cleaning.html)，这样就能把所有需要的信息汇聚在同一个屏幕上。以 Lucy 为例，我们需要同时查看多个信息来源（trace 日志、CRM 等）才能搞清楚 AI 到底做了什么。这正是需要被消除的阻力。在 Rechat 的场景下，这意味着要补充展示以下信息：

1. 当前正在评测的是哪个工具（功能）和场景。
2. 该 trace 来自合成输入还是真实用户输入。
3. 用于在不同工具和场景组合之间切换的筛选器。
4. 指向当前记录对应的 CRM 页面和 trace 日志系统的链接。

针对我做过的每一个问题，我都搭建过这个工具的不同变体。有时，我甚至需要嵌入另一个应用，以便看到用户的实际交互界面。下图是我们为评测 Rechat 的 trace 而搭建的工具截图：

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_04_df0532f4.png" alt="图 4" />
</p>

另一个针对 Lucy 的设计选择是：我们注意到许多失败只是 LLM 最终输出中的小错误（如格式、内容等）。因此，我们决定让人工可以直接编辑最终输出，这样就能顺便为微调整理和修正数据。

这类工具可以用轻量级前端框架（如 Gradio、Streamlit、Panel 或 Shiny）在不到一天的时间内搭建出来。上图展示的工具就是用 Shiny for Python 构建的。此外，还有像 [Lilac](https://www.lilacml.com/) 这样的工具，它能利用 AI 对数据进行语义搜索和过滤，在调试问题时用来查找一组相似的数据点非常顺手。

我通常会从将样本标记为“好”或“坏”（good or bad）开始。我发现，相比二元评分，打分制或更细粒度的评级管理起来要麻烦得多。虽然有一些进阶技术可以提高人工评测的效率或准确性（例如[主动学习 active learning](https://en.wikipedia.org/wiki/Active_learning_(machine_learning))、[共识投票 consensus voting](https://supervisely.com/blog/labeling-consensus/) 等），但我建议从简单的方法起步。最后，和单元测试一样，你应该整理并分析人工评测的结果，以评估自己是否随着时间在不断进步。

正如后文将讨论的，这些标注好的样本既能衡量系统质量、验证自动化评测，又能为微调整理高质量的合成数据。

###### 你应该看多少数据？

经常有人问我应该检查多少数据。在起步阶段，你应该尽可能多地检查数据。作为底线，我通常会通读**所有**测试用例生成的 trace 以及用户生成的 trace。**你永远不能停止看数据——世上没有免费的午餐。** 不过，随着时间推移，你可以更多地采用抽样方式来减轻负担。[3]

##### 基于 LLM 的自动化评测

许多厂商想向你推销号称“无需人工再看数据”的工具。实际上，定期让人工至少抽检一部分 trace 是个好主意。我常常发现，“正确性”在某种程度上是主观的，你必须将模型与人类对齐。

你应该持续追踪基于模型的评测与人工评测之间的相关性，以此决定可以在多大程度上依赖自动化评测。此外，通过收集标注人员解释其判断依据的评语（critiques），你可以借助提示词工程或微调来不断迭代评测模型，使其与人类保持对齐。不过，对于评测模型的对齐，我更倾向于使用提示词工程。

我特别喜欢用 Excel 这种低技术门槛的工具来迭代模型评测与人类评测的对齐。例如，在另一个涉及[自然语言查询生成器](https://www.honeycomb.io/blog/introducing-query-assistant)的项目中，我每隔几天就会给同事 Phillip 发下面这样一份电子表格让他打分。表格包含以下信息：

1. **model response（模型回复）**：原始 LLM 做出的预测结果。
2. **model critique（模型评语）**：由另一个（通常更强大的）LLM 对原始 LLM 的预测所写的评价。
3. **model outcome（模型结论）**：评审模型给 `model response` 打出的“good”或“bad”二元标签。

随后，Phillip 会一次性为 25–50 条样本填上他自己版本的同类信息——也就是他的评语、结论和期望回复（即下图中以 `phillip_` 为前缀的列）：

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_05_56929de6.png" alt="图 5" />
</p>

这些信息让我能够持续迭代评审模型的提示词，使其随时间推移与 Phillip 达到充分对齐。这个过程也可以用电子表格以低技术门槛的方式轻松追踪：

<p align="center">
 <img src="./assets/36-hamel-your-ai-product-needs-evals/fig_06_878547f8.png" alt="图 6" />
</p>

这是一张电子表格截图，记录了我们尝试将基于模型的评测与人工评测者对齐的过程。

关于基于模型的评测，有几条通用建议：

- 使用你能负担得起的最强模型。要给出高质量的评价，通常需要很强的推理能力。相比生产环境中使用的模型，评测输出时你往往可以接受更慢但更强大的模型。
- 基于模型的评测是你大问题中的一个“元问题”（meta-problem）。你必须维护一个小型的评测体系来追踪它自身的质量。我有时会在这个阶段微调一个模型（但我尽量不这么做）。
- 在让模型评测者与人类对齐之后，你仍必须定期开展对齐检查，持续监控模型与人类之间的一致性。

在这个例子中，我们使用了模型与人工评测者之间的一致率（agreement），因为我们的数据集大致是均衡的（大约 50% 的样本是失败案例）。然而，通常并不建议使用原始一致率，因为在类别不平衡时它会具有误导性。相反，你通常应该分别衡量[精确率（precision）和召回率（recall）](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall)，以更准确地把握裁判模型（judge）的对齐程度。

构建一个优秀的评测模型，我最喜欢的一点在于：它的评语可以被用来筛选和整理高质量的合成数据，这一点我稍后会进一步展开。

#### Level 3：A/B 测试

最后，开展 A/B 测试来确保你的 AI 产品真正推动了你期望的用户行为或业务结果，总是一个好主意。LLM 产品的 A/B 测试与其他类型产品的 A/B 测试并没有太大区别。如果你想深入了解 A/B 测试，我推荐阅读 [Eppo 博客](https://www.geteppo.com/blog)（由我以前共事过的、在 A/B 测试领域堪称大牛的同事们创办）。

在充分准备好、并确信你的 AI 产品已经适合向真实用户展示之前，完全可以把这一阶段推后。这一层次的评测通常只适用于相对更成熟的产品。

#### 评测 RAG

除了将系统作为一个整体进行评测，你还可以单独评测 AI 的子组件，例如 RAG。如何评测 RAG 超出了本文的讨论范围，但你可以通过 [Jason Liu 的这篇文章](https://jxnl.github.io/blog/writing/2024/02/28/levels-of-complexity-rag-applications/)了解更多相关内容。

### 评测体系免费解锁的“超能力”

除了实现快速迭代，评测体系还能为你解锁微调（fine-tuning）和调试（debugging）能力，从而将你的 AI 产品推向新的高度。

#### 微调（Fine-Tuning）

Rechat 通过微调解决了许多单靠提示词工程无法克服的失败模式。**微调最擅长学习语法、风格和规则，而像 RAG 这样的技术则用于为模型提供上下文或最新事实。**

微调工作中 99% 的精力都花在收集覆盖 AI 产品功能面的高质量数据上。然而，如果你已经像 Rechat 一样建立了一套扎实的评测体系，你就已经拥有了一个强大的数据生成与整理引擎！我将在未来的文章中更详细地展开微调流程。[4]

##### 数据合成与整理

为了说明为什么一旦有了评测体系，数据整理与合成几乎就是顺手可得的，不妨设想这样一个场景：你想为前面提到的房源查找器创建更多微调数据。首先，你可以用类似下面这样的提示词让 LLM 生成合成数据：

```
Imagine if Zillow was able to parse natural language. Come up with 50 different ways users would be able to search listings there. Use real names for cities and neighborhoods.

You can use the following parameters:

<omitted for confidentiality>

Output should be a JSON code block array. Example:

[
"Homes under $500k in New York"
]
```

这与之前生成测试用例的做法几乎一模一样！接着，你可以用 Level 1 和 Level 2 测试过滤掉不符合要求的数据——也就是未通过断言或被评审模型判定为错误的样本。你还可以直接利用现有的人工评测工具来查看 trace，从中挑选和整理出用于微调的数据集。

#### 调试（Debugging）

当你收到用户投诉或发现 AI 产品出现错误时，你应当能够迅速完成调试。如果你拥有一套稳健的评测体系，你就已经具备了以下条件：

- 一个支持搜索和过滤的 trace 数据库。
- 一套能够帮助你标记错误和不良行为的机制（断言、测试等）。
- 能够帮你定位错误根因的日志搜索与导航工具（例如，错误可能出在 RAG、代码 Bug 或模型表现不佳上）。
- 针对错误做出修改并快速验证其有效性的能力。

简而言之，评测所需的基础设施与调试所需的基础设施之间存在着极其庞大的重叠。

### 结语

评测体系能打造出一个飞轮，让你以极快的速度迭代。这几乎总是人们在构建 AI 产品时卡壳的地方。希望这篇文章能让你对如何构建自己的评测体系建立起直觉。请牢记以下几点核心要点：

- 彻底消除查看数据过程中的**一切**阻力。
- 保持简单。不要盲目购买花哨的 LLM 工具，先把手头已有的东西用起来。
- 如果你没有看大量数据，那你的做法一定是错的。
- 不要依赖通用评测框架来衡量你的 AI 质量，而要针对自己的具体问题构建专属的评测体系。
- 编写大量测试，并频繁更新它们。
- 可以借助 LLM 来打通构建评测体系的卡点，例如用 LLM 来：
  - 生成测试用例和编写断言
  - 生成合成数据
  - 评价和标注数据等
- 将你的评测基础设施复用于调试和微调。

如果你想系统掌握 AI 评测（AI Evals），我与 [Shreya Shankar](https://www.sh-reya.com/) 共同开设了一门完整的课程 [AI Evals For Engineers & PMs](https://maven.com/parlance-labs/evals?promoCode=hamel-dev)。该课程会持续更新最新技术。

*本文改编自我与 Emil Sedgh 和 Hugo Browne-Anderson 在 [Vanishing Gradients 播客](https://vanishinggradients.fireside.fm/)中的[这次对谈](https://www.youtube.com/watch?v=B_DMMlDuJB0)。感谢 Jeremy Howard、Eugene Yan、Shreya Shankar、Jeremy Lewi 和 Joseph Gleasure 对本文的审阅。*

#### 脚注

1. 这并不是说人们偷懒。很多人只是不知道如何搭建评测体系，因此跳过了这些步骤。↩︎
2. 一些例子包括 [arize](https://arize.com/)、[human loop](https://humanloop.com/)、[openllmetry](https://github.com/traceloop/openllmetry) 和 [honeyhive](https://www.honeyhive.ai/)。↩︎
3. 一个合理的经验法则是：一直读日志，直到你觉得自己再也学不到任何新东西为止。↩︎
4. 如果你等不及，我很快将开设[这门关于微调的课程](https://maven.com/parlance-labs/fine-tuning)。↩︎
