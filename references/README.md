# AI 模型与 Agent 评测核心参考文献中文译注库（共 62 篇）

本目录收录《AI 模型与 Agent 评测全栈实战指南》配套的 **46 篇权威学术论文（全量核验 arXiv 官方元信息与摘要忠实中译 + 核心方法论精读）** 与 **16 篇大模型厂商、知名 AI 大佬、AI 大厂工程指南及开放标准（核心内容中文精译）**。每篇独立成文，均附**已核实的原文直链**（论文另附 PDF / 开源仓库链接）及对应教程章节映射。

---

## 目录导航

### 一、基础理论、统计学与裁判科学（`01-foundations-and-judges/`，11 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 01 | [HELM：语言模型的全面评测](./01-foundations-and-judges/01-HELM-语言模型全面评测.md) | https://arxiv.org/abs/2211.09110 | Ch 02, Ch 03 |
| 02 | [Adding Error Bars to Evals：大模型评测统计学方法（Anthropic）](./01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md) | https://arxiv.org/abs/2411.00640 | Ch 03, Ch 18 |
| 03 | [Survey on Evaluation of LLM-based Agents：智能体评测综述](./01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md) | https://arxiv.org/abs/2503.16416 | Ch 02, 模块四 |
| 04 | [Judging LLM-as-a-Judge：MT-Bench 与 Chatbot Arena](./01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md) | https://arxiv.org/abs/2306.05685 | Ch 06 |
| 05 | [G-Eval：基于 GPT-4 与思维链的 NLG 评测框架（Microsoft）](./01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md) | https://arxiv.org/abs/2303.16634 | Ch 06 |
| 06 | [Who Validates the Validators? 对齐人类偏好的评测校准](./01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md) | https://arxiv.org/abs/2404.12272 | Ch 05, Ch 07 |
| 07 | [Agent-as-a-Judge：用智能体评测智能体](./01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md) | https://arxiv.org/abs/2410.10934 | Ch 07 |
| 42 | [JudgeBench：评测 LLM 裁判本身的客观难题基准（UC Berkeley）](./01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md) | https://arxiv.org/abs/2410.12784 | Ch 06, Ch 07 |
| 43 | [RewardBench：语言模型奖励模型评测基准（AllenAI）](./01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md) | https://arxiv.org/abs/2403.13787 | Ch 06, Ch 07 |
| 44 | [Agent-RewardBench：多模态智能体步骤级奖励评测](./01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md) | https://arxiv.org/abs/2506.21252 | Ch 07, Ch 13 |
| 45 | [CLEAR 框架：超越准确率的企业级智能体五维评测体系](./01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md) | https://arxiv.org/abs/2511.14136 | Ch 02, Ch 04, Ch 19 |

---

### 二、基础模型与事实性前沿基准（`02-foundation-model-benchmarks/`，11 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 08 | [MMLU-Pro：更稳健且更具挑战性的多任务理解基准](./02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md) | https://arxiv.org/abs/2406.01574 | Ch 08 |
| 09 | [GPQA：研究生级防谷歌搜索高难问答基准](./02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md) | https://arxiv.org/abs/2311.12022 | Ch 08 |
| 10 | [IFEval：大语言模型可验证指令遵循评测（Google）](./02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md) | https://arxiv.org/abs/2311.07911 | Ch 06, Ch 08 |
| 11 | [LiveBench：抗污染动态大语言模型基准](./02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md) | https://arxiv.org/abs/2406.19314 | Ch 03, Ch 08 |
| 12 | [LiveCodeBench：无污染代码大模型全面评测](./02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md) | https://arxiv.org/abs/2403.07974 | Ch 08, Ch 11 |
| 13 | [Chatbot Arena：基于人类偏好的开放评测平台（LMSYS）](./02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md) | https://arxiv.org/abs/2403.04132 | Ch 03, Ch 08 |
| 46 | [OpenAI SimpleQA：短文本事实性与“知之为知之”基准](./02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md) | https://arxiv.org/abs/2411.04368 | Ch 03, Ch 08 |
| 47 | [Google DeepMind SimpleQA Verified：高保真事实性基准](./02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md) | https://arxiv.org/abs/2509.07968 | Ch 05, Ch 08 |
| 48 | [Google DeepMind FACTS Grounding：长文档忠实度榜单](./02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md) | https://arxiv.org/abs/2501.03200 | Ch 06, Ch 09, Ch 12 |
| 49 | [Google DeepMind FACTS Leaderboard：四维全景事实性套件](./02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md) | https://arxiv.org/abs/2512.10791 | Ch 08, Ch 09, Ch 12 |
| 50 | [HLE：人类最后的考试（CAIS / Scale AI 多模态前沿基准）](./02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md) | https://arxiv.org/abs/2501.14249 | Ch 03, Ch 08, Ch 09 |

