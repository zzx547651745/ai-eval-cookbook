# 模块三：基础模型全维评测与选型（Ch 08–09）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块三基础模型全维评测与选型03-foundation-model-evals)

## 章节规划

| 章节 | 主题 | 计划 Cookbook 脚本 | 核心产出 |
| :--- | :--- | :--- | :--- |
| **Ch 08** | 通用语言、推理、事实性与代码基座评测（防污染动态基准 & 开源引擎） | `08_model_bench_runner.py` | EvalScope / lm-eval 标准跑分配置 |
| **Ch 09** | 多模态、长上下文衰减与 Quality–Cost–Latency 帕累托选型 | `09_pareto_benchmark.py` | 四维模型选型打分卡与帕累托支配分析 |

## 本模块必读中文文献

- [08 · MMLU-Pro](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md) ｜ [09 · GPQA](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md) ｜ [10 · IFEval](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md)
- [11 · LiveBench](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md) ｜ [12 · LiveCodeBench](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md) ｜ [13 · Chatbot Arena](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md)
- [46 · OpenAI SimpleQA](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md) ｜ [47 · DeepMind SimpleQA Verified](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md)
- [48 · DeepMind FACTS Grounding](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md) ｜ [49 · DeepMind FACTS Leaderboard](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md) ｜ [50 · HLE 人类最后的考试](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)
- [59 · Hugging Face 开源大模型评测红宝书](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)
