# 模块二：评测数据工程与评分器科学（Ch 05–07）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块二评测数据工程与评分器科学02-datasets-and-graders)

## 章节规划

| 章节 | 主题 | 状态 | Cookbook 脚本 | 核心产出 |
| :--- | :--- | :---: | :--- | :--- |
| **[Ch 05](./ch05-error-analysis-and-golden-dataset.md)** | 从 Error Analysis（Open/Axial Coding）到黄金评测集构建 | ✅ 已完成 | [`05_error_analysis_clustering.py`](./05_error_analysis_clustering.py) | [`golden_dataset_schema.json`](../templates/golden_dataset_schema.json) |
| **[Ch 06](./ch06-grader-triad-and-rubric.md)** | 三层评分器金字塔（Grader Triad）与原子化加权 Rubric 工程 | ✅ 已完成 | [`06_grader_triad_and_rubric.py`](./06_grader_triad_and_rubric.py) | [`atomic_rubric_template.yaml`](../templates/atomic_rubric_template.yaml) |
| **[Ch 07](./ch07-judge-calibration-and-agent-judge.md)** | 裁判校准（TPR/TNR/$\kappa$）、标准漂移与 Agent-as-a-Judge | ✅ 已完成 | [`07_judge_calibration_and_agent_judge.py`](./07_judge_calibration_and_agent_judge.py) | [`judge_calibration_report.md`](../templates/judge_calibration_report.md) |

## 本模块必读中文文献

- [04 · Judging LLM-as-a-Judge：MT-Bench 与三大偏差](../references/01-foundations-and-judges/04-Judging-LLM-as-a-Judge-MT-Bench与Chatbot-Arena.md)
- [05 · G-Eval：基于 GPT-4 与思维链的 NLG 评测框架](../references/01-foundations-and-judges/05-G-Eval-基于GPT-4的NLG评测框架.md)
- [06 · Who Validates the Validators? 标准漂移与对齐校准](../references/01-foundations-and-judges/06-Who-Validates-the-Validators-对齐人类偏好的LLM评测校准.md)
- [07 · Agent-as-a-Judge：用智能体评测智能体](../references/01-foundations-and-judges/07-Agent-as-a-Judge-用智能体评测智能体.md)
- [42 · JudgeBench：评测 LLM 裁判本身的客观难题基准](../references/01-foundations-and-judges/42-JudgeBench-评测LLM裁判本身的客观难题基准.md)
- [43 · RewardBench](../references/01-foundations-and-judges/43-RewardBench-语言模型奖励模型评测基准.md) ｜ [44 · Agent-RewardBench](../references/01-foundations-and-judges/44-Agent-RewardBench-多模态智能体感知规划安全奖励评测.md)
- [36 · Hamel Husain：AI 产品评测指南](../references/05-industry-guides-and-standards/36-Hamel-Husain-Your-AI-Product-Needs-Evals-AI产品评测实战指南.md) ｜ [55 · Hamel & Shreya：AI Evals FAQ 与提效手册](../references/06-frontier-labs-and-ai-leaders/55-Hamel-Husain-AI-Evals-FAQ-and-Field-Guide-评测高频疑难与产品提效手册.md)
- [51 · OpenAI HealthBench：262 位医生编写原子 Rubric 标杆](../references/03-agent-benchmarks/51-OpenAI-HealthBench-262位医生编写Rubric的医疗大模型评测.md)
