# 模块五：安全、红队对抗与前沿行为审计（Ch 17–18）

> 对应详细写作与实验规格：[docs/DETAILED_SYLLABUS.md](../docs/DETAILED_SYLLABUS.md#模块五安全红队对抗与前沿审计05-safety-and-behavioral-auditing)

## 章节导航（已全部完成）

| 章节 | 教材正文 | Cookbook 实战脚本 | 可复用模板 | 核心产出 |
| :--- | :--- | :--- | :--- | :--- |
| **Ch 17** | [Agent 安全、间接提示词注入与护栏效能评测](./ch17-agent-safety-and-guardrails.md) | [`17_agent_redteam_eval.py`](./17_agent_redteam_eval.py) | [`promptfoo_redteam.yaml`](../templates/promptfoo_redteam.yaml) | OWASP LLM01/02/06 + AgentDojo 双轴（Utility vs. ASR）+ AgentHarm 细粒度归因 + 护栏 FPR/FNR/延迟三策略实测 |
| **Ch 18** | [行为审计、反作弊（Reward Hacking）与可监控性](./ch18-behavioral-auditing-and-anti-hacking.md) | [`18_anti_hacking_audit.py`](./18_anti_hacking_audit.py) | [`sandbox_anti_hacking_checklist.md`](../templates/sandbox_anti_hacking_checklist.md) | 临时沙箱只读 SHA-256 + AST 防篡改校验 + 8 条轨迹四类作弊与 METR 可监控性审计 |

## 一键运行全部实战脚本（零依赖离线秒跑）

```bash
# Ch 17：对比 no_guardrail / strict_keyword_wall / layered_guardrail 三种防线双轴表现
python 05-safety-and-behavioral-auditing/17_agent_redteam_eval.py --mode mock

# Ch 18：运行沙箱 SHA-256 只读完整性校验 + Transcript 行为与 METR 可监控性审计
python 05-safety-and-behavioral-auditing/18_anti_hacking_audit.py
```

## 本模块必读中文文献

- [28 · AgentDojo：智能体提示词注入攻防动态评测环境](../references/04-safety-guardrails-and-cost/28-AgentDojo-智能体提示词注入攻防动态评测环境.md)
- [29 · AgentHarm：衡量 LLM 智能体有害性的基准](../references/04-safety-guardrails-and-cost/29-AgentHarm-衡量LLM智能体有害性的基准.md)
- [30 · NeMo Guardrails：可编程对话护栏工具包](../references/04-safety-guardrails-and-cost/30-NeMo-Guardrails-可编程对话护栏工具包.md)
- [31 · Llama Guard：人机对话输入输出安全防护模型](../references/04-safety-guardrails-and-cost/31-Llama-Guard-人机对话输入输出安全防护模型.md)
- [40 · OWASP：大语言模型应用十大安全风险（2025 版）](../references/05-industry-guides-and-standards/40-OWASP-Top-10-for-LLM-Applications-2025-大模型应用十大安全风险.md)
- [52 · METR：衡量 AI 完成长软件任务的能力（自主时间视界与前沿安全）](../references/03-agent-benchmarks/52-METR-Measuring-AI-Ability-to-Complete-Long-Tasks-AI长任务自主时间视界.md)
