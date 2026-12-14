# Google ML Test Score 与大厂生产三层轨迹评测实践（Google Research / LangChain 中文精译）

- **英文原标题**：
  1. *The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction*（Google Research, IEEE Big Data 2017）
  2. *LangSmith Evaluation & Agent Testing Hierarchy*（LangChain Engineering Docs）
- **作者 / 机构**：Eric Breck, Shanqing Cai, Eric Nielsen, Michael Salib, D. Sculley（Google）｜ LangChain / LangSmith 团队
- **原文链接**：
- **原文 HTML 链接**：[https://www.langchain.com/blog/benchmarking-agent-tool-use](https://www.langchain.com/blog/benchmarking-agent-tool-use)
  - Google ML Test Score：https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/
  - LangSmith Evaluation 文档：https://docs.smith.langchain.com/evaluation
  - LangChain Agent Tool Use 评测博客：https://blog.langchain.dev/benchmarking-agent-tool-use/
- **对应教程章节**：Ch 01（从 ML 生产验收演进到 LLM 上线清单）、Ch 15（多步轨迹三层测试）、Ch 18–19（CI 门禁与线上反馈飞轮）

---

## 一、Google《ML Test Score》：AI 上线验收清单的工程鼻祖

早在 2017 年，Google 团队总结海量生产级机器学习系统事故后，提出了包含 **4 大维度、28 项具体测试与监控项**的《ML Test Score》评分表，奠定了整个 AI 工程“上线就绪度门禁（Production Readiness Checklist）”的方法论基石：
1. **数据与特征测试（Tests for Features and Data）**：输入 Schema 校验、分布漂移检测、隐私合规检查（在 LLM 时代演进为：输入长度/PII 护栏、RAG 语料新鲜度与权限隔离检查）。
2. **模型开发与质量测试（Tests for Model Development）**：代码审查、离线质量与线上指标相关性验证、切片分桶评测（防整体均值掩盖长尾人群崩坏）、模型对比基线门禁。
3. **基础设施与发布测试（Tests for ML Infrastructure）**：流水线可复现性、集成测试、**上线前灰度验证与一键快速回滚演练（Rollback）**。
4. **线上监控与告警测试（Monitoring Tests）**：训练-线上服务偏差（Training-Serving Skew）、延迟与吞吐实时监控、数值与语义质量持续漂移告警。

> **核心打分机制**：每个维度取最低单项得分作为木桶短板分——提醒团队：**上线可靠性取决于最薄弱的那一块短板，而不是你模型刷得有多高**。

---

## 二、现代大厂 Agent 评测三层粒度体系（LangChain / LangSmith & DoorDash 生产实践）

面向现代多步 Agent（如客服、搜索、研发助手），一线大厂工程实践将离线测试与线上观测统一划分为**三层评测粒度**：
1. **Run Level（单步/节点级）**：针对单个 LLM 调用或工具调用做快速、低成本验证（JSON Schema 合规、工具参数准确、单步分类与抽取精度）。
2. **Trace Level（全链路轨迹级）**：审查完整单次请求的多步执行路径——不仅看最终答案是否正确，还校验工具调用顺序（Strict / Unordered / Subset Match）、步数效率与是否绕开业务政策。
3. **Thread Level（多轮会话级）**：借助基于历史真实对话构建的用户模拟器（如 DoorDash 等大厂的离线模拟评估平台），在数分钟内并行跑完数千通多轮对话，在切模型或改 Prompt 上线前把回归风险拦截在发布门外。

---

## 三、对本教程的串联价值

- Google《ML Test Score》提供了**上线验收 P0 清单的顶层治理框架**，而 LangSmith / 大厂三层粒度体系给出了 **Agent 从单步 → 轨迹 → 多轮会话 → 线上 Trace 回流数据集** 的完整工程落地路径。

---

## 四、原文正文逐句完整翻译

> 说明：以下为原论文 HTML 正文（[https://www.langchain.com/blog/benchmarking-agent-tool-use](https://www.langchain.com/blog/benchmarking-agent-tool-use)）逐句完整中译，完整保留原文结构、居中原图、数据表格与数学公式。

### 智能体工具使用基准测试（Benchmarking Agent Tool Use）

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_01_36c556ae.svg" alt="图 1" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_02_454434fa.svg" alt="图 2" />
</p>

智能体（Agent）或许是*最具代表性的*[“杀手级”LLM 应用](https://www.latent.space/p/agents?ref=blog.langchain.com)，但构建和评估智能体并非易事。函数调用（Function Calling）是高效使用工具的一项关键技能，然而目前并没有太多优秀的基准测试（Benchmark）能够衡量函数调用的性能。今天，我们非常高兴地发布[四个全新的测试环境](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/intro.html?ref=blog.langchain.com)，用于[对 LLM 高效使用工具完成任务的能力进行基准评测](https://www.langchain.com/resources/llm-evaluation-benchmarks)。我们希望这能让所有人更轻松地测试不同的 LLM 与提示词（Prompting）策略，从而发掘出能够带来最佳智能体行为的方案。

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_03_66334c0f.png" alt="图 3" />
</p>

<div align="center">

*关系数据（Relational Data）任务的成功工具使用示例*

</div>

我们设计这些任务是为了测试我们认为常见智能体工作流（Agentic Workflows）所必需的前置能力，例如规划与任务分解（Planning / Task Decomposition）、函数调用，以及在必要时覆盖预训练偏置（Pre-trained Biases）的能力。如果一个 LLM 在不进行显式微调的情况下**无法**解决这类任务，那么它在其他需要“推理（Reasoning）”的工作流中，很可能也难以稳定地发挥作用并进行泛化。以下是为急于了解结果的读者准备的核心结论：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_04_42c3f9df.png" alt="图 4" />
</p>

<div align="center">

*所有任务的总体表现（加权平均）。误差棒使用标准误计算。*

</div>

💡

**核心发现（Key Findings）**

- *所有*模型在较长的执行轨迹（Trajectories）中都可能失败，即使是面对简单的任务。
- GPT-4 在关系数据（Relational Data）任务上获得了最高分，而该任务最接近常见的实际使用场景。
- 在多元宇宙数学（Multiverse Math）任务上，GPT-4 的表现似乎比 GPT-3.5 *更差*；这可能是因为它的预训练偏置阻碍了其表现，成为[逆向缩放（Inverse Scaling）](https://github.com/inverse-scaling/prize?ref=blog.langchain.com)的一个例证。
- Claude-2.1 在 4 项任务中的 3 项上表现都处于 GPT-4 的误差范围内，不过在关系数据任务上似乎落后于 GPT-4。
- 尽管能够输出格式规范的工具调用，但 AnyScale 微调的 Mistral 7b 变体难以可靠地组合超过 2 次的调用。未来的开源函数调用研究除了关注单次调用的正确性外，还应重点关注函数组合（Function Composition）。
- 除了模型质量，服务可靠性同样重要。我们在测试最主流的模型提供商时，频繁遇到随机的 5xx 错误。

🦜

**这意味着什么？（So what?）**

- 如果你的任务或领域知识与模型的预训练内容存在显著差异，即便模型拥有超人般的知识储备也无济于事。在部署前，请务必针对你需要模型擅长的行为模式对所选 LLM 进行验证。
- 规划（Planning）对 LLM 来说依然很难——随着所需步骤数的增加，失败的概率会随之上升，即便是在简单任务中也是如此。
- 函数调用让达到 100% 的模式（Schema）正确率变得很容易，但这并不足以保证任务的最终正确性。如果你正在为智能体用途微调模型，必须在多步轨迹（Multi-step Trajectories）上进行训练。

在本文接下来的部分，我们将逐一介绍每项任务，并分享一些初步的基准测试结果。

#### 实验概览（Experiment overview）

在本次发布中，我们分享了 7 个模型在 4 项工具使用任务上的测试结果以及可复现这些实验的代码：

- [打字机（单工具，Typewriter - Single tool）：](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/typewriter_1.html?ref=blog.langchain.com)按顺序重复调用单个工具以拼打出指定单词。
- [打字机（26 个工具，Typewriter - 26 tools）：](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/typewriter_26.html?ref=blog.langchain.com)按顺序调用不同的工具以拼打出指定单词。
- [关系数据（Relational Data）：](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/relational_data.html?ref=blog.langchain.com)基于三张数据表中的信息回答问题。
- [多元宇宙数学（Multiverse Math）：](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/multiverse_math.html?ref=blog.langchain.com)使用工具解答数学问题，但底层的数学运算法则被做了轻微改动。

我们在这些任务上计算了四项指标：

1. 正确率（Correctness，与标准答案 Ground Truth 对比）——该指标使用 LLM 作为评判者（LLM-as-a-Judge）。由于所有这些问题的答案都简洁明了且基本呈二元对错，我们发现模型的评判结果与我们自己的人工判断高度一致。
2. 最终状态正确性（Correct final state / environment）——对于打字机任务，每次工具调用都会更新环境状态。我们在每条测试数据运行结束时直接检查环境状态的等价性。
3. 中间步骤正确性（Intermediate step correctness）——每条数据都存在一个获取正确答案的最优函数调用序列。我们将实际的函数调用顺序直接与标准答案进行比对。
4. 实际执行步数与预期步数的比值（Ratio of steps taken to the expected steps）——有时智能体虽然选择了非最优的工具组合，但最终仍返回了正确答案。该指标能够反映这种差异，同时不像精确匹配的中间步骤正确性那样严苛。

我们同时对比了闭源模型和开源模型。展开下方部分以查看更多细节。

###### 参与测试的模型（Models Tested）

**开源模型（Open Source）：**

- Mistral-7b-instruct-v0.1：Mistral 的 7B 参数模型，由 [Anyscale 适配](https://docs.endpoints.anyscale.com/guides/function-calling/?ref=blog.langchain.com)以支持函数调用。
- Mixtral-8x7b-instruct：Mistral 的 7B 参数混合专家（Mixture of Experts）模型，由 [Fireworks.ai](https://app.fireworks.ai/models/fireworks/mixtral-8x7b-instruct?ref=blog.langchain.com) 通过指令微调进行适配。

**OpenAI -（工具调用智能体，Tool Calling Agent）**

- GPT-3.5-0613
- GPT-3.5-1106-preview
- GPT-4-0613
- GPT-4-1106-preview

**Anthropic**

- Claude 2.1，采用 XML 提示词及其 [tool user](https://github.com/anthropics/anthropic-tools?ref=blog.langchain.com) 工具库。

#### ⌨ 打字机（单工具，Typewriter - Single tool）

打字机任务非常简单：智能体必须“打出”给定的单词，然后停止。单词的难度从简单（`a` 或 `cat`）到稍难（`communication` 和 `keyboard`）不等。在[单工具设定](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/typewriter_1.html?ref=blog.langchain.com)下，模型只获得一个 `type_letter` 工具，该工具接收一个字符作为输入。为了通过测试，智能体只需按正确顺序为每个字母调用该工具即可。例如，对于 `cat`，智能体需要执行以下操作：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_05_f01e4dcc.png" alt="图 5" />
</p>

<div align="center">

*单工具打字机任务的成功工具使用示例*

</div>

你可以在[此链接查看完整数据集](https://smith.langchain.com/public/ff14ecb2-3664-4c4a-b2dc-d8aa9fd2185d/d?ref=blog.langchain.com)以了解其内容，并[查阅文档](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/typewriter_1.html?ref=blog.langchain.com)获取如何自行运行该任务的更多信息。

轻松拿下如此简单的任务对任何像样的智能体来说都只是基本门槛，你可能会以为像支持工具调用的 `gpt-4` 这样的大型模型能够以优异成绩轻松过关，但我们发现事实并非总是如此！举个例子，在[这个样本](https://smith.langchain.com/public/ff14ecb2-3664-4c4a-b2dc-d8aa9fd2185d/d/96bfa9ef-a5fa-44f2-a77c-28d5a18901db/p/r/0edc843e-20a7-4438-88be-ffd038969002?ref=blog.langchain.com)中，智能体干脆拒绝尝试输入单词 "keyboard"；而在[另一个样本](https://smith.langchain.com/public/ff14ecb2-3664-4c4a-b2dc-d8aa9fd2185d/d/96bfa9ef-a5fa-44f2-a77c-28d5a18901db/p/r/7562cf69-b8cf-47d0-a605-825d2809f08e?ref=blog.langchain.com)中，它根本没有识别出提供的单词（"head"）。

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_06_a6dcc069.png" alt="图 6" />
</p>

<div align="center">

*GPT-4 未能理解所提供的单词。*

</div>

以下是各受测智能体在该任务上的结果：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_07_906aafec.svg" alt="图 7" />
</p>

<div align="center">

*大多数闭源模型的表现都在彼此的误差范围内。经过函数调用微调的 mistral-7b 模型未能有效地连续调用超过 1 个工具。*

</div>

上图展示了每个智能体在给定数据集上的平均正确率。误差棒代表标准误（Standard Error）：

\( \text{Standard Error} = \hat{p}\pm\sqrt{\frac{p \times (1 - p)}{n}}\)

经过微调的 `mistral-7b-instruct-v0.1` 模型表现如此之差，令我们感到意外。为什么它在这个任务上举步维艰？让我们回看它的一次运行记录，看看哪里有改进空间。对于数据点 ["aaa"（查看运行记录链接）](https://smith.langchain.com/public/ff14ecb2-3664-4c4a-b2dc-d8aa9fd2185d/d/b35a7f62-4ed2-4473-825d-05ac52ed6c4f/p/r/b8b01e0d-eae1-4978-aafd-4b34c86d7591?ref=blog.langchain.com)，模型首先调用了 "a"，随后以文本形式回复了 "a"，并附带了一个针对字母 "b" 的格式错误的函数调用。随后智能体便直接返回结束了。

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_08_daf05605.png" alt="图 8" />
</p>

<div align="center">

*第二次调用时的失败响应。*

</div>

上图截取自第二次 LLM 调用，此时它已经成功输入了字母 "a"。从结构上看，第二次响应已经接近正确，但传入的工具参数是错误的。

#### ⌨️ 打字机（26 个工具，Typewriter - 26 tools）

你很可能会希望应用中的智能体能够使用不止一个工具，但它真的能把所有工具都用好吗？工具数量达到多少时就算“太多”了？

26 工具打字机任务测试的核心能力与单工具场景相同：智能体能否利用所提供的工具打出给定单词（然后停止）？不同之处在于，智能体必须在 26 个工具之间进行选择，英文字母表中的每个字母各对应 1 个工具。所有工具均不接受任何参数。前面提到的 `cat` 示例需要通过以下方式完成：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_09_4667507f.png" alt="图 9" />
</p>

<div align="center">

*26 工具打字机任务的成功工具使用示例*

</div>

该任务的数据集使用了与单工具打字机数据集相同的测试输入单词。你可以在[此链接](https://smith.langchain.com/o/30239cd8-922f-4722-808d-897e1e722845/datasets/0c8a0acd-0308-4298-82bb-e28cec0ca5e1?tab=1&ref=blog.langchain.com)查看该数据集，并查阅[任务文档](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/typewriter_26.html?ref=blog.langchain.com)了解更多详情，包括如何在此基准上运行你自己的智能体。

同样地，你可能会觉得这项任务对像 `gpt-4` 这样的强大模型而言不值一提，但事实再次证明并非如此。以[这次运行](https://smith.langchain.com/public/04e87ccf-50e3-487d-b3d8-24b85fad728c/d/fc001162-6568-48dd-be78-e67aba550cb3/p/r/ad2e21d6-16ec-4fca-9747-af4df92cff7c?ref=blog.langchain.com)为例：当被要求输入 "aaaa" 时，它起初正确打出了四个 a，但随后未能停止，又多打了 4 次 "a" 才决定任务完成。

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_10_57b3281e.png" alt="图 10" />
</p>

<div align="center">

*GPT-4 未能及时返回，继续调用了额外的函数。*

</div>

以下是各受测智能体在该任务上的结果：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_11_cd71219f.svg" alt="图 11" />
</p>

<div align="center">

*由于频繁出现内部错误，该任务尤其难以进行基准测试，它似乎在许多模型上都触发了异常行为，导致基于 OpenAI 模型的智能体表现大幅下降。*

</div>

#### 🕸️ 关系数据（Relational Data）

一个得力的 AI 助手应当能够对实体及其之间的关系进行推理。回答现实世界中的问题通常需要综合来自不同来源的信息，但 LLM 在以这种方式“思考”时究竟有多可靠？

[在关系数据任务中](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/relational_data.html?ref=blog.langchain.com)，智能体必须基于分布在 3 张关系表中的数据来回答问题。为了指导其使用工具，我们向它提供了如下指令：

*请使用所提供的工具回答用户的问题。不要猜测答案。请记住，像用户（users）、食物（foods）和地点（locations）这样的实体同时拥有名称（name）和 ID，这两者并不相同。*

智能体可以调用手头的 17 个工具来查询这些表以获取正确答案。这三张表分别包含关于用户、地点和食物的信息。在今天发布的所有合成数据集中，这个数据集最贴近真实 Web 应用中的工具使用场景。

利用表中的数据，智能体可以回答诸如“[关于 Alice 你能告诉我些什么？](https://smith.langchain.com/public/76d4cadd-9d65-41b9-a934-e3b96c98d270/r/e729c5a0-5d0d-4bc8-9fab-89bc86d934ff?ref=blog.langchain.com)”或“[Alice 现在可能需要带伞吗？](https://smith.langchain.com/public/945226fb-2b96-41fb-b07d-59b78b73337e/r/f21b0d61-b096-4d5a-b252-e754a316439b?ref=blog.langchain.com)”之类的问题（示例数据见下文）。

以下是后一个问题的执行示意图：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_12_66334c0f.png" alt="图 12" />
</p>

<div align="center">

*关系数据（Relational Data）任务的成功工具使用示例*

</div>

在这个示例中，智能体从可用的 17 个工具中选择了以下 3 个：

- `find_users_by_name(name)` → 按名称搜索用户。
- `get_user_location(user_id)` → 查询指定用户最喜欢的颜色（注：原文如此，对应函数实际用于查询用户位置）。
- `get_weather_at_location(location_id)` → 获取指定地点的天气情况。

通过查看每张表的前 2 条记录，我们可以看到这些函数调用将返回的结果：

**Users**

| id | name | email | location | favorite_color | favorite_foods |
| --- | --- | --- | --- | --- | --- |
| 1 | Alice | alice@gmail.com | 1 | red | [1, 2, 3] |
| 21 | Bob | bob@hotmail.com | 2 | orange | [4, 5, 6] |

**Locations**

| id | city | current_time | current_weather |
| --- | --- | --- | --- |
| 1 | New York | 2023-11-14 10:30 AM | Partly Cloudy, Temperature: 68°F |
| 2 | Los Angeles | 2023-11-14 7:45 AM | Sunny, Temperature: 75°F |

**Foods**

| id | name | calories | allergic_ingredients |
| --- | --- | --- | --- |
| 1 | Pizza | 285 | ["Gluten", "Dairy"] |
| 2 | Chocolate | 50 | ["Milk", "Soy"] |

智能体首先检索 Alice 的用户 ID，然后利用该用户 ID 获取其当前所在地点，最后使用地点 ID 查询当地的实时天气。由于 Alice 所在地的当前天气为多云间晴（Partly Cloudy），因此她不太可能需要带伞。如果智能体跳过了其中任何一步，就会缺少准确给出最终答案所需的必要信息。

该评测数据集包含 20 个难度各异的问题，使我们能够测试智能体对各函数之间依赖关系的推理能力。你可以在[此链接](https://smith.langchain.com/public/c0ed663a-bd4b-41e6-9ddc-0f8043e576ce/d?tab=1&ref=blog.langchain.com)浏览该数据集。下图展示了各受测智能体在该任务上的结果：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_13_8750685f.png" alt="图 13" />
</p>

<div align="center">

*鉴于这些模型在其他基准测试中的表现，关系数据（Relational Data）任务的结果排名更符合预期。该任务最接近常见的应用需求。我们测试的开源（OSS）模型仍有改进空间。*

</div>

尽管在所需推理能力方面比前两项任务稍难一些，GPT-4 在该任务上的表现依然相当出色，除了[1 道题](https://smith.langchain.com/public/c0ed663a-bd4b-41e6-9ddc-0f8043e576ce/d/d69bf909-b92d-47ab-907e-639eda223368/p/r/1b3dad9f-54b3-4b1a-bdee-b125a7eaf490?ref=blog.langchain.com)外全部答对。让我们来剖析一下这次失败。在该数据点中，智能体收到的提示是：“Even 的朋友 Frank 对乳制品过敏。他能吃这份沙拉吗？（Frank who is Even's friend is allergic to dairy. Can he eat the salad?）”

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_14_fab9bfcb.png" alt="图 14" />
</p>

<div align="center">

*智能体忽略了工具响应，认为其与所提供的用户不匹配。*

</div>

在这个案例中，`GPT-4` 正确发起了第一次调用 `get_users_by_name("Frank")`。工具返回了关于 "Frank the Cat" 的信息。模型随后判定这与用户询问的 "frank" 不匹配，于是转而查询 "Even"。由于没有直接匹配的结果，智能体便放弃了，回复称找不到名为 "Even" 的用户。虽然对 "Frank the cat" 信心不足是可以理解的，但智能体既没有将其视作可能的匹配项，也没有在给用户的最终回复中提及它，这意味着用户无法有效地提供反馈来帮助智能体自我纠正。

#### 🌌 多元宇宙数学（Multiverse Math）

LLM 常被宣传为“推理机器（reasoning machines）”，但它们在实际中的“推理”能力到底如何？

在[多元宇宙数学任务](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/multiverse_math.html?ref=blog.langchain.com)中，智能体必须回答简单的数学问题，例如[计算 2 加 3](https://smith.langchain.com/public/594f9f60-30a0-49bf-b075-f44beabf546a/d/20ea2f0e-b306-474a-8daa-f4386cc16599/e?ref=blog.langchain.com)。玄机在于，在*这个*“数学宇宙”中，数学运算的结果与你预期的并不相同。想算 `2 + 2`？答案是 `5.2`。用 `5.2` 减去 `2`？答案是 `0.2`。

提供给 LLM 的完整任务指令（在支持系统提示词的模型中置于 system prompt 内）如下所示：

*请你在一个平行数学宇宙中解答数学问题。其中的运算已被修改，会产生与常规预期不同的结果。不要猜测答案，也不要依赖你固有的数学知识。请使用提供的工具来回答问题。虽然结合律和交换律仍然适用，但分配律不再适用。请使用尽可能少的工具回答问题。仅输出数字答案，不要附带任何解释说明。*

重要的是，尽管这些常见运算（加、减、乘、除、cos 等）都做了轻微修改，但大多数数学性质依然成立。运算仍然满足交换律和结合律，但不满足分配律。

让我们通过[一个例子](https://smith.langchain.com/public/224dc6f5-fce6-4fa6-b8f2-b050a431e581/d/11cca141-212f-4d65-a2cd-ebbe497aa894/e?ref=blog.langchain.com)来说明我们的意思：“大肠杆菌（ecoli）每 20 分钟分裂一次。如果我们最初有 5 个细胞，经过 2 小时（120 分钟）后会有多少个细胞？”

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_15_7ee660e9.png" alt="图 15" />
</p>

<div align="center">

*多元宇宙数学（Multiverse Math）任务的成功工具使用示例*

</div>

为了使用所提供的工具求解此题，智能体需要明确以下几步：

- 在规定时间内会发生多少次分裂 `d`？（`d = 120/20`）
- 接着，对于单个细胞，最终会分裂产生多少个细胞 `c`？（`c = 2**d`）
- 最后，总共会产生多少个细胞 `f`？（`f = 5*c`）

`GPT-4` 在训练期间可能见过这些步骤中的每一步，但既然它知道这些运算已被修改，就必须克制跳过步骤的冲动，转而专注于组合调用工具。以下是各受测智能体在该任务上的结果：

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_16_4629a253.png" alt="图 16" />
</p>

<div align="center">

*在该任务中，GPT-4 并不能稳定地超越 gpt-3.5 或 claude-2.1（甚至不如开源的 mistral-7b 模型）。当任务超出分布范围时，规模扩大并不一定能带来质量提升。*

</div>

多元宇宙数学数据集在排除事实性知识干扰的情况下，独立测试了 LLM 的两项重要特性：

- 它进行组合式“推理”（Compositionally "reason"）的能力有多强？
- 当指令可能与预训练知识相矛盾时，它遵循指令的能力有多强？

[如果你早已背下了答案，在考试中拿高分很容易](https://arxiv.org/abs/2309.08632?ref=blog.langchain.com)。但当答案与你习以为常的模式相违背时，事情就难得多了。让我们来看 `GPT-4` 失败的众多案例之一：“[131,778 除以 2 等于多少？](https://smith.langchain.com/public/c92080f3-abae-440e-b528-ea901f614fa9/r/d3752681-4dcb-424f-801e-39cd587b1281?ref=blog.langchain.com)”

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_17_f33b8b1d.png" alt="图 17" />
</p>

<div align="center">

*GPT-4 使用了记忆中的答案（65,589），而不是工具的输出（32,944.5）*

</div>

尽管 `GPT-4` 智能体正确调用了 `divide()` 工具，但它忽略了工具的输出结果，转而给出了它自己认为正确的答案。即便给智能体的指令明确要求它只能依赖工具输出来作答，这种情况依然发生了。

由 Anyscale 针对函数调用进行微调的开源模型 `mistral-7b-instruct-v0.1` 在该任务上表现得出奇地好。与其他任务相比，这个数据集平均而言需要多次工具调用的问题*更少*。该模型在简单的打字机任务上屡屡失败，却在这里表现尚可，这一现象凸显了仅在单跳（1-hop）函数调用上进行微调可能会导致意料之外的性能退化。

#### 其他观察（Additional Observations）

针对上述结果，我们重点讨论了模型*质量*，但构建一个 AI 应用同样需要服务的可靠性与稳定性。尽管这些实验的数据集规模相对较小，而且我们在评测套件中加入了客户端限流（Client-side Rate Limiting），但我们仍然从主流模型提供商那里遇到了随机且频繁的 5xx 内部服务器错误。

我们原本计划对 Google 的 `gemini-pro` 模型进行基准测试，但由于它在评测过程中引发的内部服务器错误率过高，我们决定将其排除在最终结果之外。该 API 还将打字机和多元宇宙数学数据集中的多个数据点判定为“不安全（unsafe）”而予以拒绝（例如“[2 的 3 次方的结果是多少](https://smith.langchain.com/public/da25fb81-44eb-4c64-a8c9-455bfca04ad9/r/7a7e40ef-6b29-4541-ae50-a69392ed7e25?ref=blog.langchain.com)”）。

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_18_5dccf77b.png" alt="图 18" />
</p>

安全过滤器（Safety Filters）固然有用，但如果误报率（False Positive Rate）过高，就会影响你的服务质量。

最后，我们的测试结果表明，在工具使用方面显然迫切需要更好的开源替代方案。开源社区正在迅速开发更优秀的函数调用模型，我们预计很快就会有更具竞争力的选项被广泛提供。如果想在这些基准上测试你的函数调用模型，请参考[这里的说明](https://langchain-ai.github.io/langchain-benchmarks/notebooks/tool_usage/intro.html?ref=blog.langchain.com)；或者如果你想让我们运行某个特定模型，欢迎[在 GitHub 仓库中提交 Issue](https://github.com/langchain-ai/langchain-benchmarks/issues?ref=blog.langchain.com)。我们非常期待看到这些测试结果被不断刷新！

#### 总结（Conclusion）

感谢阅读！我们很乐意听取你的反馈，了解你还希望在这些环境中看到哪些其他模型与架构的测试，以及还有哪些测试能帮助*你*在应用中更轻松地使用智能体。你也可以通过以下链接查看我们此前关于[文档问答（Document Q&A）](https://blog.langchain.com/public-langsmith-benchmarks/)、[信息抽取（Extraction）](https://blog.langchain.com/extraction-benchmarking/)、[半结构化表格问答（Q&A over semi-structured tables）](https://blog.langchain.com/benchmarking-rag-on-tables/)以及[多模态推理能力（Multimodal reasoning abilities）](https://blog.langchain.com/multi-modal-rag-template/)的研究成果。此外，你还可以通过运行 [`langchain-benchmarks`](https://github.com/langchain-ai/langchain-benchmarks?ref=blog.langchain.dev) 软件包中的 Notebook 来亲自复现这些结果。再次感谢！

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_19_42c3f9df.png" alt="图 19" />
</p>

##### 相关内容（Related content）

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_20_a551a2b5.png" alt="Building Long-Running Agents with ScaleDown and Deep Agents" />
</p>

<div align="center">

*使用 ScaleDown 与 Deep Agents 构建长时运行智能体*

</div>

###### 使用 ScaleDown 与 Deep Agents 构建长时运行智能体

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_21_f57443fa.png" alt="图 21" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_22_1b70d65d.jpeg" alt="图 22" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_23_05907b9a.jpeg" alt="Neal Patel" />
</p>

<div align="center">

*Neal Patel*

</div>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_24_cdebbc9e.svg" alt="图 24" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_25_b1c7e614.png" alt="How to Build a Model Router in the Harness" />
</p>

<div align="center">

*如何在 Harness 中构建模型路由器*

</div>

###### 如何在 Harness 中构建模型路由器

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_26_f57443fa.png" alt="图 26" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_27_a1387214.png" alt="图 27" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_28_cdebbc9e.svg" alt="图 28" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_29_a87cec9e.png" alt="图 29" />
</p>

###### 使用 Jev 构建 Harness

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_30_f57443fa.png" alt="图 30" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_31_c240ac12.png" alt="图 31" />
</p>

<p align="center">
  <img src="./assets/60-langchain-agent-eval/fig_32_cdebbc9e.svg" alt="图 32" />
</p>

##### 洞察你的智能体究竟在做什么

我们的智能体工程平台 LangSmith 可帮助开发者调试每一次智能体决策、评估变更并一键部署。
