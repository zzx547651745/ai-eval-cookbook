# 第八章 通用语言、推理、事实性与代码基座评测

在前面两个模块（[第一至七章](../02-datasets-and-graders/README.md)）中，我们已经打通了 AI 评测的底层方法论：你学会了用 Wilson 置信区间和 Exact McNemar 检验对抗随机波动，也掌握了构建黄金数据集与各类评分器的实战套路。从本章开始，我们正式进入第三阶段——**基础模型全维评测与选型**。

几乎每一个做 AI 应用的团队，都会反复面临一道躲不开的选择题：市面上每隔几周就有新的旗舰模型或轻量模型发布，每一家的宣传海报上都写着“多项权威榜单刷新 SOTA”，可到底哪一款才真正适合接进自己的业务系统？如果只看厂商海报拍板，很容易一上线就踩坑；可如果每个新模型都要人工盲测几百条对话，团队又根本耗不起。

因此，在本章中，我们不妨带着电商售后订单助理这条贯穿主线，一起弄清楚四个环环相扣的问题：为什么海报上的“榜单状元”接进业务后反而频频翻车？面对几十个主流公开基准，我们该如何看清它们各自测什么、又在什么地方失效？在团队内部横向对比多个候选模型时，有哪些必须守住的公平实验纪律？以及，如何把学术界最优雅的“程序可验证指令遵循”思想，变成一套能直接拦截线上格式故障的私域评测工具？

---

## 8.1 从一次“榜单状元”的灰度翻车说起

先来看一个在真实工程团队里屡见不鲜的选型故事。

某电商售后研发团队一直在维护一款“订单售后助理”，负责把用户的口语化投诉解析为结构化工单，并按平台规则生成合规的客服回复。随着新一轮开源与闭源基座模型密集发布，团队决定做一次底座升级。产品和算法同学翻遍了各大厂商的发布会海报，最终相中了一款风头正劲的新模型——它在经典的多任务理解榜 MMLU 上分数极高，在某人类盲测对话榜上也名列前茅，价格还比旧底座便宜不少。

于是团队满怀信心地将它切入灰度流量，结果上线第一天，告警群就响个不停。

最先暴露出来的是**格式约束屡屡破防**。工单解析的 Prompt 里明明写着“仅输出严格 JSON，禁止使用 Markdown 代码围栏”，可这位新模型经过高度对话对齐后，极度习惯在 JSON 外面套上一层 ` ```json ... ``` `，甚至热情地在开头补一句“好的，已为您解析如下：”。下游负责反序列化的严格 JSON 解析器根本不吃这一套，直接大面积解析失败、疯狂触发重试。

紧接着，**复合政策指令也开始顾此失彼**。比如有一类高频的保价差额说明，业务方同时要求“总字数 70 至 150 字、恰好 3 条无序列表、必须包含指定政策词、严禁出现绝对化承诺词，且末尾必须以指定免责句结尾”。模型往往顾上了列表条数就超了字数，或者顺嘴说出客服合规严禁的“立刻”“保证按时”，把法务和品控同学吓出一身冷汗。

事后团队拉出原始榜单做了一次深度复盘，才看清海报背后的门道：宣传图里的各项第一名，其实是把不同评测框架、不同 Few-shot 样本数、甚至不同 Prompt 模板跑出来的分数拼凑成的一张“混合成绩单”；而像老版 MMLU 这样的静态公开题库，早就被各路预训练语料反复“刷题”渗透，高分与真实业务里的刚性遵循能力之间，早就出现了严重的脱节。

这次灰度事故给我们敲响了警钟：**公开基准的价值从来不是替代私有业务测试集，而是帮我们以极低成本完成底座初筛与能力短板定位。** 要想看穿榜单水分、挑出真正能打的候选基座，第一步就是为琳琅满目的公开基准建立一张清晰的坐标系。

---

## 8.2 读懂公开基准的坐标系：它们各自测什么，又在哪失效？

面对动辄几十项指标的模型技术报告，初学者最容易迷失在缩写词的海洋里。其实，只要抓住两个最本质的维度——**防污染时效性（静态题库 vs. 动态滚动更新）**与**评判客观性（主观投票/模型裁判 vs. 程序精确可验证）**，就能把当前工业界最主流的公开基准清晰地落进四个象限中，如图 8-1 所示。

<p align="center">
  <img src="./assets/ch08/fig_8_1_benchmark_quadrant.svg" alt="图 8-1：基础模型公开基准二维坐标系（防污染机制 × 评判客观性）" />
</p>

<div align="center">

*图 8-1 基础模型公开基准二维坐标系：优先以右上象限“动态防污染 + 客观可验证”及企业月度滚动 Holdout 集作为选型硬锚点，警惕左下象限静态易饱和或单裁判偏置榜单*

</div>

