# AI 评测高频疑难全解答与产品提效实战手册（Hamel Husain & Shreya Shankar 中文精译）

- **英文原标题**：Frequently Asked Questions About AI Evals & A Field Guide to Rapidly Improving AI Products
- **作者**：Hamel Husain & Shreya Shankar（业界影响力最大的 Applied AI Evals 课程联合主讲人）
- **原文链接**：
  - AI Evals FAQ：https://hamel.dev/blog/posts/evals-faq/
  - 产品快速提效实战手册：https://hamel.dev/blog/posts/field-guide/
- **对应教程章节**：Ch 05（Error Analysis 与黄金集）、Ch 06–07（Judge 校准与实操避坑）

---

## 一、核心方法论总纲：Analyze → Measure → Improve

Hamel Husain 与 Shreya Shankar 将无数团队的成败经验浓缩为一套极简但威力巨大的三步工作流：
1. **Analyze（深度错误分析）**：在写任何自动化评分器之前，先由领域核心负责人（Domain Expert / Benevolent Dictator）亲自通读 50–100 条真实 Trace，做 **Open Coding（自由记笔记）→ Axial Coding（归类互斥失败模式）**；
2. **Measure（构建并校准度量体系）**：只为高频且高痛点的失败模式建指标——能写代码断言的绝不用 LLM Judge；必须用 LLM Judge 时坚持 **二分类（Pass/Fail）+ Critique**，并拿专家盲标集反复测 **TPR / TNR** 直到高度对齐；
3. **Improve（精准修复与回归闭环）**：针对占比最高的失败簇修 Prompt、修检索、修工具或微调，跑回归集验证是否真改善且未引入新退化，然后开启下一轮飞轮。

---

## 二、工程师最常问的 6 大评测痛点直击（FAQ 核心精译）

1. **问：我应该直接买/用评测平台自带的“通用幻觉分 / 相关性分 / 礼貌分”吗？**
   - *答*：**不要！** 通用开箱即用指标定义模糊，极易带来虚假安全感。花 2 小时做 Error Analysis 写出的 5 条业务专属二分类检查项，价值远胜 20 个花哨的通用 0–1 分数。
2. **问：什么时候该用合成数据（Synthetic Data）？怎么防同质化？**
   - *答*：冷启动没真实流量、或补齐长尾高危边界场景时非常有用；但绝不能只写一句“帮我生成 50 条测试用例”，必须先列**多维特征组合表（Dimensions × Values，如用户角色 × 业务场景 × 异常噪声类型）**再按组合逐条生成并人工抽检。
3. **问：应该让多少人一起标注金标集？**
   - *答*：早期不要拉一群外包或委员会投票吵架！指定一位最懂业务的首席裁决者（Benevolent Dictator）先定出统一锐利的标准，等标准稳定后再扩展多人标注并计算标注员间一致性（Cohen's $\kappa$）。
4. **问：非确定性模型跑测试集每次结果都变怎么办？**
   - *答*：关键用例跑多次 Trial 统计均值与一致性（`pass^k`），对比改动时用配对统计检验判断是否为显著变化，并把温度（`temperature`）控制在合理区间。
5. **问：测试集到底需要多大才够？**
   - *答*：不要被“必须上千条”吓退——**50–100 条高信噪比真实失败与边界用例**就已经能支撑极高效的早期迭代，再通过线上 Badcase 持续滚雪球壮大。
6. **问：怎么评估多轮对话或长链路 Agent？**
   - *答*：将 Trace 拆解为“**首次出错的转折点（First Failure Point）**”做归因统计——多数长链路崩溃都是前面第 2 步检索或工具参数错引发的多米诺骨牌效应，抓住首个失效节点就能一击治本。

---

## 三、原文正文逐句完整翻译

