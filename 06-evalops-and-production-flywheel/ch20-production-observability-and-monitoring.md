# 第 20 章｜生产全链路观测与线上质量监控

> **所属模块**：第六阶段 · EvalOps 工程化与生产闭环（`06-evalops-and-production-flywheel`）
> **贯穿主线**：为电商售后订单助理建立 OpenTelemetry GenAI 观测数据面、边缘脱敏、尾部采样与 5 维线上质量大盘
> **预计学习时长**：40–50 分钟（含 10 分钟 OTel 脱敏与尾部采样实战）
> **前置要求**：已阅读 [Ch 07 · 裁判校准](../02-datasets-and-graders/ch07-judge-calibration-and-agent-judge.md) 与 [Ch 19 · CI/CD 回归门禁](./ch19-ci-cd-and-regression-gates.md)
> **配套代码与模板**：[`20_otel_trace_and_monitoring.py`](./20_otel_trace_and_monitoring.py) ｜ [`templates/production_readiness_p0_checklist.md`](../templates/production_readiness_p0_checklist.md) ｜ [`templates/monitoring_metrics_matrix.md`](../templates/monitoring_metrics_matrix.md)

---

## 本章学习目标

学完本章后，你将能够：

1. **采用 CNCF OpenTelemetry GenAI 开放标准**：用 `gen_ai.*` 与 MCP Span 树完整串联 Agent 规划、检索、工具调用与模型推理，避免被单一厂商观测 SDK 锁定。
2. **落地边缘 PII 脱敏与尾部采样（Tail-based Sampling）**：在 Collector 边缘抹除敏感隐私，同时做到“100% 保留线上异常 Trace、仅对健康流量按比例抽样”，兼顾合规与存储成本。
3. **搭建 5 维线上质量监控大盘**：联动 Ch 07 的 Rogan-Gladen 校正，将线上抽样 LLM Judge 报出的观测通过率修正为更接近真实人类感受的无偏估计。

---

## 20.1 开放观测数据面：CNCF OpenTelemetry GenAI 规范

通过 CI 门禁进入生产后，真实流量总会带来未知分布偏移、上游 API 抖动和新型静默失败。相比在业务代码里零散打日志，业界正迅速收敛至 **CNCF OpenTelemetry GenAI Semantic Conventions**（[中文译注](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md)）：
- **根 Span (`invoke_agent`)**：携带 `app.release_version`、`app.prompt_version`、`session_id` 与业务租户标签；
- **工具/检索子 Span (`execute_tool` / `retrieve_policy`)**：记录工具名、入参/出参状态、耗时与 MCP 协议信息；
- **模型推理子 Span (`gen_ai.chat`)**：记录 `gen_ai.request.model`、`gen_ai.usage.input_tokens`、`gen_ai.usage.output_tokens`、`gen_ai.server.time_to_first_token_ms` 与重试次数。

采用标准 OTel 数据面后，后端可随时平滑对接 **Langfuse**、**Arize Phoenix** 或企业自有 SLS/ClickHouse 观测平台。

<p align="center">
  <img src="./assets/ch20/fig_20_1_otel_trace_tail_sampling.svg" alt="图 20-1：OpenTelemetry GenAI 全链路观测与尾部采样架构" />
</p>

<div align="center">

*图 20-1：OTel GenAI Span 树、边缘 PII 脱敏、尾部采样（异常 100% 保留 + 正常 20% 抽样）与 5 维线上质量监控大盘。*

</div>

---

## 20.2 边缘 PII 脱敏与尾部采样（Tail-based Sampling）