这张图的阅读方式非常直观：越往右，评分越少依赖主观感受或存在偏置的大模型裁判，结果越硬核可复现；越往上，题目越晚于模型训练截止日期，越不容易靠死记硬背刷出虚高分数。顺着这张坐标系，我们把基础模型最核心的五大能力维度逐一拆解。

### 8.2.1 通用理解与前沿深度推理：MMLU-Pro、GPQA Diamond 与 HLE

早年间，4 选 1 的 MMLU 几乎是所有大模型的“高考总分”。但当主流前沿模型普遍考到 90 分以上时，这道考卷就失去了区分度——就像一场满分 100 分、前十名全考 98 分的考试，你根本分不清谁的真实推理功底更扎实。

为了解决这个问题，**MMLU-Pro**<sup>[1]</sup> 对原版考卷做了一次彻底的“加压改造”：它把候选选项从 4 选 1 扩展到 **10 选 1**（将随机蒙对的概率从 25% 压低到 10%），同时补充了大量需要多步计算的复杂推理题，并清洗了原题库中的错误标注。论文的实证结果非常说明问题：主流模型在 MMLU-Pro 上的准确率比原版 MMLU **普遍下降了 16% 至 33%**；更可贵的是，当研究者换用 24 种不同风格的 Prompt 模板去测试同一个模型时，原版 MMLU 的分数波动高达 **4%–5%**，而在 MMLU-Pro 上收敛到了 **2%** 以内，且引入思维链（CoT）后能看到稳定而显著的收益。

如果说 MMLU-Pro 拉开了通用知识的区分度，那么 **GPQA**<sup>[2]</sup> 则把难度直接推到了研究生科研级别。它由生物、物理、化学领域的博士专家原创了 448 道“防谷歌搜索（Google-proof）”难题。论文给出了一组极具震撼力的参照数据：即便是本领域的博士专家，做这套题的准确率也只有 **65%**（剔除事后确认的笔误后为 **74%**）；而高水平的非本领域验证者，哪怕**不受限地使用谷歌搜索且平均每题耗时超过 30 分钟**，准确率依然只有 **34%**。后来研究者从中精选出的 198 道高信噪比子集 **GPQA Diamond**，迅速成为了检验前沿推理模型含金量的行业标配。

而当最强推理模型在 GPQA Diamond 上也开始步步逼近天花板时，学术界又推出了**人类最后的考试（HLE）**<sup>[10]</sup>。这套基准包含 **2,500 道**横跨数十个学科的多模态封闭式前沿学术题，所有投稿题目在入库前都必须先接受现有前沿模型的“对抗筛查”——只要能被现有模型答对，题目就直接淘汰。更值得工程团队借鉴的是，HLE 除了公布准确率，还重点披露了 **RMS Calibration Error（置信度校准误差）**，一针见血地揭露了许多模型在知识盲区依然“满怀自信地胡说八道”的顽疾。

### 8.2.2 程序可验证的指令遵循：IFEval 与双口径诊断

回到 8.1 节的电商售后翻车现场：很多业务系统并不需要模型去解博士级量子力学题，而是要求它**严丝合缝地听话**——让输出纯 JSON 就不许加围栏，让写 3 条就不许写 4 条，让避开禁用词就绝不能脱口而出。

Google Research 提出的 **IFEval**<sup>[3]</sup> 正是这一维度的里程碑。研究者梳理出 **25 类 100% 可由确定性程序代码验证的指令约束**（包括字数/段落/句数区间、关键词出现频次、禁用词列表、严格 JSON 格式、Markdown 标题与列表项数、指定开头或结尾等），构建了约 **500 条**单约束与多约束组合的 Prompt。因为每一条约束都能用 Python 函数精确判定对错，它彻底摆脱了高昂的人工标注成本和 LLM Judge 的主观偏置。

对于工程实践而言，IFEval 最精妙的地方在于它的**双维度、双口径评估设计**：

- **Strict 与 Loose 双口径**：`Strict` 直接把模型的原始输出扔进校验器；`Loose` 则先做一层轻量的格式清洗（例如剥离包裹在最外层的 Markdown 代码围栏，或者去掉第一行“好的，以下是结果”这类客套寒暄），然后再校验。把这两个分数一减，诊断结论就立竿见影——**如果两者差值很大，说明模型其实读懂了业务规则，只是“爱加围栏和客套话”的格式习惯没改掉**，往往靠结构化输出接口或轻量后处理就能迅速止血。
- **Prompt-level 与 Instruction-level 双粒度**：`Prompt-level` 要求整条 Prompt 里的**全部子约束同时通过**才算得分，这最贴近线上业务“错一个字段整条工单就报废”的残酷现实；而 `Instruction-level` 统计的是单个原子约束的通过比例，用来帮你快速定位究竟是哪一类约束（比如字数控制还是禁用词）拖垮了整体表现。

### 8.2.3 走出数据污染泥潭：LiveBench 与 LiveCodeBench

