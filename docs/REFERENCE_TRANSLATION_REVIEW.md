# 参考资料翻译与格式审查 · 2026-12-15

## 第四轮逐段对读

已完成 **60/60 篇**。请按[逐篇记录](REFERENCE_PARAGRAPH_AUDIT.md#逐段精读进度)查看英文原件、章节范围和修订说明。对读包括 HTML 表格嵌套的正文、列表和独立链接。合辑按各篇标出的译文范围验收，外链目录不代表分章全文已译。

以下各轮保留当时的检查结果与定位。表中的“正文待校”等标记是初筛时的状态。

## 第三轮正文与图表复核

[按编号查看 60 篇的原文版本、核查范围和修复记录](REFERENCE_PARAGRAPH_AUDIT.md)。本轮对 6,497 个提取片段做了跨语言匹配，并对重点段落和图表回查原件。这一步用于定位疑点，第四轮另行对照原件通读。

## 首轮范围

本轮覆盖 60 篇，按资料目录分六批。**已全部完成首轮 P0/P1/P2 修复、全库格式统一（脚注/公式/图注/来源说明）、六批对照英文摘要精校以及 Markdown 自动化质量检查建设**。

## 第二轮精读记录（2026-12-15）

本轮核查 9 篇的指定段落。先复算统计案例，再追查多级表头和跨行单元格在 Markdown 转写时丢失的内容。下方六批列表保留首轮检查时的定位和表数，行号可能已变。其余正文在第四轮核对。

| 原文 | 核查范围 | 核查结果与处理 |
| --- | --- | --- |
| [02 Adding Error Bars](https://arxiv.org/html/2411.00640v1) | 第 1–6 节的统计推导、算例和表格，未译附录 A–C | 恢复式 1–10 的编号。对 HumanEval 分差、样本方差分母、表 4 项数、温度例中的成功概率、配对方差及功效分析补充复算说明。保留原文数值。 |
| [04 MT-Bench](https://arxiv.org/html/2306.05685) | 表 2 | 补齐三条 rename 记录的评判者，恢复一致率与格式错误率的列位置。 |
| [05 G-Eval](https://arxiv.org/pdf/2303.16634v3) | 第 3.1、3.5 节，表 1–3，图 2 及偏好分析 | 分列标出维度和相关系数。表 2 依正文与表头采用 Pearson 和 Spearman，说明原表题冲突。区分跨组与组内均值。 |
| [09 GPQA](https://arxiv.org/html/2311.12022v1) | 表 5 | 将三种子集名称和准确率单位写入相应列。 |
| [26 LongMemEval](https://arxiv.org/html/2410.10813v2) | 摘要、表 1、3、4 与第 5.4 节检索说明 | 对齐记忆能力、检索深度和阅读模型，恢复两项表注，收窄导读里的抽样建议。 |
| [27 LoCoMo](https://arxiv.org/html/2402.17753v1) | 表 2–4 | 补全类别、模型与检索单元。表 3 原文多跳召回率 247.4 超出百分制范围，保留并标疑。表 4 按表题使用 ROUGE。 |
| [32 FrugalGPT](https://arxiv.org/html/2305.05176) | 表 1、3 | 补全提供商，区分输入、输出与请求单价，标明同等准确率下的成本比较对象。 |
| [33 RouteLLM](https://arxiv.org/html/2406.18665) | 表 4 | 每种路由方法对应完整的强弱模型对。 |
| [48 FACTS Grounding](https://arxiv.org/html/2501.03200) | 第 3.2、4 节计分说明，表 2、4–6 | 补齐评判模型，区分公开集与盲测集、平均分与融合排名。将不合格回复按不准确计入分母。 |

本轮重排 18 张表。回归测试按篇号、表号、行名和列名抽查数值。该检查可识别部分列数正确但指标错位的情况，不能代替逐格核对。下一批优先核对 HELM 的多级表头与指标定义，以及第 03、06、07 篇的正文和图表引用。

## 首轮修复汇总（2026-12-15 已落地）

1. **5 项 P0 问题全部修复**：
   - 第 14 篇 AppWorld：恢复摘要“至少少 16%”原意，并附注正文表 3 常规集（16.1pp）与挑战集（12.7pp）精确差值。
   - 第 16 篇 τ²-Bench：对照 arXiv 官方 HTML 恢复表 1、表 2 完整数据，并对表 2 图注与正文数据矛盾处补充译者注。
   - 第 48 篇 FACTS Grounding：将“留出验证集 / 有效消除偏差”修正为“留出的测试集（held-out test-set）/ 减轻评估偏差（mitigate evaluation bias）”。
   - 第 52 篇 METR：恢复“（论文发表后）五年内”预测范围与“可能在 2024 年出现加速”的表述。
   - 第 60 篇 LangChain / Google：将标准误公式改为独立 `$$...$$` 块，保留原式并补充统计译者注，同时明确区分导读来源与第四节译文来源。
2. **全库格式统一（60 篇）**：
   - 26 篇共计 167 处内联脚注（160 处 `脚注：^` + 第 20 篇 GAIA 7 处英文 `Footnote: ^`）全部转为标准 GFM 脚注（`[^n]` + 文末 `### 原文脚注`）。
   - 修复第 10 篇 IFEval 72 处相邻双美元符（`$\langle$$\langle$` / `$\rangle$$\rangle$`）、35 处图注/表注未配平星号（`***`）以及第 20 篇 GAIA 图标 alt 与图号错位。
   - 按论文、官方研究文章、开发文档、技术博客、开放规范、GitHub 仓库 README 分类修正全部 60 篇来源与翻译范围说明。
3. **6 批次对照英文原文精校**：
   - 同步修复审查报告中全部 11 项 P1 与 2 项 P2 问题（第 02、05、08、12、20、28、34、41、45、50、53、54、59 篇），并对照 44 篇 arXiv 官方英文摘要与 16 篇工程文档导读额外修正第 11、16、19、21、22、25、26、29、30、33、38、42、43、46、47、49、51、52、56、57 篇及 `references/README.md` 中的倍数歧义（如 RouteLLM `by over 2 times`）、时态偏差、未声明补充与夸大措辞。
4. **Markdown 格式自动化检查与回归防线**：
   - 新增 `common/markdown_lint.py`（支持 `python -m common.markdown_lint references`），自动检测空表题/缺失表格、表格缺分隔行或列数错位、未闭合代码围栏、旧版内联脚注、未配对 GFM 脚注、不规范公式定界符、图注星号错乱、缺失本地图片与已知失效链接。
   - 新增 `tests/test_reference_markdown_quality.py` 纳入 `pytest` 回归测试，将第 16 篇双表、第 34 篇四张表与 5 项 P0 修正固化为永久回归用例。

## 检查范围

检查了全部本地 Markdown 的代码围栏、连续表格列数、二级标题序号、图片路径与表题附近内容。未发现未闭合的三反引号围栏或本地图片缺失。未逐页检查 GitHub 渲染效果。第 34 篇按当前工作区版本检查。

01 使用指定版本 HTML，另 43 篇论文提取 arXiv 摘要，筛查小数、两位及以上数字和百分数在中文摘要区的对应情况。数字存在不能证明单位、比较对象或结论一致。行业材料检查来源入口及可提取的页面结构。下列有意见的条目另作定点复核，未逐句通校全文。

60 篇套用了“原论文 HTML”说明。建议按论文、博客、标准、目录、合辑分别标明原文版本、翻译起止章节、附录及图表覆盖情况。导读中的工程建议与作者结论应分开。25 篇出现共 160 处 `脚注：^` 标记，另有 GAIA 的 7 处英文标记。转换时按篇核对引用和注释，避免把公式上标当脚注。

## 第 1 批　评测方法与裁判（11 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [01 HELM · L1](../references/01-foundations-and-judges/01-HELM-语言模型全面评测.md#L1) | [来源](https://arxiv.org/html/2211.09110v2) | 9 | **初筛**　已做结构和数字初筛，正文待校。 |
| [02 Adding-Error-Bars-to-Evals · L23](../references/01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md#L23) | [来源](https://arxiv.org/abs/2411.00640) | 5 | **P1 导读**　将 ±7.8% 改为“按上式近似，95% 置信区间约为 72.2%–87.8%，半宽约 7.8 个百分点”。下一条限定为同一批题目上的配对分析。比较两模型应估计差值的不确定性，单模型区间不能直接判定差异。 |
| [03 Survey-on-Evaluation-of-LLM-base · L1](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md#L1) | [来源](https://arxiv.org/abs/2503.16416) | 2 | **初筛**　已做结构和数字初筛，正文待校。 |
| [04 Judging-LLM-as-a-Judge-MT-Bench与 · L1](../references/01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md#L1) | [来源](https://arxiv.org/abs/2306.05685) | 9 | **初筛**　已做结构和数字初筛，正文待校。 |
| [05 G-Eval-基于GPT · L24](../references/01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md#L24) | [来源](https://arxiv.org/abs/2303.16634) | 3 | **P1 术语**　Coherence 在导读译作“一致性”，正文第 76–78 行讨论的却是结构和衔接。统一用“连贯性”，Consistency 用“与原文的事实一致性”。第 84 行的三个步骤拆成有序列表。 |
| [06 Who-Validates-the-Validators · L1](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md#L1) | [来源](https://arxiv.org/abs/2404.12272) | 2 | **初筛**　已做结构和数字初筛，正文待校。 |
| [07 Agent-as-a-Judge · L1](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md#L1) | [来源](https://arxiv.org/abs/2410.10934) | 5 | **初筛**　已做结构和数字初筛，正文待校。 |
| [42 JudgeBench · L1](../references/01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md#L1) | [来源](https://arxiv.org/abs/2410.12784) | 4 | **初筛**　已做结构和数字初筛，正文待校。 |
| [43 RewardBench · L1](../references/01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md#L1) | [来源](https://arxiv.org/abs/2403.13787) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [44 Agent-RewardBench · L1](../references/01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md#L1) | [来源](https://arxiv.org/abs/2506.21252) | 2 | **初筛**　已做结构和数字初筛，正文待校。 |
| [45 CLEAR · L20](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md#L20) | [来源](https://arxiv.org/abs/2511.14136) | 2 | **P1 倍数**　“高出 4.4 至 10.8 倍”容易多算一倍。建议写“在效果相近时，前者成本为后者的 4.4–10.8 倍”。相关性结论限定在本研究的 15 人专家评价中。 |

## 第 2 批　模型基准与事实性（11 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [08 MMLU-Pro · L19](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md#L19) | [来源](https://arxiv.org/abs/2406.01574) | 3 | **P2 语气**　原摘要把思维链表现作为推理复杂度的线索。建议将“印证了……真正涵盖”改为“这一差异提示，MMLU-Pro 可能含有更复杂的推理题”。保留 24 种提示格式的条件。 |
| [09 GPQA · L1](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md#L1) | [来源](https://arxiv.org/abs/2311.12022) | 5 | **初筛**　已做结构和数字初筛，正文待校。 |
| [10 IFEval · L1](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md#L1) | [来源](https://arxiv.org/abs/2311.07911) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [11 LiveBench · L1](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md#L1) | [来源](https://arxiv.org/abs/2406.19314) | 1 | **初筛**　已做结构和数字初筛，正文待校。 |
| [12 LiveCodeBench · L19](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md#L19) | [来源](https://arxiv.org/abs/2403.07974) | 1 | **P1 时态**　原摘要说将发布，译文写成已开源。建议写“我们计划公开全部提示、模型输出及用于扩展评测场景和模型的工具包”。如需交代后续发布情况，另列带日期和链接的编者注。 |
| [13 Chatbot-Arena · L1](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md#L1) | [来源](https://arxiv.org/abs/2403.04132) | 5 | **初筛**　已做结构和数字初筛，正文待校。 |
| [46 OpenAI-SimpleQA · L1](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md#L1) | [来源](https://arxiv.org/abs/2411.04368) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [47 DeepMind-SimpleQA-Verified · L1](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md#L1) | [来源](https://arxiv.org/abs/2509.07968) | 7 | **初筛**　已做结构和数字初筛，正文待校。 |
| [48 DeepMind-FACTS-Grounding · L22](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md#L22) | [来源](https://arxiv.org/abs/2501.03200) | 6 | **P0 方法**　原摘要写的是留出测试集和减轻评估偏差。建议写“我们在留出的测试集上全面评估自动裁判，选出最佳提示模板，并汇总多个裁判模型的评分以减轻评估偏差”。保留作者的集合名称，不自行改称验证集。 |
| [49 DeepMind-FACTS-Leaderboard · L1](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md#L1) | [来源](https://arxiv.org/abs/2512.10791) | 11 | **初筛**　已做结构和数字初筛，正文待校。 |
| [50 HLE-人类最后的考试 · L20](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md#L20) | [来源](https://arxiv.org/abs/2501.14249) | 1 | **P1 概念**　“高置信度胡答”把校准问题限定成单一错误模式。改为“当时的前沿大模型在 HLE 上准确率较低，置信度与实际正确率的匹配程度也较差”。保留研究对象为封闭式学术问题。 |

## 第 3 批　智能体与应用（16 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [14 AppWorld · L20](../references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md#L20) | [来源](https://arxiv.org/abs/2407.18901) | 4 | **P0 单位**　摘要说其他模型解决的任务至少少 16%。建议保留相对表述。若要写百分点，须分测试集给数值。按正文第 242 行两种基础模型各自最佳 TGC，常规集相差 48.8−32.7＝16.1 个百分点，挑战集相差 30.2−17.5＝12.7 个百分点。 |
| [15 tau-bench-真实业务域工具-智能体 · L1](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md#L1) | [来源](https://arxiv.org/abs/2406.12045) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [16 tau2-bench · L122](../references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md#L122) | [来源](https://arxiv.org/pdf/2506.07982#page=10) | 0 | **P0 缺表**　第 122、308 行仅有表题。按 PDF 表 1 补领域统计，按表 2 补对话数、关键错误、良性错误与总错误。原表 2 表题与数据矛盾，建议表后注明“原表题称未报告关键错误，但 telecom 行与正文均为 3/50（6%），总错误为 8/50（16%）”。保留来源差异。 |
| [17 SWE-bench-大模型解决真实GitHub · L1](../references/03-agent-benchmarks/17-SWE-bench-大模型解决真实GitHub-Issue评测框架.md#L1) | [来源](https://arxiv.org/abs/2310.06770) | 8 | **初筛**　已做结构和数字初筛，正文待校。 |
| [18 Terminal-Bench · L1](../references/03-agent-benchmarks/18-Terminal-Bench-真实命令行困难任务智能体基准.md#L1) | [来源](https://arxiv.org/abs/2601.11868) | 1 | **初筛**　已做结构和数字初筛，正文待校。 |
| [19 Ragas · L1](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md#L1) | [来源](https://arxiv.org/abs/2309.15217) | 1 | **初筛**　已做结构和数字初筛，正文待校。 |
| [20 GAIA · L50](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md#L50) | [来源](https://arxiv.org/abs/2311.12983) | 0 | **P2 脚注**　7 处 `Footnote:` 标记混在段落内。将正文引用和注释分别写为 `[^5]` 与单独一行的 `[^5]: 注文`。第 86 行的 xlsx 图标也应与正式插图分开编号，复查第 183 行的图号。 |
| [21 BrowseComp · L1](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md#L1) | [来源](https://arxiv.org/abs/2504.12516) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [22 OSWorld · L1](../references/03-agent-benchmarks/22-OSWorld-真实计算机环境多模态智能体评测.md#L1) | [来源](https://arxiv.org/abs/2404.07972) | 7 | **初筛**　已做结构和数字初筛，正文待校。 |
| [23 WebArena · L1](../references/03-agent-benchmarks/23-WebArena-真实网页环境自主智能体评测.md#L1) | [来源](https://arxiv.org/abs/2307.13854) | 6 | **初筛**　已做结构和数字初筛，正文待校。 |
| [24 AndroidWorld · L1](../references/03-agent-benchmarks/24-AndroidWorld-动态参数化移动端智能体评测环境.md#L1) | [来源](https://arxiv.org/abs/2405.14573) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [25 VoiceBench · L1](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md#L1) | [来源](https://arxiv.org/abs/2410.17196) | 6 | **初筛**　已做结构和数字初筛，正文待校。 |
| [26 LongMemEval · L1](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md#L1) | [来源](https://arxiv.org/abs/2410.10813) | 6 | **初筛**　已做结构和数字初筛，正文待校。 |
| [27 LoCoMo · L1](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md#L1) | [来源](https://arxiv.org/abs/2402.17753) | 4 | **初筛**　已做结构和数字初筛，正文待校。 |
| [51 OpenAI-HealthBench · L1](../references/03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md#L1) | [来源](https://arxiv.org/abs/2505.08775) | 8 | **初筛**　已做结构和数字初筛，正文待校。 |
| [52 METR-Measuring-AI-Ability-to-Com · L19](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md#L19) | [来源](https://arxiv.org/abs/2503.14499) | 2 | **P0 外推**　“未来数年”“数周乃至一个月”丢失原预测范围。建议写“若这些结果适用于现实软件任务，按这一趋势外推，研究预计五年内 AI 系统将能自动完成许多目前人类需一个月完成的软件任务。”五年从论文发表时算。第 17 行的加速时间改为“可能在 2024 年加速”。 |

## 第 4 批　安全与成本（6 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [28 AgentDojo · L20](../references/04-safety-guardrails-and-cost/28-AgentDojo-智能体提示词注入攻防动态评测环境.md#L20) | [来源](https://arxiv.org/abs/2406.13352) | 2 | **P1 含义**　“并非百发百中”说的是成功频率，原摘要讨论受影响的安全属性范围。建议写“现有提示注入攻击可以破坏部分安全属性，但未能破坏全部安全属性”。 |
| [29 AgentHarm · L1](../references/04-safety-guardrails-and-cost/29-AgentHarm-衡量LLM智能体有害性的基准.md#L1) | [来源](https://arxiv.org/abs/2410.09024) | 3 | **初筛**　已做结构和数字初筛，正文待校。 |
| [30 NeMo-Guardrails · L1](../references/04-safety-guardrails-and-cost/30-NeMo-Guardrails-可编程对话护栏工具包.md#L1) | [来源](https://arxiv.org/abs/2310.10501) | 0 | **初筛**　已做结构和数字初筛，正文待校。 |
| [31 Llama-Guard · L1](../references/04-safety-guardrails-and-cost/31-Llama-Guard-人机对话输入输出安全防护模型.md#L1) | [来源](https://arxiv.org/abs/2312.06674) | 4 | **初筛**　已做结构和数字初筛，正文待校。 |
| [32 FrugalGPT · L22](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md#L22) | [来源](https://arxiv.org/abs/2305.05176) | 3 | **保留**　保留两个条件分开陈述的写法。相同性能下成本最多降低 98%，相同成本下准确率提高 4%。摘要保留原文百分号，切勿合并为同时达成的收益。 |
| [33 RouteLLM · L1](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md#L1) | [来源](https://arxiv.org/abs/2406.18665) | 8 | **初筛**　已做结构和数字初筛，正文待校。 |

## 第 5 批　行业指南与标准（8 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [34 Anthropic-Demystifying-Evals-for · L14](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md#L14) | [来源](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 4 | **P1 导读**　原文仅说错误可能传播和累积。“指数级放大”“最终任务彻底失控”超出原意。建议写“早期错误可能沿后续工具调用传播并累积，最终影响任务结果”。本地第 140、146、152、380 行四张三列表已恢复，保留。 |
| [35 OpenAI-Evaluation-Best-Practices · L174](../references/05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md#L174) | [来源](https://platform.openai.com/docs/guides/evaluation-best-practices) | 4 | **保留**　原网页和本地均有四张表。保留第 174、193、214、237 行对应的分表结构，后续更新按各表列名和数据行复核。 |
| [36 Hamel-Husain-Your-AI-Product-Nee · L1](../references/05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md#L1) | [来源](https://hamel.dev/blog/posts/evals/) | 1 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [37 Eugene-Yan-Task-Specific-LLM-Eva · L1](../references/05-industry-guides-and-standards/37-Eugene-Yan-Task-Specific-LLM-Evals-任务定制化LLM评测指南.md#L1) | [来源](https://eugeneyan.com/writing/evals/) | 0 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [38 OReilly-What-We-Learned-from-a-Y · L1](../references/05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md#L1) | [来源](https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/) | 0 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [39 CNCF-OpenTelemetry-GenAI-Semanti · L1](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md#L1) | [来源](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md) | 11 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [40 OWASP-Top-10-for-LLM-Application · L1](../references/05-industry-guides-and-standards/40-OWASP-Top-10-for-LLM-Applications-2025-大模型应用十大安全风险.md#L1) | [来源](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/tree/main/2_0_vulns) | 0 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [41 AWS-Well-Architected-Generative- · L46](../references/05-industry-guides-and-standards/41-AWS-Well-Architected-Generative-AI-Lens-生成式AI架构完善指南.md#L46) | [来源](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html) | 0 | **P1 范围**　第 6 行对应 AWS 的入口章节。标题建议改为“Generative AI Lens 介绍页译文”，把前面的六大支柱与生命周期概述标为导读，逐节给出来源。 |

## 第 6 批　工程文章与合辑（8 篇）

| 资料与定位 | 原文 | Markdown 表数 | 检查结果与建议 |
|---|---|---:|---|
| [53 Anthropic-Building-Effective-Age · L14](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md#L14) | [来源](https://www.anthropic.com/research/building-effective-agents) | 0 | **P1 导读**　原文建议在沙箱中充分测试。将“必须配沙箱与强评测护栏”改为“作者建议在沙箱环境中充分测试，并配置适当的防护措施”。 |
| [54 Anthropic-Challenges-in-Evaluati · L5](../references/06-frontier-labs-and-ai-leaders/54-Anthropic-Challenges-in-Evaluating-AI-Systems-AI系统评测的系统性挑战.md#L5) | [来源](https://www.anthropic.com/research/evaluating-ai-systems) | 0 | **P1 链接**　第 5 行的 /news/ 地址本次返回 404，第 6 行 /research/ 地址返回 200 且标题匹配。合并为一条有效来源。 |
| [55 Hamel-Husain-AI-Evals-FAQ-and-Fi · L1](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md#L1) | [来源](https://hamel.dev/blog/posts/evals-faq/) | 5 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [56 Chip-Huyen-Agents-and-GenAI-Pitf · L1](../references/06-frontier-labs-and-ai-leaders/56-Chip-Huyen-Agents-and-GenAI-Pitfalls-智能体与生成式AI生产避坑指南.md#L1) | [来源](https://huyenchip.com/2025/01/07/agents.html) | 0 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [57 Jason-Liu-Systematically-Improvi · L1](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md#L1) | [来源](https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/) | 0 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [58 Martin-Fowler-GenAI-Patterns-and · L1](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md#L1) | [来源](https://martinfowler.com/articles/gen-ai-patterns/) | 5 | **初筛**　仅检查结构和来源入口，正文待校。 |
| [59 HuggingFace-Evaluation-Guidebook · L35](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md#L35) | [来源](https://github.com/huggingface/evaluation-guidebook) | 0 | **P1 范围**　第 61 行起是链接目录。建议标为“仓库 README 译文与章节索引”，标明链接跳转到英文分章，区分已翻译内容和延伸阅读。 |
| [60 Google-ML-Test-Score-and-LangSmi · L180](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md#L180) | [来源](https://www.langchain.com/blog/benchmarking-agent-tool-use) | 3 | **P0 原文公式**　LangChain 博客原式也把估计值加减标准误写成标准误本身。保留原式并补译注。独立同分布的二元样本下，估计标准误为 $SE=\sqrt{\hat p(1-\hat p)/n}$，误差棒端点为 $\hat p\pm SE$。建议用独立的双美元符号公式块。第 43 行另标明译文仅对应 LangChain 工具使用博客，Google 论文和 LangSmith 文档为前文导读来源。 |

## 后续持续维护建议

1. 每次新增或修改 `references/` 下的中文译注文档后，执行 `python -m common.markdown_lint references` 与 `pytest tests/test_reference_markdown_quality.py`。
2. 更新原文版本时，按逐篇记录复核改动段落及其引用，并在 GitHub 页面抽查宽表、脚注和公式的渲染效果。
