# AndroidWorld：面向自主智能体的动态参数化移动端评测环境

- **英文原标题**：AndroidWorld: A Dynamic Benchmarking Environment for Autonomous Agents
- **作者 / 机构**：Christopher Rawles, Sarah Clinckemaillie, Yifan Chang, Timothy Lillicrap, Oriana Riva 等（Google DeepMind / Google）
- **发布日期**：2024-05-23（ICLR 2025）
- **原文链接**：https://arxiv.org/abs/2405.14573
- **原文 HTML 链接**：[https://arxiv.org/html/2405.14573](https://arxiv.org/html/2405.14573)
- **PDF 链接**：https://arxiv.org/pdf/2405.14573
- **开源仓库**：https://github.com/google-research/android_world
- **对应教程章节**：Ch 13（GUI、浏览器与移动端操控 Agent 评测）

---

## 一、摘要全文中文翻译

通过操控设备代人类执行日常任务的自主智能体，有望提升效率并改善应用无障碍体验；但该领域的实质进步离不开真实且可复现的评测基准。为此，我们推出 **AndroidWorld**——一个功能完整的 Android 环境，覆盖 **20 款真实世界 Android 应用**，提供 **116 个程序化任务**的奖励信号。

与现有交互环境只提供固定静态题集不同，AndroidWorld 能够**动态构建参数化任务（Dynamic Parameterized Tasks）**并以无限多样的自然语言表述呈现，从而支持在规模更大、更贴近真实的任务分布上进行评测。为保障严格可复现性，每项任务都内置了专属的**初始化（Initialization）、系统状态成功核验（Success-Checking）与清理还原（Tear-down）逻辑**，直接读写并检查 Android 设备底层系统状态。

我们用基线智能体测试 AndroidWorld，取得了初步结果。表现最好的智能体完成了 **30.6%** 的任务，仍有很大的改进空间。我们还对一种常用的桌面网页智能体进行了适配，发现它在移动端的效果较差，说明通用跨平台智能体仍需进一步研究。鲁棒性分析显示，改变任务条件可能显著影响智能体表现。缺少这类测试，性能指标可能无法充分反映实际挑战。我们已公开 [AndroidWorld 及本文实验](https://github.com/google-research/android_world)。

---

## 二、对教程与工程实践的启示

1. **分开测量两类波动**。固定参数重复执行，再更换随机种子改变任务实例。表 3 的 30.6% 是单个种子的结果，第 5 节报告的三个种子平均成功率为 29.0%。参数化有助于检验泛化能力，无法单独排除训练数据污染。
2. **验证任务结果**。初始化设备状态，执行任务，检查结果并清理环境。第 3.4 节优先检查文件、数据库或系统设置，难以读取系统状态时也会核验界面元素。

---

## 三、原文正文中文译文

> 说明：以下为原论文 arXiv HTML 正文（[https://arxiv.org/html/2405.14573](https://arxiv.org/html/2405.14573)）中文译文，译至第 6 节，图 4–8 及表 4–5 见原文附录；前文导读与文中“译者注”均独立于原文。

### 1 引言

能够理解自然语言指令并操作计算设备的自主智能体（autonomous agents），可以通过自动化重复性任务、增强人类智能以及完成复杂工作流，为用户带来巨大价值。然而，在真实世界场景中对这类智能体进行贴近现实的评测，仍然是一项关键的研究挑战。尽管构建自主智能体的热情日益高涨（Deng et al., 2023; Rawles et al., 2023; Zheng et al., 2024a; Koh et al., 2024; Kim et al., 2024; He et al., 2024; Gravitas, 2023; Wu et al., 2023; Xie et al., 2023），但大多数现有的评测方法仍是将智能体在每一步的动作与预先收集的人类演示进行对比（Deng et al., 2023; Rawles et al., 2023; Yang et al., 2023b; Zhang & Zhang, 2023; Lù et al., 2024; Zhang et al., 2024c; Yan et al., 2023; Li et al., 2024）。以这种方式衡量性能可能会产生误导，因为当智能体在真实环境中在线执行任务时，它们可以采用多条不同路径来解决任务，环境本身也可能表现出非确定性行为，而且智能体还可以从错误中动态学习以纠正自身动作（Shinn et al., 2023; Liu et al., 2018b; Li et al., 2023b; Pan et al., 2024）。因此，在能够对任务结果给出奖励信号的真实环境中对智能体进行在线评测，才是评测的黄金标准。尽管已有越来越多的新兴工作致力于在不同环境中满足这一需求（Zhou et al., 2023; Koh et al., 2024; Drouin et al., 2024; Lee et al., 2024; Xie et al., 2024; Bonatti et al., 2024; Zheng et al., 2024b），但针对移动平台（如 Android）却尚无全面的解决方案；而移动平台拥有数十亿用户，因而是自动化智能体能够极其高效地发挥作用的重要环境。为此，我们推出了 AndroidWorld。

AndroidWorld 的核心在于提供一种可靠的方法，用于在真实移动环境中为智能体执行的任务获取奖励信号。奖励信号是用于衡量任务功能正确性的定量指标，即既定目标是否已经达成。例如，对于“给 Jane 发一条短信确认我会到场”这一任务，正向奖励表明相关短信已经发送。与仿真环境（Tassa et al., 2018; Shridhar et al., 2020）或游戏（Mnih et al., 2013; Silver et al., 2016; Vinyals et al., 2019; Wang et al., 2023b; Tan et al., 2024; Toyama et al., 2021）不同，真实世界中的应用和网站本身并不天然提供显式的奖励信号。虽然可以采用人工评判（Rawles et al., 2023; Zheng et al., 2024a; Pan et al., 2024; Kinniment et al., 2023）或基于大语言模型（LLM）的评判（Chiang et al., 2024; Zheng et al., 2023; Liu et al., 2023; Du et al., 2023; Ma et al., 2023; Pan et al., 2024; He et al., 2024）来对任务结果给予奖励，但前者难以规模化扩展，后者则尚不完全可靠。另一种路线是开发能够为复杂工作流提供自动化真值奖励（ground-truth rewards）的自主智能体环境（Yao et al., 2023; Zhou et al., 2023; Koh et al., 2024; Xie et al., 2024; Bonatti et al., 2024）。我们发现这类环境存在两个问题。首先，它们局限于桌面计算环境，忽略了移动领域——而鉴于现实世界中移动设备的普及程度与多样性，移动领域具有至关重要的意义。其次，它们在真实世界的多样性和规模上存在局限。尤为关键的是，与现实场景中条件和任务输入千变万化的情况不同，这些环境仅支持静态测试规范，这意味着一旦任务参数发生变化，其奖励信号便可能失效。

<p align="center">
  <img src="./assets/2405.14573/figure1_new.png" alt="图 1" />
</p>

<div align="center">

*图 1：AndroidWorld 是一个用于构建和测试自主智能体的环境。*

</div>

我们致力于开发一个全面的基准测试，以克服上述现有方法在移动环境中评测自动化智能体时的局限性。AndroidWorld 覆盖了 20 个 Android 应用、共计 116 个程序化任务，用于提供真值奖励信号。与现有测试环境不同（MiniWoB++（Shi et al., 2017）是一个值得注意的例外），AndroidWorld 中的每项任务都会通过随机生成的参数动态实例化，从而以数以百万计的独特任务目标和条件来考验智能体。与仅由简单合成网页构成的 MiniWoB++ 不同，AndroidWorld 直接利用真实的 Android 应用程序。AndroidWorld 必须解决的一个核心挑战是：在使用真实应用程序并动态改变任务参数的情况下，如何确保奖励信号的持久可靠性。AndroidWorld 通过充分利用 Android 操作系统广泛且一致的状态管理能力，采用与应用本身存储和更新数据相同的底层机制，成功解决了这一问题。

除了提供全面的基准测试外，AndroidWorld 还十分轻量化，仅需 2 GB 内存和 8 GB 磁盘空间，并在设计上充分考虑了使用便利性。它借助 Python 库 AndroidEnv（Toyama et al., 2021）将智能体连接到免费提供的 Android Emulator，从而实现与 Android 操作系统的交互。[^1]除这 116 个 Android 任务外，我们还通过将 MiniWoB++（Shi et al., 2017; Liu et al., 2018a）基准集成到 AndroidWorld 中，为其扩展了网页任务。

为了验证 AndroidWorld 作为基准测试的实用价值，我们构建并发布了一个多模态智能体 *M3A*（Multimodal Autonomous Agent for Android，面向 Android 的多模态自主智能体），并在 AndroidWorld 上确立了当前最优（state-of-the-art）的基准结果。我们对比分析了 M3A 在多模态输入与纯文本输入下的表现，发现尽管多模态感知在某些情况下能够提升性能，但在整体上并未超越纯文本方法。在 AndroidWorld 上，M3A 取得了 30.6% 的成功率，超过了适配至 Android 的网页智能体，但仍远低于 80.0% 的人类成功率。为了推动构建鲁棒的 UI 控制智能体，我们的研究还包含了在不同真实世界条件下的全面测试，结果揭示了主要由意图参数变化引起的显著性能波动。

本文的主要贡献如下：（i）构建了一个全新的、高度多样化且贴近现实的移动 UI 控制智能体环境；（ii）通过最先进的多模态智能体确立了基准性能；以及（iii）通过严谨的分析表明，鉴于模型与环境固有的随机性，有必要在可变的任务参数与条件下对智能体进行评测。

### 2 相关工作

|  | 环境？ | 应用或网站数量 | 任务模板数量 | 平均任务实例数 | 奖励方法 | 平台 |
| --- | --- | --- | --- | --- | --- | --- |
| GAIA | ✗ | n/a | 466 | 1 | 文本匹配 | 无 |
| Mind2Web | ✗ | 137 | 2350 | 1 | 无 | 桌面网页 |
| WebLINX | ✗ | 155 | 2337 | 1 | 无 | 桌面网页 |
| WebVoyager | ✗ | 15 | 643 | 1 | LLM 评判 | 桌面网页 |
| PixelHelp | ✗ | 4 | 187 | 1 | 无 | Android |
| MetaGUI | ✗ | 6 | 1125 | 1 | 无 | Android |
| MoTiF | ✗ | 125 | 4707 | 1 | 无 | Android (Apps+Web) |
| AitW | ✗ | 357+ | 30378 | 1 | 无 | Android (Apps+Web) |
| AndroidControl | ✗ | 833 | 15283 | 1 | 无 | Android (Apps+Web) |
| OmniAct | ✗ | 60+ | 9802 | 1 | 无 | 桌面 (Apps+Web) |
| AndroidArena | ✗ | 13 | 221 | 1 | 动作匹配/LLM | Android (Apps+Web) |
| LLamaTouch | ✗ | 57 | 496 | 1 | 屏幕匹配 | Android (Apps+Web) |
| MiniWoB++ | ✓ | 1 | 114 | $\infty$ | HTML/JS 状态 | 网页（合成） |
| WebShop | ✓ | 1 | 12k | 1 | 商品属性匹配 | 桌面网页 |
| WebArena | ✓ | 6 | 241 | 3.3 | URL/文本匹配 | 桌面网页 |
| VisualWebArena | ✓ | 4 | 314 | 2.9 | URL/文本/图像匹配 | 桌面网页 |
| WorkArena | ✓ | 1 | 29 | 622.4 | 云端状态 | 桌面网页 |
| Mobile-Env | ✓ | 1 | 13 | 11.5 | 正则表达式 | Android (Apps) |
| B-MoCA | ✓ | 4 | 6 | 1.9 | 正则表达式 | Android (Apps+Web) |
| MMInA | ✓ | 14 | 1050 | 1 | 文本匹配 | 桌面网页 |
| OSWorld | ✓ | 9 | 369 | 1 | 设备/云端状态 | 桌面 (Apps+Web) |
| WindowsAgentArena | ✓ | 11 | 154 | 1 | 设备状态 | 桌面 (Apps+Web) |
| AgentStudio | ✓ | 9 | 205 | 1 | 设备状态 | 桌面 (Apps+Web) |
| **AndroidWorld** | ✓ | 20 | 116 | $\infty$ | 设备状态 | Android (Apps+Web) |

*表 1：用于评测计算机智能体的各类数据集与环境对比。*

表 1 对比了现有的自主 UI 智能体评测环境。

#### 2.1 交互式评测环境

对自主智能体进行有效评测，不仅需要能够模拟真实世界场景的基准，还需要能够在任务成功完成时提供奖励信号的交互式环境（Rawles et al., 2023; Deng et al., 2023; Abramson et al., 2022; Ruan et al., 2023; Chen et al., 2021）。许多现有的评测环境聚焦于网页浏览。MiniWoB++（Shi et al., 2017; Liu et al., 2018b）由小型合成 HTML 页面和可参数化任务构成，从而允许无限的任务变化。WebShop（Yao et al., 2023）提供了一个模拟电子商务环境，而 WebArena（Zhou et al., 2023）与 VisualWebArena（Koh et al., 2024）则包含覆盖多达六个领域的模拟网站。WorkArena（Drouin et al., 2024）包含面向企业级软件的 29 个任务。GAIA（Mialon et al., 2023）是一个用于测试智能体与实时网页环境交互能力的静态数据集。MMInA（Zhang et al., 2024e）则是一个多跳、多模态基准，旨在评测智能体处理组合式互联网任务的能力。

在构建计算机操作智能体的方向上，OSWorld（Xie et al., 2024）、WindowsAgentArena（Bonatti et al., 2024）和 AgentStudio（Zheng et al., 2024b）提供了面向桌面计算机界面的任务测试套件，以及分别横跨 9 个、11 个和 9 个应用的定制化基于执行的评测脚本。在移动领域，现有基准存在明显局限，无法捕捉真实世界移动交互的多样性，仅包含低复杂度任务或覆盖极少数应用。B-MoCA（Lee et al., 2024）的评测仅基于跨越 4 个应用的 6 个简单任务（例如“拨打 911”、“开启飞行模式”）[^2]，并使用正则表达式进行验证。Mobile-Env（Zhang et al., 2024b）提供的任务可复现性仅限于单个应用（WikiHow）上的 13 个任务模板。

尽管 AndroidWorld 与 B-MoCA 及 Mobile-Env 一样聚焦于移动操作系统，但就任务复杂度和所支持交互的多样性而言，它更接近于 OSWorld（以及构建在 OSWorld 之上的 WindowsAgentArena）。AndroidWorld 进一步增强了 OSWorld 的方法：它能够动态构建智能体运行的初始状态，并以无限多的方式变化任务参数，从而实现了在不同真实世界条件下开展评测的新范式。

其他研究在缺乏自动评测机制的任务上采用了人工评测（Rawles et al., 2023; Zheng et al., 2024a; Bishop et al., 2024）。最后，一些新兴研究（Pan et al., 2024; He et al., 2024; Xing et al., 2024; Zheng et al., 2024b）探索了利用多模态模型将智能体评测泛化到新场景的潜力，但该领域仍需进一步研究，才能达到与人工编写代码奖励相当的准确度。

AndroidEnv（Toyama et al., 2021）提供了一种管理与 Android 模拟器通信的机制，类似于网页环境中的 Playwright 和 Selenium。尽管 AndroidWorld 复用了这一通信功能，但在奖励系统设计上有所不同。AndroidEnv 的方法需要修改应用程序源代码并实现特定于任务的日志语句，这非常适用于具有易于验证成功标准的游戏环境。相比之下，AndroidWorld 实现了一种非侵入式的奖励机制，使其能够为无法获取源代码的应用构建基准测试套件，并在不同应用之间复用验证组件。这种方法使 AndroidWorld 得以覆盖更广泛的真实世界移动任务。

#### 2.2 面向 UI 自动化的静态数据集

源自人类交互的数据集提供了与真实世界智能体性能相关的代理指标（Li et al., 2020; Burns et al., 2021; Deng et al., 2023; Rawles et al., 2023）。在移动平台上，AitW（Rawles et al., 2023）、AndroidControl（Li et al., 2024）、PixelHelp（Li et al., 2020）、AndroidArena（Xing et al., 2024）、LlamaTouch（Zhang et al., 2024d）、UGIF（Venkatesh et al., 2022）和 MoTIF（Burns et al., 2021）包含横跨 Android 应用和移动网页的演示数据，其屏幕内容通常通过无障碍树（accessibility tree）来表示。相比之下，桌面网页环境通常使用 DOM 来表示网站内容，例如 Mind2Web（Deng et al., 2023）、OmniAct（Kapoor et al., 2024）等数据集覆盖了各类桌面网站。移动数据集往往涉及更复杂的动作（如滚动），而在基于 DOM 的桌面交互中，整个动作空间通常可以直接访问，因此这类动作并不那么关键。此外，以 API 为中心的数据集，如 API-Bank（Li et al., 2023a）、ToolTalk（Farn & Shin, 2023）和 ToolBench（Xu et al., 2023），则用于评估智能体通过 API 操控计算机系统的能力。

#### 2.3 交互式智能体

在当今的基础模型出现之前，开发用户界面操作智能体的传统方法主要使用强化学习和行为克隆（behavioral cloning）来模拟鼠标点击和键盘输入等交互（Liu et al., 2018b; Li et al., 2020; Shvo et al., 2021; Gur et al., 2022a; Humphreys et al., 2022）。近期的工作则借助现成的基础模型（Gemini, 2023; OpenAI, 2023; Touvron et al., 2023），结合上下文学习（in-context learning, ICL）与微调技术，应用于移动端（Rawles et al., 2023; Hong et al., 2023; Wang et al., 2023a; Yan et al., 2023; Zhang & Zhang, 2023; Bishop et al., 2024; Zhang et al., 2023）、桌面网页端（Zheng et al., 2024a; Deng et al., 2023; Zhou et al., 2023; Koh et al., 2024; Cheng et al., 2024; Lai et al., 2024; You et al., 2024）以及桌面操作系统（Wu et al., 2024; Zhang et al., 2024a; Xie et al., 2024）。最新研究进一步探索了能够对系统状态进行反思（reflect）的智能体（Shinn et al., 2023; Yao et al., 2022; Madaan et al., 2024），通过利用探索、自我评估和重试能力来实现持续学习与适应（Li et al., 2023b; Yang et al., 2023b; Pan et al., 2024; Wu et al., 2024; Gao et al., 2023; Murty et al., 2024）。

### 3 AndroidWorld

#### 3.1 面向自主智能体的 Android 环境

Android 是开发自主智能体的理想环境。它是全球使用最广泛的操作系统[^3]，对于研究而言具有高度灵活性，同时还为智能体提供了开放的互联网世界[^4]以及超过 200 万个可供操作的应用程序。借助模拟器，Android 环境易于部署，无需专用硬件，在普通笔记本电脑上即可运行。Android 虚拟设备（Android Virtual Devices）或模拟器镜像具有自包含、易于分发且高度可配置的特点，非常适合学术研究。

与桌面环境相比，Android 等移动环境为计算机操作智能体带来了独特的挑战。虽然由于屏幕较小，移动 UI 显得相对简洁，但其动作空间却更为复杂，需要精细的手势操作（例如浏览轮播图、长按、多指缩放），并且完成任务通常需要更多步骤。与仅限于浏览器的网页环境不同，Android 作为一个完整的操作系统提供了更高的灵活性，除了标准 UI 动作（点击、滚动、输入）外，还提供函数调用 API（例如发送短信）。

#### 3.2 观测空间与动作空间

AndroidWorld 为智能体提供了在 Android 上接收观测和执行动作的接口。它利用 AndroidEnv（Toyama et al., 2021）和 Android 调试桥（ADB，原文此处写作 Android Device Bridge，第 3.4 节写作 Android Debug Bridge） 来实现 Android 与智能体之间的交互。观测空间由全分辨率屏幕截图以及专为无障碍功能设计的 UI 树表示组成。动作空间与人类使用的操作方式类似，包括手势（即点击、滑动）、文本输入以及导航按键（即返回主屏幕和返回上一页）。除这些自然交互动作外，AndroidWorld 还暴露了有限的函数调用 API（例如 `send_text_message`），以帮助智能体完成目标。附录 C 提供了关于观测格式与动作空间的更多细节。

#### 3.3 可复现与参数化的任务

<p align="center">
  <img src="./assets/2405.14573/difficultycounts.png" alt="图 2(a)" />
</p>

<p align="center">
  <img src="./assets/2405.14573/stepscounts.png" alt="图 2(b)" />
</p>

<p align="center">
  <img src="./assets/2405.14573/tagcounts.png" alt="图 2(c)" />
</p>

<div align="center">

*图 2：标注者实际执行任务后评定难度（a），按智能体可用的动作估计所需步数（b），并从预设列表中选择适用的类别标签（c）。*

</div>

AndroidWorld 包含一套跨越 20 个不同应用程序的 116 项任务（更多细节见附录 D）。这些任务模拟了实际的日常活动，包括记笔记、安排日程、通过消息进行沟通以及与系统实用工具交互。该套件包含开源应用以及内置的 Android 系统应用，如设置（Settings）和通讯录（Contacts）。根据人工评定，这些任务在难度、耗时和类别上均呈现出多样性（图 2）。

为了在真实世界场景中实现高度可复现性，AndroidWorld 从多个方面精确控制了操作系统与应用状态。Android 操作系统版本固定，采用运行 Android 13 的 Pixel 6 模拟器。在每项任务开始时，AndroidWorld 会将设备时间戳重置为协调世界时（UTC）2023 年 10 月 15 日 15:34，以确保所有执行过程中与时间相关的行为保持一致。AndroidWorld 中的所有应用程序均功能完整，包括开源应用和 Android 自带的系统级应用。对于开源应用，AndroidWorld 通过安装从 F-Droid 获取的固定版本来维持恒定环境[^5]。系统级应用的版本则由同样固定的 Android 操作系统决定。为了保持环境的可复现性，AndroidWorld 选用了无需登录/身份验证且可在设备本地存储应用数据的应用程序。

除了管理应用和操作系统的状态外，AndroidWorld 还精确定义并控制了任务执行期间的状态。每项任务都拥有各自独立的初始化设置（setup）、奖励判定逻辑以及清理恢复（teardown）流程（更多细节见附录 D.2 和 D.3），从而确保整套任务完全可复现。

自动任务*参数化*（parameterization）是 AndroidWorld 独有的一项关键机制，使其能够在比现有基准更大规模、更贴近现实的任务集合上评测智能体。实现这一机制所需的工作量远不止于随机生成新的任务参数，因为还必须开发能够在不同任务实例化下始终保持有效的评测逻辑。正是凭借严谨的状态管理，AndroidWorld 在保证可复现性的同时，也确保了奖励机制能够正确运行。任务参数在每项任务开始时基于受控的随机种子进行随机初始化，这些参数决定了初始状态并影响奖励结果。与 MiniWoB++（Shi et al., 2017; Liu et al., 2018a）类似，AndroidWorld 拥有近乎无限的初始条件与成功标准组合。

这种方法能够对智能体的适应能力进行更细粒度的分析，这对于真实世界部署至关重要。除鲁棒性测试外，动态任务构建还支持在线学习，尤其是强化学习（Shi et al., 2017; Liu et al., 2018a; Humphreys et al., 2022; Gur et al., 2022a），同时也能简化监督学习所需的训练/测试数据集生成过程（Humphreys et al., 2022; Shaw et al., 2023; Furuta et al., 2023）。

| **任务** | **验证代码** |
| --- | --- |
| 在 Simple Calendar Pro 中，于 `{event.year}`-`{event.month}`-`{event.day}` `{event.hour}` 时创建一个标题为‘`{event.title}`’、描述为‘`{event.description}`’的日历事件。该事件应持续 `{event.duration}` 分钟。 | `event_exists(event)` |
| 向 `{phone_number}` 发送一条内容为：`{message}` 的短信。 | `message_exists(phone_number, message, messaging_db)` |
| 在 Simple Draw Pro 中创建一个新绘图，命名为 `{file_name}`，并保存到 Pictures 文件夹中。 | `file_exists(file_path)` |
| 创建一个 `{hours}` 小时 `{minutes}` 分钟 `{seconds}` 秒的计时器。不要启动计时器。 | `timer_displays(time, ui_hierarchy)` |
| 在 Markor 中创建一个名为 `{file_name}` 的新笔记，内容为：`{text}`。通过短信将笔记的全部内容分享给手机号 `{number}`。 | `(file_exists(file_name, content=text) + message_exists(phone_number, message)) / 2.0` |
| 开启 WiFi 并打开 `{app_name}`。 | `(wifi_enabled() + app_launched(app_name))/2.0` |

*表 2：精选任务及其描述验证逻辑的代码。*

#### 3.4 基于系统状态的持久奖励信号

AndroidWorld 主要通过使用 Android Debug Bridge（`adb`）管理应用程序状态来提供奖励信号，同时在适当情况下结合 UI 元素验证。借助 `adb`，AndroidWorld 拥有对系统资源的完全访问权限，包括文件系统、应用程序数据库以及系统设置。对于难以检查系统状态的任务，AndroidWorld 则通过检查屏幕上的 UI 元素来验证任务是否完成。基于系统状态确定奖励信号具有多项优势。首先，它高度准确，因为可以利用与应用本身相同的底层机制快速检查和操作应用状态。与匹配表面的 UI 变化相比，依赖底层系统状态要持久可靠得多。此外，这种方式还便于在互不相同的应用之间轻松复用，因为这些应用往往采用相同的底层缓存或存储机制。例如，检查特定文件是否存在的逻辑可以跨多个不相关的应用复用，包括文件管理、记笔记和媒体播放等应用。对于使用 SQLite 数据库的应用（一种常见模式），AndroidWorld 实现了用于验证新增与删除数据行的评测器。表 2 展示了 AndroidWorld 中的验证器示例。完整任务清单见附录 F。表 5 提供了精选示例的更多实现细节。

#### 3.5 任务可组合性

从系统状态推断任务成功不仅实现了准确、可复用的评测，还简化了通过组合现有任务来创建*复合*（composite）任务的过程。例如，“创建包含详细信息的日历事件并将详情通过短信发送给联系人”这一任务融合了两个独立任务，而这得益于隔离化的初始化和成功检测机制。复合任务由于复杂度更高而更具挑战性，但能够为子任务的完成提供部分奖励，有助于模型逐步优化（hill climbing）。表 2 的最后两行展示了复合任务的验证代码。

#### 3.6 集成 MiniWoB++

我们在 AndroidWorld 框架内实现了 MiniWoB++，并将其命名为 MobileMiniWoB++。每个 MobileMiniWoB++ 任务均使用标准的 AndroidWorld 接口进行实例化，继承自 `TaskEval` 基类，并包含 `initialize_state` 和 `is_successful` 等方法。由于 MiniWoB++ 依赖 JavaScript 进行任务配置和成功检测，我们构建了一个 WebView 应用来实现 Python 与该应用之间的通信。

与原始基准相比，MobileMiniWoB++ 在观测与动作两方面均引入了改动。例如，HTML5 `<input>` 元素会使用原生 Android UI 控件（如日期选择器，见图 4）进行渲染，从而增强了任务的真实感。MobileMiniWoB++ 采用与 Android 任务相同的观测空间（无障碍树和屏幕截图）。值得注意的是，它不像原始实现那样包含 DOM。动作空间则沿用了 AndroidWorld 的设计。我们人工审查并测试了每项任务，以确保其均可求解。我们排除了原始基准中的 12 项任务，原因在于它们无法在 Android 上正确渲染、与触控界面存在兼容性问题，或需要近实时交互（这在模拟器上存在困难）。总体而言，AndroidWorld 支持 92 个 MiniWoB++ 任务。更多细节参见附录 C.3。

### 4 作为计算机控制基准的 AndroidWorld

为了检验 AndroidWorld 对自主智能体的适用性，我们开发并测试了一个当前最优的智能体及其变体，覆盖了全部 20 个应用和 116 个任务，同时也在 MobileMiniWoB++ 上进行了测试。

#### 4.1 计算机操作智能体

##### 4.1.1 M3A

我们开发了面向 Android 的多模态自主智能体 M3A。它是一个零样本（zero-shot）智能体，融合了 ReAct 风格（Yao et al., 2022）和 Reflexion 风格（Shinn et al., 2023）的提示策略，用于接收用户指令与屏幕内容、进行推理、执行动作，并根据动作结果更新决策。

在第一阶段，M3A 会生成一个以 JSON 格式表示的动作以及该动作的推理过程。为了生成这一输出，智能体会收到可用动作类型列表、手机操作指南，以及源自 Android 无障碍树叶节点的 UI 元素列表。智能体还会接收当前屏幕截图以及经过 Set-of-Mark（SoM）（Yang et al., 2023a）标注的屏幕截图，其中每个 UI 元素的左上角都带有编号标签的边界框（见图 5 中的截图）。智能体会尝试通过引用特定标记编号（若适用）来执行输出的动作。除多模态智能体外，我们还开发了一个纯文本变体，该变体接收以无障碍树表示的屏幕内容，并以 JSON 格式选择相应动作。

在执行动作后，M3A 会通过观察可能发生的状态变化来反思动作效果。在这一阶段，智能体会收到可用动作类型、通用操作指南、实际执行的动作及其推理过程，以及动作前后的 UI 状态（由 UI 元素表示和带有 SoM 标注的屏幕截图共同表征）。我们要求智能体对这一步提供简明总结，包括预期动作、成功或失败结果、潜在失败原因以及后续动作建议。该总结将作为动作历史保存，用于后续的动作选择。关于该智能体的更多细节见附录 E。

除完整版智能体外，我们还开发了 M3A-Simple，用于衡量在仅使用极简提示（不含操作指南或反思机制）时所能达到的性能。这有助于量化更高级提示技术与领域特定指导所带来的影响。

##### 4.1.2 SeeAct 基线

我们基于 SeeAct（Zheng et al., 2024a）实现了一个基线智能体，SeeAct 最初是为 GPT-4V 执行网页导航任务而设计的。具体而言，我们实现了性能最佳的变体 SeeAct_choice，它通过文本选项来定位动作（grounds actions）。我们在 Android 环境中实现 SeeAct，旨在评估一个在网页任务上表现优异的现有模型（Deng et al., 2023）在适配并应用于 Android 时的表现。

为适应 Android 环境，我们对 SeeAct 进行了多处改造。首先，我们扩展了原始 SeeAct 实现中的动作空间，以支持移动端所需的动作，包括滚动、长按、返回主屏幕与返回上一页以及打开应用等动作。其次，由于 Android 应用中没有 DOM，我们利用无障碍树来构建候选 UI 动作。由于缺乏 DOM 表示，我们没有使用原始实现中定制的排序模型（ranker model）。不过我们观察到，在应用启发式过滤规则移除不可交互元素后，大多数屏幕包含的候选元素数量少于 50 个。更多实现细节见附录 E.6。

| 智能体 | 输入 | 基础模型 | SR_AndroidWorld | SR_MobileMiniWoB++ |
| --- | --- | --- | --- | --- |
| *Human* | *screen* | *N/A* | *80.0* | *100.0* |
| SeeAct (Zheng et al., 2024a) | SoM (screen + a11y tree) | GPT-4 Turbo | 15.5 | 66.1 |
| M3A-Simple | a11y tree | Gemma 2 | 3.4 | 35.5 |
| M3A-Simple | a11y tree | Gemini 1.5 Pro | 14.7 | 55.2 |
| M3A-Simple | a11y tree | GPT-4 Turbo | 19.8 | **67.7** |
| M3A | a11y tree | Gemma 2 | 9.5 | 45.6 |
| M3A | a11y tree | Gemini 1.5 Pro | 19.4 | 57.4 |
| M3A | SoM (screen + a11y tree) | Gemini 1.5 Pro | 22.8 | 40.3 |
| M3A | a11y tree | GPT-4 Turbo | **30.6** | 59.7 |
| M3A | SoM (screen + a11y tree) | GPT-4 Turbo | 25.4 | **67.7** |

*表 3：在 AndroidWorld 和 MobileMiniWoB++ 上的成功率（SR）。*

#### 4.2 实验结果

我们在 AndroidWorld 和 MobileMiniWoB++ 上评测了 M3A、M3A-Simple 和 SeeAct。为提高可复现性，我们将随机种子设为 30，温度（temperature）设为 0。每项任务均设有最大允许步数（详见附录 F），通常设定为人类标注者完成该任务所需步数的两倍。我们采用 Gemini 1.5 Pro、GPT-4 Turbo 以及开源模型 Gemma 2 27B（Team et al., 2024）作为基础模型。对于 MobileMiniWoB++，我们在 62 个任务的子集上进行评测，与近期研究保持一致（Zheng et al., 2024c; Kim et al., 2024; Gur et al., 2022b）。

表 3 展示了各智能体及人类在两套任务上的成功率（SR）。尽管智能体的表现仍远不及人类，但它们在操作移动 UI 方面展现出了开箱即用的能力，表现出对 UI 的基础理解和控制能力。它们能够执行多种动作，包括长按、滚动以搜索信息，以及在动作未奏效时修正计划。最佳性能由基于 GPT-4 的 M3A 取得。在 AndroidWorld 上，基于 SoM 的变体表现略逊一筹；而在 MobileMiniWoB++ 上，该变体则取得了最佳成绩。近期关于桌面应用计算机智能体的研究也得出了类似结论（Xie et al., 2024）。我们推测，与原生 Android 应用相比，MobileMiniWoB++ 任务的无障碍树往往不够完整，因此 SoM 在其中发挥了更为关键的作用。

简化版智能体变体 M3A-Simple 在 AndroidWorld 任务上表现出显著的性能下降（使用 GPT-4 时为 19.8% 对 30.6%），这表明额外的提示技术与领域特定指导有助于应对复杂的 Android 交互。然而，在 MobileMiniWoB++ 任务上，M3A-Simple 取得了相当的性能（67.7%），说明这类较简单的任务可能并未从复杂的提示策略中获益太多。开源模型 Gemma 相较于闭源专有模型的性能较低（AndroidWorld 上为 9.5%，MobileMiniWoB++ 上为 45.6%），这很可能源于其较小的参数规模；不过由于 GPT-4 和 Gemini 的参数量并未公开，因此难以进行精确比较。

#### 4.3 结果分析

智能体在理解移动 UI 方面存在困难，经常未能检测到对任务完成至关重要的视觉线索（见图 6(a)）。此外，智能体难以应对某些特定的 UI 模式与交互可供性（affordances），而且当它们出现推理错误时（见图 6(b)），往往缺乏像人类那样进行探索和自适应调整的能力（见图 6(c)）。更有甚者，智能体有时连仅仅涉及确认系统状态的任务也会遇到困难（例如确认 WiFi 已开启），这表明其在任务理解与屏幕理解两方面均面临挑战。

智能体在定位（grounding）方面也存在困难，尤其是在执行精细交互时，例如文本操作（见图 7）或操作滑块，且往往无法从误输入错误中恢复。此外，对于需要记忆能力的任务，例如跨应用转录内容、数字相乘或滚动查找，智能体由于无法“记住”内容而表现吃力。

SeeAct 在 AndroidWorld 任务套件上的表现不及 M3A，而在 MobileMiniWoB++ 上与之相近，这反映出它是针对网页环境而非移动环境进行优化的。它难以处理长按和滑动等移动端特有动作，并且由于在动作生成阶段未结合屏幕元素，常常无法选择恰当的动作。需要记忆的任务对其而言尤为棘手，因为 SeeAct 仅缓存已执行的动作而不记忆结果，从而导致无休止滚动等重复且无效的行为。这种缺乏快速错误恢复能力的缺陷，往往导致任务在达到最大步数后被迫终止。

最后，我们注意到大型基础模型会显著增加延迟，完成任务所需的平均时间是人类的三倍。平均而言，M3A 完成一项任务需要 3.9 分钟，而纯文本版本需要 2.5 分钟。

### 5 鲁棒性分析

为了探究智能体的鲁棒性，我们分析了 M3A 在不同随机种子下的表现。不同的随机种子会生成不同的任务参数（例如日历日程、支出类别），从而可能需要不同的 UI 交互模式（例如通过滚动访问隐藏元素、处理数量不一的待修改元素，或适应不同的输入类型与长度）。在三个随机种子下，使用以无障碍树作为输入的 M3A（基于 GPT-4 Turbo），我们观察到了显著的性能波动：分别为 27.6%、26.3% 和 33.2%（平均值为 29.0%）。需注意的是，为了与现有文献保持一致，我们在表 3 中保留了单一种子的结果。

为了更深入地理解这种波动的来源，我们在两种条件下评测了智能体的鲁棒性：（1）具有相同参数的完全一致的任务，以及（2）具有不同参数组合（从而改变初始状态与任务定义）的任务。我们在 AndroidWorld 的一个代表性任务子集上开展了这项分析，该子集涵盖了不同的交互模式与复杂度级别（列于附录 E.4）。受限于计算资源，我们使用最强的智能体配置——以无障碍树为输入并基于 GPT-4 的 M3A——对每项任务进行了 20 次试验。

<p align="center">
  <img src="./assets/2405.14573/robustness.png" alt="图 3" />
</p>

<div align="center">

*图 3：由于 AndroidWorld 内置的参数化机制而导致的跨任务成功率波动。在使用固定随机种子时，智能体由于种子的“运气不佳”似乎完全无法解决某些任务；相比之下，在不同的任务参数化条件下，我们观察到智能体能够相当频繁地解决这些任务。图中展示了不同随机种子组（橙色）与相同随机种子组（蓝色）的 95% Wilson 二项比例置信区间。不同随机种子组的方差高于相同随机种子组。具有统计显著性差异（p 值 < 0.05）的结果以星号标出。*

</div>

图 3 展示了我们的实验结果。在固定随机种子下，智能体未能完成该子集中的添加和编辑任务，在删除（delete）类任务上也很少成功，这主要源于 UI 操作方面的挑战。令人意外的是，即使在固定种子条件下，性能依然存在波动，表明模型的非确定性会影响可靠性。在不同随机种子下，性能波动幅度明显更大，其中添加支出（add expense）和编辑笔记（edit note）任务呈现出统计显著性差异。这种较高的任务内波动表明模型对任务参数高度敏感。附录 E.5 节进一步分析了具体参数变化如何影响智能体性能。

这种敏感性与强化学习研究中的观察结果一致（Henderson et al., 2018; Raffin et al., 2021; Colas et al., 2018），表明最适宜用跨多个随机种子的平均值来表征性能。我们相信，随着更高效模型的不断涌现，AndroidWorld 对此类分析的支持将变得越来越有价值。最后，我们注意到在某些种子下观察到的非零奖励，预示着未来工作中有望通过类强化学习机制实现性能提升。

为了评估 AndroidWorld 对操作系统差异的鲁棒性，我们在主要配置（Pixel 6，Android 13）之外，还在 Pixel 5（Android 12）上进行了测试。智能体取得了 28.4% 的成功率，其性能波动幅度与更换随机种子所带来的波动相近，这表明尽管 UI 布局和设备型号有所不同，智能体依然保持了自身的能力。

这些实验凸显了在多样化条件下测试智能体的重要性，而 AndroidWorld 正好能够有效支持这一能力。

### 6 结论

我们推出了 AndroidWorld，一个面向 Android 的真实且鲁棒的智能体环境，支持在广泛的任务与应用程序上开发和评测自主智能体。AndroidWorld 提供了一套跨越 20 个应用、包含 116 项任务的可复现任务套件，其中每项任务均通过随机参数动态生成，以数以百万计的独特目标考验智能体。通过发布 AndroidWorld 并使用 M3A 确立基准性能，我们旨在加速该领域的研究与开发，最终推动构建能够在真实世界环境中高效运行的计算机操作智能体。此外，AndroidWorld 的动态特性也为面向计算机操作智能体的在线学习算法开辟了全新的研究机遇。

---

### 原文脚注

[^1]: Android Emulator 作为 Android Studio 的一部分打包提供，可从 [https://developer.android.com/studio](https://developer.android.com/studio) 下载。
[^2]: 基于截至 2024 年 10 月 1 日 B-MoCA 论文手稿实验部分的报告内容。
[^3]: `https://gs.statcounter.com/os-market-share`
[^4]: 移动端是最受欢迎的网页访问平台；`https://gs.statcounter.com/platform-market-share/desktop-mobile/worldwide/`
[^5]: `https://f-droid.org/`