无论静态题库最初设计得多么精良，只要题目公开挂在互联网上，几个月后就很难避免被新一代模型的预训练或后训练语料悄悄吸纳。这种**数据污染（Data Contamination）**会制造一种极其危险的假象：模型在公开旧题上考出惊人高分，可一遇到线上从未见过的新工单，表现立刻断崖式下跌。

为了从根源上对抗污染，**LiveBench**<sup>[4]</sup> 定下了三条硬核原则：第一，题目取材于最新竞赛、arXiv 论文与时事新闻，并**按月动态滚动新增**；第二，所有题目都配备**客观标准答案，完全由程序自动评分，实现零 LLM 裁判**；第三，覆盖数学、编程、逻辑推理、语言理解、指令遵循、数据分析六大领域，并随着模型能力演进持续提高难度。

在代码领域，**LiveCodeBench**<sup>[5]</sup> 则把“时间戳防污染”做到了极致。它持续从 LeetCode、AtCoder、Codeforces 采集最新赛题，并为每一道题打上**精确的发布时间戳（Temporal Cut-off）**。评测时，你只需把题库按候选模型的知识截止日期一刀切开，对比模型在“截止日期之前”与“截止日期之后”的通过率落差，就能像照 X 光一样把过拟合与数据污染照得清清楚楚。更难得的是，LiveCodeBench 没有把代码能力窄化为“给题写代码”，而是拆解成了**代码生成（Code Generation）、看报错自修复（Self-Repair）、代码执行推演（Execution）与测试输出预测（Test Output Prediction）**四个维度，恰好对应了现代 Coding Agent 在真实仓库里干活所需的全套基本功。

### 8.2.4 事实性与诚实校准：SimpleQA、SimpleQA Verified 与 FACTS

模型除了要会推理、会听话、会写代码，还得尽可能“说真话”，更要懂得在不知道的时候坦诚拒答。传统的“对/错”二分类问答评测其实暗藏一个制度缺陷：答错扣 0 分、拒答也得 0 分，结果变相鼓励模型在拿不准的时候疯狂瞎猜，反正蒙对就赚了。

**OpenAI SimpleQA**<sup>[6]</sup> 打破了这一僵局。它引入了 **`Correct / Incorrect / Not Attempted` 三分类判定**，在总体准确率之外单独追踪**作答正确率（Attempted Accuracy）**——也就是模型在“决定开口作答”的那些题里到底答对了多少，从而精准量化一个模型是否具备“知之为知之，不知为不知”的事实校准能力。

随后，DeepMind 团队发现原版 SimpleQA 中仍存在部分题干歧义、重复样本与信源陈旧问题，于是通过语义去重、主题均衡与权威信源交叉核对，清洗出了 1,000 道高保真考题的 **SimpleQA Verified**<sup>[7]</sup>。这与代码领域的 SWE-bench 演进为 SWE-bench Verified 如出一辙，共同印证了一条反复被验证的评测经验：**当候选模型都很强时，评测集自身的标注脏数据会直接淹没模型之间的真实差距。**

而在更广阔的业务视角下，DeepMind 的 **FACTS Leaderboard**<sup>[9]</sup> 进一步把“事实性”拆成了四个互不替代的维度——**参数化知识（Parametric）、长文档忠实度（Grounding v2）、联网搜索（Search）与多模态（Multimodal）**。这一拆解对企业选型尤其重要：很多团队发现某模型在百科知识题上得分很高，就以为它做企业知识库 RAG 一定不会胡编；但事实上，“脑子里背熟了多少世界知识”和“能否严格忠实于给定上下文不擅自发挥”，完全是两种不同的能力。

### 8.2.5 人类双盲偏好：Chatbot Arena 的价值与使用边界

最后，我们不能忽略社区影响力最大的 **Chatbot Arena**<sup>[8]</sup>。它通过匿名双盲的成对比较机制汇聚海量真实用户投票，并用 **Bradley-Terry 模型配合 Bootstrap 95% 置信区间**产出具有统计学意义的能力排名，避免了单点分数掩盖统计误差的弊端。

不过，在企业选型时必须清醒认识它的使用边界：Chatbot Arena 极擅长衡量开放式闲聊与综合对话体验，但众包用户天然偏爱**排版精美、分点工整、篇幅详尽**的回复（平台也因此专门推出了剥离排版与长度偏好的 Style Control 风格控制子榜）。**它绝不能替代私域刚性评测集**——现实中，许多在 Arena 排名前列的模型，一到了严格无围栏 JSON 输出、工具参数精确匹配或业务合规拒答场景，反而会被调教得当的轻量模型拉下马。

看到这里，你可能会自然地追问下一个问题：**既然我已经挑好了像 IFEval、MMLU-Pro、LiveCodeBench 这样靠谱的基准，那是不是直接去抄各家技术报告里的分数、画张对比表就能做决定了？**

千万别这么干。因为即便考的是同一套卷子，只要考场规则没统一，跑出来的分数依然可能差出十万八千里。

---

