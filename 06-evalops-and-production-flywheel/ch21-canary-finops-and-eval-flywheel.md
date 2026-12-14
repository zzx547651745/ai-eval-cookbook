# 第 21 章｜灰度发布保护、FinOps 成本治理与 Badcase 回流飞轮

> **所属模块**：第六阶段 · EvalOps 工程化与生产闭环（`06-evalops-and-production-flywheel`）
> **贯穿主线**：为电商售后订单助理补齐线上最后三道护城河——语义熔断降级、路由缓存降本、异常 Trace 自动回流黄金集
> **预计学习时长**：40–50 分钟（含 10 分钟熔断、成本路由与飞轮回流实战）
> **前置要求**：已阅读 [Ch 19 · CI/CD 回归门禁](./ch19-ci-cd-and-regression-gates.md) 与 [Ch 20 · 生产全链路观测](./ch20-production-observability-and-monitoring.md)
> **配套代码与模板**：[`21_circuit_breaker_and_flywheel.py`](./21_circuit_breaker_and_flywheel.py) ｜ [`templates/finops_cost_estimator.py`](../templates/finops_cost_estimator.py)

---

## 本章学习目标

学完本章后，你将能够：

1. **设计 AI 专属语义熔断与 Fallback 降级链**：不再只盯着 HTTP 5xx 熔断，而是针对滑窗 JSON 解析失败率、TTFT 暴涨与预算超限自动切换备模/缓存，并在冷却后探测恢复。
2. **用非劣效检验指导 FinOps 降本**：结合 **FrugalGPT / RouteLLM** 动态路由与 Prompt Caching 前缀缓存，在不击穿质量底线的前提下把单位任务成本压低 50%–75%。
3. **闭环 Eval Flywheel（持续评测飞轮）**：将线上尾部采样捕获的低分/异常 Trace 经脱敏与防泄漏骨架查重后，增量回流为下一版黄金集并固化进 CI 门禁。

---

## 21.1 渐进发布与 AI 专属语义熔断降级链

传统微服务熔断只看 HTTP 5xx 或连接超时，但在 AI 生产系统中，上游模型往往返回 `200 OK` 却大面积输出损坏 JSON 或延迟暴涨至 5 秒以上。因此生产级保护需要：
1. **Shadow → Canary 粘性灰度**：先跑暗流量校验延迟与结构合规率，再按 `user_id / session_id` 粘性放量（1% → 10% → 50% → 100%），并预演不可变 Artifact Bundle 秒级回滚（业务阈值示例：MTTR `< 5 min`）；
2. **AI 语义熔断状态机（CLOSED → OPEN → HALF-OPEN）**：监控滑动窗口内的首次协议失败率与 TTFT 超限比例，一旦越线立即切流至 **三级 Fallback 降级链**（异构备用模型 → 语义缓存命中 → 安全静态兜底/转人工）。

<p align="center">
  <img src="./assets/ch21/fig_21_1_circuit_breaker_and_flywheel.svg" alt="图 21-1：AI 语义熔断降级链、FinOps 成本路由与 Eval Flywheel 闭环" />
</p>

<div align="center">

*图 21-1：生产保护、成本治理与持续进化三联环——熔断兜底止损、路由缓存降本、异常 Trace 脱敏防泄漏回流驱动黄金集持续生长。*

</div>

---

## 21.2 FinOps 成本治理：动态路由、前缀缓存与非劣效验证

根据 **FrugalGPT**（[中文译注](../references/04-safety-guardrails-and-cost/32-FrugalGPT-降本增效的大模型级联与调用框架.md)）与 **RouteLLM**（[中文译注](../references/04-safety-guardrails-and-cost/33-RouteLLM-基于偏好数据的LLM动态路由学习.md)）的研究与工业实践，绝大多数业务流量呈明显的二八分布（约 70% 为常规查单/政策问答，30% 为复杂多步退改）：
- **难度路由（Routing）**：将简单请求分流至低成本轻量模型，仅把复杂多步或高危请求路由给旗舰模型；
- **前缀缓存（Prompt Caching）**：固定 System Prompt 与工具 Schema 前缀位置，避免动态时间戳插在开头破坏缓存，使系统前缀输入成本降至 0.25x；
- **预算硬上限**：为每个 Agent 强制设置 `max_steps` 与单 Trace Token 上限，防范死循环一夜烧干预算；
- **统计学护航**：任何降本切模方案上线前，必须用 Ch 03 的 **非劣效检验（Non-inferiority Test）** 验证质量差值的 95% 置信区间下界未突破业务容忍红线（示例 `Δ = -3.0pp`）。