> 说明：以下为原论文 HTML 正文（[https://hamel.dev/blog/posts/evals-faq/](https://hamel.dev/blog/posts/evals-faq/)）逐句完整中译，完整保留原文结构、居中原图、数据表格与数学公式。

本文整理了 Shreya 和我在向 5,000 多名工程师和产品经理[教授](https://maven.com/parlance-labs/evals?promoCode=evals-info-book) AI 评测（AI Evals）课程期间最常收到的问题。*提示：这些观点立场鲜明，代表在大多数情况下行之有效的实践，并非放之四海而皆准的真理，请结合实际情况自行判断。*

### 如何使用本 FAQ

你可以直接浏览感兴趣的问题，或从下方选择一份指南，按精选阅读路径系统学习相关 FAQ 与延伸文章。

| 你目前处于哪个阶段？ | 这说的是我 |
| --- | --- |
| [我是评测新手](https://hamel.dev/notes/llm/evals/start/new-to-evals/index.html) | 我听说过这个词，但不确定评测具体包含哪些内容，也不确定自己是否需要它。 |
| [我不知道该测什么](https://hamel.dev/notes/llm/evals/start/getting-started/index.html) | 我正在构建一款 AI 产品，但还没弄清楚该衡量哪些失败情形，或者怎样才算表现良好。 |
| [我不信任我的评测分数](https://hamel.dev/notes/llm/evals/start/trust-your-evals/index.html) | 我们已经有了评测，但分数和我们对输出的判断不一致，或者测试全通过了但用户依然遇到问题。 |
| [我的产品感觉太难评测了](https://hamel.dev/notes/llm/evals/start/hard-to-evaluate/index.html) | 我们的输出带有主观性、篇幅很长或涉及很多步骤，连懂行的人也很难判断它到底对不对。 |
| [评测太耗时间或太花钱](https://hamel.dev/notes/llm/evals/start/reduce-eval-cost/index.html) | 我们在审查输出、维护测试或运行评测器上投入了过多精力。 |

#### 全部问题

按章节浏览所有问题。

- 入门与基础概念（Getting Started & Fundamentals）
  - Q：什么是 AI 评测（AI Evals）？
  - Q：什么是链路追踪（Trace）？
  - Q：最小可行的评测配置（Minimum Viable Evaluation Setup）是什么样的？
  - Q：我应该将多少开发预算分配给评测？
  - Q：鉴于 AI 发展如此之快，今天的评测方法在 5-10 年后还会适用吗？
  - Q：我该如何说服团队在评测上进行投入？
- 错误分析与数据收集（Error Analysis & Data Collection）
  - Q：为什么“错误分析（Error Analysis）”在 AI 评测中如此重要，应该如何开展？
  - Q：在标注数据之前，我需要先准备参考答案或评分标准（Rubric）吗？
  - Q：不是模型导致的问题，我也应该记录下来吗？
  - Q：构建评测需要多少条样本？
  - Q：除了用户反馈之外，我该如何发掘有问题的 Trace 以供审查？
  - Q：我应该以多高的频率对生产系统重新运行错误分析？
  - Q：当我的“黄金（Gold）”评测数据集过时时，该怎么办？
  - Q：生成合成数据（Synthetic Data）的最佳方法是什么？
  - Q：有哪些场景下合成数据可能并不可靠？
  - Q：当 Trace 中包含敏感数据时，该如何开展评测？
  - Q：当我的插件运行在别人的宿主框架（Harness）中时，该如何收集 Trace？
  - Q：当系统需要处理多样化的用户查询时，该如何设计评测？
  - Q：如何高效地对生产环境的 Trace 进行抽样审查？
- 评测设计与方法论（Evaluation Design & Methodology）
  - Q：为什么推荐二元（通过/失败）评测，而不是 1-5 分制（李克特量表）？
  - Q：如何将多项评测合并为一个单一指标？
  - Q：面向利益相关者展示的优秀评测仪表盘应该长什么样？
  - Q：我应该践行评测驱动开发（Eval-Driven Development）吗？
  - Q：我应该为发现的每一种失败模式都构建自动化评测器吗？
  - Q：应该选用哪个模型或 LLM 来构建自动化评测？
  - Q：我可以用 Jev 来做评测吗？
  - Q：我如何知道自己是否可以信任自动化评测器？
  - Q：如果我的 LLM 裁判（LLM Judge）始终无法与人工评审达成一致，该怎么办？
  - Q：我应该使用“开箱即用”的评测指标吗？
  - Q：相似度指标（BERTScore、ROUGE 等）对评测 LLM 输出有用吗？
  - Q：主任务和评测可以使用同一个模型吗？
  - Q：我应该给 LLM 裁判提供多少上下文？
  - Q：如何评测模型表达不确定性或“知之为知之，不知为不知”的能力？
- 人工标注与流程（Human Annotation & Process）
  - Q：应该安排多少人来标注我的 LLM 输出？
  - Q：如何让 AI 的输出更容易被人工评测？
  - Q：产品经理和工程师应该协作开展错误分析吗？具体怎么做？
  - Q：如果我不是领域专家，我还能参与评测工作吗？
  - Q：如何评测我不懂的语言所生成的输出？
  - Q：我应该将标注和打标工作外包给第三方吗？
  - Q：如何审查一条非常庞大的 Trace？
  - Q：评测中的哪些环节可以用 LLM 实现自动化？
  - Q：我应该停止手写提示词，转而使用自动化工具吗？
- 工具与基础设施（Tools & Infrastructure）
  - Q：我应该自建自定义标注工具，还是使用现成的产品？
  - Q：一个好用的自定义 LLM 输出审查界面应该具备哪些特点？
  - Q：评测工具链中存在哪些缺口，需要我做好自行填补的准备？
  - Q：内部评测平台应该在跨团队层面标准化哪些内容？
  - Q：你们最喜欢的评测厂商是哪家？
  - Q：我应该如何对提示词进行版本控制和管理？
  - Q：哪些内容应该放进系统提示词（System Prompt），哪些应该放进用户提示词（User Prompt）？
- 生产环境与部署（Production & Deployment）
  - Q：评测在 CI/CD 与生产环境监控中的使用方式有何不同？
  - Q：我应该以多高的频率运行评测？
  - Q：护栏（Guardrails）和评测器（Evaluators）有什么区别？
  - Q：我的评测器能否同时用于在生产环境中自动*修复*或*纠正*输出？
  - Q：我应该在模型选型上花多少时间？
- 领域特定应用（Domain-Specific Applications）
  - Q：RAG 已死吗？
  - Q：我该如何评测一个编程智能体（Coding Agent）？
  - Q：我该如何着手评测我的 RAG 系统？
  - Q：文档处理任务中该如何选择合适的分块大小（Chunk Size）？
  - Q：如何调试多轮对话（Multi-Turn Conversation）的 Trace？
  - Q：如何评测包含人工接管（Human Handoff）的会话？
  - Q：如何评测复杂的多步骤工作流？
  - Q：如何评测智能体工作流（Agentic Workflows）？

### 入门与基础概念

#### Q：什么是 AI 评测（AI Evals）？

AI 评测（AI Evals）是用来告诉你 AI 系统是否按预期工作的测试。当产品偏离用户需求或业务目标时，它们会为团队提供反馈；它们捕获的失败案例也会成为你用来改进系统的数据。

更正式地说，评测是对质量的系统性度量。每项评测在相关样本上检查某一种行为，并返回分数或结构化评审结果。大多数 AI 产品都需要多项评测，因为它们可能以多种不同的方式失败。

当你听到“evals（评测）”这个词时，它通常指以下两种概念之一：模型基准测试（Model Benchmarks）或产品评测（Product Evals）。

##### 模型基准测试

模型基准测试在共享任务上横向比较通用模型。模型提供商在发布新模型时会公布这些基准测试结果。常见例子包括：用于研究生级别科学推理的 **GPQA Diamond**、用于智能体在命令行环境中完成复杂工作的 **Terminal-Bench**，以及涵盖广泛学科知识与推理能力的 **MMLU**。这些分数可以帮助你挑选一个有潜力的模型作为起点。但要评估模型在你自家任务上的质量，你需要的是产品评测，我们接下来会讨论这一点。

##### 产品评测

产品评测衡量你具体的 AI 产品是否做到了你想让它做的事。它们将你对“什么是良好产品体验”的判断，转化为可以持续追踪的指标。产品评测涵盖产品的全部组件，包括模型、提示词、检索、工具以及应用代码。这类评测聚焦于捕获对用户和业务真正重要的失败情形。

以一个订单取消智能体为例。它的产品评测可能会检查：它是否选中了正确的订单，以及是否在等待取消工具执行成功之后才告知用户订单已取消。在 GPQA Diamond 或 Terminal-Bench 上拿到高分并不能为你提供这方面的信息，因为这些基准测试根本无法访问你的系统。

实现产品评测有多种机制，包括代码断言、人工评审、LLM 裁判（LLM Judges）和线上实验。具体选用哪种方法取决于所衡量的失败类型，[本系列文章](https://hamel.dev/notes/llm/evals/index.html)对此有更详细的探讨。

在 [AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/index.html) 的其余部分，我们将聚焦于产品评测。它始于分析 Trace 以发现真实的失败模式；接着我们将重要失败转化为有针对性的评测，并用评测结果指导修改；最后，[重新运行评测](https://hamel.dev/blog/posts/evals/index.html#step-3-run-track-your-tests-regularly)会告诉我们系统是否真的有所改进。

##### 从哪里开始学习评测

如果你对面向具体产品的评测完全陌生，可以先阅读以下文章：

|  | 指南 | 涵盖内容 |
| --- | --- | --- |
| [<p align="center">  <img src="./assets/55-hamel-evals-faq/fig_01_380b2568.webp" alt="Your AI Product Needs Evals cover" /> </p>  <div align="center">  *《你的 AI 产品需要评测》封面*  </div>](https://hamel.dev/blog/posts/evals/index.html) | [第 1 部分](https://hamel.dev/blog/posts/evals/index.html)：**Your AI Product Needs Evals**（你的 AI 产品需要评测） | 通过范围明确的测试、Trace 审查、人工评测和实验，构建领域特定的评测体系。 |
| [<p align="center">  <img src="./assets/55-hamel-evals-faq/fig_02_a2b43590.webp" alt="Using LLM-as-a-Judge For Evaluation cover" /> </p>  <div align="center">  *《使用 LLM-as-a-Judge 进行评测》封面*  </div>](https://hamel.dev/blog/posts/llm-judge/index.html) | [第 2 部分](https://hamel.dev/blog/posts/llm-judge/index.html)：**Using LLM-as-a-Judge For Evaluation: A Complete Guide**（使用 LLM-as-a-Judge 进行评测：完整指南） | 捕获领域专家的判断，使用 LLM 裁判将其自动化，并对照人工标签验证裁判的可靠性。 |
| [<p align="center">  <img src="./assets/55-hamel-evals-faq/fig_03_8d856f98.webp" alt="A Field Guide to Rapidly Improving AI Products cover" /> </p>  <div align="center">  *《快速改进 AI 产品的实战指南》封面*  </div>](https://hamel.dev/blog/posts/field-guide/index.html) | [第 3 部分](https://hamel.dev/blog/posts/field-guide/index.html)：**A Field Guide to Rapidly Improving AI Products**（快速改进 AI 产品的实战指南） | 借助错误分析、真实数据与可信赖的评测，运转起可持续的产品改进闭环。 |

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-are-llm-evals.html)

#### Q：什么是链路追踪（Trace）？

Trace（链路追踪）是从单次初始用户查询直到最终响应期间，所有操作、消息、工具调用和数据检索的完整记录。它涵盖了会话中所有智能体、工具及系统组件的每一个步骤：多条用户消息、助手回复、检索到的文档以及中间的工具交互过程。

**术语说明：** 不同的可观测性厂商对 Trace 和 Span 的定义各不相同。[Alex Strick van Linschoten 的分析](https://mlops.systems/posts/2025-06-04-instrumenting-an-agentic-app-with-arize-phoenix-and-litellm.html#llm-tracing-tools-naming-conventions-june-2025)重点展示了这些差异（见下方截图）：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_04_22853c48.webp" alt="图 4" />
</p>

<div align="center">

*截至 2025-07-02 各厂商在 Trace 定义上的差异*

</div>

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-is-a-trace.html)

#### Q：最小可行的评测配置（Minimum Viable Evaluation Setup）是什么样的？

从错误分析开始，而不是从搭建基础设施开始。每当你做出重要改动时，花 30 分钟手动审查 20-50 条 LLM 输出。指定一位了解用户的领域专家担任质量决策者（即所谓的“仁慈独裁者（benevolent dictator）”）。

**使用 Notebook** 来审查 Trace 和分析数据，或者借助 Claude、Codex 这样的 AI 编程助手构建你自己的自定义标注界面。无论采用哪种方式，你都可以自由编写代码、可视化数据并快速迭代。下方[视频](https://youtu.be/aqKUwPKBkB0?si=5KDmMQnRzO_Ce9xH)展示了在 Notebook 中构建的一个简易标注界面。

[在 YouTube 上观看《Build Your Own Eval Tools With Notebooks!》](https://www.youtube.com/watch?v=aqKUwPKBkB0)

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/whats-a-minimum-viable-evaluation-setup.html)

#### Q：我应该将多少开发预算分配给评测？

需要认识到，评测是开发过程的一部分，而不是一项单独的预算条目，就像调试是软件开发的一部分一样。

你应该始终坚持开展[错误分析](https://www.youtube.com/watch?v=qH1dZ8JLLdU)。当你通过错误分析发现问题时，其中许多只是简单的 Bug，你可以立即修复。这些修复并不需要单独的评测基础设施，它们本来就是开发工作的一部分。

是否构建自动化评测器，归根结底是一笔成本收益账。如果一个简单的断言或正则表达式检查就能捕获某个错误，那成本极低，通常很值得做；但如果你需要去对齐一个 LLM-as-a-Judge 评测器，就要权衡这种失败模式是否值得这样的投入。

在我们参与过的项目中，**我们在错误分析和评测上花费了 60%-80% 的开发时间**。请做好心理准备：你的大部分精力都会花在理解失败（也就是看数据）上，而不是构建自动化检查上。

请[警惕盲目追求高评测通过率](https://ai-execs.com/2_intro.html#a-case-study-in-misleading-ai-advice)。如果你的评测通过率达到了 100%，很可能说明你的测试对系统的挑战还不够大。70% 的通过率反而可能意味着这是一套更有意义的评测，真正对你的应用进行了压力测试。把精力放在帮你捕获真实问题的评测上，而不是那些只为了让指标好看的评测上。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-much-of-my-development-budget-should-i-allocate-to-evals.html)

#### Q：鉴于 AI 发展如此之快，今天的评测方法在 5-10 年后还会适用吗？

会的。即便模型已经做到完美无缺，你仍然需要验证它们是否在解决正确的问题。对系统性错误分析、领域特定测试以及监控的需求依然会非常重要。

今天的提示词工程技巧或许会过时，但你仍然需要理解失败模式。此外，LLM 无法读懂你的心思，而且[研究表明](https://arxiv.org/abs/2404.12272)，人们必须通过观察 LLM 的实际行为，才能将自己的需求准确地外化表达出来。

若想更深入地了解这一争论，可以参考这两种针锋相对的观点：[《The model is the product》（模型即产品）](https://m.youtube.com/watch?si=qknrtQeITqJ7VsJH&v=4dUFIRj-BWo&feature=youtu.be) 与 [《The model is NOT the product》（模型并非产品）](https://www.youtube.com/watch?v=EEw2PpL-_NM)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/will-these-evaluation-methods-still-be-relevant-in-5-10-years-given-how-fast-ai-is-changing.html)

#### Q：我该如何说服团队在评测上进行投入？

不要试图向团队推销“evals”这个概念。相反，直接向他们展示你在看数据时发现了什么。

先由你自己动手做错误分析。翻看 50 到 100 条真实的用户对话，找出产品最常见的失败方式。用这些发现，借助数据讲一个好故事。

向你的团队展示：

- 你发现的高频失败模式清单。
- 显示高影响错误发生频率的指标。
- 用户与产品交互时令人意想不到的方式。
- 你发现并修复的 Bug 报告，将其表述为“已预防的生产环境事故”。

把评测定位为开发流程的组成部分，而非可有可无的测试。维护一份持续更新的日志，记录你捕获的错误、得出的经验、采取的修复措施以及避免的潜在影响，并按周或按月分享。像“我们在用户看到之前拦截了 47 个问题”这样具体的报告，远比关于评测的抽象宣讲更能让人直观看到价值。

这种做法能够建立信任。不要只展示仪表盘和指标，要讲述你在数据中发现的故事。通过叙述你的发现，你在向团队传递自己学到的东西，从而立即创造价值。当你修复一个问题后，展示该特定问题的错误率如何下降。很快，团队就会看到进展，并主动问你是怎么做到的。让结果而非方法论来主导对话。

这与经典的机器学习项目非常相似：结果具有探索性，进展取决于[持续迭代实验](https://hamel.dev/blog/posts/field-guide/#your-ai-roadmap-should-count-experiments-not-features)。在这种情况下，分享每次实验的收获至关重要，这样才能展现进展并鼓励团队继续投入。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-make-the-case-for-investing-in-evaluations-to-my-team.html)

### 错误分析与数据收集

#### Q：为什么“错误分析（Error Analysis）”在 AI 评测中如此重要，应该如何开展？

错误分析是**评测中最重要的活动**。错误分析帮你决定一开始到底该写哪些评测。它让你能够识别出你的应用和数据所特有的失败模式。具体流程包括：

##### 1. 创建数据集

收集具有代表性的用户与 LLM 交互的 Trace。如果你目前还没有数据，可以先生成合成数据作为起步。

##### 2. 开放式编码（Open Coding）

人工标注者（理想情况下是一位“仁慈独裁者”）逐条审查 Trace，并写下开放式的观察笔记，记录任何问题。这一过程类似于“写日记”，改编自定性研究方法论。在查看智能体给出的建议之前，先自己动手标注至少 30 条 Trace。刚开始时，建议重点记录一条 Trace 中观察到的第一个失败点，因为上游错误往往会引发下游问题；当然如果可行，也可以标记所有彼此独立的失败。这一步应由[领域专家](https://hamel.dev/blog/posts/llm-judge/#step-1-find-the-principal-domain-expert)来执行。

##### 3. 主轴编码（Axial Coding）

将开放式笔记归类为一套“失败分类体系（Failure Taxonomy）”。换句话说，把相似的失败归入不同的类别。主轴编码是最关键的一步。最后，统计每个类别下的失败数量。你可以借助 LLM 来辅助完成这一步。

##### 4. 迭代精炼

让你的智能体对数据进行聚类，并挑选出一个多样化的初始样本集。在你完成前 30 条人工标注后，让智能体在剩余 Trace 中搜索与你所描述失败相似的疑似案例。逐一接受或拒绝它的建议，并不断迭代，直到达到[理论饱和（Theoretical Saturation）](https://delvetool.com/blog/theoreticalsaturation)——即继续审查新样本已不再揭示新的失败模式，也不会改变现有分类。

大约 100 条多样化的 Trace 组成的工作池，是这种人机协作闭环的一个实用护栏。智能体可以将你的注意力聚焦在最具信息量的 Trace 上，因此你不再需要按顺序逐条读完全部 100 条。关于各类评测需要多少样本的完整拆解，请参阅下文对应问答。

你应该频繁重温这一流程。还有一些更进阶的高效[数据抽样方法](https://hamel.dev/blog/posts/evals-faq/how-can-i-efficiently-sample-production-traces-for-review.html)，例如聚类、按用户反馈排序以及按高概率失败模式排序。假以时日，你会对“数据里哪里容易出问题”培养出敏锐的嗅觉。

千万不要跳过错误分析。它能确保你构建的评测指标扎根于真实的应用行为，而不是依赖适得其反的通用指标（尽管大多数平台都会引导你去用那些通用指标）。想看错误分析如何发挥作用的实例，请观看[这段视频](https://www.youtube.com/watch?v=e2i6JbU2R-s)或阅读这篇[博客文章](https://hamel.dev/blog/posts/field-guide/)。

下方是我们的一位学员 [Pawel Huryn](https://www.linkedin.com/in/pawel-huryn/) 绘制的错误分析流程图，展示了它如何融入整体评测流程：

<p align="center">
 <img src="./assets/55-hamel-evals-faq/fig_05_9de79177.webp" alt="Infographic showing an error-analysis workflow: review traces, refine failure modes, recode examples, then build application-specific evaluators" />
</p>

<div align="center">

*展示错误分析工作流的信息图：审查 Trace、提炼失败模式、重新编码样本，然后构建面向具体应用的评测器*

</div>

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)

#### Q：在标注数据之前，我需要先准备参考答案或评分标准（Rubric）吗？

不需要。在看过样本之前就先写评分标准，反而可能会碍事。

我们先厘清两个定义：

- 参考答案（Reference Answer）是一个正确回复的示例。
- 评分标准（Rubric）是一套用于评判回复的准则，例如回复是否遵循了退款政策。

两者都能派上用场，但请把你最初的预期当作一个起点，之后随时准备修订。

通常更好的做法是先审查一批样本，再制定详细的评分标准。如果过早定好标准，评审者往往会过于专注于逐条核对清单，从而忽略标准之外的问题。留出空间让评审者去发现你未曾预料到的问题至关重要。这种对“什么是好输出”认知的变化，被称为[“标准漂移（Criteria Drift）”](https://arxiv.org/abs/2404.12272)。

举个例子，假设你有一个处理退款的客服智能体，它按照政策将退款请求转接给人工处理。你可能只有在读过几条真实交互记录后，才会意识到这个流程让用户非常抓狂。千万不要低估在审查样本过程中发生标准漂移的程度！

我们推荐使用[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)来系统地审查样本，并决定哪些内容应该纳入评分标准。具体做法是写下关于“哪里看起来不对劲”的开放式笔记，然后将相似笔记归类，看哪些问题反复出现。可以观看这场[现场演示](https://www.youtube.com/watch?v=BsWxPI9UM4c)了解完整操作流程。

完成错误分析后，你就能结合用户行为和应用表现写出更好的评分标准。你还应该[定期](https://hamel.dev/blog/posts/evals-faq/how-often-should-i-re-run-error-analysis-on-my-production-system.html)重新开展错误分析，确保评分标准始终与时俱进。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/do-i-need-a-reference-answer-before-annotating-data.html)

#### Q：不是模型导致的问题，我也应该记录下来吗？

是的。在审查交互记录时，凡是降低产品实用性的问题都要记下来。这包括与模型毫无关系的缺失功能或故障功能。此外，此时先不要纠结错误为什么会发生，根因分析应当留到你确定好修复优先级之后再做。

例如，客服智能体可能告诉顾客订单已发货，却没有提供物流追踪链接。即便你的 AI 根本没有获取物流链接的能力，也要把这个问题记录下来。构建评测的前提是通过[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)识别问题并确定修复优先级。其中一些问题最终可能属于工程或设计问题，[并不需要](https://hamel.dev/blog/posts/evals-faq/should-i-build-automated-evaluators-for-every-failure-mode-i-find.html)自动化评测器，但它们同样非常重要，必须修复！

最后，我们发现推迟根因分析、先专注于记录问题本身，能够让你在浏览更多数据的同时写出质量更高的标注。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-record-problems-that-arent-the-models-fault.html)

#### Q：构建评测需要多少条样本？

构建评测是一条流水线，每个阶段所需的数据量各不相同。我们在下表中逐一说明这些阶段：

| 阶段 | 具体做法 |
| --- | --- |
| 1. 审查应用 | 阅读 Trace 并记录应用失败的方式。这一过程称为[错误发现（Error Discovery）](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)。从 100 条多样化的 Trace 开始，并亲自标注至少前 30 条。 |
| 2. 创建并验证评测器 | 在两种评测器之间做选择。当客观规则能够识别失败时，使用[基于代码的评测（Code-Based Eval）](https://hamel.dev/blog/posts/evals/index.html#level-1-unit-tests)，为每个条件和重要边界情况都包含通过（Pass）和失败（Fail）样本。当失败需要人工判断时，使用 [LLM 裁判（LLM Judge）](https://hamel.dev/blog/posts/llm-judge/index.html)，为每种失败模式标注 100 到 200 条样本。 |
| 3. 构建可复用的评测集 | 收集代表重要工作流和已确认失败的样本。每当你修改应用时就运行这套评测集。这类数据集通常会增长到 100 条或更多样本。 |

##### 阶段 1：审查 Trace 以发现失败

Trace 是用户与你的应用单次会话的完整记录。让编程智能体帮你对初始样本池进行抽样，使其覆盖不同用户和工作流。我们的 [evals 插件](https://github.com/ai-evals-course/evals-skills)可以协助抽样，并为你的 Trace 搭建一个标注界面。

###### 亲自审查至少 30 条 Trace

我们建议在让智能体提出失败建议之前，先通过[错误发现](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)流程亲自标注至少 30 条 Trace。站在用户视角，用自由文本记下所有看起来不对劲的地方。这些样本会为智能体提供一份关于你判断标准的具体记录。

第一轮请务必保持人工操作。如果智能体过早开始猜测问题，它的猜测会左右你的判断，你可能会漏掉那些依赖产品上下文或取决于你对“良好用户体验”定义的失败。

标注完 30 条之后，再让智能体在剩余样本池中搜索相似案例。亲自审查它的每一条建议：逐一接受或拒绝，并在它误解你的标准时及时纠正。

###### 何时停止

持续审查，直到新的 Trace 不再揭示新的失败模式，也不会改变现有分类。定性研究者将此称为[理论饱和](https://delvetool.com/blog/theoreticalsaturation)。我们建议至少审查 100 条 Trace；只要你还在不断有新发现，就继续往后看。

如果你想看整个流程的现场演示，可以观看这段[实操演示视频](https://youtu.be/tqUDjc1HzO4)。视频展示了 Shreya Shankar 如何借助智能体快速审查 Trace，同时始终由人类主导失败标准的制定。

这一轮审查的产物是一份失败分类体系（Failure Taxonomy），即列出你的应用具体会以哪些方式失败。用这份分类体系来决定要构建哪些评测器。

##### 阶段 2：创建并验证评测器

为每一种重要的失败模式选择一个评测器。评测器的类型决定了你需要多少条带标签的样本。基于代码的评测适用于客观规则；LLM 裁判适用于需要人工判断的失败。

###### 基于代码的评测需要覆盖率

当确定性规则就能识别失败时，使用基于代码的评测。例如检查 JSON 能否正确解析，或者工具调用是否使用了正确的参数。

所需样本数量取决于检查所覆盖的场景。至少要为每个条件都包含应当通过（Pass）和应当失败（Fail）的样本，并加入你在错误发现阶段找到的重要边界情况。仅包含一条规则的检查，可能只需要几条通过样本和几条失败样本。

###### LLM 裁判需要带标签的样本

当失败需要主观判断或领域特定判断时，使用 LLM 裁判。为每种失败模式计划标注 100 到 200 条样本。如果错误发现阶段已经标注过匹配该失败模式的 Trace，可以直接复用，然后再继续收集直到达到该数量区间。标签应当来自可信赖的[领域专家](https://hamel.dev/blog/posts/evals-faq/how-many-people-should-annotate-my-llm-outputs.html)，并且包含足够多的通过和失败样本，以便同时评估两类情况。

将这些样本划分为训练集（train）、开发集（dev）和测试集（test）。用 10% 到 20% 作为可能放进提示词的训练样本；用 40% 到 45% 作为开发集来打磨裁判；保留剩余 40% 到 45% 用于唯一一次最终测试。如果条件允许，在开发集和测试集中各包含 30 到 50 条通过样本以及 30 到 50 条失败样本。

[验证指南](https://hamel.dev/blog/posts/llm-judge/index.html#how-do-you-validate-an-llm-judge-against-human-labels)详细说明了完整流程，[裁判验证闪卡](https://hamel.dev/notes/llm/evals/flashcards/7-how-to-trust-a-llm-judge.png)也是很好的视觉参考。

验证好评测器之后，就可以组装你在开发过程中反复运行的样本集了。

##### 阶段 3：构建可复用的评测集

从错误发现阶段中捕获了重要失败模式的样本起步，并随时把新确认的失败加入其中。

一个专门构建的评测集通常会增长到 100 条或更多样本。最终规模由覆盖面决定：每条重要工作流和每种已知失败都应有代表样本，同时数据集的运行成本要足够低，方便频繁执行。基于代码的检查和 LLM 裁判可以在同一批样本上运行。[CI 评测](https://hamel.dev/blog/posts/evals-faq/how-are-evaluations-used-differently-in-cicd-vs-monitoring-production.html) FAQ 解释了如何在开发过程中使用这套数据集。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-many-examples-do-i-need-for-an-eval.html)

#### Q：除了用户反馈之外，我该如何发掘有问题的 Trace 以供审查？

虽然用户反馈是锁定问题 Trace 的好方法，但其他手段同样很有用。以下是三种互补的方法：

##### 从随机抽样开始

最简单的方法是随机抽取一批 Trace 进行审查。如果你发现的问题很少，就升级为压力测试：构造刻意挑战提示词约束的查询，看看 AI 是否遵守你的规则。

##### 使用现有评测进行初筛

利用已有的评测找出存在问题的 Trace 和潜在隐患。一旦定位到这些样本，你就可以按照常规评测流程，从错误分析开始进一步深入。

##### 借助高效抽样策略

若想更精细地发掘 Trace，可以采用异常值检测、按指标排序和分层抽样来寻找有价值的 Trace。即便通用指标并不能直接衡量质量，它们也可以作为探索信号，帮你筛选出值得审查的 Trace。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-surface-problematic-traces-for-review-beyond-user-feedback.html)

#### Q：我应该以多高的频率对生产系统重新运行错误分析？

每当你做出重大改动时——包括新功能上线、提示词更新、切换模型或重大 Bug 修复——都应重新运行错误分析。一个实用的经验法则是设定目标：每个审查周期*至少*审查 100 条以上的新鲜 Trace。我们见过的典型审查周期通常在 2 到 4 周之间。关于如何高效抽样 Trace，请参阅下文对应的 FAQ。

在两次大规模分析之间，每周审查 10-20 条 Trace，重点关注异常值：异常冗长的对话、包含多次重试的会话，或被自动化监控标记出来的 Trace。根据系统稳定性和使用量增速调整频率：新系统需要每周分析，直到失败模式趋于稳定；成熟系统在用户行为模式没有变化的情况下，可能只需每月分析一次。每当发生线上事故、用户投诉激增或指标漂移时，务必立即开展分析。使用规模的扩张总会带来新的边界情况。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-often-should-i-re-run-error-analysis-on-my-production-system.html)

#### Q：当我的“黄金（Gold）”评测数据集过时时，该怎么办？

随着产品和用户的变化，评测数据集自然会变得过时。请通过定期[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)发现新问题，并更新你的样本或参考答案。[审查频率](https://hamel.dev/blog/posts/evals-faq/how-often-should-i-re-run-error-analysis-on-my-production-system.html)取决于你的业务场景以及产品或用户行为的变化速度。

像单元测试一样，评测能捕获修复后又复发的问题。然而，评测的维护和运行成本往往远高于单元测试。因此，你应当权衡每项评测的成本与其信号的价值。如果[所有测试一直全部通过](https://hamel.dev/blog/posts/evals-faq/how-much-of-my-development-budget-should-i-allocate-to-evals.html)，这就说明该评测的价值已经下降，应该降低运行频率或将其退役。对于 LLM-as-a-Judge 这类昂贵的评测，淘汰节奏应当比廉价评测更果断。

随着评测集不断变化，新分数可能不再能与旧分数直接横向比较。这完全没关系！评测的目的之一就是为你提供可以持续爬坡优化（hill climb）的挑战。随着产品演进，这些挑战理应随之更新，以推动你不断进步。

如果要在更长的时间跨度上用指标追踪进展，通常更好的做法是在评测之外结合产品指标，例如流失率、活跃用户数、营收等。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-should-i-do-when-my-gold-eval-dataset-becomes-stale.html)

#### Q：生成合成数据（Synthetic Data）的最佳方法是什么？

一个常见误区是不加任何结构约束，直接提示 LLM `"give me test queries"`（给我一些测试查询），结果往往产出泛泛而谈、千篇一律的样本。基于维度的结构化方法能为 LLM 应用测试生成质量高得多的合成数据。

##### 什么时候应该用合成数据做评测？

在你还没有足够的生产流量之前，可以用合成数据启动错误分析；或者用它来测试某种在真实数据中很少出现的已知失败。定义好所需的变化维度，生成样本，让它们跑过完整的系统，然后审查产出的 Trace。

合成数据无法告诉你某种失败在生产环境中究竟有多常见，也可能会漏掉专业领域中至关重要的细节。一旦有了真实数据，应尽快将合成样本与真实数据做对比。关于哪些情形需要额外谨慎审查，请参阅下文“合成数据可能不可靠的场景”。

##### 先定义重要维度

**从定义维度（Dimensions）开始**：维度是用来描述用户查询不同侧面的类别，每个维度捕获用户行为中的一种变化。例如：

- 对于一款食谱应用，维度可以是饮食限制（*纯素*、*无麸质*、*无限制*）、菜系类型（*意大利菜*、*亚洲菜*、*家常治愈系*）以及查询复杂度（*简单请求*、*多步骤*、*边界情况*）。
- 对于一个客服机器人，维度可以是问题类型（*账单*、*技术*、*常规咨询*）、客户情绪（*沮丧*、*中性*、*开心*）以及前置上下文（*新问题*、*跟进问题*、*已解决*）。

**从失败假设出发**。如果你对失败模式缺乏直觉，就深度试用你自己的应用，或找朋友来试用，然后选择针对那些可能失败之处的维度。

**先手动编写元组（Tuples）**：亲手写 20 个元组，每个元组从各个维度中各取一个值，例如（*纯素*，*意大利菜*，*多步骤*）。这项手动工作能帮助你真正理解问题空间。

**用两步生成法扩展规模**：

1. **生成结构化元组**：让 LLM 创建更多组合，例如（*无麸质*，*亚洲菜*，*简单*）。
2. **将元组转化为查询**：在另一个独立的提示词中，把每个元组改写成自然语言。

将两步分离可以避免措辞重复单调。元组（*纯素*，*意大利菜*，*多步骤*）会变成：`"I need a dairy-free lasagna recipe that I can prep the day before."`（“我需要一份不含乳制品、可以提前一天备菜的千层面食谱。”）

##### 生成方式

生成元组有两种途径：

**先做笛卡尔积再过滤**：生成所有维度的全部组合，然后用 LLM 过滤掉不合理的组合。这种方法能保证覆盖度，包括各类边界情况；适用于大多数维度组合都有效的情形。

**直接由 LLM 生成**：直接要求 LLM 生成元组。这样产出的组合往往更贴近现实，但容易趋于平庸、漏掉罕见场景；适用于大量维度组合无效的情形。

**先修复显而易见的问题**：不要为那些你立刻就能修掉的问题生成合成数据。如果你的提示词压根没提饮食限制，直接改提示词就好，没必要专门生成测试查询。

在迭代好元组和提示词之后，**把这些合成查询跑过你的真实系统，以捕获完整的 Trace**。一个由大约 100 条多样化 Trace 组成的样本池，是开展失败发现的良好起点。让智能体协助抽样，亲自标注至少 30 条 Trace，再持续审查智能体的建议，直到你的收获趋于平缓。完整说明请参阅上文“错误发现需要多少样本”。

这里有一张[可视化图卡](https://hamel.dev/notes/llm/evals/flashcards/9-synthetic-data.png)，可以帮助你直观理解这一流程。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-is-the-best-approach-for-generating-synthetic-data.html)

#### Q：有哪些场景下合成数据可能并不可靠？

有的：合成数据可能会误导你，甚至掩盖真实问题。关于在合适场景下如何生成合成数据，请参阅上文“生成合成数据的最佳方法是什么？”。

合成数据经常失灵的常见场景包括：

1. **复杂的领域特定内容**：LLM 往往会忽略专业文档（如法律文书、病历、技术表单）的结构、细微差别或特殊格式。没有真实样本，关键的边界情况就会被遗漏。
2. **低资源语言或方言**：对于低资源语言或方言，LLM 生成的样本往往很不真实，基于它们做出的评测无法反映实际表现。
3. **无法验证真实性的场景**：如果由于领域复杂度过高或缺乏真值（Ground Truth），你根本无法验证合成样本是否逼真，那么真实数据对准确评测就至关重要。
4. **高风险领域**：在医疗、法律、应急响应等高风险领域，合成数据往往缺乏微妙细节和边界情况。这类领域出错后果严重，且人工验证难度大。
5. **代表性不足的用户群体**：对于代表性不足的用户群体，LLM 可能会歪曲他们的背景、价值观或面临的挑战。合成数据还会放大 LLM 训练数据中固有的偏见。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/are-there-scenarios-where-synthetic-data-may-not-be-reliable.html)

#### Q：当 Trace 中包含敏感数据时，该如何开展评测？

查看真实交互记录没有任何东西可以完全替代。这种情况确实不理想，但你仍有一些可行的做法。按优先顺序排列如下：

1. 设法获取你被允许查看的真实数据。客户可能会同意共享一小部分 Trace，或者测试用户可能允许你审查他们的交互记录。哪怕访问权限有限，也能为你提供人们实际使用产品的宝贵样本。
2. 如果你自己不能看这些数据，就与有权查看数据的领域专家合作。把你的产品设计得[更便于他们在日常工作中顺手验证](https://hamel.dev/blog/posts/eval-smell/index.html)。例如，医学研究助手可以向临床医生展示每条论断背后的证据，并标出相互冲突的来源供其复核。临床医生在使用产品的同时，就能修正某条具体论断或解决冲突。这些决策能为评测提供额外数据（当然同样需要遵守数据存储与共享的合规限制）。
要做好这种设计，首先要了解专家平时是如何核查答案的。为他们提供指向支撑证据的链接，并把工作拆分成更小的可审查单元。仅仅询问“最终答案有没有帮助”，通常很难告诉你到底哪里出了错。我在[这篇文章](https://hamel.dev/blog/posts/eval-smell/)中讨论了这种方法。
3. 对 Trace 进行脱敏或改写，使其可以安全共享。如果敏感信息不允许存储，就在写日志之前完成脱敏。脱敏工具可能会漏掉敏感信息，因此务必检查其输出。在允许共享脱敏后 Trace 的前提下，移除个人身份信息并替换敏感细节，就能让真实样本用于审查。同时要核查这些改写是否保留了你需要评测的行为。
4. 如果以上选项全不可行，合成数据才是你的最后手段。合成数据能帮你发现初期问题，但缺点是它只能提供关于真实用户行为的有限证据。延伸阅读：[合成数据在哪些场景下可能不可靠](https://hamel.dev/blog/posts/evals-faq/are-there-scenarios-where-synthetic-data-may-not-be-reliable.html)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-can-i-do-error-analysis-when-production-traces-contain-sensitive-data.html)

#### Q：当我的插件运行在别人的宿主框架（Harness）中时，该如何收集 Trace？

如果你的插件运行在别人的宿主框架（如 Codex 或 Claude）中，你可能只能看到 Trace 的一部分。例如，你可以记录对你的 MCP 服务器的调用日志，但这些日志未必能体现用户最初问了什么，或者智能体之后是如何利用你工具的返回结果的，这会让你很难弄清楚到底哪里出了错。

指望用户为宿主框架插件开启“全天候”遥测（telemetry）通常不现实。相反，可以给用户提供一个报告问题的入口，由他们自行决定何时共享上下文。例如，Codex 的 [`/feedback` 反馈流程](https://developers.openai.com/codex/app/troubleshooting#feedback-and-logs)允许用户提交反馈，并选择是否附带当前会话。你可以为自己的插件构建类似命令，让用户把排查特定失败所需的上下文发送给你。

大多数宿主框架都会把会话历史保存在本地文件系统中。例如，Codex 将会话记录存储在 [`$CODEX_HOME/sessions`](https://learn.chatgpt.com/docs/reference/troubleshooting#feedback-and-logs)（默认为 `~/.codex/sessions`）。这让你可以构建能够从这些文件中读取并分享任意会话完整上下文的插件。

收集到足够多的用户会话后，你就可以使用[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)来识别反复出现的失败，并决定要构建哪些评测。

最后，也别停掉你所能控制的工具调用日志。尽管孤立的工具调用只是用户会话的局部记录，但它仍然有助于错误发现。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-can-i-collect-traces-when-my-plugin-runs-inside-someone-elses-agent.html)

#### Q：当系统需要处理多样化的用户查询时，该如何设计评测？

> 复杂的应用往往支持截然不同的查询模式——从“退货政策是什么？”到“对比符合这些条件的产品在各地区的定价趋势”。每种查询类型调用的系统能力各不相同，让人不知该如何设计评测标准。

***你只需要[错误分析（Error Analysis）](https://youtu.be/e2i6JbU2R-s?si=8p5XVxbBiioz69Xc)。*** 你的评测策略应当从实际观察到的失败模式（即错误分析）中生长出来，而不是基于预先拍脑袋想出来的查询分类。与其炮制一张覆盖你能想象到的所有查询类型的庞大评测矩阵，不如让系统的真实表现来指引你该把评测精力投向何处。

在错误分析过程中，你很可能会发现某些查询类别共享相同的失败模式。比如，所有需要时间推理的查询可能都表现不佳，无论它们是简单的信息查询还是复杂的聚合分析；同样，需要综合多方信息源的查询可能会以一致的方式失败。这些通过错误分析发现的模式，才应该决定你的评测优先级。按查询类别对失败进行分组也许是个不错的办法，但在分析数据之前你无从得知。

想看基础错误分析的实战演示，请观看[这段视频](https://youtu.be/e2i6JbU2R-s?si=8p5XVxbBiioz69Xc)。

[在 YouTube 上观看《Error Analysis: The Highest ROI Technique In AI Engineering》](https://www.youtube.com/watch?v=e2i6JbU2R-s)

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-approach-evaluation-when-my-system-handles-diverse-user-queries.html)

#### Q：如何高效地对生产环境的 Trace 进行抽样审查？

对生产环境的 Trace 进行抽样审查有很多种方法，下面列出几种常见手段：

| 方法 | 作用 | 主要局限 |
| --- | --- | --- |
| 随机抽样（Random） | 以相等概率抽取 Trace。 | 批次较小时容易漏掉罕见案例。 |
| 聚类抽样（Clustering） | 按内容相似度将 Trace 分组，并从每组中抽取样本。 | 结果依赖于特征选取和聚类参数。 |
| 数据分析（Data analysis） | 审查延迟、工具调用次数等极端值样本。 | 极端值可能与输出质量毫无关系。 |
| 分类器筛选（Classification） | 用评测器或其他模型标记出可能失败的样本。 | 偏向于发现分类器原本就认识的问题。 |
| 用户反馈（Feedback） | 抽取收到负面用户反馈的 Trace。 | 会漏掉用户没有主动反馈的问题。 |

上表按照从最具探索性到最具针对性的顺序排列了各种抽样方法。起步阶段，你应当优先考虑对数据的探索；随着你对系统了解加深，再逐步更多地依赖信号来筛选 Trace。合适的组合方式取决于你的目标，需要通过实验不断摸索。

请在每一批次中都保留一部分随机 Trace，这样你才有机会发现现有信号尚未覆盖的新失败模式。

##### 如何衡量罕见的失败模式？

使用定向抽样来寻找罕见失败。搜索与该失败相关的信号，例如特定的工具调用序列、异常冗长的 Trace、重试行为或某种已知的输入模式。审查这一定向批次，以收集更多样本并完善失败定义。

我们评测闪卡系列中的[这张闪卡](https://hamel.dev/notes/llm/evals/flashcards/8-sample-traces.png)直观展示了这些方法。

##### 利用已有标签挑选下一批 Trace

我们可以借用机器学习中的主动学习（Active Learning）技术来抽样生产 Trace。在主动学习中，系统会请人类标注对其下一次更新最有价值的数据点。

在 [Shreya Shankar 的实操演示](https://youtu.be/tqUDjc1HzO4)中，Claude Code 会先对 Trace 聚类，并从每个簇中挑选样本供人工审查。一个 `monitor` 命令会监听 `annotations.json` 中的新标签；每当有新标签写入，智能体就会更新失败分类体系，并寻找相似案例或不同类型的失败。

[在 YouTube 上观看《How to Automate AI Evals (Correctly)》](https://www.youtube.com/watch?v=tqUDjc1HzO4)

在上述视频中，主动学习被用于错误分析以寻找待审查的新案例。但实际上，这种方法可以应用于工作流中任何需要人工标注数据的环节。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-can-i-efficiently-sample-production-traces-for-review.html)

**👉 *想更深入学习 AI 评测？欢迎了解我们的 [AI Evals 课程](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)**。* 这是一期包含动手实战练习和答疑时间（office hours）的直播同期班。这里为读者提供一份 [75 折优惠码](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)。👈

### 评测设计与方法论

#### Q：为什么推荐二元（通过/失败）评测，而不是 1-5 分制（李克特量表）？

> 工程师们常常认为李克特量表（1-5 分评分）比二元评测能提供更多信息，便于追踪渐进式改进。然而在实践中，这种额外的复杂度带来的问题往往比解决的问题更多。

二元评测迫使人们思考得更清晰，并带来更一致的标注结果。李克特量表会引入诸多棘手问题：相邻分数之间的界限（如 3 分和 4 分）主观性强，不同标注者难以保持一致；要检测出统计显著的差异需要更大的样本量；而且标注者经常倾向于打中间分，以逃避做艰难的决定。

只有二元选项会迫使人们明确表态，而不是把不确定性藏在中间分里。在错误分析期间，二元决策也更快——你不必把时间浪费在争论某条回复究竟该打 3 分还是 4 分上。

如果想追踪渐进式改进，建议将具体子维度拆成各自独立的二元检查，而不是使用多级打分。例如，与其给事实准确性打 1-5 分，不如用独立的二元检查去追踪“预期的 5 个事实中包含了 4 个”。这样既保留了衡量进步的能力，又维持了清晰、客观的标准。

从二元标签开始，先弄清“差”长什么样。数值打分属于进阶手段，通常并不必要。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html)

#### Q：如何将多项评测合并为一个单一指标？

你创建的每项评测都应当返回[二元结果](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html)（例如通过 Pass 或失败 Fail）。最终你很可能会拥有许多项评测，每一项检查一种不同的失败。但组织里的利益相关者可能希望有一个单一数字来追踪整体情况。

我喜欢采用的一个简单方法是“全部通过率（pass all rate）”。一条样本只有在通过了*每一项*检查时才算通过。例如，如果 100 条样本中有 80 条通过了所有检查，你的全部通过率就是 80%。设计报告或仪表盘时，要支持从整体的全部通过率向下钻取到每项检查各自的通过率，这样你就能一眼看出哪些问题对失败贡献最大。

介于“单一总分”和“每项评测单独报告”之间的折中方案，是将相关检查按主题分组，然后报告每一组的全部通过率。例如，审查 [Nurture Boss 的公寓租赁助手](https://hamel.dev/blog/posts/field-guide/index.html#bottom-up-vs.-top-down-analysis)时，我们发现了对话流程、人工转接和重新预约三类问题，这些主题就可以成为评测分组。

另一种分组方式是按失败的严重程度划分：例如，报告一组“必须阻塞发布”的检查的全部通过率，再报告另一组“可容忍问题”的全部通过率。这种方式非常适合用于生产发布门禁。

如果你仍然需要一个能体现权重差异的单一分数，可以给某些检查赋予更高权重。但我并不鼓励复杂的加权总分，原因与我在 LLM 裁判中反对[李克特量表](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html)相同：如果你的仪表盘显示综合分从上周的 3.2 涨到了 3.7，人们很容易为此感到高兴，却根本不知道对用户而言究竟变好了什么。根据我们的经验，这类仪表盘大多流于形式，纯属浪费大家的时间。

无论选择哪种方式，请记住：随着评测集的演进，[新分数可能不再能与旧分数直接比较](https://hamel.dev/blog/posts/evals-faq/what-should-i-do-when-my-gold-eval-dataset-becomes-stale.html)。评测为你提供待攻克的挑战，而这些挑战应当随着产品发展而变化。要在更长周期上追踪指标进展，通常最好在评测之外配合产品指标。诸如流失率或活跃用户数之类的指标，能在你的评测持续演变时提供更稳定的对比基准。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-combine-my-evals-into-a-single-metric.html)

#### Q：面向利益相关者展示的优秀评测仪表盘应该长什么样？

我很少发现仪表盘真的有用，因为它们把“找出重点”的负担甩给了读者，而且往往不具备可操作性。利益相关者真正需要的是对以下内容的清晰说明：发生了什么变化、可能的根本原因以及下一步计划。

与其套用千篇一律的仪表盘模板，不如围绕真正重要的问题撰写一份有理有据的叙事报告，并配以定制化的数据可视化图表。例如，如果你的客服智能体在处理退款请求方面有所改善，但在取消订单方面依然吃力，就分别展示这两个趋势的专属图表，并附上可能的根因分析。

如今 AI 已经让制作定制化数据可视化变得轻而易举，因此我们更没有借口把每一次进展汇报都硬塞进同一个仪表盘里。

如果你发现自己在多次汇报中反复展示同一张图表，做成一个仪表盘或许尚可接受。即便如此，定制化图表往往依然更有效。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-does-a-good-eval-dashboard-look-like.html)

#### Q：我应该践行评测驱动开发（Eval-Driven Development）吗？

**通常不建议。** 评测驱动开发（在实现功能之前先写评测器）听起来很诱人，但在实践中制造的问题往往比解决的更多。与失败模式可预测的传统软件不同，LLM 潜在的失败表面积几乎是无限的，你无法提前预料哪里会出错。

更好的做法是从错误分析起步：为你*真实发现*的错误编写评测器，而不是为你*凭空想象*的错误编写评测器。这样既避免了在“到底该测什么”上卡壳，也防止把精力浪费在对真实系统质量毫无影响的指标上。

**例外情况：** 对于那些你非常明确成功标准的具体约束，评测驱动开发可能是可行的。比如要新增一条“绝不提及竞争对手”的规则，提前写好对应的评测器是可以接受的。

最重要的是，在实现任何评测之前，务必做一次成本收益分析：问问自己这种失败模式是否值得投入成本。错误分析会告诉你哪些失败对用户真正重要。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-practice-eval-driven-development.html)

#### Q：我应该为发现的每一种失败模式都构建自动化评测器吗？

把自动化评测器集中在“修复提示词后依然存在”的失败上。很多团队发现，LLM 之所以不符合预期，仅仅是因为他们压根没在提示词里写清楚偏好——比如想要简短回复、特定格式或分步推理。先把这些显而易见的缺口补上，再去搭建复杂的评测基础设施。

请考虑不同类型评测器的成本层级。简单断言和基于参考答案的检查（与已知正确答案比对）构建和维护成本都很低；而 LLM-as-a-Judge 评测器则需要 100 条以上的标注样本、持续的每周维护，以及开发者、产品经理和领域专家之间的协作。这种成本差异应当直接塑造你的评测策略。

只为你会反复迭代的问题构建昂贵的评测器。既然 LLM-as-a-Judge 带来显著的维护开销，就把它留给顽固的泛化失败，而不是随手就能修掉的问题。尽可能从廉价的基于代码的检查入手：正则表达式、结构校验或执行测试。把复杂的评测留给简单规则无法捕捉的主观质量维度。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-build-automated-evaluators-for-every-failure-mode-i-find.html)

#### Q：应该选用哪个模型或 LLM 来构建自动化评测？

首先检查该条件能否用代码断言来测试。例如，假设一个 AI 助手负责管理你的联系人，你想测试它在收到指令时是否真的创建了联系人。要测这项功能，你可以让它创建一个新联系人，然后查询数据库，验证是否存在且仅存在一条符合要求细节的匹配记录。使用代码断言可以省去人工标注的麻烦。

当检查需要主观判断时，使用 LLM 或其他机器学习分类器。使用 LLM 裁判时，我们建议将其用作一个分类器，针对你想捕获的错误返回[通过（Pass）或失败（Fail）](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html)。无论选用哪种模型，在信任它的裁决之前，都必须对照人工标签对它进行[验证](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html)。

例如，你可以尝试 [TypeSafe](https://typesafe.ai/) 的 Jev、BERT 或逻辑回归（Logistic Regression）。不同的模型可能更便宜或更快，与人工标签的一致度也可能更高或更低。在你自己的数据上衡量这些差异，找到最契合应用需求的模型。可以参考 [《How To Use Decision Models for Evals》](https://hamel.dev/blog/posts/decision-model-evals/)，其中在真实对话 Trace 上对比了六种决策模型，并提供了调优决策阈值的指南。比如，如果能捕获高代价失败，你或许可以接受更慢的评测；而当需要即时反馈时，则会偏好更快的模型。

使用 LLM 时，先从强大的模型入手会更容易把裁判的提示词调好。一旦效果稳定，再尝试更小、更便宜的模型，并测量准确率下降了多少。你也可以[使用与应用本身相同的模型](https://hamel.dev/blog/posts/evals-faq/can-i-use-the-same-model-for-both-the-main-task-and-evaluation.html)。

当你明确定义了任务并准备好带标签的样本后，可以让智能体协助优化裁判提示词。给它指定一个具体的待检测失败，以及一种对照人工标签衡量进展的方法。“找出所有错误并不断改进”太过笼统——智能体需要明确什么算错误，以及如何判断一次改动是否有效。务必在优化流程之外保留一份[独立的测试集](https://hamel.dev/blog/posts/evals-faq/how-many-examples-do-i-need-for-an-eval.html)，用来检验[裁判能否泛化](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html)到未参与调优的样本上。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-model-or-llm-should-i-use-to-build-automated-evals.html)

#### Q：我可以用 Jev 来做评测吗？

可以。[TypeSafe 推出的 Jev](https://typesafe.ai/) 是一款通用分类器，可用于构建评测。返回[通过（Pass）或失败（Fail）](https://hamel.dev/blog/posts/evals-faq/why-do-you-recommend-binary-passfail-evaluations-instead-of-1-5-ratings-likert-scales.html)的 LLM 裁判本质上也是一个分类器。

验证 Jev 的方式与验证[任何其他用于评测的分类器](https://hamel.dev/blog/posts/evals-faq/what-model-or-llm-should-i-use-to-build-automated-evals.html)完全相同：将它的预测结果与可信的人工标签进行比对。正因如此，我们在[原始闪卡](https://hamel.dev/notes/llm/evals/flashcards/7-how-to-trust-a-llm-judge.png)中划掉了“LLM Judge（LLM 裁判）”，将其替换为“Classifier for Evals（评测用分类器）”：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_06_1af1e630.png" alt="图 6" />
</p>

<div align="center">

*对照人工标签进行度量，并将训练集、开发集与测试集严格分离，以避免过拟合。*

</div>

若想了解闪卡中描述的验证流程，请参阅[这篇文章](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html)。

快速且低价的分类器（如 Jev）的优势在于，它能大幅降低自动化提示词调优（Automated Prompt Tuning）的成本并显著提速。提示词调优会自动尝试修改评测器的提示词，并检验其决策是否更贴近人工标签。[GEPA](https://arxiv.org/pdf/2507.19457) 就是一种提示词调优算法。提示词调优有时需要执行数百甚至数千次评测，因此单次运行成本的降低会累积成可观的节省。

没有哪一款分类器能在所有评测中都做到最好。借助人工标签进行验证，可以帮你针对自己的应用在准确率、成本和速度之间做出权衡。若想查看 Jev 与其他五种决策模型的基准对比及阈值调优方法，请阅读 [《How To Use Decision Models for Evals》](https://hamel.dev/blog/posts/decision-model-evals/)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/can-i-use-jev-for-evals.html)

#### Q：我如何知道自己是否可以信任自动化评测器？

对于需要做出主观判断的评测器，要针对你想检测的失败类型，用人工标注样本对其进行测试。这适用于 LLM 裁判以及其他机器学习分类器。你需要清楚它们捕获真实失败的频率，以及误报（False Alarm）的频率。如果代码可以直接检查该条件，那么这项检查就不需要人工标签。请参阅[评测应选用哪个模型或方法](https://hamel.dev/blog/posts/evals-faq/what-model-or-llm-should-i-use-to-build-automated-evals.html)。

首先将带标签的样本划分为三个互不重叠的数据集：

- **训练集（Training set）：** 用这些样本教评测器该识别什么。对于 LLM 裁判或像 [Jev](https://hamel.dev/blog/posts/evals-faq/can-i-use-jev-for-evals.html) 这样的零样本分类器，你可以把它们放进提示词里。
- **开发集（Development set / dev）：** 在这些样本上运行评测器，并将其判断与你的标签对比。检查分歧案例以改进提示词或在模型间做选择。在开发评测器的过程中不断重复这一步。提示词调优算法也会使用开发集来指导改动。
- **测试集（Test set）：** 在你完成所有改动之前，把这些样本完全搁置一旁。最后用它们在从未影响过评测器任何决策的样本上做一次终检。

每当你根据开发集的结果修改提示词或更换模型，这些样本中的信息就已经渗入了评测器。经过多轮迭代后，它可能在开发集上表现极佳，但在新样本上表现糟糕。这就是过拟合（Overfitting），即便你从未把开发集样本直接写进提示词，过拟合依然会发生。测试集能让你在未参与调优的数据上做一次最终检验。

如果测试集分数远低于开发集分数，就要排查是否发生了过拟合。样本量太小会导致测量结果不稳定，各数据集之间的分布差异也可能造成差距。如果确认过拟合，请重新审视指令与样本，然后用一份全新的、未触碰过的测试集重新开发并做最终检验。如何解决过拟合超出了本 FAQ 的讨论范围。

为了衡量评测器与人工判断的对齐程度，请使用以下指标。这里与下方闪卡保持一致，“正例（positive）”表示存在错误：

- **真正率（True positive rate, TPR），也称召回率（recall）：** 衡量评测器捕获了多少真实失败。如果人工识别出 10 条失败而评测器抓住了 8 条，其 TPR 就是 80%。当漏掉一次失败的代价很高时，应优先保证 TPR。
- **真负率（True negative rate, TNR）：** 衡量评测器正确放行了多少合格输出。如果人工认定 100 条合格输出而评测器放行了 95 条，其 TNR 就是 95%，另外 5 条就是误报。高 TNR 有助于避免浪费人力去复查被误标为失败的合格输出。

在每次改动时同时追踪这两个指标。捕获更多失败往往以更多误报为代价，请根据你的应用后果选择合适的可接受水平。如果失败本身很罕见，哪怕很小的误报率也可能制造大量无谓的人工复查。

下方闪卡以 LLM 裁判为例展示了这一流程。同样的开发集与测试集分离原则也适用于[其他评测器](https://hamel.dev/blog/posts/evals-faq/can-i-use-jev-for-evals.html)。

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_07_8b45a781.png" alt="图 7" />
</p>

<div align="center">

*如何信任一个 LLM 裁判：对照人工标签验证，将训练集、开发集与测试集样本分离，并度量 TPR 与 TNR。*

</div>

闪卡中的数据集划分比例适用于基于提示词的裁判或[零样本分类器](https://hamel.dev/blog/posts/evals-faq/can-i-use-jev-for-evals.html)；如果要训练一个分类器，可能需要更大比例的训练数据。请根据你应用中漏报和误报各自的代价来设定目标值。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html)

#### Q：如果我的 LLM 裁判（LLM Judge）始终无法与人工评审达成一致，该怎么办？

要调试 LLM 裁判，你需要带有人工“通过/失败”标签的样本来对照它的判断。获取这些标签的一个高效途径是[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)，它为你提供了一种结构化审查应用数据并发现错误的方法。

随着你收集带标签样本（我们建议至少 50 条通过样本和 50 条失败样本），逐一检查裁判与人工标签出现分歧的案例，从中寻找需要修复的线索。常见问题包括[缺少上下文](https://hamel.dev/blog/posts/evals-faq/how-much-of-a-trace-should-i-give-an-llm-judge.html)或指令含糊不清。如果你自己都很难决定某条样本究竟该算通过还是失败，这说明你需要把成功的定义提炼得更加精确。

在尝试自动化提示词调优之前，先手动检查几条分歧案例。像 [GEPA](https://arxiv.org/pdf/2507.19457) 这样的算法会尝试修改裁判的提示词，并衡量其与人工标签的一致度是否提升。但如果你过早启动提示词调优，可能会漏掉那些与提示词无关的关键问题（比如缺失上下文、标签本身有误等）。

人们最常犯的错误，是让同一个 LLM 裁判一次性去捕获太多种不同类型的错误。相反，我们建议为每种失败类型构建一个独立的裁判。例如，检查“助手在需要时是否转接给了人工”，就比“给整体对话质量打分”具体得多。聚焦单一维度的裁判不仅更容易与人工标签对齐，其结果也更具可操作性。

最后，确保你的裁判能够泛化到未见过的数据上（即没有过拟合到调优所用的数据）。最好的检验方法是留出一批人工标注样本专门用于最终测试。[验证 FAQ](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html) 说明了如何划分数据并衡量裁判在未见样本上与人工评审的一致性。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-should-i-do-when-i-cant-get-my-llm-judge-to-agree-with-human-reviewers.html)

#### Q：我应该使用“开箱即用”的评测指标吗？

**不应该。当你把通用评测当作质量度量标准时，它们既浪费时间，又会制造虚假的信心。** 不过，它们仍然可以帮你筛选出值得检查的 Trace。

##### 为什么通用评测指标具有误导性？

通用评测指标随处可见。各类评测库都内置了“有帮助性（helpfulness）”、“连贯性（coherence）”、“质量（quality）”等评分，承诺让你轻松完成评测。但这些指标衡量的是抽象特质，未必与你的业务场景相关——在这些指标上拿到高分，绝不意味着你的系统运转良好。

相反，应当通过错误分析来理解失败，基于真实问题定义二元失败模式，为这些失败构建定制评测器，并对照人工判断进行验证。

经验丰富的从业者有时会把通用指标当作探索信号。一旦你明白为什么它们不能作为质量度量，就可以利用它们来发掘有意思的 Trace 供人工审查。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-use-ready-to-use-evaluation-metrics.html)

#### Q：相似度指标（BERTScore、ROUGE 等）对评测 LLM 输出有用吗？

在大多数 AI 应用中，BERTScore、ROUGE、余弦相似度（cosine similarity）这类通用指标对评测 LLM 输出并无用处。相反，我们建议通过错误分析识别与你应用行为紧密相关的指标，并设计二元通过/失败评测（使用 LLM-as-a-Judge）或基于代码的断言。

举个例子，假设你在做一个房地产 CRM 助手：推荐根本无法预约的看房时段（可以用代码断言测试）或者混淆客户画像（可以用 LLM-as-a-Judge 测试），都是严重的问题，而相似度或冗长度这类通用指标根本抓不到这些问题。引用我们课程中的一句话：

> “通用指标的滥用已经泛滥成灾。许多评测厂商都在兜售开箱即用的指标，把工程师拖入毫无意义的多余工作中。”

不过，相似度指标并非一无是处。它们在搜索和推荐等领域很有价值（因此可用于优化和调试 RAG 的检索环节）。例如，Embedding 之间的余弦相似度可以衡量检索系统中的语义接近度，而平均两两相似度可以评估输出的多样性（相似度越低表示多样性越高）。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/are-similarity-metrics-bertscore-rouge-etc-useful-for-evaluating-llm-outputs.html)

#### Q：主任务和评测可以使用同一个模型吗？

在为 LLM-as-a-Judge 选型时，使用同一个模型通常完全没问题，因为裁判执行的任务与你的主 LLM 流水线本身是不同的。虽然[研究表明](https://arxiv.org/pdf/2508.06709)模型在评估自身输出时可能表现出偏见，但最终真正重要的是你的裁判与人工判断的对齐程度。我们推荐构建的裁判执行的是范围明确的二元分类任务，实践证明，在这种受约束的任务上，通常可以通过迭代实现与人工标签的良好对齐。

把重心放在让裁判在留出的带标签测试集上取得高真正率（TPR）和高真负率（TNR）。如果你确实很难做到与人工评分对齐，再考虑换用其他模型。然而，在某些组织里引入新的模型提供商需要付出不小的成本，因此除非出现明确的对齐问题，否则我们并不主张默认使用不同模型。

挑选裁判模型时，先从手头最强的模型起步，以建立与人工判断的强对齐；等建立起可靠的评测标准后，再做成本优化。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/can-i-use-the-same-model-for-both-the-main-task-and-evaluation.html)

#### Q：我应该给 LLM 裁判提供多少上下文？

只给每个裁判提供判断该失败模式所必需的那部分 Trace，不要默认把同一份完整 Trace 塞给所有裁判。多余的上下文会引发[上下文腐烂（Context Rot）](https://hamel.dev/notes/llm/rag/p6-context_rot.html)，反而让裁判表现变差。

找出恰当的上下文片段往往需要实验。通过将裁判的决策与人工标签对比来验证你的选择，然后检查分歧案例，看看裁判究竟是缺少必要证据，还是被无关信息分散了注意力。

如果不确定某段信息是否有帮助，可以做一次消融实验（Ablation Study）：每次移除一项信息，观察对照人工标签的结果如何变化。如果表现持平甚至更好，就可以把它去掉。

长程运行的智能体可能会产生非常庞大的 Trace，撑满甚至超出裁判的上下文窗口。遇到这种情况，可以考虑给裁判配备一个工具，让它按需检索所需片段。但除非绝对必要，否则不要加这个工具，因为它会引入额外的复杂度、成本和延迟。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-much-of-a-trace-should-i-give-an-llm-judge.html)

#### Q：如何评测模型表达不确定性或“知之为知之，不知为不知”的能力？

许多应用都要求模型在缺乏足够信息时能够拒绝回答问题。要评估这种拒答行为是否校准得当，你需要测试模型是否能在合适的时机拒答，同时又不会把*本该*回答出来的问题也拒掉。

为了有效做到这一点，你应当构建一个包含以下两类样本的评测集：

1. **可回答的问题（Answerable Questions）：** 在模型获得的上下文或其通用知识中，存在正确、可验证答案的场景。
2. **不可回答的问题（Unanswerable Questions）：** 专门设计用来诱使模型产生幻觉的场景，包括前提错误的问题、询问上下文中明确缺失的信息，或远远超出其知识库范围的话题。

具体比例不必苛求精确，大致对半的均衡集合是一个很好的起点。问题的多样性与难度比精确比例更重要。

评测本身是对模型判断力的二元（通过/失败）检查。“通过”要求模型同时满足两个条件：回答可回答的问题，并且拒绝回答不可回答的问题。只要对不可回答的问题编造了答案，就判定为失败，这表明模型的校准度不佳。

在学术文献中，这种能力被称为“拒答能力（Abstention Ability）”。如果想改进这一表现，值得在 [Arxiv 上搜索该术语](https://arxiv.org/search/?query=Abstention+Ability&searchtype=all)以了解最新技术。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-we-evaluate-a-models-ability-to-express-uncertainty-or-know-what-it-doesnt-know.html)

### 人工标注与流程

#### Q：应该安排多少人来标注我的 LLM 输出？

对大多数中小型公司而言，任命一位领域专家担任“仁慈独裁者（benevolent dictator）”是最有效的方法。这个人将成为质量标准的最终拍板人——比如心理健康聊天机器人由心理学家负责，法律文档分析由律师负责。

单专家制消除了标注冲突，避免了“厨子太多坏了汤”导致的决策瘫痪。仁慈独裁者可以吸纳他人的意见和反馈，但由他主导整个流程。如果你觉得评判单次交互都需要五位领域专家坐在一起商量，那往往说明你的产品范围划得太宽了。

不过，大型组织或跨多领域运营的公司（例如面对不同文化背景的跨国企业）可能需要多名标注者。当你确实使用多人标注时，需要用 Cohen’s Kappa 之类的指标来衡量他们之间的一致度（该指标排除了随机碰巧一致的影响）。但仍请结合实际判断：即便在大公司里，一位专家也常常足够了。

##### 标注者之间出现分歧该如何解决？

先让标注者在讨论之前各自独立标注同一批样本，然后计算一致度并收集标签不一致的案例。在对齐会议上，追问评分标准中的哪一部分导致了分歧，以及增加什么规则能让下一次决策更清晰。

用涵盖争议案例的定义、规则或示例来更新评分标准，然后重新标注受影响的样本。如果标注者依然无法达成一致，就指定一位领域专家做出最终裁决并记录理由。

只要可行，就从“仁慈独裁者”起步；只有在绝对必要时才引入多人复杂度。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-many-people-should-annotate-my-llm-outputs.html)

#### Q：如何让 AI 的输出更容易被人工评测？

先从审视你的产品设计开始。在生成最终结果之前，把可供用户核查的中间输出呈现出来往往非常有帮助。例如，假设你有一个通过综合患者病史来撰写医疗报告的智能体。与其让医生直接对整份报告提反馈，不如先展示提取出来的事实并附上指向原始资料的链接，让医生在生成最终报告前先修正事实或解决相互冲突的证据。这也能让医生保持参与感，通过边查边用建立信任。下面是一个这类界面的示意草图：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_08_5afd28ac.png" alt="ClaimDraft review interface with source-linked findings, controls to resolve contradictions, and an option to add notes before generating a report." />
</p>

<div align="center">

*ClaimDraft 审查界面：展示带来源链接的发现条目、用于解决矛盾的控件，以及在生成报告前添加备注的选项。*

</div>

<div align="center">

*一个在生成报告前引导医生核查事实与冲突证据的原型草图。*

</div>

关于“面向可验证性进行设计”的更多讨论，请参阅[《“难以评测”是一种产品坏味道》](https://hamel.dev/blog/posts/eval-smell/index.html)。该文章展开剖析了这个案例，并配以多组改造前后的界面原型对比。

完成面向可验证性的产品设计后，要确保审查界面能消除看数据时的阻力。可以参考关于[构建审查界面](https://hamel.dev/blog/posts/evals-faq/what-makes-a-good-custom-interface-for-reviewing-llm-outputs.html)的建议，常见技巧包括：

- 以熟悉的格式展示输出：把生成的邮件渲染成邮件样式，为代码加上语法高亮。
- 把评审者所需的上下文放在同一屏内；把次要细节放进可按需展开的折叠区域。
- 增加用于切换样本和记录判断的键盘快捷键，无需伸手碰鼠标就能轻松保存笔记。
- 显示进度（如“已审查 45 / 100 条样本”），让评审者清楚还剩多少工作量。

接下来，调试你的审查流程。首先，减少单批样本数量，让评审者有充裕时间仔细检视每一条。让多人独立审查同一批样本并[讨论分歧](https://hamel.dev/blog/posts/evals-faq/how-many-people-should-annotate-my-llm-outputs.html)，也可以一起看样本，观察大家在哪里卡壳。分歧往往会暴露出指令不清晰或信息缺失的问题。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-if-human-reviewers-approve-ai-outputs-without-checking-them-carefully.html)

#### Q：产品经理和工程师应该协作开展错误分析吗？具体怎么做？

在起步阶段，双方应当紧密协作以建立共同上下文。工程师擅长发现技术问题，如检索故障和工具调用报错；产品经理则擅长识别产品失败，如未满足用户预期、回复令人困惑，或缺少用户期望的功能。

随着项目推进，错误分析应逐步过渡到“仁慈独裁者”模式：由一位深刻理解用户需求的领域专家或产品经理主导。赋能领域专家去评估*实际结果*，而不是技术实现——问他们“预约办成了吗？”，而不是“工具调用成功了吗？”。赋能领域专家的最佳方式，是为他们提供自定义标注工具，在 Trace 旁边直接展示系统结果，例如用来验证目标已达成的确认函、生成的邮件或数据库更新记录。把所有上下文整合在同一屏幕中，让非技术评审者可以专注于结果本身。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-product-managers-and-engineers-collaborate-on-error-analysis-how.html)

#### Q：如果我不是领域专家，我还能参与评测工作吗？

完全可以，尤其是在刚开始做评测的时候。我在看数据时经常惊讶地发现，有大量“唾手可得”的问题根本不需要领域专业知识就能发现。比如，我曾作为局外人在专业领域中揪出过以下问题：

- 短信聊天机器人被人们发短信时习惯拆成很多条简短零碎消息的对话节奏搞晕了（这与常规在线聊天很不同）。
- 当用户请求明显含糊时，系统缺乏查询消歧或追问机制。
- 从一开始就缺少妥当的埋点、日志或 Trace。
- 缺少帮助用户完成任务的小组件、UI 元素或其他交互提示，而是过度依赖纯文本回复。

此外，你可以请领域专家带你走查一条样本，解释它为什么好或为什么差。观察他们检查哪些内容、需要哪些证据，并利用你学到的信息去[构建更好的标注界面](https://hamel.dev/blog/posts/evals-faq/what-makes-a-good-custom-interface-for-reviewing-llm-outputs.html)，让审查变得更轻松。

你还可以协助团队收集交互数据并定期组织审查。例如，参考[产品经理和工程师如何协作开展错误分析](https://hamel.dev/blog/posts/evals-faq/should-product-managers-and-engineers-collaborate-on-error-analysis-how.html)，了解如何搭建跨职能协作机制。

最后，请确保把需要专业知识的判断留给专家；但千万别以为必须成为领域专家才能开始发挥价值！

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/can-i-help-with-evals-if-im-not-a-domain-expert.html)

#### Q：如何评测我不懂的语言所生成的输出？

尽管你可以用 LLM 把外语交互翻译成你懂的语言，但要谨慎依赖这种方式。翻译往往会丢失原意，因为某些词汇和表达在目标语言中没有直接对应物。更重要的是，“好”的标准往往取决于文化和社交规范——比如，仅仅理解回答的字面意思，不足以判断它的语气在另一种文化语境下是否得体。

鉴于这些局限，我们建议邀请一位既懂该语言又了解用户文化背景的评审者参与进来。你依然可以通过协助组织审查、排查你自己能识别出的问题来[为评测做贡献](https://hamel.dev/blog/posts/evals-faq/can-i-help-with-evals-if-im-not-a-domain-expert.html)，而由那位评审者来[制定错误分析的标准](https://hamel.dev/blog/posts/evals-faq/should-product-managers-and-engineers-collaborate-on-error-analysis-how.html)。

如果实在找不到同时懂该语言和文化背景的评审者，请务必清醒地认识到你的评估结果将存在明显局限。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-evaluate-outputs-in-a-language-i-dont-speak.html)

#### Q：我应该将标注和打标工作外包给第三方吗？

外包错误分析通常是一个大错误（少数例外情况除外）。评测的核心在于建立产品直觉，而这种直觉只能通过系统性地分析自家系统的失败来获得。你应当对把这一过程委托出去的做法保持高度警惕。

##### 外包的隐患

当你把标注外包出去时，往往会切断“观察失败”与“理解如何改进产品”之间的反馈闭环。外包带来的问题包括：

- 肤浅的标注：即便是定义清晰的指标，也需要外部团队所缺乏的细腻判断。错误分析中的一个致命失误就是将领域专家排除在标注之外。把这项任务外包给没有领域专长的人（如普通外包开发或 IT 人员），往往导致敷衍或错误的标注。
- 隐性知识的流失：首席领域专家拥有无法完全写进评分标准的隐性知识（tacit knowledge）和对用户的深刻理解。让专家参与进来，有助于挖掘他们一开始未必能完全说清的偏好和期望。
- 标注冲突与难以对齐：缺乏共同上下文时，外部标注团队制造的分歧往往比解决的还多。即便在内部团队中达成一致已属不易，外包只会让你在对齐上耗费更多时间。

##### 推荐做法：构建内部能力

与其外包，不如专注于建立高效的内部评测流程：

1. 任命一位“仁慈独裁者”。对大多数团队来说，最有效的策略是任命一位内部领域专家作为质量的最终决策者。此人负责制定标准、确保一致性并培养主人翁意识。
2. 多人标注时采用结构化协作流程。如果确实需要多名标注者，请遵循结构化流程以确保对齐：* 先起草一份包含清晰通过/失败定义及示例的初始评分标准；* 让每位标注者独立标注同一批共享 Trace，以暴露理解差异；* 使用经过随机一致度校正的指标（如 Cohen’s Kappa）衡量标注者间一致度（Inter-Annotator Agreement, IAA）；* 组织对齐会议讨论分歧并打磨评分标准；* 不断迭代这一流程，直到一致度稳定保持在较高水平。

##### 如何应对人力受限

建立内部能力并不意味着你要标注每一条 Trace。可以使用以下策略控制工作量：

- 聪明抽样：透彻审查一小批有代表性的 Trace。深入分析 100 条多样化 Trace 来提炼规律，远比走马观花地标注几千条更有效。
- “出声思考法（Think-Aloud Protocol）”：为了最大化利用专家有限的时间，可以借用可用性测试中的这一技巧——请专家在审查几条 Trace 时把自己的思考过程口述出来。这种方法往往在短短一小时的会议中就能挖掘出深刻洞见。
- 构建轻量级自定义工具：搭建自定义标注工具来理顺审查流程，提升审查吞吐量。

##### 可以寻求外部协助的例外场景

虽然不建议外包核心的错误分析流程，但在以下几种场景下引入外部帮助是合理的：

- 纯机械性任务：对于高度客观、毫无歧义的任务（如识别电话号码或校验电子邮箱），在经过严格的内部流程定好评分标准后，可以交由外部标注员处理。
- 无需产品上下文的任务：定义清晰且不需要理解你产品特定需求的任务可以外包。翻译就是一个好例子：它需要语言学专长，但不需要深入的产品知识。
- 聘请领域专家（SME）：聘请外部领域专家来充当你的内部领域专家，这不叫外包，而是把必需的专业能力引入你的评测流程。例如，[AnkiHub](https://www.ankihub.net/) 聘请了医学院四年级学生来评测他们的医学内容 RAG 系统，而不是外包给通用标注团队。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-outsource-annotation-and-labeling-to-a-third-party.html)

#### Q：如何审查一条非常庞大的 Trace？

当智能体运行时间很长或检索了大量上下文时，Trace 会变得非常庞大。一个实用的启发式方法是聚焦于[第一个上游失败](https://hamel.dev/blog/posts/evals-faq/how-do-i-debug-multi-turn-conversation-traces.html)。错误往往会层层叠加，因此优先处理更早发生的错误可以节省大量时间。

在你的审查工具中采用渐进式披露（Progressive Disclosure）：先展示最相关的信息，再让评审者按需展开细节。例如，默认只显示对话内容，把工具输出折叠起来，直到评审者需要检查时再点开。

如果单条 Trace 依然大到难以审查，就与领域专家一起确定他们真正需要核查的内容。构建一个工具来提取相关证据，并链接回它在 Trace 或检索文档中的原始位置。例如，审查一份关于长合同的回答时，工具可以展示相关条款并附上指向原页码的链接。务必找领域专家验证这种提取逻辑的可靠性。

质量比数量更重要。仔细深挖几条失败案例，通常比匆匆扫过一大堆 Trace 收获大得多。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-if-the-source-material-is-too-large-for-a-person-to-review.html)

#### Q：评测中的哪些环节可以用 LLM 实现自动化？

LLM 可以加速评测工作流中的部分环节，但在需要你专业判断的地方，它无法替代人类。例如，如果你把全部[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)（即审查和标注 Trace）都交给 LLM，你可能会漏掉对产品真正关键的失败案例。假设用户在反馈中反复提到“卡顿（lag）”，但 LLM 把它们笼统归进了“性能问题”，而没有单独建立一个“延迟（latency）”类别，你就会错过一个高频出现的响应缓慢投诉，也就不会优先修复它。

话虽如此，*在人工监督的前提下*，LLM 依然是加速评测工作流特定环节的宝贵工具。

##### 以下是 LLM 可以发挥作用的环节：

- **初轮主轴编码（First-pass axial coding）：** 在你自己完成 30-50 条 Trace 的开放式编码之后，可以用 LLM 把你的原始失败笔记整理成初步分组。这能帮你快速发现规律，但务必亲自审查并精炼这些聚类。*注：如果你还不熟悉开放式编码与主轴编码，请参阅[这篇 FAQ](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)。*
- **将标注映射到失败模式：** 定义好失败类别之后，可以让 LLM 为每条新 Trace 建议适用的类别（例如：“根据这条标注：[open_annotation] 和这些失败模式：[list_of_failure_modes]，哪些适用？”）。
- **提出提示词改进建议：** 当你发现反复出现的问题时，可以让 LLM 对你的提示词提出具体修改方案。在采纳任何改动之前，务必亲自审查这些建议。
- **分析标注数据：** 使用 LLM 或 AI 驱动的 Notebook 在标签中挖掘模式，例如“高峰期关于卡顿的反馈增加了 3 倍”或“响应缓慢大多来自移动端用户”。

##### 但是，以下工作绝不应外包给 LLM：

- **初始开放式编码：** 起步阶段一定要亲自阅读原始 Trace。这是你发现新型失败、理解用户痛点并建立数据直觉的必经之路，绝不能跳过或代劳。
- **验证失败分类体系：** LLM 生成的分组必须经过你的审查。例如，LLM 可能会把“登录后应用崩溃”和“登录耗时太长”都归入同一个“登录问题”类别，尽管前者是稳定性问题，后者是性能问题。没有你的介入，你就会忽略它们需要完全不同的修复方案。
- **真值标注（Ground truth labeling）：** 凡是用于测试/验证 LLM-as-a-Judge 评测器的数据，每一条标签都必须人工验证。LLM 会犯错，从而导致基准失真。
- **根因分析：** LLM 或许能指出显而易见的问题，但只有人工审查才能捕捉到特定工作流或边界情况下的隐蔽规律——比如只有当用户从 Excel 粘贴数据时才会触发的 Bug。

总之，先动手人工看数据，弄清到底哪里出了错；用 LLM 来放大你已经学到的规律，而不是用它来逃避看数据。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-parts-of-evals-can-be-automated-with-llms.html)

#### Q：我应该停止手写提示词，转而使用自动化工具吗？

自动化提示词工程听起来很诱人，但对那些承诺替你自动优化提示词的工具，尤其是在开发早期，你应当保持怀疑态度。当你亲手写提示词时，你会被迫厘清自己的假设，并将需求清晰地外化出来——好的写作就是好的思考（1）。如果你过早把这项工作交给自动化工具，你很可能永远无法真正理解自己的需求或模型的失败模式。

这是因为自动化提示词优化通常只是在既定的评测指标上做爬山优化（hill-climb）。它可以打磨提示词以在*已知*失败上表现更好，却无法发现*新*的失败——发现新错误必须依靠错误分析。此外，研究表明，人们在审查模型输出后，评测标准往往会发生变化，这种现象称为“标准漂移（criteria drift）”（2）。这意味着评测是一个迭代的、以人为主导的意义建构过程，而不是一个设定一次就能交给优化器跑完的静态目标。

一种务实的做法是：基于开放式编码（对 Trace 的开放式笔记），借助 LLM 来改进提示词。这样你始终保持人类在环，一边看数据一边外化需求。等你拥有了一套高质量的评测之后，提示词优化工具就可以在“最后一公里”的性能提升中发挥实效。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-stop-writing-prompts-manually-in-favor-of-automated-tools.html)

**👉 *想更深入学习 AI 评测？欢迎了解我们的 [AI Evals 课程](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)**。* 这是一期包含动手实战练习和答疑时间（office hours）的直播同期班。这里为读者提供一份 [75 折优惠码](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)。👈

### 工具与基础设施

#### Q：我应该自建自定义标注工具，还是使用现成的产品？

**自建自定义标注工具。** 这是你在 AI 评测工作流中能做出的最具影响力的一项投资。借助 Cursor 或 Lovable 这类 AI 辅助开发工具，你在几个小时内就能搭出一套量身定制的界面。我经常看到拥有自定义标注工具的团队迭代速度快上大约 10 倍。

自定义工具之所以胜出，是因为：

- 它们把来自多个系统的全部上下文集中展示在一个地方。
- 它们能以贴合产品的方式渲染数据（图片、小组件、Markdown、按钮等）。
- 它们专为你的具体工作流而设计（自定义筛选、排序、进度条等）。

只有当你需要协调几十名分布式标注员并要求企业级权限控制时，现成工具才可能物有所值。即便如此，许多团队依然发现其配置开销和功能限制得不偿失。

[Isaac 的 Anki 闪卡标注应用](https://youtu.be/fA4pe9bE0LY)充分展示了自定义工具的威力——单次查询可处理 400 多条结果，支持键盘导航与领域特定的评测标准，这在通用工具里几乎不可能配置出来。

[在 YouTube 上观看《Building Eval Tools with FastHTML》](https://www.youtube.com/watch?v=fA4pe9bE0LY)

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/should-i-build-a-custom-annotation-tool-or-use-something-off-the-shelf.html)

#### Q：一个好用的自定义 LLM 输出审查界面应该具备哪些特点？

优秀的界面能让人工审查变得快速、清晰且有动力。我们建议构建贴合自身领域的自定义标注工具。以下功能是我们在实践中见过效果很好的增强项，但你不必全部实现。下方截图仅用于说明概念；在实践中，我很少在单个应用里把这些功能全部堆上去。最终还是要结合你的具体需求和约束来取舍。

##### 1. 智能地渲染 Trace，而非千篇一律地展示：

以符合领域直觉的方式呈现 Trace。如果你在评测生成的邮件，就把它渲染成邮件的样子；如果输出是代码，就加上语法高亮。让评审者可以看到完整 Trace（用户输入、工具调用和 LLM 推理过程），但把次要细节放进可展开的折叠区域。下面是一个用于审查房地产助手邮件的自定义标注工具示例：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_09_bfe7bacb.webp" alt="图 9" />
</p>

<div align="center">

*用于审查房地产助手邮件的自定义界面。*

</div>

##### 2. 显示进度并支持键盘导航：

通过减少操作摩擦并激励完成，让评审者保持心流状态。加入进度指示器（例如“第 45 / 100 条 Trace”），让审查任务有明确边界并鼓励坚持做完。为切换 Trace（如按 N 进入下一条）、打标签和快速保存笔记配置快捷键。下方是这些功能的示意图：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_10_f82b4994.webp" alt="图 10" />
</p>

<div align="center">

*带有进度条和快捷键指南的标注界面*

</div>

##### 3. 通过聚类、筛选和搜索导航 Trace：

允许评审者按元数据筛选 Trace 或按关键词搜索。语义搜索有助于找出概念上相似的问题；将相似 Trace 聚类（例如按用户画像分组）则能让评审者发现反复出现的问题并探索假设。下方是这些功能的示意图：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_11_bc9ce1f6.webp" alt="图 11" />
</p>

<div align="center">

*聚类视图展示了邮件分组（如聚焦房源或聚焦客户的样本），评审者可以下钻到具体分组查看单条 Trace。*

</div>

##### 4. 优先标注可能存在问题的 Trace：

把被护栏（Guardrails）、CI 失败或自动化评测器标记出来的 Trace 推到前面供审查。提供快捷按钮以执行后续操作，例如加入数据集、提交 Bug 或重新运行流水线测试。在界面中直接展示相关上下文（流水线版本、评测分数、评审者信息），尽量减少上下文切换。下方是这些思路的示意图：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_12_7abc6979.webp" alt="图 12" />
</p>

<div align="center">

*一种 Trace 视图，可快速查看自动评测器判定结果、将 Trace 加入数据集或提单，同时展示流水线版本、评审者信息等元数据。*

</div>

##### 总体原则：保持极简

让你的标注界面保持极简。只有当某项功能带来的收益明显大于额外的复杂度和维护开销时，才把它加进去。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-makes-a-good-custom-interface-for-reviewing-llm-outputs.html)

#### Q：评测工具链中存在哪些缺口，需要我做好自行填补的准备？

大多数评测工具把基础功能做得不错：记录完整 Trace、追踪指标、提示词演练场（prompt playgrounds）以及标注队列。这些都是入场门槛。以下四个领域，你很可能需要自己补充现有工具的不足。

留意那些正在填补这些缺口的厂商：这是他们真正理解一线从业者需求的强烈信号。

##### 1. 错误分析与模式发现

在你审查完 AI 失败的 Trace 之后，你的工具能否自动把相似问题聚类？例如，如果多条 Trace 显示助手对高端豪宅客户使用了过于随意的语气，你需要工具能识别出背后更广泛的“人设-语气不匹配”模式。我们建议构建能够利用 AI 推荐分组、将你的观察笔记改写为更清晰的失败分类体系、并通过语义搜索查找相似案例的能力。

##### 2. 贯穿全工作流的 AI 辅助

最高效的工作流会在评测的每一个阶段都利用 AI 加速。在错误分析期间，你需要 LLM 帮你把开放式观察笔记归类为连贯的失败模式。比如，你可能在几条 Trace 上分别记了“对投资客语气不对”、“对豪宅买家太随意”等笔记，工具应当识别出它们属于同一底层模式，并建议统一归入“人设-语气不匹配”类别。

你还会希望 AI 协助提出修复建议。当你找出 20 个助手在房源摘要中遗漏宠物政策的案例后，你的工作流能否分析这些失败并给出具体的提示词修改方案？当它发现 SQL 生成中反复遗漏 `WHERE` 子句时，能否起草对 SQL 生成指令的改进？

优秀的工作流还应该帮助你对标注和 Trace 进行数据分析。我喜欢使用内置 AI 协作的 Notebook，如 [Julius](https://julius.ai/) 或 [Hex](https://hex.tech)。它们能帮我发现诸如“当用户提及社区名称时，地点歧义错误飙升 3 倍”或“语气不匹配在邮件生成中比其他模态高发 80%”这样的洞见。

##### 3. 用自定义评测器替代通用指标

做好从零构建大多数评测器的准备。“幻觉分数”或“有帮助性评分”这类通用指标很少能抓住对你应用真正关键的问题——比如推荐了不可预约的看房时间，或在邮件中漏掉了预算限制。根据我们的经验，成功的团队会把大部分精力投入到面向具体应用的定制指标上。

##### 4. 支持自定义标注应用的 API

对大多数团队而言，自定义标注界面效果最好，而这要求可观测性平台提供设计良好的 API。我经常不得不自己写封装库和抽象层，仅仅是为了让批量导出数据变得可用。你不应该为了拿自己的数据而被迫翻页调用几千次接口，或者疲于应付动不动就超时的端点。请寻找那些提供真正批量导出能力的平台——同样关键的是，提供让你高效写回标注结果的 API。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-gaps-in-eval-tooling-should-i-be-prepared-to-fill-myself.html)

#### Q：内部评测平台应该在跨团队层面标准化哪些内容？

搭建内部评测平台时，人们很容易从工具、基础设施和一套共享指标入手。但这往往会导致各团队盲目采用平台提供的现成功能，而不去检验这些东西是否真的帮他们发现并修复了产品问题。

应当先从鼓励团队开展[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)和高效地[抽样数据](https://hamel.dev/blog/posts/evals-faq/how-can-i-efficiently-sample-production-traces-for-review.html)进行审查开始。团队可以利用发现的失败来决定构建哪些[自动化检查](https://hamel.dev/blog/posts/evals-faq/should-i-build-automated-evaluators-for-every-failure-mode-i-find.html)，然后对照人工标签[验证评测器](https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html)。把这些*流程*标准化，同时允许每个团队自主开发自己的指标以及按需定制工具。[实战指南](https://hamel.dev/blog/posts/field-guide/index.html)展示了一个将这些环节串联起来的示例。

给予团队自建工具的灵活性，尤其是在如今 AI 编程智能体已经把定制软件的开发成本大幅拉低的情况下。例如，[数据标注](https://hamel.dev/blog/posts/evals-faq/should-i-build-a-custom-annotation-tool-or-use-something-off-the-shelf.html)工具往往需要贴合待审数据的[自定义界面](https://hamel.dev/blog/posts/evals-faq/what-makes-a-good-custom-interface-for-reviewing-llm-outputs.html)——审查扫描文档提取出的文本，与审查聊天对话，所需要的界面截然不同。

平台仍然可以提供评测结果的共享存储，并支持多人协作标注。先集中精力把一个团队、一个业务场景服务好，再随着你摸清哪些需求是真正共性的而逐步扩展。当各团队需求迥异且自建工具成本很低时，强行标准化的收益其实很小。

跨项目比较评测分数，只有在检查项和测试数据具备可比性时才有意义。**我们强烈反对把[通用指标](https://hamel.dev/blog/posts/evals-faq/should-i-use-ready-to-use-evaluation-metrics.html)**（如“有帮助性”或“连贯性”）当作捷径提供给团队。它们几乎从来不能充当有效的质量度量，反而容易分散团队对真正影响用户的失败的注意力。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-should-an-internal-eval-platform-standardize-across-teams.html)

#### Q：你们最喜欢的评测厂商是哪家？

评测工具正处于竞争白热化的赛道，逐项对比它们的功能纯属徒劳——如果我今天做一份功能对比分析，一周后就会过时！我在日常工作中最常自然遇到的厂商有：[Langsmith](https://www.langchain.com/langsmith)、[Arize](https://arize.com/) 和 [Braintrust](https://www.braintrust.dev/)。

当我帮客户做厂商选型时，决策权重很大程度上倾向于“谁能提供最好的技术支持”，而不是纯粹比拼功能清单。这会因客户规模、业务场景等因素而异。没错——真正重要的是人的因素，甚至可以说，是合作氛围（vibes）。

我并没有最偏爱的厂商。在核心功能上它们大同小异，而且我经常会在它们之上构建自己的定制工具来满足需求。

这里有一个[视频系列](https://hamel.dev/blog/posts/eval-tools/)，对上述三家厂商各自的优缺点做了现场点评。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/whats-your-favorite-eval-vendor.html)

#### Q：我应该如何对提示词进行版本控制和管理？

把提示词紧贴代码存放，还是放在非技术利益相关者也能访问的环境里，这之间存在一种不可避免的张力。

**我首选的做法是将提示词存储在 Git 中。** 这样就把提示词当作软件制品来管理，可以与应用代码一起进行版本控制、评审和原子化部署。虽然 Git 命令行对非技术同事不够友好，但 [GitHub](https://github.com) 网页界面和 GitHub [桌面客户端](https://desktop.github.com/) 已经非常平易近人。我在 GitHub 工作期间，曾与许多非技术专业人士（包括律师和会计师）共事，他们都能非常顺畅地使用这些工具。这里有一篇专门面向非技术角色的[入门博客](https://ben.balter.com/2023/03/02/github-for-non-technical-roles/)。

另一种选择是，LLM 工具生态中的大多数厂商——如 Arize、Braintrust 和 LangSmith 等可观测性平台——都提供专门的提示词管理工具。这些工具方便快速迭代，但有引入额外间接层的风险。

**为什么提示词管理工具往往力不从心：** AI 产品通常包含许多动态组件：工具调用、RAG、智能体等。提示词管理工具天生受限，因为它们很难直接执行你的应用代码；即便支持，也往往伴随大量间接封装，让你难以结合系统的真实能力来测试提示词。

**只要条件允许，Notebook 是做提示词实验的绝佳方案。** 如果你的代码库有 Python 入口，或者本身就是用 Python 写的，Jupyter Notebook 在这方面尤其强大。你可以带着完整的工具和 RAG 能力，直接在真实的 AI 智能体上试验提示词并迭代。这能让你更清晰地理解系统在实战中的表现。此外，你还可以在 Notebook 里创建交互组件和小型界面，兼得实验与迭代的双重优势。想看实战效果，Teresa Torres 做了一场精彩的动手演示，分享了她作为产品经理如何使用 Notebook 跑通整个评测和实验生命周期：

[在 YouTube 上观看《From Noob to Automated Evals In A Week (as a PM) w/Teresa Torres》](https://www.youtube.com/watch?v=N-qAOv_PNPc)

如果你的代码库不适合用 Notebook，那么搭建一个[集成式提示词环境](https://hamel.dev/blog/posts/field-guide/#build-bridges-not-gatekeepers)也能很好地支持实验。无论哪种方式，我都更倾向于用 Git 对提示词进行版本控制和管理。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-should-i-version-and-manage-prompts.html)

#### Q：哪些内容应该放进系统提示词（System Prompt），哪些应该放进用户提示词（User Prompt）？

**没有什么能替代实验。** 请针对你的具体模型和业务场景测试两种方案（最好配合评测）。不同模型对系统提示词和用户提示词的处理方式各不相同，且会随模型提供商和版本而变化。把指令在两者之间挪动，实测哪种方式在你的具体任务上效果更好。

**通用指导原则：** 把静态指令和角色定义放进系统提示词；把动态内容、示例和任务特定细节放进用户提示词。把系统提示词想象成模型的“宪法”——适用于所有请求的通用规则，包括身份设定、行为约束、输出格式要求和常驻指令，例如：“你是一名医疗助手，绝不提供诊断，始终建议咨询医疗专业人员。”

用户提示词则包含具体任务、相关上下文、少样本示例（few-shot examples）以及待处理的数据。待分析的文档、随查询变化的参数和上下文信息都属于这里。当界限不清晰时，优先放进用户提示词——它在跨模型迁移时兼容性更好，也更容易调试。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/what-should-go-in-the-system-prompt-vs-the-user-prompt.html)

### 生产环境与部署

#### Q：评测在 CI/CD 与生产环境监控中的使用方式有何不同？

CI 评测在部署前防范已知回归（Regressions）；线上监控则在生产流量中发现新失败，并估算它们的发生频率。

##### CI 中的评测

用于 CI 的测试数据集规模较小（许多情况下为 100 多条样本）且目标明确。样本覆盖核心功能、历史 Bug 的回归测试以及已知边界情况。由于 CI 测试运行频繁，必须审慎考量每项测试的成本（这也是为什么需要精心策划数据集）。应优先使用代码断言或其他确定性检查，而非 LLM-as-a-Judge 评测器。

##### 生产环境的线上监控

为了评测生产流量，你可以对实时 Trace 进行抽样，并异步运行评测器。由于生产数据通常没有参考输出，你可能会更多地依赖无需参考答案但成本更高的评测器（如 LLM-as-a-Judge）。此外，要为生产指标追踪置信区间——一旦置信区间下界跌破阈值，就应深入排查。

##### 打通两套体系

这两套体系相辅相成：当生产监控通过错误分析和评测揭示出新的失败模式时，把具有代表性的样本补充进你的 CI 数据集，从而防止新问题在未来回归。

[这张可视化图卡](https://hamel.dev/notes/llm/evals/flashcards/12-deploy-evals.png)有助于对比这两种方式。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-are-evaluations-used-differently-in-cicd-vs-monitoring-production.html)

#### Q：我应该以多高的频率运行评测？

需要综合考虑三个维度：

1. 运行和维护该评测的**成本**。评测越昂贵，就需要提供越大的收益才值得高频运行。例如，LLM-as-a-Judge 的运行成本高于单元测试。
2. 该评测在数据集上的**饱和程度**。如果所有样本全部通过，它就不再为你提供任何新信息。一旦饱和，应当考虑将其退役或降低运行频率。不过在这之前，你应该先尝试[提高评测难度](https://hamel.dev/blog/posts/evals-faq/what-should-i-do-when-my-gold-eval-dataset-becomes-stale.html)，让它不再轻易饱和。
3. 捕获该错误的**业务价值**。对于严重错误，捕获它的业务价值可能高到即便成本昂贵也值得高频运行。这里有一个提醒：不要被凭空假想的错误带偏节奏。在实现评测之前，至少应该先通过对应用做红队测试（red-teaming）证明你至少能触发一次该错误（这也能帮你写出更好的评测）。

这方面没有一刀切的硬性规则，往往需要结合实际情况做出判断，而不是套用公式。下面两张图可以帮助你权衡这些取舍：

<p align="center">
 <img src="./assets/55-hamel-evals-faq/fig_13_7d0a703f.png" alt="How often to run an eval based on its cost, how many test examples pass, and the business value of catching the error." />
</p>

<div align="center">

*根据评测成本、测试样本通过情况以及捕获错误的业务价值，决定评测的运行频率。*

</div>

<p align="center">
 <img src="./assets/55-hamel-evals-faq/fig_14_c9a0e6f9.png" alt="How often to run an eval based on its cost, how many test examples pass, and the business value of catching the error." />
</p>

<div align="center">

*根据评测成本、测试样本通过情况以及捕获错误的业务价值，决定评测的运行频率。*

</div>

##### 实例参考

下面是一些具体示例，帮助你理解涉及的各项因素（注：仅作示意）：

| 评测项 | 测试样本通过情况 | 失败的业务代价 | 建议运行频率 |
| --- | --- | --- | --- |
| 使用 GPT-6 Astra（最高推理档位）的回答质量裁判。 | 全部通过 | 中 | 退役或低频运行（如每两周一次） |
| 检查联系人是否正确保存的代码断言。 | 全部通过 | 中 | 因为极其便宜，可以在每次代码变更时运行。 |
| 使用 Fable 5 的裁判，检查客服智能体是否遵循新退款政策。 | 全部未通过 | 中 | 尽管昂贵，但由于目前无一通过，它正在提供高价值反馈，且捕获该错误的业务价值足够高，我会尽可能高频运行。 |
| 使用 GPT-6 Luna 的裁判，检查客服智能体是否解决了客户问题。 | 部分通过 | 中 | 因为模型较小所以不算太贵，且评测仍在持续捕获错误，我会以较高频率运行（如每晚一次）。 |
| 使用 GPT-6 Astra（最高推理档位）的裁判，检查法律助手是否不当泄露机密信息。 | 全部通过 | 高 | 尽管昂贵且评测已饱和，但捕获该错误的业务价值极高，我会在每次发布前运行。鉴于该错误的重要性，我还会设法提高评测难度，使其更有价值。 |
| 使用 GPT-6 Astra（中等推理档位）的裁判，检查一项次要的格式偏好。 | 部分通过 | 低 | 偶尔运行或直接退役；如可能，改用代码检查。 |

永远值得探索[更便宜的评测器](https://hamel.dev/blog/posts/evals-faq/what-model-or-llm-should-i-use-to-build-automated-evals.html)，看看能否以更低成本获得与人工标签相近甚至更高的一致度。

##### 离线评测 vs. 线上评测

这里的讨论主要聚焦于离线评测（Offline Evals）。线上评测（Online Evals）的考量类似，只是多了一个决策维度：要抽样多少生产 Trace。例如，你可以对每条 Trace 运行廉价检查，同时每晚对抽样批次运行昂贵的裁判。关于这两种方式如何协同工作，请参阅[《评测在 CI/CD 与生产环境监控中的使用方式有何不同？》](https://hamel.dev/blog/posts/evals-faq/how-are-evaluations-used-differently-in-cicd-vs-monitoring-production.html)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-often-should-i-run-my-evals.html)

#### Q：护栏（Guardrails）和评测器（Evaluators）有什么区别？

护栏（Guardrails）是直接位于请求/响应路径上的**内联安全检查（inline safety checks）**。它们在任何内容到达用户*之前*校验输入或输出，因此通常具备以下特点：

- **快速且确定**——延迟预算通常只有几毫秒。
- **简单且可解释**——正则表达式、关键词黑名单、Schema 或类型校验器、轻量级分类器。
- **针对界限清晰的高影响失败**——个人身份信息（PII）泄露、脏话、违规指令、SQL 注入、格式错误的 JSON、非法代码语法等。

一旦触发护栏，系统可以进行脱敏、拒答或重新生成回复。由于这类检查触发时对用户直接可见，误报（False Positive）会被视为生产 Bug；团队会对护栏规则做版本控制、记录每次触发日志并监控触发率，使其保持保守稳健。

另一方面，评测器（Evaluators）通常在回复生成**之后**运行。评测器衡量简单规则无法捕捉的质量维度，如事实正确性、完整性等。它们的判定结果会汇入仪表盘、回归测试和模型改进闭环，但不会阻塞原始回复。

评测器通常异步或批量运行，以承担更重的计算开销，例如 [LLM-as-a-Judge](https://hamel.dev/blog/posts/llm-judge/)。*只有*当延迟预算和可靠性目标都允许时，才可能将 LLM-as-a-Judge 用作内联检查；较慢的 LLM 裁判或许可以在级联架构中仅对少数边界案例运行。

用护栏针对需要立即介入的客观失败提供实时防护；用评测器监控和改进主观或细腻的质量标准。两者结合，构成多层防护体系。

温馨提示：切勿盲目套用开箱即用的 LLM 护栏，务必[查看其底层提示词](https://hamel.dev/blog/posts/prompt/)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/whats-the-difference-between-guardrails-evaluators.html)

#### Q：我的评测器能否同时用于在生产环境中自动*修复*或*纠正*输出？

可以，但仅限于其中一小部分。这正是我们之前讨论的**评测器**与**护栏**之间的区别。回顾一下：

- **评测器**通常在回复生成后*异步*运行，它们衡量质量，但不干预用户的即时体验。
- **护栏**在请求的关键路径中*同步*运行，在输出展示给用户之前发挥作用，职责是实时阻止高影响失败。

决定是否将一个评测器用作护栏时，有两个核心判断标准：

1. **延迟与成本**：该评测器能否在关键请求路径上足够快且足够便宜地运行，而不会损害用户体验？
2. **错误率权衡**：误报（拦截了合格输出、惹恼用户）与漏报（放行了有害输出、造成损害）之间的成本收益如何平衡？在医疗建议等高风险领域，漏报的代价可能高于误报；在创意类应用中，误报扼杀合理创意可能比偶发的质量瑕疵危害更大。

大多数护栏都被设计得**极快**（以免损害用户体验）且具有**极低的误报率**（以免误拦正常回复）。正因如此，你几乎绝不会把一个缓慢或非确定性的 LLM-as-a-Judge 用作同步护栏。当然，具体权衡仍取决于你的业务场景。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/can-my-evaluators-also-be-used-to-automatically-fix-or-correct-outputs-in-production.html)

#### Q：我应该在模型选型上花多少时间？

许多开发者把模型选型当成改进 LLM 应用的首要手段。在考虑切换模型之前，请先做错误分析以弄清你的失败模式。正如 Hamel 在答疑课上指出的：“我建议一开始不要在缺乏证据的情况下把换模型当作改进系统的主轴。你的错误分析真的表明问题出在模型本身吗？”

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-much-time-should-i-spend-on-model-selection.html)

### 领域特定应用

#### Q：RAG 已死吗？

问题：我读到文章说在编程智能体领域[“RAG 已死”](https://pashpashpash.substack.com/p/why-i-no-longer-recommend-rag-for)，那我在自己的 AI 应用中是不是应该避免使用 RAG？

> 许多开发者读完宣称“RAG 已死”的文章后，对何时以及如何使用 RAG 感到困惑。理解 RAG 的真正含义，将其与狭隘的营销定义区分开来，能帮助你为 AI 应用做出更好的架构决策。

那篇广为流传、宣称 RAG 已死的文章，具体反对的是在自主编程智能体中使用*朴素向量数据库检索（naive vector database retrieval）*，而不是否定整个 RAG。由于误导性的营销口号，许多开发者忽略了这一关键区别。

RAG 的本义只是检索增强生成（Retrieval-Augmented Generation）——通过检索提供相关上下文，以改善模型输出。这一核心原则依然不可或缺：你的 LLM 需要正确的上下文才能生成准确的回答。问题不在于“要不要用检索”，而在于“如何高效地检索”。

对于编程应用，朴素的向量相似度搜索经常失效，因为代码之间的关系复杂且高度依赖上下文。像 Claude Code 这样的现代编程助手并没有彻底放弃检索，它们[依然在使用检索](https://x.com/pashmerepat/status/1926717705660375463?s=46)——只是采用智能体搜索（agentic search）来替代单纯依赖向量数据库，这与人类开发者的工作方式非常相似。

你有多种检索策略可选，从简单的关键词匹配、Embedding 相似度，到 LLM 驱动的相关性过滤。最优方案取决于你的具体场景、数据特征和性能要求。许多生产系统会组合多种策略，或使用由 LLM 智能体引导的多跳检索（multi-hop retrieval）。

遗憾的是，“RAG”已经沦为一个缺乏统一定义的流行词。有人用它泛指任何检索系统，有人则将其狭义地等同于向量数据库。请聚焦于终极目标：把 LLM 成功完成任务所需的上下文送给它。至于这是通过向量搜索、智能体探索还是混合方式实现，则是一个产品和工程决策。

与其盲从“抛弃 RAG”或“拥抱 RAG”的绝对化建议，不如动手试验不同的检索方式，并用数据衡量哪种最适合你的应用。关于 RAG 评测与优化的更多内容，请参阅[这一系列文章](https://hamel.dev/notes/llm/rag/not_dead.html)。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/is-rag-dead.html)

#### Q：我该如何评测一个编程智能体（Coding Agent）？

如果你的编程智能体要处理种类繁多的任务，可以像评估基础模型那样先从公开基准测试入手；如果智能体服务于某个窄而具体的工作流，那么面向产品的定制评测会更合适。[评测入门 FAQ](https://hamel.dev/blog/posts/evals-faq/what-are-llm-evals.html) 解释了这两者的区别。

常见的编程基准测试包括 [SWE-bench](https://www.swebench.com/)、[Terminal-Bench](https://www.tbench.ai/)、[Aider Polyglot](https://aider.chat/docs/leaderboards/) 和 [HumanEval](https://github.com/openai/human-eval)。

除了公开基准，你还可以基于组织内部的难题构建私有基准测试。OpenAI 在发布时曾介绍过如何用[内部真实的软件工程任务来评测 Codex](https://openai.com/index/introducing-codex/)。每项任务都需要一个可运行环境和基于代码的测试，用以判定智能体是否成功完成了任务。

要决定把哪些任务纳入评测集，请观察人们如何使用你的智能体以及它在哪里失败。与工程师一起审查运行记录，将反复出现的问题归类，并把有价值的案例转化为测试。这就是[错误分析](https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html)，它同样适用于编程产品。如果现有测试已经发现了失败，就利用这些结果挑选值得深入排查的运行记录。

Anthropic 的 [Clio 研究](https://www.anthropic.com/research/clio)展示了一种按主题对聊天对话进行聚类的相关方法。你可以把这一思路用到编程会话上，识别出你的基准测试应当覆盖的工作类型。

Anthropic 的[编程智能体评测指南](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)建议从定义清晰的任务和稳定的环境起步，以便用单元测试验证结果。有了这些单元测试之后，再补充单元测试抓不到的检查项，例如代码质量或智能体与用户的交互方式。比如 Claude Code 团队先后增加了针对文件编辑行为以及“过度工程化（over-engineering）”的评测。衡量文件编辑与过度工程化有很多方法，你可以先从净增代码行数和[圈复杂度（cyclomatic complexity）](https://en.wikipedia.org/wiki/Cyclomatic_complexity)等指标入手。

[John Berryman 和 Shawn Simister 关于 Copilot 的演讲](https://www.youtube.com/watch?v=LwLxlEwrtRA&t=534s)提供了更多编程智能体评测的实战案例。对于代码补全，团队从代码库中删掉函数实现，让模型重新生成，再跑现有测试；对于对话功能，他们使用带有具体标准的 LLM 裁判，并单独检查助手是否调用了正确的工具。他们还开展了 A/B 测试，追踪用户是否采纳了建议以及事后是否保留了这段代码——这些产品指标与离线评测形成了极好的互补。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-should-i-evaluate-a-coding-agent.html)

#### Q：我该如何着手评测我的 RAG 系统？

RAG 系统包含两个截然不同的组件，需要采用不同的评测方法：检索（Retrieval）与生成（Generation）。

##### 从检索评测开始

检索组件本质上是一个搜索问题，应当用传统的信息检索（IR）指标来评估。常见指标包括 Recall@k（在所有相关文档中，前 k 条结果召回了多少？）、Precision@k（在召回的 k 篇文档中，有多少是真正相关的？）或 MRR（第一篇相关文档排在多靠前的位置？）。具体选用哪些指标取决于你的场景。这些都是纯粹的搜索指标，用来衡量你有没有找对文档（下文会进一步展开）。

要评测检索，需要构建一个“查询-相关文档”配对数据集。你可以通过合成方式生成：从语料库中抽取文档，提取关键事实，然后反向生成能够由这些事实回答的问题。这种逆向流程无需人工标注，就能为你产出用于衡量检索性能的查询-文档对。如果想更深入地了解检索指标以及传统搜索基准在 RAG 中的局限性，可以参考 Nandan Thakur 关于[现代 RAG 信息检索评测](https://hamel.dev/notes/llm/rag/p2-evals.html)的分享，以及我们的 [Beyond Naive RAG 系列文章](https://hamel.dev/notes/llm/rag/not_dead.html)。

##### 接着评测生成

对于生成组件，检查 LLM 对检索到的上下文利用得如何，以及它是否正确回答了问题。通过错误分析识别失败模式、收集人工标签、构建有针对性的 LLM 裁判，并对照人工标注验证这些裁判的可靠性。

Jason Liu 的[《There Are Only 6 RAG Evals》（RAG 评测只有 6 种）](https://jxnl.co/writing/2025/05/19/there-are-only-6-rag-evals/)提供了一个与这种拆解非常契合的框架：他的 Tier 1 涵盖用于检索的传统 IR 指标；Tier 2 和 Tier 3 则评估问题（Question）、上下文（Context）和答案（Answer）三者之间的关系，包括上下文是否与问题相关（C|Q）、答案是否忠实于上下文（A|C），以及答案是否回应了问题（A|Q）。

除了 Jason 的这 6 项评测之外，针对你自有数据的错误分析还可能揭示出需要专属指标的领域特定失败模式。例如，医疗 RAG 系统可能总是分不清成人与儿童的用药剂量，而法律 RAG 系统可能混淆不同司法管辖区的边界。这些规律只能通过对真实失败的系统性审查才能浮现。一旦识别出来，你就可以在通用框架之外为这些具体问题打造定制评测器。

最后，在落地 Jason 的 Tier 2 和 Tier 3 指标时，切忌直接照搬现成提示词。标准的 LLM-as-a-Judge 流程包含多个步骤：错误分析、提示词迭代、创建带标签样本，以及对照人工标签测量裁判准确率。一旦掌握了裁判的真正率（TPR）和真负率（TNR），你就能校正它的估算结果，推算出系统的真实失败率。跳过验证步骤，你的裁判很可能根本无法反映你真正的质量标准。

总而言之：先用 IR 指标调试检索，再用经过严格验证的 LLM 裁判攻克生成质量。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-should-i-approach-evaluating-my-rag-system.html)

#### Q：文档处理任务中该如何选择合适的分块大小（Chunk Size）？

与 RAG 中为“检索”而优化分块不同，文档处理任务假设模型会阅读*每一个*分块。其目标是合理切分文本，让模型能够高效推理而不至于不堪重负。即便整篇文档能塞进上下文窗口，把它切分也往往更好——长输入会因注意力瓶颈导致性能下降，尤其是上下文的中间部分。两类任务需要截然不同的策略：

##### 1. 固定输出类任务（Fixed-Output Tasks） → 较大分块

这类任务的输出长度不会随输入增长，例如提取某个数值、回答具体问题或对章节进行分类。例如：

- “这份合同里的违约金条款是什么？”
- “2023 年 CEO 的薪酬是多少？”

在满足前提条件的情况下，尽量使用可能包含答案的最大分块。这能减少查询次数并避免上下文碎片化。但切忌塞入无关文本——模型在面对长输入时非常容易被干扰，长输入的中间部分可能得不到充分关注。此外，如果成本和延迟是瓶颈，在喂入超大块之前，应考虑对文档进行预处理或过滤（借助关键词搜索或轻量级检索器），先筛出相关段落。

##### 2. 扩展输出类任务（Expansive-Output Tasks） → 较小分块

这类任务包括摘要生成、穷举式信息提取，或任何输出长度随输入增长的任务。例如：

- “总结每一章节”
- “列出所有客户投诉”

在这些场景下，较小的分块有助于保持推理质量和输出完整性。标准做法是独立处理每个分块，然后汇总结果（例如 Map-Reduce）。确定分块大小时，尽量尊重段落、小节或章节等内容边界。分块也有助于规避输出长度上限——把任务拆成小块后，每一块的输出都能稳稳落在限制之内。

##### 通用指导原则

理解**为什么分块大小会影响结果**非常重要。分块越大，模型就不得不同时对更多信息进行推理——本质上是更重的认知负荷。LLM 在**长文本中保持和关联细节**的能力是有限的。如果一次塞进太多内容，模型可能会偏重某些部分（通常是开头或结尾），而忽略或“遗忘”中间的细节，导致摘要过于粗略或漏掉事实。相反，较小的分块界定了问题范围，让模型可以把全部注意力集中在该段落上。你本质上是在**全局上下文与局部专注度之间做权衡**。

没有任何经验法则能完美算出适合你场景的最佳分块大小——**你必须通过实验来验证**。最优分块大小会因领域和模型而异，我把分块大小当作一个需要调优的超参数来对待。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-choose-the-right-chunk-size-for-my-document-processing-tasks.html)

#### Q：如何调试多轮对话（Multi-Turn Conversation）的 Trace？

从简单做起。先用二元通过/失败判断整段对话是否达成了用户目标。通览完整 Trace，把注意力集中在第一个上游失败点上。先看用户可见的部分，弄清是否出了问题，然后再下钻到工具调用和中间步骤等技术细节。

##### 多智能体 Trace 日志记录

对于多智能体流程，为每次用户请求分配一个会话 ID（session ID）或 Trace ID，并记录每条消息的来源（哪个智能体或工具）、Trace ID 以及在序列中的位置。这样你就能完整重建跨所有智能体、从初始查询到最终结果的全路径。

##### 标注策略

初期只标注 Trace 中的第一个失败。下游失败往往是由第一个问题级联引发的，修复上游失败常常就能顺带解决依赖它的后续问题。等你积累了经验后，可以在同一条 Trace 中标注彼此独立的多个失败模式，以加快错误分析速度。

##### 尽可能化繁为简

发现失败后，用尽可能简单的测试用例去复现它。举个例子：假设购物机器人在对话第 4 轮给出了错误的退货政策。在深陷完整多轮对话的复杂性之前，先把它简化为单轮测试：“商品 X1000 的退货期限是多久？”。如果它依然失败，你就证明了这个错误与对话上下文无关——它很可能是基础检索或知识库问题，调试起来要容易得多。

##### 测试用例生成

你主要有两种方法。第一，用另一个 LLM 模拟用户，生成逼真的多轮对话。第二，使用“N-1 测试（N-1 testing）”：提供真实对话的前 N-1 轮，测试系统接下来会发生什么。N-1 方法通常效果更好，因为它使用的是真实对话前缀而非完全合成的交互，不过灵活性稍逊。

关键在于在彻底性与效率之间取得平衡。并非每一个多轮失败都需要用多轮方式来分析。

当对话涉及工具或多个智能体时，可以使用状态转移失败矩阵（transition failure matrix）来定位错误热点。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-debug-multi-turn-conversation-traces.html)

#### Q：如何评测包含人工接管（Human Handoff）的会话？

在 Trace 中捕获完整的用户旅程，包括人工接管环节。Trace 应当延续到用户需求得到解决或会话结束，而不是在 AI 转接给人工时就戛然而止。记录转接决策、触发原因、传递的上下文、等待时长、人工操作、最终解决方案，以及人工客服是否获得了充分的上下文。许多失败恰恰发生在转接边界上——AI 转接得太早、太晚，或者没有附带恰当的上下文。

在错误分析中，把人工接管当作潜在的失败模式来评估。追问：这次转接真的有必要吗？AI 提供的上下文够不够？同时追踪转接质量与转接率。有时候，最好的改进不是优化转接执行过程，而是干脆减少不必要的转接。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-evaluate-sessions-with-human-handoffs.html)

#### Q：如何评测复杂的多步骤工作流？

记录从最初触发到最终业务结果的完整工作流，在 Trace 中涵盖 LLM 调用、工具使用、人工审批和数据库写入。要准确诊断失败，这种全链路可见性必不可少。

同时使用结果指标（outcome metrics）和过程指标（process metrics）。结果指标验证最终产出是否达标：业务方案完整吗？准确吗？格式规范吗？过程指标评估执行效率：步骤数、耗时、资源消耗。过程失败通常更具确定性、更容易调试，因此应优先攻克。

按工作流阶段拆分你的错误分析。早期阶段失败（理解用户输入）不同于中期阶段失败（数据处理）和晚期阶段失败（格式化输出）。由于错误会在 LLM 链路中级联放大，改进早期阶段往往能带来最大的整体收益。

使用状态转移失败矩阵来分析工作流究竟在哪里中断：构造一张矩阵，展示“最后一个成功状态”与“首次失败发生位置”的对应关系。这能直观暴露失败热点，指引你把调试精力投向何处。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-evaluate-complex-multi-step-workflows.html)

#### Q：如何评测智能体工作流（Agentic Workflows）？

我们建议分两个阶段评测智能体工作流：

**1. 端到端任务成功（End-to-end task success）。** 将智能体视为黑盒，判断它是否达成了用户目标。为每类任务定义精确的成功规则，并用人工审查或[经过验证的 LLM 裁判](https://hamel.dev/blog/posts/llm-judge/)进行衡量。在错误分析中记录第一个上游失败点。

一旦错误分析揭示出哪些工作流最常失败，再进入步骤级诊断，弄清它们为何失败。

**2. 步骤级诊断（Step-level diagnostics）。** 在[记录系统 Trace](https://hamel.dev/blog/posts/evals/#logging-traces) 之后，你可以对各个组件分别打分，例如：

- *工具选择（Tool choice）*：检查智能体是否选对了工具。
- *参数提取（Parameter extraction）*：检查传入参数是否完整且格式正确。
- *错误处理（Error handling）*：检查智能体如何应对空结果或 API 报错。
- *上下文保持（Context retention）*：检查智能体是否记住了先前的约束条件。
- *效率（Efficiency）*：统计消耗的步骤数、秒数和 Token 数。
- *目标检查点（Goal checkpoints）*：验证长工作流中的关键里程碑。

##### 如何测试工具调用？

将工具名称、参数、返回结果以及最终引发的状态变更拆成独立检查项。当预期行为是客观的时，使用代码断言。例如，验证智能体选择了 `cancel_order`、传入了正确的订单 ID、收到了成功响应，并且确实在告知用户取消成功之前变更了订单状态。

同时别忘了测试权限校验与前置条件：即便一次工具调用在语法上完全合法，如果用户并未批准该操作或系统跳过了必需的检查，它依然是错误的。

示例：“查找伯克利 100 万美元以下的房源并预约看房”可以拆解为：参数提取正确、检索到相关房源、核查看房档期、发送日历邀请。每个检查点都可以独立判定通过或失败，让调试变得有条不紊。

**使用状态转移失败矩阵来理解错误模式。** 构建一张矩阵，行表示最后一个成功状态，列表示首次失败发生的位置。这是定位最高发失败环节的利器。

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_15_701e568e.webp" alt="图 15" />
</p>

<div align="center">

*展示 Text-to-SQL 智能体工作流中失败热点的状态转移失败矩阵*

</div>

状态转移矩阵能清晰呈现失败聚集在哪里。在这个例子中，`GenSQL → ExecSQL` 转移引发了 12 次失败，而 `DecideTool → PlanCal` 仅引发了 2 次。这些计数清楚指明了你应该优先排查哪里。下方是来自 Bryan Bischof 的另一个 [Text-to-SQL 示例](https://www.figma.com/deck/nwRlh5renu4s4olaCsf9lG/Failure-is-a-Funnel?node-id=2009-927&t=GJlTtxQ8bLJaQ92A-1)：

<p align="center">
  <img src="./assets/55-hamel-evals-faq/fig_16_dce9cb0a.webp" alt="图 16" />
</p>

<div align="center">

*Bryan Bischof，《Failure is A Funnel（失败是一个漏斗）— Data Council, 2025》*

</div>

在这个例子中，Bryan 展示了不同实验之间状态转移矩阵的变化。如何组织你的状态转移矩阵取决于应用本身的特性——例如，Bryan 的 Text-to-SQL 智能体具有天然的顺序工作流，他便利用这一特点挖掘出更深入的分析洞见。你可以观看他的[完整演讲](https://youtu.be/R_HnI9oTv3c?si=hRRhDiydHU5k6ikc)了解更多细节。

[在 YouTube 上观看《Stop Managing AI Projects Like Traditional Software》](https://www.youtube.com/watch?v=R_HnI9oTv3c)

**为智能体失败创建测试用例**

为智能体失败创建测试用例遵循与前文“调试多轮对话 Trace”相同的原则：用仍然能复现错误的最小化测试来复现它。只有当失败确实依赖于对话上下文时，才使用多轮测试。

[↗ 专注视图](https://hamel.dev/blog/posts/evals-faq/how-do-i-evaluate-agentic-workflows.html)

**👉 *想更深入学习 AI 评测？欢迎了解我们的 [AI Evals 课程](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)**。* 这是一期包含动手实战练习和答疑时间（office hours）的直播同期班。这里为读者提供一份 [75 折优惠码](https://maven.com/parlance-labs/evals?promoCode=evals-info-book)。👈

#### 脚注

1. Paul Graham，[《Writes and Write-Nots》](https://paulgraham.com/writes.html)↩︎
2. Shreya Shankar 等，[《Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences》](https://arxiv.org/abs/2404.12272)↩︎