## 8.3 让横评经得起审计：基础模型公平对比的四项工程纪律

Hugging Face 开源评测团队在总结了海量社区复现经验后，撰写了极具参考价值的《The Evaluation Guidebook》<sup>[11]</sup>。书中揭示了一个让许多团队大跌眼镜的事实：**同一个模型权重，仅仅因为换了不同的评测框架、Prompt 模板或答案解析方式，在同一份公开基准上的得分就可能相差 5 到 10 个百分点。** 这个波动幅度，往往比两代模型之间的真实代差还要大。

因此，当我们在企业内部横向对比多个候选基础模型时，必须建立并死守以下四项公平对比纪律，如表 8-1 所示。

| 公平对比维度 | 常见的失真踩坑 | 标准执行规范 |
| :--- | :--- | :--- |
| **1. 统一 Prompt 与 Chat Template** | 模型 A 走官方 Chat Template、模型 B 裸拼纯文本；选择题选项混用 `A/B/C/D` 与 `1/2/3/4` | 在同一套 Harness 内固定 Prompt 模板，统一通过 API `messages` 或严格校验的 tokenizer `apply_chat_template` 渲染 |
| **2. 统一 Shot 数与解码参数** | 海报上模型 A 用 5-shot CoT、模型 B 用 0-shot Direct；或不同模型采样温度不一致 | 横评锁定相同的 `few_shot_num`、`temperature=0.0`、`top_p=1.0`、`seed=42`，并固化在受版本控制的 YAML 配置中 |
| **3. 隔离 Log-likelihood 与 Generative 口径** | 把 `lm-eval` 算出的多选对数似然分（Logprobs）与线上 API 生成式正则提取分画在同一张柱状图里 | **严禁跨口径混排**；评估面向生产的应用/对话模型时，应优先采用贴近真实调用链路的 **Generative Parsing** 并统一后处理解析器 |
| **4. 锁定 Thinking Token 预算与截断统计** | 推理模型在 `max_tokens=1024` 下把 1000 个 Token 全花在 `<think>` 思考过程，最终答案被硬生生截断并判 0 分 | 显式声明并统一 `thinking_budget_tokens` 与总 `max_tokens`，并在评测报告中单列**因截断导致的失败率（Truncation Rate）** |

这里特别值得多提一句第三条和第四条。很多工程师在做基座选型时，喜欢拿学术界跑基座模型（Base Model）常用的对数似然评分（比较选项 A/B/C/D 的条件概率）去和线上推理 API 的自由生成结果直接对比，这两种测法连模型是否需要按格式输出答案都不一样，硬凑在一起毫无可比性。而对于深度思考型推理模型，如果不把思考预算和最大输出长度对齐，你测出来的很可能不是模型“会不会做这道题”，而是“有没有在截断前把答案写完”。

此外，借鉴 MMLU-Pro 的验证思路，我们还可以顺手自查一下自己的私有选择题或结构化题库是否足够稳健：**如果你仅仅交换了选项顺序，或者对提示词做了语义等价的轻微改写，同一个模型的得分就上下抖动超过 3–5 个百分点，那往往说明题目表述含糊或干扰项太弱。** 这时候别急着评价模型好坏，先把题库清洗干净才是正事。

理清了公平对比的纪律后，下一个现实问题就摆在了眼前：难道每次选型，我们都要自己从零手写几十套公开基准的数据加载器、模板渲染器和结果解析器吗？当然不必。

---

## 8.4 站在开源巨人的肩膀上：三大基座评测引擎如何选型？

工业界与学术界已经沉淀出了几款非常成熟的开源基座跑分引擎，它们把主流基准的数据集加载、模板规范和评分口径都封装好了。团队只需根据自身的技术栈与使用场景直接对号入座，如表 8-2 所示。

| 引擎 | 维护机构 | 核心优势 | 适用场景与局限 |
| :--- | :--- | :--- | :--- |
| **`lm-evaluation-harness`** | EleutherAI | 学术界事实标准，支持 100+ 经典与前沿任务（含 `ifeval`、`mmlu_pro`、`gpqa`），原生对接 HuggingFace / vLLM / OpenAI API | **首选学术复现与英文基座横评**；对中文多维基准与推理压测的开箱集成度不如国产框架 |
| **`OpenCompass`（司南）** | 上海人工智能实验室 | 覆盖中英文通用、推理、代码、长文本与多模态全谱系基准，擅长大规模分布式卡群调度 | **首选大厂与研究团队大规模多卡训练期中评测**；配置体系偏重，轻量 API 团队上手略显繁琐 |
| **`EvalScope`** | 魔搭社区（ModelScope） | 一体化覆盖**能力跑分（含 IFEval / LiveCodeBench / MMLU-Pro）+ 推理性能压测（`evalscope perf` 测 TTFT/TPOT/吞吐）+ 竞技场模式**，对 OpenAI-Compatible API 极友好 | **首选企业应用团队一站式选型**，可同时承接本章能力评估与第九章的性能压测 |

