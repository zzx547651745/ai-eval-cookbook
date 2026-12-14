# 模块三：基础模型全维评测与选型（Ch 08–09）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块三基础模型全维评测与选型03-foundation-model-evals)

## 章节导航与配套交付

| 章节 | 主题 | Cookbook 实验脚本 | 开箱即用模板 | 配图 |
| :--- | :--- | :--- | :--- | :--- |
| **[Ch 08](./ch08-foundation-model-benchmarks.md)** | 通用语言、推理、事实性与代码基座评测（防污染动态基准 & 开源引擎） | [`08_model_bench_runner.py`](./08_model_bench_runner.py) | [`templates/evalscope_config.yaml`](../templates/evalscope_config.yaml) | [图 8-1](./assets/ch08/fig_8_1_benchmark_quadrant.svg) |
| **[Ch 09](./ch09-multimodal-long-context-and-pareto-selection.md)** | 多模态、长上下文衰减与 Quality–Cost–Latency 帕累托选型 | [`09_pareto_benchmark.py`](./09_pareto_benchmark.py) | [`templates/model_selection_scorecard.md`](../templates/model_selection_scorecard.md) | [图 9-1](./assets/ch09/fig_9_1_pareto_frontier_and_context_decay.svg) |

## 快速运行（零费用 Mock 模式）

```bash
# Ch 08：IFEval 风格 12 题程序可验证指令遵循评测 + 双模型 McNemar 统计对比
python 03-foundation-model-evals/08_model_bench_runner.py --mode mock

# Ch 09：6 模型真实成功成本、三维帕累托前沿、4K→128K 长上下文衰减与非劣效检验
python 03-foundation-model-evals/09_pareto_benchmark.py --mode mock
```

## 本模块必读中文文献

- [08 · MMLU-Pro](../references/02-foundation-model-benchmarks/08-MMLU-Pro-更稳健且更具挑战性的多任务理解基准.md) ｜ [09 · GPQA](../references/02-foundation-model-benchmarks/09-GPQA-研究生级防搜索问答基准.md) ｜ [10 · IFEval](../references/02-foundation-model-benchmarks/10-IFEval-大模型可验证指令遵循评测.md)
- [11 · LiveBench](../references/02-foundation-model-benchmarks/11-LiveBench-抗污染动态大模型基准.md) ｜ [12 · LiveCodeBench](../references/02-foundation-model-benchmarks/12-LiveCodeBench-无污染代码大模型全面评测.md) ｜ [13 · Chatbot Arena](../references/02-foundation-model-benchmarks/13-Chatbot-Arena-基于人类偏好的开放评测平台.md)
- [45 · CLEAR 五维企业级评测框架](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md) ｜ [32 · FrugalGPT](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md) ｜ [33 · RouteLLM](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md)
- [46 · OpenAI SimpleQA](../references/02-foundation-model-benchmarks/46-OpenAI-SimpleQA-大模型短文本事实性与校准度基准.md) ｜ [47 · DeepMind SimpleQA Verified](../references/02-foundation-model-benchmarks/47-DeepMind-SimpleQA-Verified-高保真参数化知识事实基准.md)
- [48 · DeepMind FACTS Grounding](../references/02-foundation-model-benchmarks/48-DeepMind-FACTS-Grounding-长文档忠实度与防幻觉榜单.md) ｜ [49 · DeepMind FACTS Leaderboard](../references/02-foundation-model-benchmarks/49-DeepMind-FACTS-Leaderboard-大模型四维全景事实性基准.md) ｜ [50 · HLE 人类最后的考试](../references/02-foundation-model-benchmarks/50-HLE-人类最后的考试-多模态前沿学术知识基准.md)
- [59 · Hugging Face 开源大模型评测红宝书](../references/06-frontier-labs-and-ai-leaders/59-HuggingFace-Evaluation-Guidebook-开源大模型评测红宝书.md)