---

## 21.3 终极闭环：Eval Flywheel 增量回流与防泄漏检查

线上观测捕获的新型失败（例如新上线的“海外仓预售定金退款”“以旧换新抵扣券恢复”）是黄金集最宝贵的源头活水。自动化回流流水线必须经过 **4 道闸门**：
1. **边缘 PII 脱敏**（抹除手机号/身份证等隐私）；
2. **骨架去重与防泄漏过滤**（与现有 `golden_support_v1.jsonl` 比对归一化骨架与 `family_id`，拒绝重复刷屏污染 Holdout）；
3. **进入 `dev` / 待审候选池**：由领域专家人工确认标准答案与期望终态；
4. **晋升进 Ch 19 CI 回归集**：确保线上踩过的每一个坑，未来永不二次复发。

---

## 21.4 动手实战：运行 `21_circuit_breaker_and_flywheel.py`

### 运行命令

```bash
# 运行语义熔断 + FinOps 路由非劣效 + 线上 Badcase 增量回流三联实验
python 06-evalops-and-production-flywheel/21_circuit_breaker_and_flywheel.py

# 顺便体验开箱即用的单位任务成本估算模板
python templates/finops_cost_estimator.py
```

### 实际运行输出示例

```text
==========================================================================================
Ch 21 实验报告：语义熔断降级链 + FinOps 成本路由 + Eval Flywheel 增量回流
==========================================================================================

[Part A · AI 专属语义熔断与 Fallback 降级演练]
------------------------------------------------------------------------------------------
  Req#1 (schema_ok=True, ttft=720ms) -> 路由: PRIMARY_MODEL          | 状态: CLOSED (滑窗失败率 0%)
  Req#2 (schema_ok=True, ttft=810ms) -> 路由: PRIMARY_MODEL          | 状态: CLOSED (滑窗失败率 0%)
  Req#3 (schema_ok=True, ttft=790ms) -> 路由: PRIMARY_MODEL          | 状态: CLOSED (滑窗失败率 0%)
  Req#4 (schema_ok=False, ttft=900ms) -> 路由: FALLBACK_BACKUP_MODEL  | 状态: TRIP -> OPEN (滑窗语义失败率 25% >= 25%)
  Req#5 (schema_ok=False, ttft=3200ms) -> 路由: FALLBACK_BACKUP_MODEL  | 状态: OPEN (主模型已熔断，切流异构备模/缓存)
  Req#6 (schema_ok=True, ttft=750ms) -> 路由: FALLBACK_BACKUP_MODEL  | 状态: OPEN (主模型已熔断，切流异构备模/缓存)
  冷却窗探测 -> HALF_OPEN -> CLOSED (探测恢复成功，切回主模型)

[Part B · FinOps 成本治理：难度路由 + Prompt Caching（N=120 混合流量）]
------------------------------------------------------------------------------------------
  全量旗舰无缓存成本 : $0.9240  | 质量通过率: 93.3%
  路由+前缀缓存成本  : $0.2325  | 质量通过率: 92.5% (成本直降 74.8%)
  非劣效检验 (Δ=-3pp): 差值 -0.8% (95% CI: [-2.5%, +0.0%]) -> ✅ 通过非劣效（可放心降本上线）

[Part C · Eval Flywheel 线上 Badcase 脱敏、防泄漏过滤与增量回流]
------------------------------------------------------------------------------------------
  输入线上异常 Trace : 3 条 | 去重防泄漏跳过 : 1 条 | 准入回流候选 : 2 条
    - 跳过: prod-901 (与现有黄金集骨架重复，防泄漏跳过)
    + 回流: CS-FLY-002 [policy_gap] (pii_scrubbed=True) -> "海外仓预售尾款取消后定金怎么退？联系我 138****0000"
    + 回流: CS-FLY-003 [multi_rule_edge] (pii_scrubbed=True) -> "以旧换新抵扣券退货后能恢复原有效期吗？订单 ORD-9988"
==========================================================================================
```

---

## 21.5 全书收官与毕业闭环项目预告

至此，你已完整学完六大模块全部 21 章。请立即前往 [`capstone-closed-loop/`](../capstone-closed-loop/README.md)，运行一键通关闭环脚本 `run_capstone_flywheel.py`，亲手把整套方法论串成一条完整运转的电商售后质量保障飞轮！