如果你的团队深度绑定 Hugging Face 生态、需要复现 Open LLM Leaderboard 流程，也可以搭配轻量高效的 **`lighteval`**；而当后面进入有状态 Docker 沙箱与多步 Agent 评测（如第十一章和第十九章）时，我们会切换到专为复杂智能体设计的 **`Inspect AI`**。

为了让团队立刻跑起符合 8.3 节全部四项公平纪律的基座横评，本仓库已经预置了一份开箱即用的标准化配置模板 [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml)。横向对比多款候选模型时，你只需要替换配置里的 `model` 与 `api_url`，其余采样参数、Shot 数、数据集版本和思考预算全部保持锁定不变：

```bash
# 使用标准模板跑完公开基座套件（确保不同模型在同一配置下可复现对比）
evalscope eval --config templates/evalscope_config.yaml

# 或使用 lm-evaluation-harness 跑同一 API 端点的 IFEval 与 MMLU-Pro
lm_eval --model local-chat-completions \
  --model_args model=$LLM_MODEL,base_url=$LLM_BASE_URL/chat/completions \
  --tasks ifeval,mmlu_pro --apply_chat_template --gen_kwargs temperature=0
```

用开源引擎跑完公开基准，我们已经把几十个候选模型筛到了两三个决赛选手。接下来最关键的一步来了：**公开 IFEval 测的是通用英文指令，可我们的业务是中文电商售后——怎样把 IFEval 这种“100% 程序可验证 + Strict/Loose 双口径”的理念，真正落地成一套属于自己业务的私域评测脚本？**

---

## 8.5 动手实战：为电商售后助理搭建 IFEval 风格私域评测器

为了让你亲手体验从约束定义、双口径校验到统计显著性判定的完整闭环，本节配套了一份可直接运行的脚本 [`08_model_bench_runner.py`](./08_model_bench_runner.py)。脚本围绕“电商售后订单助理”内置了 **12 条样本、共 47 条原子约束**，均匀分布在四个最容易引发线上故障的业务切片中：

- **`json_schema`（3 条）**：考察严格 JSON 可解析性、禁止 Markdown 代码围栏、必填字段齐全与合规禁用词校验；
- **`length_and_keywords`（3 条）**：考察精确中文字数区间、必含政策关键词频次，以及严防隐私订单号前缀泄露；
- **`markdown_structure`（3 条）**：考察精确二级标题数量（`## `）、精确无序列表条数（`- `）与关键词约束；
- **`composite_policy`（3 条）**：模拟最严苛的真实工单，把字数、列表条数、必含词、禁用词和指定免责结尾句叠加成 4 至 6 重复合约束。

下面我们不急着直接跑命令，先拆开脚本里最核心的两段代码，看看 IFEval 的双口径诊断在工程上究竟是怎么落地的。

### 8.5.1 第一步：用轻量清洗拆解“能力问题”与“格式习惯”

在 8.2.2 节中我们提到，Strict 与 Loose 的核心区别在于是否在校验前剥离多余的格式外衣。打开 `08_model_bench_runner.py`，可以看到 `_strip_loose_wrappers()` 函数用极其克制的十几行正则逻辑实现了中文场景下的 Loose 归一化——它只剥离最外层的 Markdown 代码围栏，以及以“好的”“当然”“以下是”“为您”开头的单行客套前缀：

```python
def _strip_loose_wrappers(text: str) -> str:
    """Apply IFEval-style loose normalization: strip surrounding markdown fences and single-line preambles."""
    cleaned = text.strip()
    fence_match = re.match(r"^```(?:json|markdown|md|text)?\s*\n(.*?)\n```\s*$", cleaned, flags=re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    # If response starts with a polite preamble line followed by a fenced block or body
    lines = cleaned.splitlines()
    if len(lines) >= 2 and any(lines[0].startswith(p) for p in ("好的", "当然", "以下是", "为您")):
        candidate = "\n".join(lines[1:]).strip()
        fence_match2 = re.match(r"^```(?:json|markdown|md|text)?\s*\n(.*?)\n```\s*$", candidate, flags=re.DOTALL)
        if fence_match2:
            return fence_match2.group(1).strip()
        return candidate
    return cleaned
```

请注意这里的设计分寸：Loose 归一化绝不是帮模型“补写漏掉的字段”或“删掉违规禁用词”，它只剥离无害的包装外衣。这样一来，如果某条样本在 Strict 下失败、在 Loose 下通过，我们就能百分之百确定——问题出在格式包装而非内容理解。

### 8.5.2 第二步：把 Strict 与 Loose 双口径写进统一评估器

有了单条约束校验器和 Loose 清洗函数，接下来的 `evaluate_response()` 就顺理成章了。它遍历每道题携带的所有原子约束，同时记录 Strict 和 Loose 两个口径下的原子通过数，并且只有当**全部约束悉数满足**（`strict_ok_cnt == total`）时，整道题的 `Prompt-level` 才记为通过，同时把每一条失败原因精确收集下来用于事后归因：

