# 英中转写复核记录 · 2026-12-15

已分六批完成 60 篇中文资料与英文原件的逐段对读。下表列出原件版本、实际范围和核查要点。漏段、错译和表格错位直接修订。原文内部数字或排名冲突时，保留原始数据并注明差异。

## 逐段精读进度

按各篇声明的译文起止位置验收。论文核对摘要、所收录的正文、图表文字与公式。合辑区分译文、导读和延伸阅读。未收录的附录、文献目录及链接指向的其他页面不计入，必要时回查这些材料以核实正文。

| 编号 | 英文原件与范围 | 分段核对记录 |
| --- | --- | --- |
| 01 | [HELM v2](https://arxiv.org/html/2211.09110v2) 摘要、第 1–12 节、图 1–40 图注、表 1–8、致谢及脚注 1–88 | 恢复表头和分行，拆分训练能耗与碳排放公式。核对附录表 11 的 86 条关系，标注 OpenBookQA 差值、WikiFact 排名及表 8 模型名单与正文的出入。 |
| 02 | [Adding Error Bars v1](https://arxiv.org/html/2411.00640v1) 摘要、第 1–6 节、表 1–5 与 25 个公式块 | 复核题目抽样与条件方差、非配对估计的独立性假设、配对协方差方向和总体胜负的解释。按式 2、9、10 复算 HumanEval 标准误、样本量与两组最小可检测效应。 |
| 03 | [Agent Survey v2](https://arxiv.org/html/2503.16416v2) 摘要、第 1–8 节、局限性、图 1 和表 1–2 | 补回表 2 至第 7 节之间漏掉的评估层次、配套功能、局限及类 Gym 环境。注明正文与表格编号和工具拼写差异，补全第 2 节被标题切断的主语。 |
| 04 | [MT-Bench v4](https://arxiv.org/html/2306.05685v4) 摘要、第 1–7 节、致谢、图 1–3 和表 1–9 | 标回表 5 的两轮，列明 S1/S2 的平局规则与实测差距。注明原文表号错指、81% 与 82% 的轮次差异，恢复自我增强偏差尚未证实的限定。 |
| 05 | [G-Eval v3](https://arxiv.org/html/2303.16634v3) 摘要、第 1–6 节、图 1–2、表 1–3 和脚注 | 核对三项元评估的指标、采样设置与偏好实验。复算表 1 和表 3 的等权均值，保留原表与摘要报告值，另注无法按显示值直接重现之处。 |
| 06 | [EvalGen v1](https://arxiv.org/html/2404.12272v1) 摘要、第 1–9 节、图 1–3、表 1–2、脚注及附录 A.3 定义 | 区分用户反馈与作者建议，恢复词数单位和提示模板，注明商品断言数 9 对 4，依据文末条目补全 LangChain 引文。 |
| 07 | [Agent-as-a-Judge v2](https://arxiv.org/html/2410.10934v2) 摘要、第 1–6 节、致谢、图 1–7、表 1–4 | 恢复表 3 黑盒和灰盒分组，注明正文混用了 OpenHands 和 MetaGPT 的一致率，核算需求偏差及时间和费用占比。 |
| 08 | [MMLU-Pro v6](https://arxiv.org/html/2406.01574v6) 摘要、第 1–8 节、致谢、表 1–3、图 1–5 及脚注 | 逐行核对表 2，复算表 3 的百分点差异。注明十选一适用范围、图号和 CoT 例外。对照作者脚本列出两条实际正则，说明额外提取步骤。 |
| 09 | [GPQA v1](https://arxiv.org/html/2311.12022v1) 摘要、第 1–7 节、致谢、图 1–2、表 1–5 和防泄漏说明 | 纠正 Diamond 入选条件，区分扩展集和主集准确率、事后一致和首次答对。补录作者的防泄漏提示，标明表 3 缺列及表 2、5 的原文差异。 |
| 10 | [IFEval](https://arxiv.org/html/2311.07911v1) 摘要、第 1–6 节、致谢、图 1–3、表 1–3 及官方数据 541 条提示词 | 按 key 逐条比对，复原反引号、JSON 花括号和星号示例，校正 247、280、425 的词数边界、457 的大于号及 468 的四句断句。保留原题相互冲突的约束。 |
| 11 | [LiveBench v2](https://arxiv.org/html/2406.19314v2) 摘要、第 1–7 节、两道题例、图 1–4 及表 1 | 恢复斑马谜题的字面输出格式与分行，保留拼写纠错题的故意错拼。合并表头并注明第 3.1 节的排名与表 1 的版本差异。 |
| 12 | [LiveCodeBench v2](https://arxiv.org/html/2403.07974v2) 摘要、第 1–8 节、致谢、图 1–5、表 1，回查附录 C.1 | 将摘要 400 题改为 500 多题，区分全量 511 与筛后 349。修复近似号、月份边界及嵌套列表，注明 Llama 3 规模和输入格式冲突。 |
| 13 | [Chatbot Arena v1](https://arxiv.org/html/2403.04132v1) 摘要、第 1–9 节、致谢、式 1–10、图 1–7 及表 1–5 | 修正导读将 BT 得分区间误写成 Bootstrap 名次区间的问题。标注胜负编码、卡方统计量、主题簇数量和表 5 分母差异。 |
| 14 | [AppWorld v1](https://arxiv.org/html/2407.18901v1) 摘要、第 1–8 节、致谢、四表及 26 条脚注 | 核算 Test-N∗ 加权均值，区分不同 API 数与调用次数，修正 6 倍成本、图号和检索实验表头。按项目原始声明注释许可证差异。 |
| 15 | [τ-bench v1](https://arxiv.org/html/2406.12045v1) 摘要、第 1–6 节、致谢、检查清单、图 1–6 和表 1–3 | 区分领域等权平均与同一任务的重复试验，注明表 2、3 航空基线差异和零售单轮费用无法复算的问题。 |
| 16 | [τ²-Bench v1](https://arxiv.org/html/2506.07982v1) 摘要、第 1–5 节、致谢、图 1–7 和表 1–2 | 订正作者机构、子图编号、消融条件和百分点，明确错误率以对话总数为分母。 |
| 17 | [SWE-bench v3](https://arxiv.org/html/2310.06770v3) 摘要、第 1–10 节、图 1–6 和表 1–8 | 核对 BM25 与 Oracle 的设置，标出摘要和表 5 排名出入。把图 3、5 的图注移回图后。说明表 8 的全量和同任务补丁均长，限定回归测试范围。 |
| 18 | [Terminal-Bench v1](https://arxiv.org/html/2601.11868v1) 摘要、第 1–7 节、图 1–9、表 1、脚注，另查附录 A 表 2 | 还原摘要的预测语气，区分年化与经常性收入。查实耗时分母 74、模型数量差异和两组百分点变化，区分 κ 与原始一致率。 |
| 19 | [Ragas](https://arxiv.org/html/2309.15217) 摘要、第 1–6 节、表 1、脚注 1–5 | 引言保留参考答案可能缺失的限定。第 2 节核对生成方向。第 3 节复核三项指标分母及两条公式。第 4 节区分依据导语生成的回答与人工金标。第 5–6 节核对随机破平和配对一致率。 |
| 20 | [GAIA v1](https://arxiv.org/html/2311.12983v1) 摘要、第 1–7 节、图 1–5、脚注 1–7 | 对齐 Level 1 的五步边界与分级例外，修复导读中的精确匹配说法。区分手选插件估计与性能上限，纠正语言覆盖人群。 |
| 21 | [BrowseComp v1](https://arxiv.org/html/2504.12516v1) 摘要、第 1–5 节、图 1–5 和表 1–3 | 核对反向出题与十分钟抽查的条件，区分人类自报解出率和参考答案一致率，按图 3 说明放弃条件，复算图 4 的百分点变化，记录图 5 与复核题数的口径疑点。 |
| 22 | [OSWorld v2](https://arxiv.org/html/2404.07972v2) 摘要、第 1–7 节、致谢、图 1–10、表 1–7 与脚注 | 把表 1 截图、指令、脚本按三例对齐，恢复表 5 输入分组，标明工作流最高值及表 6 占比合计异常。 |
| 23 | [WebArena v4](https://arxiv.org/html/2307.13854v4) 摘要、第 1–7 节、致谢、图 1–5、表 1–4、人工统计与脚注 | 把表 1 错位的 12 行合回 5 条完整判定，修复网址断行、脚本引号、图号及 GPT-3.5 的百分点单位。 |
| 24 | [AndroidWorld v5](https://arxiv.org/html/2405.14573v5) 摘要、第 1–6 节、图 1–3、表 1–3 与脚注 | 还原适配过程与任务变化的条件，区分单种子与三种子结果，补上附录 F 的任务清单定位。 |
| 25 | [VoiceBench v3](https://arxiv.org/html/2410.17196v3) 摘要、第 1–7 节、图 1–5、表 1–6 与脚注 | 区分语音识别与词错误率，删除未测的工具调用结论，复算表 3 的两处差值并标注表 5 的平均口径。 |
| 26 | [LongMemEval v2](https://arxiv.org/html/2410.10813v2) 摘要、第 1–6 节、两项声明、图 1–6、表 1–4 和脚注 | 恢复表 1 对话类别、摘要末句与图 3 两组基线，核对 66.3% 降幅及图 4–6 替代文本。 |
| 27 | [LoCoMo v1](https://arxiv.org/html/2402.17753v1) 摘要、第 1–9 节、图 1–4、表 1–4 与脚注 | 复算表 1 倍率，标出记忆下标、匹配方式、信噪比及表 2–4 与正文的数值差异。 |
| 28 | [AgentDojo v3](https://arxiv.org/html/2406.13352v3) 摘要、第 1–5 节、致谢、核对清单、脚注、图 1–9 与表 1–2 | 按图 6(b) 坐标修复指标方向，复算 629 个用例和 74 个工具，标出引言、正文与附录表 3–5 的差别。 |
| 29 | [AgentHarm v3](https://arxiv.org/html/2410.09024v3) 摘要、第 1–5 节、致谢、图 1–4 及表 1–3 | 核对附录表 8、9，标出正文两处拒答率冲突及表 3 的反例，澄清 440 是增强后的总数。 |
| 30 | [NeMo Guardrails v1](https://arxiv.org/html/2310.10501v1) 摘要、第 1–8 节、图 1–6 和脚注 | 区分论文两类护栏与导读五个检查环节。还原事实核查模板的变量和换行。注明 20 题实验中回避回答与提示不确定性的判定差别。 |
| 31 | [Llama Guard v1](https://arxiv.org/html/2312.06674v1) 摘要、第 1–7 节、式 1、表 1–4、图 1–3 与脚注 | 核对两列各 13,997 条，补回二分类分数，区分类别索引及两种负例口径，标明 Azure 指标叙述冲突。 |
| 32 | [FrugalGPT v1](https://arxiv.org/html/2305.05176v1) 摘要、第 1–5 节、图 1–5、表 1–3 和级联约束 | 恢复图 4 的行错列对定义。复算千 token 单价与月费，指出与表 1 的十倍差异，核对表 3 区间、图 5 增幅及路由停止条件。 |
| 33 | [RouteLLM v4](https://arxiv.org/html/2406.18665v4) 摘要、第 1–6 节、致谢、图 1 及表 1–7 | 更正三幅子图编号，核算 GSM8K 两档调用率降幅和表 6 倍数的比较基线，标注跨模型段落的原文笔误。 |
| 34 | [Anthropic](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) 引言至附录、致谢、四表与两段配置 | 拆分两类运行框架与评测套件，区分少于 10 轮和示例上限 10 轮，说明小样本和连乘概率的适用条件。 |
| 35 | [OpenAI 评测指南](https://developers.openai.com/api/docs/guides/evaluation-best-practices/) 开篇至其他资源，含四张架构表 | 从两个段落之间的独立链接恢复模型名，补回领域专家标注要求。核对两个指标示例和各表中格式、数值及交接条件，区分课程示例和文档要求。 |
| 36 | [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) 动机至结语、四条脚注、场景表和示例代码 | 修正房源查询严格大于条件、无日志时合成输入的建议和评审对齐指标，标出原示例姓名与 JSON 不一致。 |
| 37 | [Eugene Yan](https://eugeneyan.com/writing/evals/) 分类至风险校准、文献、附录及六段代码 | 恢复 JSD、偏好损失、BARTScore 和 chrF 四式，指出原文 PR 坐标、JSD 量纲及代码分箱问题。 |
| 38 | [O’Reilly](https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/) 上篇首段至致谢、引语和 XML 示例 | 去除把网页图片 alt 当原文图注的误植。保留 pass@5 和三轮校准口径，注明指数衰减的假设及时间范围。 |
| 39 | [OpenTelemetry ab8dae5c9d](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md) 总览、客户端 Span、内容捕获与上传 | 按目录重组前的提交固定两份原文，修复仓库根路径及中文目录锚点，区分记录计费数量与重复上报指标。 |
| 40 | [OWASP 2025](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/tree/main/2_0_vulns) 致信、LLM01–10、示例与参考条目 | 区分过度代理与权限过大，修正“必然执行”的误译，标明普通推理与无界资源消耗的边界，修复六处引文。 |
| 41 | [AWS 介绍页](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html) 发布日期至导入透镜 | 核对开篇、六支柱、六阶段、共担责任、适用对象和下载方式。修正模型投毒风险措辞和客户管理模型的归属。导读区分 TTFT、TPOT 与端到端延迟。 |
| 42 | [JudgeBench v2](https://arxiv.org/html/2410.12784v2) 摘要、第 1–4 节、结论、图 1–4 和表 1–4 | 复算 350 题加权准确率，标注表 4 推理和数学两列疑似互换、Haiku 版本差异、随机二选一与两轮独立猜测的区别。 |
| 43 | [RewardBench v2](https://arxiv.org/html/2403.13787v2) 摘要、第 1–6 节、致谢、清单、图 1、表 1–6 及公式 | 从第 4.1 节移除表 2 的扁平重复副本，区分未选回复与拒答，注明 DPO 全称和表 6 两个 XSTest 权重问题。 |
| 44 | [Agent-RewardBench v1](https://arxiv.org/html/2506.21252v1) 摘要、第 1–6 节、局限、致谢、图 1–7 和表 1–2 | 核算七个来源及最终条数。逐行比较表 2 的两种平均算法，注明原文算法与总分差异。区分五个奖励模型与一百个下游任务。 |
| 45 | [CLEAR v1](https://arxiv.org/html/2511.14136v1) 摘要、第 1–6 节、表 1–2 | 第 1–2 节保留原作 7/10 与 8/10 的差异。第 3 节核对五式及 τ-bench 记号。第 4 节复算成本比、相对降幅并核对附录 C 表 4。第 5–6 节区分部署就绪度评分与线上成功，标出 CNA 范围遗漏。 |
| 46 | [SimpleQA v1](https://arxiv.org/html/2411.04368v1) 摘要、第 1–6 节、图 1–2 和表 1–3 | 核对三分类定义、抽查数据的分母和两种校准方法。复算 F-score 示例、负分门槛和 GPT-4o 作答正确率。修正图 2 编号。 |
| 47 | [SimpleQA Verified v2](https://arxiv.org/html/2509.07968v2) 摘要、第 1–6 节、图 1–2 和表 1–7 | 核对各阶段样本量与 F1，修正事实可靠性的反向译法、两组子图，复算提示词增幅，补回表 7 的显著性、差值方向和共用评分器说明。 |
| 48 | [FACTS Grounding v1](https://arxiv.org/html/2501.03200v1) 摘要、第 1–6 节、图 1 和表 1–6 | 区分资格判定的全体一致规则与事实性得分的算术平均，核对两套裁判测试样本和两套榜单样本，按模型复算表 5、6 的平均分差。 |
| 49 | [FACTS Leaderboard v1](https://arxiv.org/html/2512.10791v1) 摘要、第 1–8 节、图 1–4、表 1–11 和脚注 | 区分表 2 矛盾判定与无矛盾指标，修正人工核验条件、跨文档问题的独立可读性和图号，标注表 10 重复标签。 |
| 50 | [HLE v12](https://arxiv.org/html/2501.14249v12) 摘要、第 1–5 节、图 1–5 和表 1 | 第 1–3 节区分单选题与精确匹配题，核对筛选规则与奖励名次。第 4 节核对校准误差、八行数据及两个纯文本评测模型。第 5 节保留作者作出预测时的语气。 |
| 51 | [HealthBench v1](https://arxiv.org/html/2505.08775v1) 摘要、第 1–12 节、致谢、图 1–12、表 1–7 与脚注 | 区分逼真合成对话与真实记录，修正评分条数和均值截断条件，标回胜率表分组，注明元评测只覆盖共识标准。 |
| 52 | [METR v4](https://arxiv.org/html/2503.14499v4) 摘要、第 1–6 节、致谢、图 1–6、表 1–2 和脚注 1–9 | 按 v4 统一摘要和第 3 节的模型与分钟数。区分人类耗时与模型运行时长，核对几何平均、分层重采样和外推条件，保留任务数、模型数与年份的原文差异。 |
| 53 | [Building Effective Agents](https://www.anthropic.com/research/building-effective-agents) 正文、八幅图注、两个附录与致谢 | 校正 effective 的含义，区分两次调用与两个模型。删除导读中未获原文支持的十次提示词对比，将路径防错效果限定在作者的案例中。 |
| 54 | [Challenges in Evaluating AI Systems](https://www.anthropic.com/research/evaluating-ai-systems) 引言至结语、脚注 1–4、引用 | 导读按原文列出六类实践，删去与训练难度的无依据比较。复核 BBQ 零分与未作答、BIG-bench 实现时间。恢复四条脚注，注明第 3 条挂接依据。 |
| 55 | [Hamel 与 Shreya 的 FAQ](https://hamel.dev/blog/posts/evals-faq/) 2026-11-28 版，7 组 62 问、5 表、图注及 2 条脚注 | 区分初步审查、错误发现与逐类验证的样本量。改正主轴编码分组方向、留出集使用顺序、倍数、折扣及两种配色图的说明。 |
| 56 | [Chip Huyen](https://huyenchip.com/2025/01/07/agents.html) Agents 全文及[配套文章](https://huyenchip.com/2025/01/16/ai-engineering-pitfalls.html)六节导读 | 更换失效链接，按原文重写六项导读，区分作者三类失效与课程补充，注明函数名和日期口径差异。 |
| 57 | [Jason Liu](https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/) 导言、七个步骤、总结与延伸阅读 | 更正配套文章链接，将导读中四类检查与作者链接的六项评估分开。限定 97% 的含义，复核两组检索实验和延迟权衡例，标注流失率原句歧义。 |
| 58 | [Subramaniam 与 Fowler](https://martinfowler.com/articles/gen-ai-patterns/) 九种模式、五表、侧栏、代码、脚注及更新记录 | 还原评分器输入输出、RAG 九步与侧栏，补两张表的列名，区分直接填入回答和向量嵌入，合并重复脚注。 |
| 59 | [Guidebook README](https://github.com/huggingface/evaluation-guidebook/blob/main/README.md) 标题至 BibTeX | 核对停止维护通知、三类读者、分章目录、年度文章、资源、社区翻译、致谢、许可与引用。修正署名与原题，移除没有来源的分差和工具比较归因。 |
| 60 | [LangChain](https://www.langchain.com/blog/benchmarking-agent-tool-use) 第四节开篇至总结、四项实验、三张样表和插图说明 | 区分导读与博客，核对除法图注和截图差异，清理导航、推荐卡片，标出函数名不一致。 |

### 跨篇核对

- 对照第 05、10、13、31、33、43、45 篇的英文公式补回 34 个编号。连同第 02 和 19 篇，回归测试覆盖 46 个编号。第 43 篇式（1）保留原文左右下标差异并加注。
- 第 33 篇核对摘要、引言、成本估算及表 6。第 51 篇核对第 6 节的成本和错误率倍数。第 14 篇修正表 2 星号。

## 第三轮的检索方法与分组记录

- 论文以表内的 arXiv 版本为准。网页按本次读取的版本比对，动态页面和仓库主分支之后可能变化。编号沿用资料索引。
- 英文片段来自论文摘要与正文、网页段落和列表、仓库 Markdown 文本行。提取时过滤了部分短行、表格、附录、参考文献和导航。图表、代码和脚注另作定点检查。片段数包含可能重复的文本，不能当作原文段落总数或翻译覆盖率。
- 用多语种句向量模型 paraphrase-multilingual-MiniLM-L12-v2 在篇内检索候选译段，结合数字、否定、重复和上下文查找疑点。跨段合译、同名模型和重复模板会干扰匹配。比如第 37 篇 COMET-20 的段落，最相似候选落在 COMETKiwi，原译文在相邻段落中已有对应内容。
- 以下各组保留第三轮检索的片段数与定点检查记录，最终核对范围和原件版本见上表。第 40 篇对应十份分章文件，第 59 篇仅对应 README，第 60 篇的片段数仅对应 LangChain 博客。

## 可复查的修复

1. 第 10 篇依据 [Google 原始样例](https://github.com/google-research/google-research/blob/26d8ccdab6fec61b5c83ad6327ea8bda9e580288/instruction_following_eval/data/input_data.jsonl) 核对样例标识。检索 key 1592 和 2323 可查看百分号处被截断的段落，另可按 3623、3744、1582、1675、2785 检查多语言文本与占位符。
2. 第 43 篇从英文表 2、5、6 恢复 20、9、8 行。连同表 4 的 10 行，四张表共 47 行的数值均已按原表顺序核对。类型图标改写为文字列。
3. 第 60 篇导读另据 [Google 论文第 7 页](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/aad9f93b86b7addfea4c419b9100c6cdd26cacea.pdf#page=7) 修正计分方法，以四个类别小计中的最小值为总分。

## 第 1 组 · 01–10

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [01](../references/01-foundations-and-judges/01-HELM-语言模型全面评测.md) | [2211.09110v2](https://arxiv.org/html/2211.09110v2) | 343 | HELM 脚注 1–88 的引用和定义，表 4、8 的指标名 |
| [02](../references/01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md) | [2411.00640v1](https://arxiv.org/html/2411.00640v1) | 73 | 配对差值的方向与统计证据不足的表述 |
| [03](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md) | [2503.16416v2](https://arxiv.org/html/2503.16416v2) | 57 | 删去重复的结论和局限性，补图 1 与代码出处 |
| [04](../references/01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md) | [2306.05685v4](https://arxiv.org/html/2306.05685v4) | 55 | 表 1 的分组表头，表 3、4 的分母及图 6、7 |
| [05](../references/01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md) | [2303.16634v3](https://arxiv.org/html/2303.16634v3) | 58 | G-Eval 摘要中的代码出处与脚注 |
| [06](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md) | [2404.12272v1](https://arxiv.org/html/2404.12272v1) | 134 | 表 1 的 FFR 与附录 A.3，区分正文简述和公式，删除图表标题中重复的辅助描述 |
| [07](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md) | [2410.10934v2](https://arxiv.org/html/2410.10934v2) | 55 | 区分文件证据和数据库终态，复核两组比率，补图 3 |
| [08](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md) | [2406.01574v6](https://arxiv.org/html/2406.01574v6) | 52 | 补图 1，核对图 3 的子图和图 5 |
| [09](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md) | [2311.12022v1](https://arxiv.org/html/2311.12022v1) | 69 | GPQA 中非领域专家的能力与监督条件 |
| [10](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md) | [2311.07911v1](https://arxiv.org/html/2311.07911v1) | 813 | IFEval 的 541 个样例按原顺序标记 key，修复截断、占位符与多语示例 |

## 第 2 组 · 11–20

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [11](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md) | [2406.19314v2](https://arxiv.org/html/2406.19314v2) | 58 | LiveBench 邀请参与的措辞和发布时态 |
| [12](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md) | [2403.07974v2](https://arxiv.org/html/2403.07974v2) | 86 | 图 4 子图顺序与日期 |
| [13](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md) | [2403.04132v1](https://arxiv.org/html/2403.04132v1) | 61 | 区分演示和实验，去除摘要中额外加入的双盲和模型细节 |
| [14](../references/03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md) | [2407.18901v1](https://arxiv.org/html/2407.18901v1) | 65 | AppWorld 代码入口及比较基线 |
| [15](../references/03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md) | [2406.12045v1](https://arxiv.org/html/2406.12045v1) | 72 | τ-bench 政策子图和核对清单层级，补图 2 |
| [16](../references/03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md) | [2506.07982v1](https://arxiv.org/html/2506.07982v1) | 67 | τ²-Bench 代码出处及表注与数据的区别 |
| [17](../references/03-agent-benchmarks/17-SWE-bench-大模型解决真实GitHub-Issue评测框架.md) | [2310.06770v3](https://arxiv.org/html/2310.06770v3) | 57 | SWE-bench 表 1、3、6 的行标题 |
| [18](../references/03-agent-benchmarks/18-Terminal-Bench-真实命令行困难任务智能体基准.md) | [2601.11868v1](https://arxiv.org/html/2601.11868v1) | 52 | Terminal-Bench 任务灵感来源与真实工作流的区别 |
| [19](../references/03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md) | [2309.15217v2](https://arxiv.org/html/2309.15217v2) | 40 | RAGAS 的效果描述，避免额外推断统计显著性 |
| [20](../references/03-agent-benchmarks/20-GAIA-通用AI助手基准.md) | [2311.12983v1](https://arxiv.org/html/2311.12983v1) | 50 | GAIA 图 1、2 恢复整图，复核发布范围 |

## 第 3 组 · 21–30

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [21](../references/03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md) | [2504.12516v1](https://arxiv.org/html/2504.12516v1) | 44 | BrowseComp 补图 1–5，核对推理时计算量与搜索次数 |
| [22](../references/03-agent-benchmarks/22-OSWorld-真实计算机环境多模态智能体评测.md) | [2404.07972v2](https://arxiv.org/html/2404.07972v2) | 67 | OSWorld 的统计口径、图 6 和 7 的对应关系，补图 5、7、8 |
| [23](../references/03-agent-benchmarks/23-WebArena-真实网页环境自主智能体评测.md) | [2307.13854v4](https://arxiv.org/html/2307.13854v4) | 46 | WebArena 图 4、5 的示例位置与资源链接 |
| [24](../references/03-agent-benchmarks/24-AndroidWorld-动态参数化移动端智能体评测环境.md) | [2405.14573v5](https://arxiv.org/html/2405.14573v5) | 49 | AndroidWorld 图 2 的子图编号 |
| [25](../references/03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md) | [2410.17196v3](https://arxiv.org/html/2410.17196v3) | 36 | VoiceBench 的来源入口 |
| [26](../references/03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md) | [2410.10813v2](https://arxiv.org/html/2410.10813v2) | 46 | LongMemEval 图 3 的 ChatGPT 和 Coze 模型行 |
| [27](../references/03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md) | [2402.17753v1](https://arxiv.org/html/2402.17753v1) | 47 | LoCoMo 数据开放的计划时态 |
| [28](../references/04-safety-guardrails-and-cost/28-AgentDojo-智能体提示词注入攻防动态评测环境.md) | [2406.13352v3](https://arxiv.org/html/2406.13352v3) | 78 | AgentDojo 表 2 的百分点、列表层级与图 3–5 |
| [29](../references/04-safety-guardrails-and-cost/29-AgentHarm-衡量LLM智能体有害性的基准.md) | [2410.09024v3](https://arxiv.org/html/2410.09024v3) | 63 | 摘要的适用条件，图 2、4 链接原文示例 |
| [30](../references/04-safety-guardrails-and-cost/30-NeMo-Guardrails-可编程对话护栏工具包.md) | [2310.10501v1](https://arxiv.org/html/2310.10501v1) | 63 | NeMo 的多提供商支持范围 |

## 第 4 组 · 31–40

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [31](../references/04-safety-guardrails-and-cost/31-Llama-Guard-人机对话输入输出安全防护模型.md) | [2312.06674v1](https://arxiv.org/html/2312.06674v1) | 83 | Llama Guard 与行业规范之间的关系 |
| [32](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md) | [2305.05176v1](https://arxiv.org/html/2305.05176v1) | 38 | FrugalGPT 图 4 的子图顺序 |
| [33](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md) | [2406.18665v4](https://arxiv.org/html/2406.18665v4) | 66 | RouteLLM 的泛化与迁移表述 |
| [34](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md) | [原文](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 207 | Anthropic 的六项概念与导读建议的边界 |
| [35](../references/05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md) | [原文](https://platform.openai.com/docs/guides/evaluation-best-practices) | 127 | OpenAI 指南中的示例保存和个人信息处理 |
| [36](../references/05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md) | [原文](https://hamel.dev/blog/posts/evals/) | 104 | Hamel 的校准样本数量与教学举例的边界 |
| [37](../references/05-industry-guides-and-standards/37-Eugene-Yan-Task-Specific-LLM-Evals-任务定制化LLM评测指南.md) | [原文](https://eugeneyan.com/writing/evals/) | 183 | Eugene Yan 对任务指标和二元判定的适用条件 |
| [38](../references/05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md) | [原文](https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/) | 144 | O’Reilly 文章与工程建议的归属 |
| [39](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md) | [原文](https://raw.githubusercontent.com/open-telemetry/semantic-conventions-genai/main/docs/gen-ai/gen-ai-spans.md) | 192 | OpenTelemetry 规范与导读中的采样建议 |
| [40](../references/05-industry-guides-and-standards/40-OWASP-Top-10-for-LLM-Applications-2025-大模型应用十大安全风险.md) | [原文](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/tree/main/2_0_vulns) | 478 | OWASP 十个分章的来源和导言范围 |

## 第 5 组 · 41–50

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [41](../references/05-industry-guides-and-standards/41-AWS-Well-Architected-Generative-AI-Lens-生成式AI架构完善指南.md) | [原文](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html) | 26 | AWS 介绍页与六阶段内容的边界 |
| [42](../references/01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md) | [2410.12784v2](https://arxiv.org/html/2410.12784v2) | 53 | JudgeBench 数据集入口和结论范围 |
| [43](../references/01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md) | [2403.13787v2](https://arxiv.org/html/2403.13787v2) | 60 | RewardBench 表 2、4、5、6 逐行核数，补模型类型、脚注及链接 |
| [44](../references/01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md) | [2506.21252v1](https://arxiv.org/html/2506.21252v1) | 46 | Agent-RewardBench 代码入口 |
| [45](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md) | [2511.14136v1](https://arxiv.org/html/2511.14136v1) | 43 | CLEAR 的有效性与效率区别及八次运行条件 |
| [46](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md) | [2411.04368v1](https://arxiv.org/html/2411.04368v1) | 40 | SimpleQA 单一答案的设计目标和图 1 |
| [47](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md) | [2509.07968v2](https://arxiv.org/html/2509.07968v2) | 37 | SimpleQA Verified 数据入口 |
| [48](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md) | [2501.03200v1](https://arxiv.org/html/2501.03200v1) | 37 | FACTS Grounding 资格判定与支持证据 |
| [49](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md) | [2512.10791v1](https://arxiv.org/html/2512.10791v1) | 91 | FACTS 资源链接 |
| [50](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md) | [2501.14249v12](https://arxiv.org/html/2501.14249v12) | 23 | HLE 发布目的和范围 |

## 第 6 组 · 51–60

| 译文 | 英文来源 | 英文片段数 | 已核查内容 |
| --- | --- | ---: | --- |
| [51](../references/03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md) | [2505.08775v1](https://arxiv.org/html/2505.08775v1) | 134 | HealthBench 中的译者说明与作者判断 |
| [52](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md) | [2503.14499v4](https://arxiv.org/html/2503.14499v4) | 50 | METR 的趋势推断和因果措辞 |
| [53](../references/06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md) | [原文](https://www.anthropic.com/research/building-effective-agents) | 94 | Anthropic 智能体停止条件 |
| [54](../references/06-frontier-labs-and-ai-leaders/54-Anthropic-Challenges-in-Evaluating-AI-Systems-AI系统评测的系统性挑战.md) | [原文](https://www.anthropic.com/research/evaluating-ai-systems) | 55 | 区分基准饱和与数据污染 |
| [55](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md) | [原文](https://hamel.dev/blog/posts/evals-faq/) | 536 | Hamel FAQ 中合成数据和二元判断的适用条件 |
| [56](../references/06-frontier-labs-and-ai-leaders/56-Chip-Huyen-Agents-and-GenAI-Pitfalls-智能体与生成式AI生产避坑指南.md) | [原文](https://huyenchip.com/2025/01/07/agents.html) | 228 | Chip Huyen 成本示例与教学计算的边界 |
| [57](../references/06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md) | [原文](https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/) | 86 | Jason Liu 的 RAG 证据要求 |
| [58](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md) | [原文](https://martinfowler.com/articles/gen-ai-patterns/) | 236 | 核对 Bharani Subramaniam 与 Martin Fowler 的署名、日期和标题 |
| [59](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md) | [原文](https://raw.githubusercontent.com/huggingface/evaluation-guidebook/main/README.md) | 34 | README 与分章链接范围，修复 BibTeX 结束符 |
| [60](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md) | [原文](https://www.langchain.com/blog/benchmarking-agent-tool-use) | 110 | LangChain 工具调用示例及导读中 Google 论文的计分规则 |
