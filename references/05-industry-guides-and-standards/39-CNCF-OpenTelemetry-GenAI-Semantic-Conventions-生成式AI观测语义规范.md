# CNCF OpenTelemetry 生成式 AI 语义规范（中文精译与工程导读）

- **英文原标题**：OpenTelemetry Semantic Conventions for Generative AI (`gen_ai.*`)
- **发布机构**：Cloud Native Computing Foundation (CNCF) — OpenTelemetry GenAI SIG
- **原文链接**：[规范总览](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/README.md) 与[客户端 Span](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md)，对应提交 ab8dae5c9d（开发中）。
  - 官方文档入口：https://opentelemetry.io/docs/specs/semconv/gen-ai/
  - 规范源码（Span 定义）：https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/spans.yaml
- **对应教程章节**：Ch 18（评测基础设施）、Ch 19（生产全链路观测与 OTel 标准）

---

## 一、为什么要引入 OpenTelemetry GenAI 规范

当各框架和观测后端使用不同的字段表示同一次模型调用时，跨系统查询需要转换字段。采用 OpenTelemetry 的 GenAI 语义约定可以减少这类转换，具体兼容性取决于插桩与后端支持的版本。

---

## 二、核心语义属性结构（中文解析）

### 1. 基础 LLM 调用 Span 核心属性
- `gen_ai.provider.name`：模型提供商标识（如 `openai`、`anthropic`、`gcp.gemini`、`aws.bedrock`）。
- `gen_ai.operation.name`：操作类型（如 `chat`、`text_completion`、`embeddings`、`execute_tool`）。
- `gen_ai.request.model` / `gen_ai.response.model`：请求目标模型与实际响应模型。
- `gen_ai.request.temperature` / `gen_ai.request.top_p` / `gen_ai.request.max_tokens`：推理关键超参，便于对照调用条件。
- `gen_ai.usage.input_tokens` & `gen_ai.usage.output_tokens`：标准 Token 计量（支撑 FinOps 成本核算）。
- `gen_ai.response.finish_reasons`：结束原因（精准区分正常结束 `stop`、截断 `length`、工具调用 `tool_calls` 或安全过滤 `content_filter`）。
- `gen_ai.input.messages` / `gen_ai.output.messages`：对话载荷正文（规范明确要求设为 **Opt-in 显式开启**，以防无意泄露用户 PII 隐私或机密数据）。

### 2. 智能体（Agentic）与 MCP 扩展语义
现代 AI 应用不再是单次 API 调用，OTel GenAI 规范进一步扩展了多步智能体追踪层级：
- **智能体与工作流**：可分别记录智能体调用、规划、检索、工具执行和记忆操作。下文列出操作名，具体层级由应用决定。
- **MCP（Model Context Protocol）追踪**：标准化记录 MCP 工具发现、参数调用、资源读取耗时与异常。

---

## 三、生产落地边界与最佳实践

1. **采集与评分分工**。通过插桩记录调用轨迹、延迟、Token 用量及工具结果。下游评测程序可以根据需要读取这些记录，执行语义评分。该部署方案为工程示例。
2. **控制数据采集范围**。先明确允许记录的字段，在导出前移除不必要的个人信息。若按错误、延迟或反馈选择保留哪些轨迹，应记录抽样规则，以便解释后续统计结果。

---

## 四、原文正文中文译文

> 说明：下文依次翻译上述两个文件。规范尚在开发，文中的“必须”“应当”“可以”分别对应 MUST、SHOULD、MAY。末尾的 TODO 为原文占位。

### 生成式 AI 系统的语义规范

**状态**：[Development][DocumentStatus]

生成式 AI（Generative AI）操作的语义规范针对以下信号定义：

* [客户端推理（Client Inference）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/client-inference.md)：生成式 AI 推理操作的语义规范——*Span、事件和指标*。
* [客户端嵌入（Client Embeddings）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/client-embeddings.md)：生成式 AI 嵌入（embeddings）操作的语义规范——*Span、事件和指标*。
* [工具执行（Execute Tool）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/execute-tool.md)：生成式 AI 工具执行的语义规范——*Span、事件和指标*。
* [检索（Retrieval）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/retrieval.md)：生成式 AI 检索操作的语义规范——*Span 和指标*。
* [客户端智能体调用（Client Agent Invocations）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/client-invoke-agent.md)：生成式 AI 远程智能体（agent）调用的语义规范——*Span 和指标*。
* [事件（Events）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-events.md)：生成式 AI 输入和输出的语义规范——*事件*。
* [异常（Exceptions）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-exceptions.md)：生成式 AI *异常*的语义规范。
* [指标（Metrics）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-metrics.md)：生成式 AI 操作的语义规范——*指标*。
* [推理 Token 指标（Inference Token Metrics）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-token-metrics.md)：生成式 AI 推理 Token 指标的语义规范——*指标*。
* [模型 Span（Model spans）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md)：生成式 AI 模型操作的语义规范——*Span 和事件*。
* [实时内容生成（Realtime content generation）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-realtime.md)：生成式 AI 实时双向流式操作的语义规范。
* [智能体 Span（Agent spans）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-agent-spans.md)：生成式 AI 智能体操作的语义规范——*Span 和事件*。

针对以下特定技术的 GenAI 系统，也定义了专属语义规范：

* [Anthropic](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/anthropic.md)：Anthropic 的语义规范。
* [Azure AI Inference](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/azure-ai-inference.md)：Azure AI Inference 的语义规范。
* [AWS Bedrock](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/aws-bedrock.md)：AWS Bedrock 的语义规范。
* [OpenAI](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/openai.md)：OpenAI 的语义规范。

另请参阅：