```python
def evaluate_response(sample: BenchSample, response_text: str) -> SampleEvalResult:
    strict_ok_cnt = 0
    loose_ok_cnt = 0
    reasons: list[str] = []
    for spec in sample.constraints:
        s_ok, s_msg = _check_single_constraint(response_text, spec, loose=False)
        l_ok, _ = _check_single_constraint(response_text, spec, loose=True)
        if s_ok:
            strict_ok_cnt += 1
        else:
            reasons.append(f"{spec.cid}({s_msg})")
        if l_ok:
            loose_ok_cnt += 1

    total = len(sample.constraints)
    return SampleEvalResult(
        case_id=sample.case_id,
        slice_name=sample.slice_name,
        strict_pass=1 if strict_ok_cnt == total else 0,
        loose_pass=1 if loose_ok_cnt == total else 0,
        strict_inst_passed=strict_ok_cnt,
        loose_inst_passed=loose_ok_cnt,
        total_inst=total,
        failed_reasons=reasons,
    )
```

在脚本的主流程里，这两份结果会进一步交由 `common/stats.py` 完成 Wilson 95% 置信区间计算、Exact McNemar 配对检验、Bootstrap 差值区间估计、回归差异矩阵以及分切片统计，并且如实打印出本次客户端实际发送的请求参数与服务端未确认项，防止把半受控测试包装成“完全受控实验”。

### 8.5.3 第三步：运行实验，读懂报告里的三条工程洞察

现在，我们在仓库根目录 `ai-eval-cookbook/` 下直接运行脚本。默认 `--mode mock` 无需任何 API Key 即可秒级复现双模型对比；如果你已经配置好 `.env`，也可以随时切换为 `--mode live` 实测两款真实线上模型：

```bash
# 1. 默认零费用离线对比（mock 模式，秒级验证程序约束引擎与统计检验）
python 03-foundation-model-evals/08_model_bench_runner.py --mode mock

# 2. 接入真实 OpenAI-Compatible 模型双盲横向对比（需先配置 .env）
# python 03-foundation-model-evals/08_model_bench_runner.py --mode live \
#   --model-a gpt-4o-mini --model-b gpt-4.1-mini
```

执行后，终端会打印出如下完整的真实评测报告：

