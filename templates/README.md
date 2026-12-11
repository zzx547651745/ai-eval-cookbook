# 开箱即用工程模板库（Templates）

本目录沉淀可直接复制到企业项目与 CI/CD 流程中的标准化 AI 评测模板与上线治理清单：

| 模板文件 | 适用阶段 | 说明 |
| :--- | :--- | :--- |
| [standard_eval_sop.md](./standard_eval_sop.md) | 评测立项与执行 | 通用 6 步规范评测 SOP（定基准 → 定指标 → 定数据集 → 跑 Harness → 统计归因 → 门禁回流） |
| [atomic_rubric_template.yaml](./atomic_rubric_template.yaml) | 评分器设计（Ch 06） | 对标 OpenAI HealthBench 的原子化正负权重 Rubric YAML 模板 |
| [production_readiness_p0_checklist.md](./production_readiness_p0_checklist.md) | 上线验收（Ch 20） | 覆盖评测、观测、安全可靠性与 FinOps 成本治理的 P0/P1 上线验收清单 |
| [monitoring_metrics_matrix.md](./monitoring_metrics_matrix.md) | 生产运维（Ch 20） | 5 维生产监控指标矩阵、告警阈值参考与自动处置动作 |
