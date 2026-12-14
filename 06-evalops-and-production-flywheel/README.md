# 模块六：EvalOps 工程化与生产闭环（Ch 19–21）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块六evalops-工程化与生产闭环06-evalops-and-production-flywheel)

## 章节规划

| 章节 | 主题 | Cookbook 脚本 | 核心产出 |
| :--- | :--- | :--- | :--- |
| **[Ch 19](./ch19-ci-cd-and-regression-gates.md)** | 四层开源评测栈、原子化发版（Artifact Bundle）与 CI/CD 回归门禁 | [`19_ci_regression_gate.py`](./19_ci_regression_gate.py) | [GitHub Actions 门禁](../templates/github_actions_eval_gate.yml) · [Promptfoo 配置](../templates/promptfooconfig.yaml) |
| **[Ch 20](./ch20-production-observability-and-monitoring.md)** | OTel GenAI 全链路观测、边缘 PII 脱敏、尾部采样与线上质量监控 | [`20_otel_trace_and_monitoring.py`](./20_otel_trace_and_monitoring.py) | [上线 P0 清单](../templates/production_readiness_p0_checklist.md) · [5 维监控矩阵](../templates/monitoring_metrics_matrix.md) |
| **[Ch 21](./ch21-canary-finops-and-eval-flywheel.md)** | 灰度发布保护、语义熔断降级、FinOps 成本治理与 Badcase 回流飞轮 | [`21_circuit_breaker_and_flywheel.py`](./21_circuit_breaker_and_flywheel.py) | [FinOps 成本估算器](../templates/finops_cost_estimator.py) |

## 本模块必读中文文献

- [32 · FrugalGPT：降本增效的大模型级联框架](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md)
- [33 · RouteLLM：基于偏好数据的动态路由学习](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md)
- [35 · OpenAI：评测最佳实践指南](../references/05-industry-guides-and-standards/35-OpenAI-Evaluation-Best-Practices-评测最佳实践指南.md)
- [38 · O'Reilly：一年 LLM 工程实践总结](../references/05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md)
- [39 · CNCF OpenTelemetry GenAI 语义规范](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md)
- [41 · AWS 架构完善框架：生成式 AI 透镜](../references/05-industry-guides-and-standards/41-AWS-Well-Architected-Generative-AI-Lens-生成式AI架构完善指南.md)
- [58 · Martin Fowler：非确定性 AI 测试与 Harness 工程](../references/06-frontier-labs-and-ai-leaders/58-Martin-Fowler-GenAI-Patterns-and-Harness-Engineering-非确定性AI测试与Harness工程.md)
- [60 · Google ML Test Score & LangSmith 三层轨迹评测](../references/06-frontier-labs-and-ai-leaders/60-Google-ML-Test-Score-and-LangSmith-Agent-Eval-大厂生产就绪度与三层轨迹评估.md)