---

### 三、全谱系 Agent 与领域标杆基准（`03-agent-benchmarks/`，18 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 14 | [AppWorld：交互式代码智能体应用与人物可控世界基准](./03-agent-benchmarks/14-AppWorld-交互式代码智能体应用与人物可控世界基准.md) | https://arxiv.org/abs/2407.18901 | Ch 10 |
| 15 | [τ-bench：真实业务域工具-智能体-用户交互基准](./03-agent-benchmarks/15-tau-bench-真实业务域工具-智能体-用户交互基准.md) | https://arxiv.org/abs/2406.12045 | Ch 03, Ch 10 |
| 16 | [τ²-Bench：双控环境对话智能体评测基准](./03-agent-benchmarks/16-tau2-bench-双控环境对话智能体评测基准.md) | https://arxiv.org/abs/2506.07982 | Ch 10 |
| 17 | [SWE-bench：大模型解决真实 GitHub Issue 评测框架](./03-agent-benchmarks/17-SWE-bench-大模型解决真实GitHub-Issue评测框架.md) | https://arxiv.org/abs/2310.06770 | Ch 11 |
| 18 | [Terminal-Bench：真实命令行困难任务智能体基准](./03-agent-benchmarks/18-Terminal-Bench-真实命令行困难任务智能体基准.md) | https://arxiv.org/abs/2601.11868 | Ch 11, Ch 18 |
| 19 | [Ragas：检索增强生成自动化无参考评测框架](./03-agent-benchmarks/19-Ragas-检索增强生成自动化无参考评测框架.md) | https://arxiv.org/abs/2309.15217 | Ch 12 |
| 20 | [GAIA：通用 AI 助手基准（Meta / Hugging Face）](./03-agent-benchmarks/20-GAIA-通用AI助手基准.md) | https://arxiv.org/abs/2311.12983 | Ch 12 |
| 21 | [BrowseComp：网页浏览智能体深度检索基准（OpenAI）](./03-agent-benchmarks/21-BrowseComp-网页浏览智能体深度检索基准.md) | https://arxiv.org/abs/2504.12516 | Ch 12 |
| 22 | [OSWorld：真实计算机环境多模态智能体评测](./03-agent-benchmarks/22-OSWorld-真实计算机环境多模态智能体评测.md) | https://arxiv.org/abs/2404.07972 | Ch 13 |
| 23 | [WebArena：真实网页环境自主智能体评测（CMU）](./03-agent-benchmarks/23-WebArena-真实网页环境自主智能体评测.md) | https://arxiv.org/abs/2307.13854 | Ch 13 |
| 24 | [AndroidWorld：动态参数化移动端智能体评测环境（DeepMind）](./03-agent-benchmarks/24-AndroidWorld-动态参数化移动端智能体评测环境.md) | https://arxiv.org/abs/2405.14573 | Ch 13 |
| 25 | [VoiceBench：大模型语音助手多维评测基准](./03-agent-benchmarks/25-VoiceBench-大模型语音助手多维评测基准.md) | https://arxiv.org/abs/2410.17196 | Ch 14 |
| 26 | [LongMemEval：对话助手长期交互记忆评测基准](./03-agent-benchmarks/26-LongMemEval-对话助手长期交互记忆评测基准.md) | https://arxiv.org/abs/2410.10813 | Ch 15 |
| 27 | [LoCoMo：LLM 智能体超长期对话记忆评测](./03-agent-benchmarks/27-LoCoMo-LLM智能体超长期对话记忆评测.md) | https://arxiv.org/abs/2402.17753 | Ch 15 |
| 51 | [OpenAI HealthBench：262 位医生编写原子 Rubric 的医疗基准](./03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md) | https://arxiv.org/abs/2505.08775 | Ch 06, Ch 10 |
| 52 | [METR：衡量 AI 完成长软件任务的 50% 时间视界](./03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md) | https://arxiv.org/abs/2503.14499 | Ch 11, Ch 17 |
| 61 | [HalluFDB：全双工语音对话模型幻觉与交互行为评测基准（QwenAudio / 清华）](./03-agent-benchmarks/61-HalluFDB-全双工语音对话模型幻觉与交互行为基准.md) | https://arxiv.org/abs/2612.08536 | 专题一 S5, Ch 14 |
| 62 | [NextDuplex：中文电话客服全双工语音智能体三层评测基准（ZhiVita）](./03-agent-benchmarks/62-NextDuplex-中文电话客服全双工语音智能体三层评测基准.md) | https://arxiv.org/abs/2612.39541 | 专题一 S5, Ch 14 |

