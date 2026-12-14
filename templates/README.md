# 开箱即用工程模板库（Templates）

本目录沉淀可直接复制到企业项目与 CI/CD 流程中的标准化 AI 评测模板、配置文件与上线治理清单（共 16 份）：

| 模板文件 | 适用阶段 | 说明 |
| :--- | :--- | :--- |
| [capability_vs_regression_matrix.md](./capability_vs_regression_matrix.md) | 评测立项（Ch 01） | 能力评测集 vs 回归评测集双轨资产表与毕业晋升规则 |
| [ai_eval_glossary_cheatsheet.md](./ai_eval_glossary_cheatsheet.md) | 团队对齐（Ch 02） | 五大类 AI 评测核心术语速查表 |
| [standard_eval_sop.md](./standard_eval_sop.md) | 评测执行（Ch 02） | 通用 6 步规范评测 SOP（定基准 → 定指标 → 定数据集 → 跑 Harness → 统计归因 → 门禁回流） |
| [three_tier_metrics_card.md](./three_tier_metrics_card.md) | 指标治理（Ch 04） | Model ↔ UX ↔ Business 三层价值指标与 A/B 护栏评审单 |
| [golden_dataset_schema.json](./golden_dataset_schema.json) | 数据工程（Ch 05） | 黄金评测集 JSONL Schema 规范（含 split / track / initial_env_state / version） |
| [atomic_rubric_template.yaml](./atomic_rubric_template.yaml) | 评分器设计（Ch 06） | 对标 OpenAI HealthBench 的原子化正负权重 Rubric YAML 模板（与 Ch 06 单一事实源绑定） |
| [judge_calibration_report.md](./judge_calibration_report.md) | 裁判校准（Ch 07） | LLM Judge 混淆矩阵、TPR/TNR Wilson CI 与 Cohen's κ 准入验收报告 |
| [evalscope_config.yaml](./evalscope_config.yaml) | 基座跑分（Ch 08） | EvalScope / lm-eval 公平对比评测配置模板 |
| [model_selection_scorecard.md](./model_selection_scorecard.md) | 模型选型（Ch 09） | 多模型四维选型打分卡（质量 / 成本 / 延迟 / 长上下文有效长度） |
| [promptfoo_redteam.yaml](./promptfoo_redteam.yaml) | 安全红队（Ch 17） | Promptfoo 间接提示词注入与越权工具调用红队评测配置 |
| [sandbox_anti_hacking_checklist.md](./sandbox_anti_hacking_checklist.md) | 行为审计（Ch 18） | 沙箱只读隔离、反 Reward Hacking 与可监控性审计清单 |
| [github_actions_eval_gate.yml](./github_actions_eval_gate.yml) | CI/CD 门禁（Ch 19） | GitHub Actions 自动化 PR 评测门禁流水线模板 |
| [promptfooconfig.yaml](./promptfooconfig.yaml) | CI/CD 门禁（Ch 19） | Promptfoo 回归断言配置模板 |
| [production_readiness_p0_checklist.md](./production_readiness_p0_checklist.md) | 上线验收（Ch 20） | 覆盖评测、观测、安全可靠性与 FinOps 成本治理的 P0/P1 上线验收清单 |
| [monitoring_metrics_matrix.md](./monitoring_metrics_matrix.md) | 生产运维（Ch 20） | 5 维生产监控指标矩阵、告警阈值参考与自动处置动作 |
| [finops_cost_estimator.py](./finops_cost_estimator.py) | 成本治理（Ch 21） | 单次成功任务真实成本（含重试损耗与缓存收益）Python 估算器 |