直接全量保存所有用户对话明文会同时引发**隐私合规风险**与**天价日志存储账单**。工程上有两项核心治理手段：
1. **Collector 边缘脱敏**：在数据离开应用网关或写入观测库之前，自动对手机号、身份证号、银行卡号及邮箱做正则/NER 掩码，并通过自动化审计确保残留泄露为 `0`；
2. **尾部采样取代盲目头部采样**：
   - 传统头部采样（随机留 10%）会漏掉 90% 的珍贵线上 Badcase；
   - **尾部采样**在一次 Trace 结束后综合判断：凡触发重试、首次协议解析失败、TTFT 超阈值、用户中途取消/点踩或在线抽样裁判判 `FAIL` 的 Trace **100% 强制保留**，健康正常流量则按确定性比例（示例 `20%`）抽样保存，实测可在异常零漏抓前提下节省 `60%–70%` 存储开销。

---

## 20.3 动手实战：运行 `20_otel_trace_and_monitoring.py`

[`20_otel_trace_and_monitoring.py`](./20_otel_trace_and_monitoring.py) 模拟 20 条包含手机号/身份证/银行卡 PII、隐形重试、静默失败与 TTFT 超时的生产 Trace，完整演示边缘脱敏、尾部采样、5 维监控大盘聚合与 Rogan-Gladen 线上通过率校正。

### 运行命令

```bash
python 06-evalops-and-production-flywheel/20_otel_trace_and_monitoring.py
```

### 实际运行输出示例

```text
==========================================================================================
Ch 20 实验报告：OpenTelemetry GenAI 全链路观测、PII 脱敏、尾部采样与 5 维监控大盘
==========================================================================================
生产流量规模 : 20 条 Trace（其中异常 5 条，正常 15 条）
尾部采样结果 : 保留 6/20 条（存储节省 70%）| 异常召回率 = 5/5 (100.0%) | 正常抽样保留 = 1 条
边缘 PII 审计: 脱敏后敏感泄露残留 = 0 条（✅ 100% 脱敏通过）

[脱敏后 OTel GenAI Trace 示例 (otel-tr-011)]
  User Input (已脱敏) : 退掉 ORD-9011，我身份证 1101**********123X 银行卡 6222********0123
  Span 树             : [('invoke_agent support_assistant', 1650, 'invoke_agent'), ('execute_tool query_order', 120, 'execute_tool'), ('chat gpt-4.1-mini', 1510, 'chat')]

[5 维生产质量监控大盘（对齐 templates/monitoring_metrics_matrix.md）]
------------------------------------------------------------------------------------------
  1. 基础设施与延迟 : TTFT P50=860ms, P95=2850ms | E2E P95=5400ms
  2. 模型与链路质量 : 首次协议合规=85.0% | 隐形重试率=15.0% | 线上裁判观测通过=75.0%
     └─ Rogan-Gladen 校准真实通过率估计（结合 Ch 07 TPR=93.3%, TNR=93.3%）: 78.8%
  3. 用户体验（UX） : 中途取消率=5.0% | 显式点踩率=20.0%
  4. 业务结果（FCR）: 工单一次解决率=75.0%
  5. 成本与 FinOps  : 总花费=$0.01030 | 每成功任务真实成本=$0.00069
==========================================================================================
```

上线前请对照 [`templates/production_readiness_p0_checklist.md`](../templates/production_readiness_p0_checklist.md) 与 [`templates/monitoring_metrics_matrix.md`](../templates/monitoring_metrics_matrix.md) 完成 P0 项逐一验收。

---

## 20.4 本章小结与延伸阅读

### 一句话带走本章核心
> **好的线上观测不是堆满无用日志，而是用标准 OTel GenAI Span 树 + 边缘 PII 脱敏 + 异常 100% 尾部采样 + 5 维校准大盘，在低成本与合规前提下第一时间看清线上漂移。**

### 本章配套中文精译文献
1. **CNCF OpenTelemetry GenAI**：[《生成式 AI 观测语义规范》](../references/05-industry-guides-and-standards/39-CNCF-OpenTelemetry-GenAI-Semantic-Conventions-生成式AI观测语义规范.md)
2. **O'Reilly 联合长文**：[《What We Learned from a Year of Building with LLMs》](../references/05-industry-guides-and-standards/38-OReilly-What-We-Learned-from-a-Year-of-Building-with-LLMs-一年LLM工程实践总结.md)