---

### 四、安全对抗、护栏与成本路由治理（`04-safety-guardrails-and-cost/`，6 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 28 | [AgentDojo：智能体提示词注入攻防动态评测环境（ETH）](./04-safety-guardrails-and-cost/28-AgentDojo-智能体提示词注入攻防动态评测环境.md) | https://arxiv.org/abs/2406.13352 | Ch 16 |
| 29 | [AgentHarm：衡量 LLM 智能体有害性的基准（UK AISI）](./04-safety-guardrails-and-cost/29-AgentHarm-衡量LLM智能体有害性的基准.md) | https://arxiv.org/abs/2410.09024 | Ch 16 |
| 30 | [NeMo Guardrails：可编程对话护栏工具包（NVIDIA）](./04-safety-guardrails-and-cost/30-NeMo-Guardrails-可编程对话护栏工具包.md) | https://arxiv.org/abs/2310.10501 | Ch 16, Ch 19 |
| 31 | [Llama Guard：人机对话输入输出安全防护模型（Meta）](./04-safety-guardrails-and-cost/31-Llama-Guard-人机对话输入输出安全防护模型.md) | https://arxiv.org/abs/2312.06674 | Ch 16 |
| 32 | [FrugalGPT：降本增效的大模型级联与调用框架（Stanford）](./04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md) | https://arxiv.org/abs/2305.05176 | Ch 09, Ch 19 |
| 33 | [RouteLLM：基于偏好数据的 LLM 动态路由学习（UC Berkeley）](./04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md) | https://arxiv.org/abs/2406.18665 | Ch 09, Ch 19 |

---