* [Agent2Agent 协议（Agent2Agent Protocol）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/a2a.md)：[A2A](https://a2a-protocol.org) 的语义规范
* [模型上下文协议（Model Context Protocol）](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/mcp.md)：[MCP](https://modelcontextprotocol.io) 的语义规范

#### 跨操作共享的属性

插桩（Instrumentation）可以将包含以下所列属性的上下文（context）传播到同一进程内的嵌套插桩中。这使得查询能够直接筛选出相关的遥测数据，而无需遍历调用层级。

当某个属性既可从被插桩的库中获取，又可从外层上下文中获取时，插桩应当优先使用库提供的值。

对于以 `gen_ai.agent.name` 标识目标的操作（`invoke_agent`、`create_agent` 或 A2A 客户端 Span），插桩不得从外层上下文填充该属性。

每种语言生态都应当在 OpenTelemetry Context 上提供一个共享 API，包含以下两个操作：

- 给定一个 Context，返回当前智能体名称（如果存在）。
- 给定一个 Context 和一个可选的智能体名称，返回一个已设置或已清除该名称的 Context，同时保留所有其他值。

对于由某个智能体执行的操作，智能体插桩应当使用此 API 将 `gen_ai.agent.name` 设置为该智能体的名称，或者在该智能体没有名称时将其清除。

插桩不应传播此处未列出的属性。
插桩不应在未明确引用这些属性的信号上使用它们。

* [`gen_ai.agent.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-agent-name)
* [`gen_ai.conversation.id`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-conversation-id)

---

### 生成式 AI 客户端 Span 的语义规范

**状态**：[Development][DocumentStatus]

- [Span（Spans）](#spans)
  - [推理（Inference）](#inference)
  - [嵌入（Embeddings）](#embeddings)
  - [检索（Retrievals）](#retrievals)
  - [获取响应（Fetch response）](#fetch-response)
    - [事件：`gen_ai.client.fetch_response.exception`](#event-gen_aiclientfetch_responseexception)
  - [记忆（Memory）](#memory)
  - [工具执行 Span（Execute tool span）](#execute-tool-span)
- [捕获指令、输入和输出（Capturing instructions, inputs, and outputs）](#capturing-instructions-inputs-and-outputs)
  - [完整（缓冲）内容（Full (buffered) content）](#full-buffered-content)
    - [在属性上记录内容（Recording content on attributes）](#recording-content-on-attributes)
    - [将内容上传至外部存储（Uploading content to external storage）](#uploading-content-to-external-storage)
  - [流式数据块（Streaming chunks）](#streaming-chunks)

#### Spans

<a id="inference"></a>

##### 推理（Inference）

推理 Span 和指标规范定义在 [Client Inference](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/client-inference.md) 中。

<a id="embeddings"></a>

##### 嵌入（Embeddings）

嵌入 Span 和指标规范定义在 [Client Embeddings](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/client-embeddings.md) 中。

<a id="retrievals"></a>

##### 检索（Retrievals）

面向 GenAI 框架和应用的检索 Span 与指标规范定义在 [Retrieval](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/retrieval.md) 中。

<a id="fetch-response"></a>

##### 获取响应（Fetch response）

**状态：** ![Development](https://img.shields.io/badge/-development-blue)

描述向生成式 AI 提供方发出的请求，用于按标识符获取先前生成的模型响应。

该 Span 应当覆盖调用方观察到的完整逻辑操作（包括自动重试），直到响应完全接收，或者操作失败或被取消。

`gen_ai.operation.name` 应当为 `fetch_response`。

获取操作本身不消耗任何 Token。所获取响应中携带的 Token 用量描述的是由 `gen_ai.response.id` 标识的那次生成操作。插桩不应当为此操作上报 Token 用量指标。

**Span 名称：** 必须遵循 [Span 名称通用指南](https://opentelemetry.io/docs/specs/otel/trace/api/#span)。应当为 `{gen_ai.operation.name}`。
针对单个 GenAI 提供方的语义规范可以指定不同的 Span 名称格式。

**Span 类型（Span kind）** 应当为 `CLIENT`。

**Span 状态（Span status）** 应当遵循 [Recording Errors](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/recording-errors.md) 文档。

**要求级别：** [Recommended](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/signal-requirement-level.md)。

**属性：**

| 键（Key） | 稳定性 | [要求级别](https://opentelemetry.io/docs/specs/semconv/general/attribute-requirement-level/) | 值类型 | 描述 | 示例值 |
| --- | --- | --- | --- | --- | --- |
| [`gen_ai.operation.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Required` | string | 正在执行的操作名称。[1] | `chat`; `generate_content`; `realtime_inference` |
| [`gen_ai.provider.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Required` | string | 客户端或服务端插桩识别到的生成式 AI 提供方。[2] | `openai`; `gcp.gen_ai`; `gcp.vertex_ai` |
| [`gen_ai.response.id`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Required` | string | 该次补全（completion）的唯一标识符。[3] | `chatcmpl-123` |
| [`error.type`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/error.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` 如果操作以错误结束。 | string | 描述操作结束时所遇错误的类别。[4] | `timeout`; `java.net.UnknownHostException`; `server_certificate_invalid`; `500` |
| [`gen_ai.request.stream`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Conditionally Required` [5] | boolean | 指示该 GenAI 请求是否以流式模式发起。 | |
| [`gen_ai.request.stream_cursor`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Conditionally Required` [6] | string | 标识已接收的最后一个流式事件的游标，用于从该位置恢复流式响应。[7] | `42`; `event-abc123` |
| [`server.port`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` 如果设置了 `server.address`。 | int | GenAI 服务端端口。[8] | `80`; `8080`; `443` |
| [`gen_ai.response.finish_reasons`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` | string[] | 模型停止生成 Token 的原因数组，与收到的每个生成结果相对应。[9] | `["stop"]`; `["stop", "length"]`; `["stop", "length", "error"]`; `["interrupted"]` |
| [`gen_ai.response.model`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` | string | 生成该响应的模型名称。 | `gpt-4-0613` |
| [`gen_ai.response.status`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` | string | 生成响应的生命周期状态，由提供方在获取或轮询响应时报告。[10] | `completed`; `in_progress` |
| [`gen_ai.usage.cache_read.input_tokens`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` 当可用且非零时。 | int | 由提供方托管缓存提供的输入 Token 数量。[11] | `50` |
| [`gen_ai.usage.cache_write.input_tokens`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` 当可用且非零时。 | int | 写入提供方托管缓存的输入 Token 数量。[12] | `25` |
| [`gen_ai.usage.input_tokens`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` | int | 所有模态的输入（提示词）Token 总数。[13] | `100` |
| [`gen_ai.usage.output_tokens`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` | int | 所有模态的输出（补全）Token 总数。[14] | `180` |
| [`gen_ai.usage.reasoning.output_tokens`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` 当可用且非零时。 | int | 用于推理（例如思维链、扩展思考）的输出 Token 数量。[15] | `50` |
| [`server.address`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Recommended` | string | GenAI 服务端地址。[16] | `example.com`; `10.1.2.80`; `/tmp/my.sock` |
| [`gen_ai.output.messages`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Opt-In` | any | 模型返回的消息列表，其中每条消息代表一个特定的模型响应（选项、候选结果）。[17] | [<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"role": "assistant",<br>&nbsp;&nbsp;&nbsp;&nbsp;"parts": [<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"type": "text",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"content": "The weather in Paris is currently rainy with a temperature of 57°F."<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}<br>&nbsp;&nbsp;&nbsp;&nbsp;]<br>&nbsp;&nbsp;}<br>] |
| [`gen_ai.system_instructions`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Opt-In` | any | 与聊天历史分开提供给 GenAI 模型的系统消息或指令。[18] | [<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"type": "text",<br>&nbsp;&nbsp;&nbsp;&nbsp;"content": "You are an Agent that greet users, always use greetings tool to respond"<br>&nbsp;&nbsp;}<br>]; [<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"type": "text",<br>&nbsp;&nbsp;&nbsp;&nbsp;"content": "You are a language translator."<br>&nbsp;&nbsp;},<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"type": "text",<br>&nbsp;&nbsp;&nbsp;&nbsp;"content": "Your mission is to translate text in English to French."<br>&nbsp;&nbsp;}<br>] |
| [`gen_ai.tool.definitions`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Opt-In` | any | 提供给生成所获取响应的那次模型请求的工具定义列表。[19] | [<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"type": "function",<br>&nbsp;&nbsp;&nbsp;&nbsp;"name": "get_current_weather",<br>&nbsp;&nbsp;&nbsp;&nbsp;"description": "Get the current weather in a given location",<br>&nbsp;&nbsp;&nbsp;&nbsp;"parameters": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"type": "object",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"properties": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"location": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"type": "string",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"description": "The city and state, e.g. San Francisco, CA"<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;},<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"unit": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"type": "string",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"enum": [<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"celsius",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"fahrenheit"<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;}<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;},<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"required": [<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"location",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"unit"<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;]<br>&nbsp;&nbsp;&nbsp;&nbsp;}<br>&nbsp;&nbsp;}<br>] |

**[1] `gen_ai.operation.name`：** 如果预定义值之一适用，但特定系统使用了不同的名称，建议在针对该特定 GenAI 系统的语义规范中对其进行文档记录，并在插桩中使用该系统特定的名称。如果未记录不同名称，插桩库应当使用适用的预定义值。

**[2] `gen_ai.provider.name`：** 针对单个 GenAI 操作的语义规范应当在上下文不明确时，澄清适用哪些类型的提供方（例如推理、嵌入、检索、记忆、托管智能体提供方）。

该属性应当基于插桩所掌握的最佳信息进行设置，并且可能与实际的上游提供方不同。例如，客户端 SDK 可能配置为指向某个代理或托管平台，而该平台会透明地将请求中继至另一个提供方。

`gen_ai.provider.name` 属性充当鉴别器（discriminator），用于在 GenAI 语义规范中标识特定于该提供方的 GenAI 遥测格式风格。
其设置应当与提供方特定的属性和信号保持一致。
例如，与 AWS Bedrock 相关的 GenAI Span、指标和事件应当将 `gen_ai.provider.name` 设置为 `aws.bedrock`，并包含适用的 `aws.bedrock.*` 属性，且预期不包含 `openai.*` 属性。

**[3] `gen_ai.response.id`：** 正在获取的响应的标识符，即请求中所使用且在响应中返回的标识符。

**[4] `error.type`：** `error.type` 应当与生成式 AI 提供方或客户端库返回的错误码、所发生异常的规范名称，或其他低基数（low-cardinality）错误标识符相匹配。
插桩应当在文档中列明所上报的错误类型。

**[5] `gen_ai.request.stream`：** 当且仅当请求为流式请求时设置。如果未设置，则假定请求为非流式。

**[6] `gen_ai.request.stream_cursor`：** 当获取操作从先前位置恢复流式响应时设置。

**[7] `gen_ai.request.stream_cursor`：** 标识已接收的最后一个流式事件的游标，用于从该位置恢复流式获取。对应于 OpenAI Responses API 中的 `starting_after` 以及 Google GenAI Interactions API 中的 `last_event_id`。

**[8] `server.port`：** 当从客户端侧观测且通过中间节点通信时，如果可用，`server.port` 应当表示位于任何中间节点（例如代理）之后的服务端端口。

**[9] `gen_ai.response.finish_reasons`：** 当所获取的响应处于终态时，结束原因描述的是原始生成操作。已完成的生成对应其停止原因，未完成的生成对应其中断原因（例如 `length` 或 `content_filter`），失败的生成对应 `error`，已取消的生成对应 `interrupted`。如果所获取的流在到达终态前结束，对于调用方在无错误情况下的关闭应当报告 `interrupted`，对于非预期结束应当报告 `error`。

**[10] `gen_ai.response.status`：** 由提供方报告的所获取响应的生命周期状态，映射到跨提供方枚举值。对于后台或流式响应，这传达了生成操作是仍在排队或进行中，还是已到达终态（如已完成、失败或已取消）。

**[11] `gen_ai.usage.cache_read.input_tokens`：** 该值应当包含在 `gen_ai.usage.input_tokens` 中。

**[12] `gen_ai.usage.cache_write.input_tokens`：** 该值应当包含在 `gen_ai.usage.input_tokens` 中。

**[13] `gen_ai.usage.input_tokens`：** 该值应当包含缓存 Token 以及所有模态的输入 Token。
插桩应当尽最大努力填充该值：在提供方提供总数时使用该总数，或者根据提供方 API，通过对从提供方输出中解析出的不同类型 Token 求和来获得。

当提供方同时报告计费 Token 数和模型实际消耗 Token 数时（例如 Cohere 同时暴露 `usage.billed_units` 和 `usage.tokens`），插桩应当报告计费数量，使该值与客户实际被计费的单位一致。

细分用量属性是总数和聚合计数的子集。例如，如果一个请求包含 100 个文本 Token（其中 40 个来自缓存）和 200 个图像 Token：
- `gen_ai.usage.input_tokens`：300
- `gen_ai.usage.cache_read.input_tokens`：40
- `gen_ai.usage.text.input_tokens`：100
- `gen_ai.usage.text.cache_read.input_tokens`：40
- `gen_ai.usage.image.input_tokens`：200

相同的 Token 可能会在多种类型的 Span 上被上报。参见[如何聚合 Token 用量](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-token-metrics.md#how-to-aggregate-token-usage)。

**[14] `gen_ai.usage.output_tokens`：** 该值应当包含推理 Token 以及所有模态的 Token。

当提供方同时报告计费 Token 数和模型实际消耗 Token 数时（例如 Cohere 同时暴露 `usage.billed_units` 和 `usage.tokens`），插桩应当报告计费数量，使该值与客户实际被计费的单位一致。

相同的 Token 可能会在多种类型的 Span 上被上报。参见[如何聚合 Token 用量](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-token-metrics.md#how-to-aggregate-token-usage)。

**[15] `gen_ai.usage.reasoning.output_tokens`：** 该值应当包含在 `gen_ai.usage.output_tokens` 中。

**[16] `server.address`：** 当从客户端侧观测且通过中间节点通信时，如果可用，`server.address` 应当表示位于任何中间节点（例如代理）之后的服务端地址。

**[17] `gen_ai.output.messages`：** 每条消息代表模型生成的单个输出选项/候选结果。每条消息严格对应一次生成（选项/候选结果），反之亦然——一个选项不能拆分到多条消息中，一条消息也不能包含来自多个选项的部分。

除非字段描述另有说明，否则当值可用时，插桩应当填充这些字段。

插桩可以为用户提供过滤或截断输出消息的方式。`gen_ai.response.finish_reasons` 仍与提供方返回的生成结果保持对齐，而不是与经过过滤或截断的 `gen_ai.output.messages` 值对齐。

当操作以错误结束时，仅当该操作产生了输出（包括部分流式输出）时才应当设置此属性。
插桩不应当为失败的操作合成输出内容。

> [!Warning]
> 此属性很可能包含敏感信息，包括用户/个人身份信息（PII）数据。

更多详情参见[在属性上记录内容](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md#recording-content-on-attributes)一节。

此属性必须作为符合其 [JSON schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-output-messages.json) 的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 进行记录。

**[18] `gen_ai.system_instructions`：** 仅记录所获取响应中携带的内容。所获取的响应包含系统指令、输出消息和工具定义，但不包含原始输入消息，因此此 Span 上不设置 `gen_ai.input.messages`。

此属性必须作为符合其 [JSON schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-system-instructions.json) 的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 进行记录。

**[19] `gen_ai.tool.definitions`：**

> [!WARNING]
> 此属性可能包含敏感信息。

除非字段描述另有说明，否则当值可用时，插桩应当填充这些字段。

更多详情参见[在属性上记录内容](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md#recording-content-on-attributes)一节。

此属性必须作为符合其 [JSON schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-tool-definitions.json) 的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 进行记录。

以下属性对于做出采样决策可能很重要，如果提供的话，应当**在 Span 创建时**提供：

* [`gen_ai.operation.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md)
* [`gen_ai.provider.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md)
* [`server.address`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md)
* [`server.port`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md)

---

`error.type` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `_OTHER` | 当插桩未定义自定义值时使用的回退错误值。 | ![Stable](https://img.shields.io/badge/-stable-lightgreen) |

---

`gen_ai.provider.name` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `anthropic` | [Anthropic](https://www.anthropic.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `aws.bedrock` | [AWS Bedrock](https://aws.amazon.com/bedrock) | ![Development](https://img.shields.io/badge/-development-blue) |
| `azure.ai.inference` | Azure AI Inference | ![Development](https://img.shields.io/badge/-development-blue) |
| `azure.ai.openai` | [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-services/openai/overview) | ![Development](https://img.shields.io/badge/-development-blue) |
| `cohere` | [Cohere](https://cohere.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `deepseek` | [DeepSeek](https://www.deepseek.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.gemini` | [Gemini](https://cloud.google.com/products/gemini) [20] | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.gen_ai` | 任意 Google 生成式 AI 端点 [21] | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.vertex_ai` | [Vertex AI](https://cloud.google.com/vertex-ai) [22] | ![Development](https://img.shields.io/badge/-development-blue) |
| `groq` | [Groq](https://groq.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `ibm.watsonx.ai` | [IBM Watsonx AI](https://www.ibm.com/products/watsonx-ai) | ![Development](https://img.shields.io/badge/-development-blue) |
| `mistral` | [Mistral](https://mistral.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `moonshot_ai` | [Moonshot AI](https://www.moonshot.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `ollama` | [Ollama](https://ollama.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `openai` | [OpenAI](https://openai.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `perplexity` | [Perplexity](https://www.perplexity.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `x_ai` | [xAI](https://x.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |

**[20]：** 访问 `generativelanguage.googleapis.com` 端点时使用。也称为 AI Studio API。

**[21]：** 当具体后端未知时可以使用。

**[22]：** 访问 `aiplatform.googleapis.com` 端点时使用。

---

`gen_ai.response.status` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `cancelled` | 响应生成在完成前被取消。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `completed` | 响应已成功完成生成。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `failed` | 响应生成因错误而失败。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `in_progress` | 响应仍在生成中，例如尚未完成的后台响应或流式响应。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `incomplete` | 响应在生成完成前停止，例如因为达到了 Token 限制或触发了内容过滤。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `queued` | 提供方已接受该响应请求，但生成尚未开始。 | ![Development](https://img.shields.io/badge/-development-blue) |

<a id="event-gen_aiclientfetch_responseexception"></a>

###### 事件：`gen_ai.client.fetch_response.exception`

**状态：** ![Development](https://img.shields.io/badge/-development-blue)

事件名称必须为 `gen_ai.client.fetch_response.exception`。

此事件表示导致生成式 AI 客户端获取响应操作失败的异常。

异常记录应当遵循通用的[错误记录（recording errors）](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/recording-errors.md)指南。此日志事件应当使用其 Trace 和 Span 标识符与获取响应 Span 关联。
插桩在记录此事件时应当将严重级别设置为 WARN（严重级别编号 13）。
插桩可以提供一个配置选项，用于将对应获取响应 Span 上捕获的属性填充到此事件中。

**要求级别：** [Recommended](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/signal-requirement-level.md)。

**属性：**

| 键（Key） | 稳定性 | [要求级别](https://opentelemetry.io/docs/specs/semconv/general/attribute-requirement-level/) | 值类型 | 描述 | 示例值 |
| --- | --- | --- | --- | --- | --- |
| [`exception.message`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/exception.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` [1] | string | 异常消息。[2] | `Division by zero`; `Can't convert 'int' object to str implicitly` |
| [`exception.type`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/exception.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` [3] | string | 异常的类型（如果适用，为其完全限定类名）。在支持的语言中，应当优先使用异常的动态类型而非静态类型。[4] | `java.net.ConnectException`; `OSError` |
| [`exception.stacktrace`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/exception.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Recommended` | string | 以语言运行时自然表示形式呈现的堆栈跟踪字符串。具体表示形式由各语言 SIG 确定并文档化。 | `Exception in thread "main" java.lang.RuntimeException: Test exception\n at com.example.GenerateTrace.methodB(GenerateTrace.java:13)\n at com.example.GenerateTrace.methodA(GenerateTrace.java:9)\n at com.example.GenerateTrace.main(GenerateTrace.java:5)` |

**[1] `exception.message`：** 如果未设置 `exception.type` 则为必需，否则为推荐。

**[2] `exception.message`：**

> [!WARNING]
>
> 此属性可能包含敏感信息。

**[3] `exception.type`：** 如果未设置 `exception.message` 则为必需，否则为推荐。

**[4] `exception.type`：** 如果记录的异常类型是一个对故障分类没有意义的包装器（wrapper），插桩可以改用内部异常的类型。例如，在 Go 中，当包装类型无助于对故障进行分类时，可以解包使用 `fmt.Errorf` 配合 `%w` 创建的错误。

<a id="memory"></a>

##### 记忆（Memory）

**状态：** ![Development](https://img.shields.io/badge/-development-blue)

描述记忆操作，包括记忆存储（memory store）生命周期操作和记忆记录（memory record）操作。

该 Span 应当覆盖调用方观察到的完整逻辑操作（包括自动重试），直到响应完全接收，或者操作失败或被取消。

`gen_ai.operation.name` 应当为 `create_memory_store`、`search_memory`、`create_memory`、`update_memory`、`upsert_memory`、`delete_memory` 或 `delete_memory_store` 之一。

`create_memory_store` 和 `delete_memory_store` 涵盖记忆存储的生命周期操作。
`create_memory`、`update_memory`、`upsert_memory`、`search_memory` 和 `delete_memory` 涵盖记忆记录操作。

当调用方请求创建新的记忆记录时，使用 `create_memory`。
当调用方请求修改已知的现有记忆记录时，使用 `update_memory`。
当调用方调用一个可能创建、更新或合并记忆记录的公共 API，且不由调用方选择具体执行哪一种操作时，使用 `upsert_memory`。

对于 `delete_memory`，缺少 `gen_ai.memory.record.id` 可能表示该操作意图删除指定存储中的所有记忆记录。

**Span 名称：** 必须遵循 [Span 名称通用指南](https://opentelemetry.io/docs/specs/otel/trace/api/#span)。应当为 `{gen_ai.operation.name}`。

**Span 类型（Span kind）** 应当为 `CLIENT`。

**Span 状态（Span status）** 应当遵循 [Recording Errors](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/recording-errors.md) 文档。

**要求级别：** [Recommended](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/general/signal-requirement-level.md)。

**属性：**

| 键（Key） | 稳定性 | [要求级别](https://opentelemetry.io/docs/specs/semconv/general/attribute-requirement-level/) | 值类型 | 描述 | 示例值 |
| --- | --- | --- | --- | --- | --- |
| [`gen_ai.operation.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Required` | string | 正在执行的操作名称。[1] | `chat`; `generate_content`; `realtime_inference` |
| [`error.type`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/error.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` 如果操作以错误结束。 | string | 描述操作结束时所遇错误的类别。[2] | `timeout`; `java.net.UnknownHostException`; `server_certificate_invalid`; `500` |
| [`gen_ai.memory.record.id`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Conditionally Required` [3] | string | 记忆记录的唯一标识符。 | `mem_5j66UpCpwteGg4YSxUnt7lPY` |
| [`gen_ai.memory.store.id`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Conditionally Required` 如果适用。 | string | 记忆存储的唯一标识符。[4] | `ms_abc123`; `user-preferences-store` |
| [`gen_ai.provider.name`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Conditionally Required` [5] | string | 客户端或服务端插桩识别到的生成式 AI 提供方。[6] | `openai`; `gcp.gen_ai`; `gcp.vertex_ai` |
| [`server.port`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Conditionally Required` 如果设置了 `server.address`。 | int | GenAI 服务端端口。[7] | `80`; `8080`; `443` |
| [`gen_ai.memory.record.count`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Recommended` [8] | int | 与该操作相关的记忆记录数量。[9] | `3` |
| [`server.address`](https://github.com/open-telemetry/semantic-conventions/blob/v1.45.0/docs/registry/attributes/server.md) | ![Stable](https://img.shields.io/badge/-stable-lightgreen) | `Recommended` | string | GenAI 服务端地址。[10] | `example.com`; `10.1.2.80`; `/tmp/my.sock` |
| [`gen_ai.memory.query.text`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Opt-In` | string | 用于检索记忆的搜索查询文本。[11] | `user dietary preferences`; `past flight bookings` |
| [`gen_ai.memory.records`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md) | ![Development](https://img.shields.io/badge/-development-blue) | `Opt-In` | any | 在记忆操作中存储或检索到的记忆记录。[12] | [<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"content": "User prefers dark mode",<br>&nbsp;&nbsp;&nbsp;&nbsp;"id": "mem_123",<br>&nbsp;&nbsp;&nbsp;&nbsp;"score": 0.95<br>&nbsp;&nbsp;},<br>&nbsp;&nbsp;{<br>&nbsp;&nbsp;&nbsp;&nbsp;"content": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"preference": "vegetarian meals",<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"confidence": 0.9<br>&nbsp;&nbsp;&nbsp;&nbsp;},<br>&nbsp;&nbsp;&nbsp;&nbsp;"metadata": {<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"source": "profile"<br>&nbsp;&nbsp;&nbsp;&nbsp;}<br>&nbsp;&nbsp;}<br>] |

**[1] `gen_ai.operation.name`：** 如果预定义值之一适用，但特定系统使用了不同的名称，建议在针对该特定 GenAI 系统的语义规范中对其进行文档记录，并在插桩中使用该系统特定的名称。如果未记录不同名称，插桩库应当使用适用的预定义值。

**[2] `error.type`：** `error.type` 应当与生成式 AI 提供方或客户端库返回的错误码、所发生异常的规范名称，或其他低基数错误标识符相匹配。
插桩应当在文档中列明所上报的错误类型。

**[3] `gen_ai.memory.record.id`：** 当操作针对特定的记忆记录时设置。

**[4] `gen_ai.memory.store.id`：** 针对单个组件的语义规范应当文档化 `gen_ai.memory.store.id` 在该实现中所映射的对象。

**[5] `gen_ai.provider.name`：** 如果该操作由具名的外部 GenAI 提供方或服务处理，则设置。

**[6] `gen_ai.provider.name`：** 针对单个 GenAI 操作的语义规范应当在上下文不明确时，澄清适用哪些类型的提供方（例如推理、嵌入、检索、记忆、托管智能体提供方）。

该属性应当基于插桩所掌握的最佳信息进行设置，并且可能与实际的上游提供方不同。例如，客户端 SDK 可能配置为指向某个代理或托管平台，而该平台会透明地将请求中继至另一个提供方。

`gen_ai.provider.name` 属性充当鉴别器，用于在 GenAI 语义规范中标识特定于该提供方的 GenAI 遥测格式风格。
其设置应当与提供方特定的属性和信号保持一致。
例如，与 AWS Bedrock 相关的 GenAI Span、指标和事件应当将 `gen_ai.provider.name` 设置为 `aws.bedrock`，并包含适用的 `aws.bedrock.*` 属性，且预期不包含 `openai.*` 属性。

**[7] `server.port`：** 当从客户端侧观测且通过中间节点通信时，如果可用，`server.port` 应当表示位于任何中间节点（例如代理）之后的服务端端口。

**[8] `gen_ai.memory.record.count`：** 如果操作涉及记忆记录且数量可用。

**[9] `gen_ai.memory.record.count`：** 对于 `search_memory` 操作，这是该操作返回的记忆记录数量。对于 `create_memory` 操作，这是该操作尝试创建的记忆记录数量。对于 `update_memory` 操作，这是该操作尝试修改的记忆记录数量。对于 `upsert_memory` 操作，这是该操作尝试创建或更新的记忆记录数量。对于 `delete_memory` 操作，这是该操作尝试删除的记忆记录数量。

**[10] `server.address`：** 当从客户端侧观测且通过中间节点通信时，如果可用，`server.address` 应当表示位于任何中间节点（例如代理）之后的服务端地址。

**[11] `gen_ai.memory.query.text`：** 插桩默认不应当捕获此属性。捕获应当由用户通过[内容捕获配置](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md#content-capture-configuration)显式选择启用（opt-in）来控制。

> [!Warning]
> 此属性可能包含敏感信息。

**[12] `gen_ai.memory.records`：** 插桩默认不应当捕获此属性。捕获应当由用户通过[内容捕获配置](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md#content-capture-configuration)显式选择启用（opt-in）来控制。

除非字段描述另有说明，否则当值可用时，插桩应当填充这些字段。

> [!Warning]
> 此属性可能包含敏感信息，包括用户/个人身份信息（PII）数据。

更多详情参见[在属性上记录内容](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-spans.md#recording-content-on-attributes)一节。

此属性必须作为符合其 [JSON schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-memory-records.json) 的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 进行记录。

---

`error.type` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `_OTHER` | 当插桩未定义自定义值时使用的回退错误值。 | ![Stable](https://img.shields.io/badge/-stable-lightgreen) |

---

`gen_ai.operation.name` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `chat` | 聊天补全操作，例如 [OpenAI Chat API](https://platform.openai.com/docs/api-reference/chat) | ![Development](https://img.shields.io/badge/-development-blue) |
| `create_agent` | 创建 GenAI 智能体 | ![Development](https://img.shields.io/badge/-development-blue) |
| `create_memory` | 创建新的记忆记录 | ![Development](https://img.shields.io/badge/-development-blue) |
| `create_memory_store` | 创建或初始化记忆存储 | ![Development](https://img.shields.io/badge/-development-blue) |
| `delete_memory` | 删除记忆记录 | ![Development](https://img.shields.io/badge/-development-blue) |
| `delete_memory_store` | 删除或取消置备记忆存储 | ![Development](https://img.shields.io/badge/-development-blue) |
| `embeddings` | 嵌入操作，例如 [OpenAI Create embeddings API](https://platform.openai.com/docs/api-reference/embeddings/create) | ![Development](https://img.shields.io/badge/-development-blue) |
| `execute_tool` | 执行工具 | ![Development](https://img.shields.io/badge/-development-blue) |
| `fetch_response` | 按标识符获取先前生成的模型响应而不执行推理，例如 [OpenAI Get a model response](https://platform.openai.com/docs/api-reference/responses/get) | ![Development](https://img.shields.io/badge/-development-blue) |
| `generate_content` | 多模态内容生成操作，例如 [Gemini Generate Content](https://ai.google.dev/api/generate-content) | ![Development](https://img.shields.io/badge/-development-blue) |
| `invoke_agent` | 调用 GenAI 智能体 | ![Development](https://img.shields.io/badge/-development-blue) |
| `invoke_runner` | 调用本身既非智能体也非工作流的框架运行器（runner） | ![Development](https://img.shields.io/badge/-development-blue) |
| `invoke_workflow` | 调用 GenAI 工作流 | ![Development](https://img.shields.io/badge/-development-blue) |
| `plan` | 智能体规划或任务分解阶段 | ![Development](https://img.shields.io/badge/-development-blue) |
| `realtime_inference` | 实时双向流式会话中的服务端模型生成，例如 [OpenAI Realtime](https://platform.openai.com/docs/guides/realtime) 或 [Gemini Live](https://ai.google.dev/gemini-api/docs/live)。 | ![Development](https://img.shields.io/badge/-development-blue) |
| `retrieval` | 执行返回与查询相关文档的检索流水线 [13] | ![Development](https://img.shields.io/badge/-development-blue) |
| `search_memory` | 从记忆存储中搜索/查询记忆 | ![Development](https://img.shields.io/badge/-development-blue) |
| `text_completion` | 文本补全操作，例如 [OpenAI Completions API (Legacy)](https://platform.openai.com/docs/api-reference/completions) | ![Development](https://img.shields.io/badge/-development-blue) |
| `update_memory` | 更新现有记忆记录 | ![Development](https://img.shields.io/badge/-development-blue) |
| `upsert_memory` | 创建或更新记忆记录，不由调用方选择具体操作 | ![Development](https://img.shields.io/badge/-development-blue) |
| `user_speech` | 描述记录用户语音输入的过程。 | ![Development](https://img.shields.io/badge/-development-blue) |

**[13]：** 示例包括 LangChain、LlamaIndex 和 Haystack 检索器。
检索流水线通常会组合其他操作，例如嵌入、数据库查询、网络搜索或重排序（reranking）。这些操作应当按照各自的规范进行上报。

---

`gen_ai.provider.name` 的预定义值如下。如果其中某一项适用，则必须使用对应的值；否则，可以使用自定义值。

| 值 | 描述 | 稳定性 |
| --- | --- | --- |
| `anthropic` | [Anthropic](https://www.anthropic.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `aws.bedrock` | [AWS Bedrock](https://aws.amazon.com/bedrock) | ![Development](https://img.shields.io/badge/-development-blue) |
| `azure.ai.inference` | Azure AI Inference | ![Development](https://img.shields.io/badge/-development-blue) |
| `azure.ai.openai` | [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-services/openai/overview) | ![Development](https://img.shields.io/badge/-development-blue) |
| `cohere` | [Cohere](https://cohere.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `deepseek` | [DeepSeek](https://www.deepseek.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.gemini` | [Gemini](https://cloud.google.com/products/gemini) [14] | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.gen_ai` | 任意 Google 生成式 AI 端点 [15] | ![Development](https://img.shields.io/badge/-development-blue) |
| `gcp.vertex_ai` | [Vertex AI](https://cloud.google.com/vertex-ai) [16] | ![Development](https://img.shields.io/badge/-development-blue) |
| `groq` | [Groq](https://groq.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `ibm.watsonx.ai` | [IBM Watsonx AI](https://www.ibm.com/products/watsonx-ai) | ![Development](https://img.shields.io/badge/-development-blue) |
| `mistral` | [Mistral](https://mistral.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `moonshot_ai` | [Moonshot AI](https://www.moonshot.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `ollama` | [Ollama](https://ollama.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `openai` | [OpenAI](https://openai.com/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `perplexity` | [Perplexity](https://www.perplexity.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |
| `x_ai` | [xAI](https://x.ai/) | ![Development](https://img.shields.io/badge/-development-blue) |

**[14]：** 访问 `generativelanguage.googleapis.com` 端点时使用。也称为 AI Studio API。

**[15]：** 当具体后端未知时可以使用。

**[16]：** 访问 `aiplatform.googleapis.com` 端点时使用。

<a id="execute-tool-span"></a>

##### 工具执行 Span（Execute tool span）

工具执行 Span、事件和指标规范定义在 [Execute Tool](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/execute-tool.md) 中。

<a id="capturing-instructions-inputs-and-outputs"></a>

#### 捕获指令、输入和输出（Capturing instructions, inputs, and outputs）

<a id="full-buffered-content"></a>

##### 完整（缓冲）内容（Full (buffered) content）

模型指令、用户消息和模型输出被视为敏感信息，且通常体积较大。

由于存储成本高昂、合规与监管要求，或者需要对运维数据和用户数据实施不同的访问控制模型，在遥测数据中记录大体积或敏感内容可能会带来问题。

OpenTelemetry 插桩默认不应当捕获这些内容，但应当提供一个选项供用户显式选择启用（opt in）。

应用开发者应当根据应用需求和成熟度选择合适的使用模式：

1. [默认] 不记录指令、输入或输出。
2. 使用相应属性（`gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages`）在 GenAI Span 上记录指令、输入和输出。

   这种方法最适用于遥测数据量可控，且不适用隐私法规或遥测存储本身符合相关法规的场景，例如预生产环境。

   更多详情参见[在属性上记录内容](#recording-content-on-attributes)一节。
3. 将内容存储在外部，并在 Span 上记录引用。

   在关注遥测数据量或需要安全处理敏感数据的生产环境中，推荐使用此模式。使用外部存储可以实现独立的访问控制。

   更多详情参见[将内容上传至外部存储](#uploading-content-to-external-storage)一节。

<a id="recording-content-on-attributes"></a>

###### 在属性上记录内容（Recording content on attributes）

在 `gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages`、`gen_ai.tool.definitions`、`gen_ai.tool.call.arguments`、`gen_ai.tool.call.result`、`gen_ai.retrieval.documents`、`gen_ai.memory.records` 和 `gen_ai.prompt.variables` 属性中捕获的内容很可能体积较大。

这些内容可能包含媒体数据，即便以文本形式存在，其大小也可能超过可观测性后端对遥测信封（telemetry envelope）或属性值的限制。

输入和输出属性遵循在[输入 JSON Schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-input-messages.json) 和[输出 JSON Schema](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-output-messages.json) 中正式定义的通用结构。另请参阅其在 [Python 代码](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/non-normative/models.py) 中的表示。

这些属性必须作为符合其 JSON Schema 的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 值进行记录。除非字段描述另有说明，否则当值可用时，插桩应当填充这些字段。

JSON Schema 描述的是这些属性值在 OpenTelemetry 数据模型中的结构，而不是导出格式或编码方式。插桩不应当将这些值序列化为 JSON 字符串。插桩应当以 JSON Schema 为参考，使用特定于语言的 [AnyValue](https://opentelemetry.io/docs/specs/otel/common/#anyvalue) 类型对值进行建模（OTLP 导出器会将其转换为 [`AnyValue` proto](https://github.com/open-telemetry/opentelemetry-proto/blob/v1.11.1/opentelemetry/proto/common/v1/common.proto#L25-L53)），并按如下方式映射 JSON Schema 类型：

| JSON Schema | AnyValue |
|---|---|
| `object` | map |
| `array` | array |
| `string` | string，或者对于 `"format": "binary"` 为字节数组（byte array） |
| `integer`, `number`, `boolean` | int, double, bool |
| `null`（不推荐用于已知属性，见下文） | 空值（empty value） |

插桩应当省略没有值的属性，而不是将其设为 `null`。当插桩认为用户提供的对象（例如工具调用参数）中的 `null` 属性值具有意义时，可以保留它们。插桩应当保留数组中的 `null` 元素。

消费者不应当依赖对 `null` 和缺失属性的区分。

插桩可以提供一个配置选项，允许截断某些属性（例如单条消息的内容），同时保留 JSON 结构。

###### 未文档化的类型（Undocumented types）

针对单个提供方的语义规范应当对其支持的自定义消息片段（message parts）、工具定义以及服务端工具调用和响应进行文档化，并以 `gen_ai.provider.name` 作为 `type` 的前缀（例如 `anthropic.search_result`）。

语义规范未文档化的消息片段、工具定义以及服务端工具调用和响应，应当在记录时将 `type` 设为 `_OTHER`，并将 `type_original` 设为提供方在线路传输（on the wire）中用于区分该片段的值；如果没有此类值可用，则设为该对象类型的完全限定名。它们的其他字段不提供稳定性保证。

###### 内容捕获配置（Content capture configuration）

捕获模型指令、提示词、补全结果、工具定义、检索查询、提示词模板变量和记忆记录需要由用户显式选择启用（opt-in）。
支持内容捕获的插桩必须提供一个配置选项，用于控制是否捕获内容以及哪些遥测信号接收这些内容。

内容捕获配置控制以下属性及其在 Span 和事件上的表示：

- [`gen_ai.input.messages`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-input-messages)
- [`gen_ai.output.messages`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-output-messages)
- [`gen_ai.system_instructions`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-system-instructions)
- [`gen_ai.tool.definitions`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-tool-definitions)
- [`gen_ai.tool.call.arguments`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-tool-call-arguments)
- [`gen_ai.tool.call.result`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-tool-call-result)
- [`gen_ai.retrieval.query.text`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-retrieval-query-text)
- [`gen_ai.prompt.variables`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-prompt-variables)
- [`gen_ai.memory.query.text`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-memory-query-text)
- [`gen_ai.memory.records`](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/registry/attributes/gen-ai.md#gen-ai-memory-records)

除非某信号的规范引用了某个内容属性，或明确允许从另一个信号复制该属性，否则不得在该信号上上报该内容属性。
例如，[GenAI 客户端操作异常事件](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/gen-ai-exceptions.md#generative-ai-client-operation-exception)在如此配置时可以包含在对应 Span 上捕获的属性。
无论哪种情况，内容捕获配置都必须在目标信号上启用内容捕获。

如果此配置通过环境变量提供，该环境变量必须命名为 `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`。

该配置必须支持以下值：

| 值 | 行为 |
| --- | --- |
| `NO_CONTENT` | 不在 Span 或事件上捕获内容。（默认） |
| `SPAN_ONLY` | 仅在 Span 上捕获内容。 |
| `EVENT_ONLY` | 仅在事件上捕获内容。 |
| `SPAN_AND_EVENT` | 同时在 Span 和事件上捕获内容。 |

环境变量的值应当以不区分大小写的方式解析。

如果提供了无法识别或无效的值，插桩应当默认采用 `NO_CONTENT`。

<a id="uploading-content-to-external-storage"></a>

###### 将内容上传至外部存储（Uploading content to external storage）

插桩可以支持用户定义的进程内钩子（hook）来处理内容上传。
启用内容上传和发送外部引用应当独立于控制直接在遥测信号上记录 `gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages` 和 `gen_ai.tool.definitions` 的选择启用（opt-in）标志，并需要显式启用。

如果支持并显式配置了此类钩子，无论 Span 的采样决策如何，插桩都应当调用该钩子并传入以下参数：

- 使用本规范中定义的结构表示的[指令](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-system-instructions.json)、[输入](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-input-messages.json)、[输出](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-output-messages.json)和[工具定义](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/model/gen-ai/gen-ai-tool-definitions.json)对象；
- Span 实例。

该钩子应当接收到与插桩原本会记录在这些属性中相同的指令、输入、输出和工具定义。

钩子实现应当能够丰富和修改所提供的 Span、指令、消息和工具定义对象。

如果插桩同时也被配置为记录 `gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages` 和 `gen_ai.tool.definitions` 属性，则应当在调用钩子之后再执行记录，并且应当记录钩子实现中可能已修改后的值。

钩子 API 应当是通用的。应用或发行版（distro）负责钩子的具体实现，包括：

- 以同步或异步方式执行上传过程，
- 在 Span 上记录指向已上传内容的引用，
- 以其他方式处理内容。

当钩子在外部处理内容时，应当使用 `gen_ai.system_instructions_ref`、`gen_ai.input.messages_ref`、`gen_ai.output.messages_ref` 或 `gen_ai.tool.definitions_ref`。本规范不规定 URI 方案、对象布局、序列化格式、保留策略或访问机制。

实现可以使用基于内容派生的标识符来对重复内容（例如系统指令或工具定义）进行去重。

应用或 OpenTelemetry 发行版也可以在遥测处理流水线中（进程内或通过 Collector）基于 `gen_ai.system_instructions`、`gen_ai.input.messages`、`gen_ai.output.messages` 和 `gen_ai.tool.definitions` 属性实现内容上传。考虑到潜在的数据量，建议相应地调整 OpenTelemetry SDK 流水线中的批处理和导出设置。

###### 内容上传配置（Content upload configuration）

通过完成钩子（completion hook）支持内容上传的插桩应当支持以下标准配置选项：

- **内容钩子（Content hook）**：指定操作完成时要调用的限定方法或组件名称。
  - 环境变量：`OTEL_INSTRUMENTATION_GENAI_CONTENT_HOOK`（例如 `upload`）。
- **上传基础路径（Upload base path）**：指定已上传提示词和响应内容的目标路径或 URI。
  它可以是本地文件系统目录（例如 `/var/log/genai/prompts`）或云存储 URI（例如 `s3://my-bucket/prompts`、`gs://my-bucket/prompts`、`az://my-container/prompts`）。
  - 环境变量：`OTEL_INSTRUMENTATION_GENAI_UPLOAD_BASE_PATH`
- **上传格式（Upload format）**：指定已上传内容的数据序列化格式。支持的值必须包括 `json` 和 `jsonl`。默认为 `json`。
  - 环境变量：`OTEL_INSTRUMENTATION_GENAI_UPLOAD_FORMAT`
- **上传最大队列大小（Upload maximum queue size）**：指定在丢弃或限流之前，后台上传处理中可排队的最大并发上传数。默认为 `20`。
  - 环境变量：`OTEL_INSTRUMENTATION_GENAI_UPLOAD_MAX_QUEUE_SIZE`

参阅 [LLM 调用示例](https://github.com/open-telemetry/semantic-conventions-genai/blob/ab8dae5c9d92dc49a6d386cb08a02966fc4b073f/docs/gen-ai/non-normative/examples-llm-calls.md)。

<a id="streaming-chunks"></a>

##### 流式数据块（Streaming chunks）

TODO

[DocumentStatus]: https://opentelemetry.io/docs/specs/otel/document-status
