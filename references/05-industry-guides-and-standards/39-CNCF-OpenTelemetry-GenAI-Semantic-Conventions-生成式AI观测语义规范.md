# CNCF OpenTelemetry 生成式 AI 语义规范（中文精译与工程导读）

- **英文原标题**：OpenTelemetry Semantic Conventions for Generative AI (`gen_ai.*`)
- **发布机构**：Cloud Native Computing Foundation (CNCF) — OpenTelemetry GenAI SIG
- **原文链接**：
  - 官方文档入口：https://opentelemetry.io/docs/specs/semconv/gen-ai/
  - 规范源码（Span 定义）：https://github.com/open-telemetry/semantic-conventions/blob/main/model/gen-ai/spans.yaml
- **对应教程章节**：Ch 18（评测基础设施）、Ch 19（生产全链路观测与 OTel 标准）

---

## 一、为什么要引入 OpenTelemetry GenAI 规范

在标准化之前，每个编排框架（LangChain、LlamaIndex 等）与每家可观测厂商都各自定义私有 Trace 字段，导致严重的**厂商锁定（Vendor Lock-in）**与跨系统看板割裂。OpenTelemetry GenAI 语义规范通过统一的 `gen_ai.*` 命名空间，让工程团队做到**“埋点一次，任意后端通用（Langfuse / Phoenix / Datadog / Grafana Tempo / 自建数仓）”**。

---

## 二、核心语义属性结构（中文解析）

### 1. 基础 LLM 调用 Span 核心属性
- `gen_ai.system` / `gen_ai.provider.name`：模型提供商标识（如 `openai`、`anthropic`、`gemini`、`aws.bedrock`）。
- `gen_ai.operation.name`：操作类型（如 `chat`、`text_completion`、`embeddings`、`execute_tool`）。
- `gen_ai.request.model` / `gen_ai.response.model`：请求目标模型与实际响应模型。
- `gen_ai.request.temperature` / `top_p` / `max_tokens`：推理关键超参，保障问题可复现。
- `gen_ai.usage.input_tokens` & `gen_ai.usage.output_tokens`：标准 Token 计量（支撑 FinOps 成本核算）。
- `gen_ai.response.finish_reasons`：结束原因（精准区分正常结束 `stop`、截断 `length`、工具调用 `tool_calls` 或安全过滤 `content_filter`）。
- `gen_ai.input.messages` / `gen_ai.output.messages`：对话载荷正文（规范明确要求设为 **Opt-in 显式开启**，以防无意泄露用户 PII 隐私或机密数据）。

### 2. 智能体（Agentic）与 MCP 扩展语义
现代 AI 应用不再是单次 API 调用，OTel GenAI 规范进一步扩展了多步智能体追踪层级：
- **Agent / Task / Action 层级**：映射规划节点、检索（Retriever）、工具执行（Tool Call）、记忆读写与多智能体协同交接；
- **MCP（Model Context Protocol）追踪**：标准化记录 MCP 工具发现、参数调用、资源读取耗时与异常。

---

## 三、生产落地边界与最佳实践

1. **数据面与控制面分离**：OpenTelemetry 是**观测数据面**（负责无侵入采集 Trace、延迟、Token、错误与工具路径），不直接承担语义打分与幻觉评测；评测引擎（Control Plane）应作为下游消费者读取 OTel 数据流进行异步评分与数据回流。
2. **隐私脱敏与尾部采样**：在 OTel Collector 边缘侧对 `input/output messages` 执行 PII 脱敏，并对大文本载荷启用**尾部采样（Tail-based Sampling）**——报错、慢请求、高费用或用户点踩的 Trace 100% 保留，常规正常流量按比例抽样以控制存储成本。