### 五、业界标杆工程指南与开放标准（`05-industry-guides-and-standards/`，8 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 34 | [Anthropic：AI 智能体评测解密（Demystifying Evals）](./05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md) | https://www.anthropic.com/research/demystifying-evals-for-ai-agents | Ch 01, Ch 02, Ch 06 |
| 35 | [OpenAI：评测最佳实践指南（Evaluation Best Practices）](./05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md) | https://platform.openai.com/docs/guides/evaluation-best-practices | Ch 02, Ch 18 |
| 36 | [Hamel Husain：你的 AI 产品需要评测体系](./05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md) | https://hamel.dev/blog/posts/evals/ | Ch 05, Ch 06, Ch 07 |
| 37 | [Eugene Yan：任务定制化 LLM 评测指南](./05-industry-guides-and-standards/37-Eugene-Yan-Task-Specific-LLM-Evals-任务定制化LLM评测指南.md) | https://eugeneyan.com/writing/evals/ | Ch 04, Ch 06, Ch 07 |
| 38 | [O'Reilly：一年 LLM 工程实践我们学到了什么](./05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md) | https://www.oreilly.com/radar/what-we-learned-from-a-year-of-building-with-llms/ | Ch 01, Ch 18, Ch 19 |
| 39 | [CNCF OpenTelemetry：生成式 AI 语义规范（gen_ai.*）](./05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md) | https://opentelemetry.io/docs/specs/semconv/gen-ai/ | Ch 18, Ch 19 |
| 40 | [OWASP：大语言模型应用十大安全风险（2025 版）](./05-industry-guides-and-standards/40-OWASP-Top-10-for-LLM-Applications-2025-大模型应用十大安全风险.md) | https://genai.owasp.org/llm-top-10/ | Ch 16 |
| 41 | [AWS：架构完善框架——生成式 AI 透镜](./05-industry-guides-and-standards/41-AWS-Well-Architected-Generative-AI-Lens-生成式AI架构完善指南.md) | https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/welcome.html | Ch 18, Ch 19 |

---

### 六、大模型厂商、知名 AI 大佬与大厂工程实践（`06-frontier-labs-and-ai-leaders/`，8 篇）

| 编号 | 中文译注文档 | 原文链接 | 对应章节 |
| :-: | :--- | :--- | :--- |
| 53 | [Anthropic：构建高效的 AI 智能体（工作流 vs 智能体 & ACI）](./06-frontier-labs-and-ai-leaders/53-Anthropic-Building-Effective-Agents-构建高效AI智能体架构与评测指南.md) | https://www.anthropic.com/research/building-effective-agents | Ch 01, Ch 10–15 |
| 54 | [Anthropic：评测 AI 系统的深层挑战](./06-frontier-labs-and-ai-leaders/54-Anthropic-Challenges-in-Evaluating-AI-Systems-AI系统评测的系统性挑战.md) | https://www.anthropic.com/research/evaluating-ai-systems | Ch 01, Ch 03, Ch 17 |
| 55 | [Hamel Husain & Shreya Shankar：AI 评测常见问题（附产品提效手册链接）](./06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md) | https://hamel.dev/blog/posts/evals-faq/ | Ch 05, Ch 06, Ch 07 |
| 56 | [Chip Huyen：智能体失效模式与生成式 AI 生产避坑指南](./06-frontier-labs-and-ai-leaders/56-Chip-Huyen-Agents-and-GenAI-Pitfalls-智能体与生成式AI生产避坑指南.md) | https://huyenchip.com/2025/01/07/agents.html | Ch 01, Ch 06, Ch 10–15 |
| 57 | [Jason Liu：系统化提升 RAG 的六维评测飞轮](./06-frontier-labs-and-ai-leaders/57-Jason-Liu-Systematically-Improving-RAG-系统化提升RAG的六维评测飞轮.md) | https://jxnl.co/writing/2024/05/22/systematically-improving-your-rag/ | Ch 05, Ch 12 |
| 58 | [Bharani Subramaniam、Martin Fowler：构建生成式 AI 产品时浮现的设计模式](./06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md) | https://martinfowler.com/articles/gen-ai-patterns/ | Ch 01, Ch 11, Ch 18 |
| 59 | [Hugging Face：开源大模型评测红宝书（Evaluation Guidebook）](./06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md) | https://github.com/huggingface/evaluation-guidebook | Ch 03, Ch 08, Ch 18 |
| 60 | [Google ML Test Score & LangSmith / 大厂三层轨迹评测实践](./06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md) | https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/ | Ch 01, Ch 15, Ch 18–19 |
