# 模块一：评测第一性原理、全景体系与统计学地基（Ch 01–04）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块一评测第一性原理全景体系与统计学地基01-foundations-and-statistics)

## 章节规划

| 章节 | 主题 | 状态 | Cookbook 脚本 | 核心产出 |
| :--- | :--- | :---: | :--- | :--- |
| **[Ch 01](./ch01-paradigm-shift.md)** | 概率系统的评测范式革命（Silent Failure / Capability vs Regression / Transcript vs Outcome） | ✅ 已完成 | [`01_silent_failure_sim.py`](./01_silent_failure_sim.py) | [`capability_vs_regression_matrix.md`](../templates/capability_vs_regression_matrix.md) |
| **[Ch 02](./ch02-eval-landscape-and-glossary.md)** | **AI 评测全景地图：核心术语词典与评测体系组成** | ✅ 已完成 | [`02_eval_anatomy_walkthrough.py`](./02_eval_anatomy_walkthrough.py) | [`ai_eval_glossary_cheatsheet.md`](../templates/ai_eval_glossary_cheatsheet.md) |
| **[Ch 03](./ch03-statistics-and-reliability.md)** | 评测统计学、信度与非确定性（Error Bars / 配对检验 / `pass@k` vs `pass^k`） | ✅ 已完成 | [`03_eval_stats_toolkit.py`](./03_eval_stats_toolkit.py)（底座见 [`common/stats.py`](../common/stats.py)） | 统计显著性与样本量检验脚本 |
| **[Ch 04](./ch04-three-tier-metrics.md)** | 三层价值指标体系（Model ↔ UX ↔ Business）与线上归因 | ✅ 已完成 | [`04_metric_correlation_demo.py`](./04_metric_correlation_demo.py) | [`three_tier_metrics_card.md`](../templates/three_tier_metrics_card.md) |

## 本模块必读中文文献

- [01 · HELM：语言模型的全面评测](../references/01-foundations-and-judges/01-HELM-语言模型全面评测.md)
- [02 · Adding Error Bars to Evals：大模型评测统计学方法](../references/01-foundations-and-judges/02-Adding-Error-Bars-to-Evals-大模型评测统计学方法.md)
- [03 · Survey on Evaluation of LLM-based Agents：智能体评测综述](../references/01-foundations-and-judges/03-Survey-on-Evaluation-of-LLM-based-Agents-智能体评测综述.md)
- [34 · Anthropic：AI 智能体评测解密](../references/05-industry-guides-and-standards/34-Anthropic-Demystifying-Evals-for-AI-Agents-AI智能体评测解密.md)
- [45 · CLEAR：超越准确率的企业级智能体五维评测框架](../references/01-foundations-and-judges/45-CLEAR-超越准确率的企业级智能体五维评测框架.md)
- [54 · Anthropic：评测 AI 系统的深层挑战](../references/06-frontier-labs-and-ai-leaders/54-Anthropic-Challenges-in-Evaluating-AI-Systems-AI系统评测的系统性挑战.md)
