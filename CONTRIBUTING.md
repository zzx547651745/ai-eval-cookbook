# 贡献指南（Contributing Guide）

欢迎一起把 **AI Eval Cookbook** 打造成中文社区最系统、最可落地的 AI 评测开源教程与脚手架！

## 你可以贡献哪些内容

1. **新增 / 完善章节正文与 Cookbook 实验**（对照 [docs/DETAILED_SYLLABUS.md](./docs/DETAILED_SYLLABUS.md)）
2. **补充新论文或大厂工程文章中文译注**（存放到 `references/` 对应分类并更新 `references/README.md`）
3. **贡献垂直行业 Rubric 模板、Golden Dataset Schema 或 CI 门禁配置**（存放到 `templates/`）
4. **修复链接、勘误与优化测试脚本**

## Cookbook 实验代码约定

- 所有章节脚本均需通过 `common/llm_client.py` 调用模型，并**默认支持 `--mode mock`**（无需 API Key、离线秒跑并输出完整报告），同时支持 `--mode live`。
- **模块四（Ch 10–16）** 的每类 Agent 章节统一包含：
  1. `README.md`（特征与故障模式 → 定基准 → 定指标 → 定数据集 → 执行与诊断）
  2. `demo_*_agent.py`（独立可测 Demo Agent）
  3. `run_eval.py`（标准化评测执行器）
- 提交前严禁包含任何真实 API Key、内网地址或未脱敏 PII 数据。
