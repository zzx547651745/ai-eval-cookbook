# 贡献指南（Contributing Guide）

欢迎一起把 **AI Eval Cookbook** 打造成中文社区最系统、最可落地的 AI 评测开源教程与脚手架！

> **开始前必读（含 AI Agent 协作入口）**：
> - 项目级强制约定与任务路由：[`AGENTS.md`](./AGENTS.md)
> - 完整课程编写、原创 SVG 配图、脚本与论文全译工程规范：[`docs/AUTHORING_GUIDE.md`](./docs/AUTHORING_GUIDE.md)

## 你可以贡献哪些内容

1. **新增 / 完善章节正文、垂直专题与 Cookbook 实验**（对照 [docs/DETAILED_SYLLABUS.md](./docs/DETAILED_SYLLABUS.md) 与 [docs/AUTHORING_GUIDE.md](./docs/AUTHORING_GUIDE.md)）
2. **补充新论文或大厂工程文章中文全译**（存放到 `references/` 对应分类并更新 `references/README.md`，遵循 `AUTHORING_GUIDE.md` §5）
3. **贡献垂直行业 Rubric 模板、Golden Dataset Schema 或 CI 门禁配置**（存放到 `templates/`）
4. **修复链接、勘误与优化测试脚本**

## Cookbook 实验代码约定

- 原理与专题类脚本优先使用**纯 Python 标准库（零外部依赖）**，真实实现核心算子并确保正文嵌入的运行输出与本地实跑逐字一致。
- 涉及 LLM/Agent 的章节脚本均需通过 `common/llm_client.py` 调用模型，并**默认支持 `--mode mock`**（无需 API Key、离线秒跑并输出完整报告），同时支持 `--mode live`。
- **模块四（Ch 10–16）** 的每类 Agent 章节统一包含：
  1. `README.md`（特征与故障模式 → 定基准 → 定指标 → 定数据集 → 执行与诊断）
  2. `demo_*_agent.py`（独立可测 Demo Agent）
  3. `run_eval.py`（标准化评测执行器）
- 提交前严禁包含任何真实 API Key、内网地址或未脱敏 PII 数据。

## 提交前必跑一键质检

```bash
python scripts/check_curriculum_quality.py
pytest -q
```