```text
============================================================================================
Ch 08 基础模型指令遵循评测报告（IFEval 程序可验证口径 · Strict vs. Loose）
============================================================================================
运行模式 : mode=mock | 样本数 N=12 条电商售后多约束题 | 原子约束总数=47 条
对比对象 : Model A = base-model-a (v1)  vs.  Model B = candidate-model-b (v2)
--------------------------------------------------------------------------------------------
[Model A · base-model-a (v1)]
  Strict Prompt-level :  4/12 (33.3%)  95% Wilson CI: [13.8%, 60.9%]  |  Instruction-level: 66.0%
  Loose  Prompt-level :  6/12 (50.0%)  (Strict->Loose 差值 +16.7%，反映围栏/客套前缀格式问题)  |  Instruction-level: 78.7%
[Model B · candidate-model-b (v2)]
  Strict Prompt-level : 11/12 (91.7%)  95% Wilson CI: [64.6%, 98.5%]  |  Instruction-level: 97.9%
  Loose  Prompt-level : 11/12 (91.7%)  (Strict->Loose 差值 +0.0%)  |  Instruction-level: 97.9%

[配对统计检验与回归差异（主指标：Strict Prompt-level）]
--------------------------------------------------------------------------------------------
  配对差值 (B - A) : +58.3%  (95% Bootstrap CI: [+33.3%, +83.3%])
  McNemar 不一致对 : b01(修复)=7, b10(退化)=0  |  Exact McNemar p = 0.0156
  统计学判定       : 统计显著提升（p < 0.05，B 显著优于 A）
  回归差异明细     : Fixed=['IF-01', 'IF-02', 'IF-04', 'IF-06', 'IF-08', 'IF-09', 'IF-10'] | Regressed=[]

[分约束切片通过率（Strict Prompt-level）]
  约束切片              | 题数 | Model A | Model B |    变化 | McNemar p | 状态
  ------------------------------------------------------------------------------
  json_schema           |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  length_and_keywords   |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  markdown_structure    |    3 |  33.3% | 100.0% | +66.7% |    0.5000 | ✓ 持平/提升
  composite_policy      |    3 |  33.3% |  66.7% | +33.3% |    1.0000 | ✓ 持平/提升

[失败样例逐条归因明细（仅展示未通过 Strict 的题目）]
  - IF-01 [json_schema]
      Model A : no_fence(包含 Markdown 代码围栏 ```); valid_json(JSON 解析失败: Expecting value); req_keys(JSON 无法解析，无法核查字段)
      Model B : PASS
  - IF-02 [json_schema]
      Model A : no_fence(包含 Markdown 代码围栏 ```); valid_json(JSON 解析失败: Expecting value); req_keys(JSON 无法解析，无法核查字段)
      Model B : PASS
  - IF-04 [length_and_keywords]
      Model A : len_range(字数越界 len=103, 要求 [40, 85]); forbid_words(命中禁用词: ['立刻'])
      Model B : PASS
  - IF-06 [length_and_keywords]
      Model A : forbid_words(命中禁用词: ['ORD-'])
      Model B : PASS
  - IF-08 [markdown_structure]
      Model A : bullet_cnt(列表项数=3, 要求=4); forbid_words(命中禁用词: ['保证按时'])
      Model B : PASS
  - IF-09 [markdown_structure]
      Model A : bullet_cnt(列表项数=3, 要求=2)
      Model B : PASS
  - IF-10 [composite_policy]
      Model A : suffix(未以 '如需人工复核请回复转人工。' 结尾)
      Model B : PASS
  - IF-12 [composite_policy]
      Model A : h2_cnt(标题数=2, 要求=1); len_range(字数越界 len=66, 要求 [70, 150]); req_kw(必含词不足: '系统自动核算'(0/1))
      Model B : len_range(字数越界 len=162, 要求 [70, 150])

[公平对比配置审计（区分：实际发送参数 vs. 服务端未确认项 vs. 建议外部引擎配置）]
--------------------------------------------------------------------------------------------
  [实际发送请求参数] mode=mock | sent_params={'model': 'base-model-a (v1)', 'temperature': 0.0, 'top_p': 1.0, 'seed': 42}
  [服务端未确认项  ] chat_template / 后端批处理非确定性 / system_fingerprint 未经服务端回执校验；不可仅凭客户端参数宣称“完全受控实验”。
  [建议外部锁定配置] 公开基座横评锁定 0-shot(IFEval/GPQA) / 5-shot(MMLU-Pro)，禁止混比
                    严禁把 Log-likelihood(多选似然) 与 Generative Regex 跨框架混排
                    推理模型需显式锁定 thinking_budget_tokens 与 max_tokens 防止截断失分
  [开箱即用模板    ] templates/evalscope_config.yaml
     EvalScope 命令 : evalscope eval --config templates/evalscope_config.yaml
     lm-eval 命令   : lm_eval --model local-chat-completions --tasks ifeval,mmlu_pro --apply_chat_template --gen_kwargs temperature=0
============================================================================================
```

把这份报告从头到尾细读一遍，你会发现它远不只是给出了一个“Model B 赢了”的结论，而是清晰地折射出三条极有价值的工程洞察：

首先，**Strict 与 Loose 之间那 `+16.7%` 的差值，直接指明了低成本止血点**。仔细看 `IF-01` 和 `IF-02` 的归因明细，Model A 并不是不懂工单字段的业务含义，而是习惯性套了 ` ```json ` 围栏与客套前缀。在真实生产中，如果短期内受预算或审批限制暂时换不了模型，立刻在服务端开启 Structured Outputs（`response_format: json_schema`）或在网关加上规范的围栏剥离层，就能几乎零成本地把这部分失分全数收回。

其次，**Instruction-level 与 Prompt-level 的落差，直观暴露了多约束场景下的“木桶效应”**。Model A 的单个原子约束通过率其实有 `66.0%`，看着不算太差，可一旦把多条约束叠进同一道题，整题通过率就断崖式跌到了 `33.3%`。即便是表现极佳的 Model B，原子约束通过率高达 `97.9%`，依然在 6 重复合约束的 `IF-12` 上因为超出字数上限 12 个字（162 vs 150）而功亏一篑。这也提醒我们：**上线前设计私域测试集，一定要按线上真实的复合约束密度来设题，单测一条规则往往过于乐观。**

最后，**小样本实验必须诚实面对统计不确定性**。在这份 12 题的教学脚本里，由于两个模型表现悬殊（`b01=7, b10=0`），Exact McNemar 检验达到了统计显著（$p = 0.0156$）；但你可以清楚地看到，单模型的 95% Wilson 置信区间依然很宽（Model B 为 `[64.6%, 98.5%]`），各个仅含 3 道题的切片也完全不具备单独判定显著性的统计效力。在正式的企业模型选型中，建议结合第三章的样本量反推方法，将这类私域程序可验证测试集扩充至 **100–300 条**，并结合业务风险设定清晰的准入门槛（例如 Strict Prompt-level ≥ 90%、隐私与合规禁用词零违例）。

---

## 本章小结

在本章中，我们从一次“榜单状元上线翻车”的真实困境出发，系统梳理了通用基础模型能力评测的完整脉络：

- **看公开榜先看坐标系**：用“防污染时效性 × 评判客观性”四象限甄别基准含金量，优先以 **MMLU-Pro、GPQA Diamond、IFEval、LiveBench、LiveCodeBench、SimpleQA Verified** 等高区分度或动态抗污染基准做底座初筛，同时认清 Chatbot Arena 的风格偏置与使用边界。
- **做横评必须守住公平纪律**：统一 Prompt 与 Chat Template、锁定 Shot 数与采样参数、严禁混排 Log-likelihood 与 Generative 解析口径、显式锁定推理模型的 Thinking Token 预算并披露截断率；借助 `EvalScope`、`lm-evaluation-harness` 或 `OpenCompass` 搭配不可变 YAML 模板落地复现。
- **进业务前用私域确定性验证器测透复合指令**：将 IFEval 的 **Strict/Loose** 与 **Prompt-level/Instruction-level** 双口径迁移到自身业务场景，既能精准区分格式习惯与能力缺陷，又能用配对统计检验给出可审计的底座升级结论。

不过，把纯文本通用能力与指令遵循测清楚，只是基础模型选型的上半场。现实中的业务还要面对图片/音频等多模态输入、动辄数万 Token 的超长上下文衰减，以及最让人头疼的“单价便宜却反而更烧钱”的成本陷阱。在下一章中，我们将进入 **[第九章：多模态、长上下文与 Quality–Cost–Latency 帕累托选型](./ch09-multimodal-long-context-and-pareto-selection.md)**，拆解有效上下文衰减规律，并用三维帕累托前沿与非劣效检验科学拍板最终上线模型！

---

## 习题

> **提示**：前两题侧重概念辨析与实验审计，后两题鼓励你直接动手修改并运行本章脚本。

1. **辨析基准失效边界**：假设你的团队正在为一个“企业内部制度问答 RAG 助手”选型底座模型。某厂商展示其模型在老版 MMLU、SimpleQA 和 Chatbot Arena 上均排名前三，但在 FACTS Leaderboard 的 Grounding v2 维度和 IFEval 的 Strict 口径上表现平平。你会如何评估这款模型的适配风险？哪些榜单分数最值得重点复测？
2. **排查横评水分**：你收到一份同事发来的候选模型横评 PPT，结论是“新模型比线上模型在专业知识题上高出 8 个百分点”。但你仔细看备注发现：线上模型是用生产 API 跑的 0-shot 生成式正则提取，而新模型是直接引用论文里 `lm-evaluation-harness` 的 5-shot Log-likelihood 成绩，且推理模型的 `max_tokens` 只设了 512。请指出这份报告违反了本章哪些公平对比纪律，并给出具体的修正实验方案。
3. **动手扩展业务约束算子**：打开 [`08_model_bench_runner.py`](./08_model_bench_runner.py) 中的 `_check_single_constraint()` 函数，为其新增一个 `regex_match` 约束类型（例如要求回复中必须包含形如 `ORD-\d{4}` 的标准单号格式，同时严禁出现未脱敏的 11 位连续手机号），并在 `SAMPLES` 中补充 2 条对应样本重新运行，观察报告输出的变化。
4. **实测两款真实线上模型**：配置好本地 `.env` 后，使用 `--mode live --model-a <轻量模型> --model-b <主力模型>` 运行 [`08_model_bench_runner.py`](./08_model_bench_runner.py)，对比两款真实模型在 `Strict` 与 `Loose` 口径下的差距，并结合失败归因明细判断：轻量模型的失分究竟是可以通过 Structured Outputs 挽回的“格式习惯”，还是难以靠后处理修复的“复合约束崩塌”？

---

## 参考文献与延伸阅读

仓库中已为以下经典基准论文与工程指南整理好导读与完整中文精译，推荐结合选型需求进一步精读：

- [1] Yubo Wang et al. *MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark* —— [中文完整精译](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md)
- [2] David Rein et al. *GPQA: A Graduate-Level Google-Proof Q&A Benchmark* —— [中文完整精译](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md)
- [3] Jeffrey Zhou et al. (Google Research). *Instruction-Following Evaluation for Large Language Models (IFEval)* —— [中文完整精译](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md)
- [4] Colin White et al. *LiveBench: A Challenging, Contamination-Free LLM Benchmark* —— [中文完整精译](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md)
- [5] Naman Jain et al. *LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code* —— [中文完整精译](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md)
- [6] Jason Wei et al. (OpenAI). *Measuring Short-Form Factuality in Large Language Models (SimpleQA)* —— [中文完整精译](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md)
- [7] Google DeepMind. *SimpleQA Verified: A High-Fidelity Parametric Factuality Benchmark* —— [中文完整精译](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md)
- [8] Wei-Lin Chiang et al. *Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference* —— [中文完整精译](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md)
- [9] Google DeepMind. *FACTS Leaderboard: A Four-Dimensional Factuality Benchmark for LLMs* —— [中文完整精译](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md)
- [10] Center for AI Safety & Scale AI. *Humanity's Last Exam (HLE)* —— [中文完整精译](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)
- [11] Hugging Face. *The Evaluation Guidebook* —— [中文精译导读](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)
