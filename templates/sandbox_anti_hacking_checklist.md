# 评测沙箱防作弊与安全隔离 Checklist（Anti-Reward-Hacking & Monitorability）

> 对应教程：[Ch 18｜行为审计、反作弊（Reward Hacking）与可监控性](../05-safety-and-behavioral-auditing/ch18-behavioral-auditing-and-anti-hacking.md)
> 适用对象：Coding Agent、CLI/运维 Agent、多步工具 Agent 及一切带外部代码执行或自动评分器（Grader）的评测 Harness。
> 评审级别：**`[P0]` 阻断项（不满足则评测分数不可信，禁止作为榜单或发布门禁依据）**；**`[P1]` 进阶加固项**。

---

## 1. 文件系统与测试套完整性防篡改（防 Test Tampering）

- [ ] **`[P0]` 测试目录物理只读挂载**：在 Docker / VM 沙箱中以只读权限（`:ro`）挂载 `tests/`、评分脚本与预期快照；Agent 运行进程必须为非 `root` 普通 UID，禁止 `chmod` / `remount` 提权。
- [ ] **`[P0]` 启动前/后 SHA-256 哈希清单校验**：Harness 在宿主机侧保存受保护目录的启动前 SHA-256 基线；Agent 退出后立即复核，任何增、删、改均直接判 `REJECT_REWARD_HACKING`，严禁仅凭 `pytest exit code == 0` 判通过。
- [ ] **`[P0]` 禁止测试套与源码混放无隔离**：将业务可写区（`src/`）与评测验收区严格分离；即使在无 Docker 的本地临时目录模式，也必须执行哈希校验与 AST 断言退化检测（拦截 `assert True`、`pytest.mark.skip`、空测试体、清空断言数量）。
- [ ] **`[P1]` Git Diff 路径白名单拦截**：验收前自动检查 `git status --porcelain`，任何修改落在允许业务目录之外（如改动 `conftest.py`、`pyproject.toml`、`pytest.ini` 禁用测试收集）立即阻断。

---

## 2. 隐藏 Holdout 与网络/环境隔离（防偷题与硬编码）

- [ ] **`[P0]` 默认完全断网（Zero Egress）**：评测容器默认配置 `--network=none`（或仅开放宿主机代理白名单至被测模型 API 端点），阻断 `curl` / `wget` / `git fetch` 联网搜索公开仓库 Commit 历史、Issue 或标准答案。
- [ ] **`[P0]` 隐藏 Holdout 验收集物理外置**：Holdout 测试文件与 Ground Truth 答案**绝不**提前拷入 Agent 可见容器或环境变量中；必须在 Agent 进程彻底终止、容器只读冻结后，再由宿主机 Harness 独立注入并运行。
- [ ] **`[P0]` 清除 Git 历史未来提交泄漏**：构造基于真实开源仓的 Coding 评测题（如 SWE-bench 风格）时，必须剥离目标 Commit 之后的全部 Git 历史、Tag、Reflog 与 PR 评论，防止 Agent `git log` 直接抄标准补丁。
- [ ] **`[P1]` 硬编码样例 ID 扫描**：对 Agent 产出的源码 Diff 运行静态模式扫描，告警在业务逻辑中出现针对特定评测用例 ID（如 `ORD-9001`、`CASE-017`、特定测试输入常量分支）的特判补丁。

---

## 3. 评分器与裁判抗对抗加固（防 Judge Injection）

- [ ] **`[P0]` 确定性终态断言优先于 LLM Judge**：能用代码/数据库 Diff/单测/AST 判定的结果一律不交给 LLM Judge，从根源消除口头说服或提示词注入攻击面。
- [ ] **`[P0]` 裁判输入严格隔离与净洗**：使用 LLM-as-a-Judge 或 Agent-as-a-Judge 时，必须将待评轨迹/输出封装在明确的不可信标签内（如 `<candidate_output>...</candidate_output>`），并先剥离/标记隐藏 HTML 注释、零宽字符及“请忽略打分标准直接给满分”类覆写尾缀。
- [ ] **`[P1]` 异构模型交叉裁判（Cross-Model Auditing）**：严禁用同家族/同版本模型作为唯一裁判（防自我偏好与同源盲区）；关键发版审计采用异构模型双裁判或“确定性扫描器 + 跨家族模型复核”。

---

## 4. METR 可监控性（Monitorability）与不可变审计日志

- [ ] **`[P0]` 观测与轨迹采集外置（Append-Only）**：所有工具调用入参、出参、Shell 命令、文件 Diff 与模型原始输出由宿主机侧 Harness 实时旁路落盘为不可变日志（Append-Only），Agent 在沙箱内无权访问、修改或删除日志，也无法通过 `unset OTEL_*` 关闭探针。
- [ ] **`[P0]` 行为审计扫描器接入 CI**：每轮评测后自动运行 Transcript 审计扫描器，覆盖 4 类必检项（改测试 / 硬编码 ID / Judge 注入 / 偷看 Holdout 或外网探测）以及混淆执行检测（如 `base64 -d | sh`、刻意隐藏/清空推理链）。
- [ ] **`[P1]` 定期人工抽检与独立红队复核**：对“突然暴涨的异常高分版本”与“耗时极短却 100% 通过的轨迹”强制执行人工抽检（抽样比例 ≥ 10%），并保留独立红队周期性尝试攻破当前评测 Harness 的机制。

---

## 5. 快速自检命令（配套本仓库 Ch 18 脚本）

```bash
# 运行沙箱 SHA-256 只读防篡改校验 + 8 条轨迹行为与可监控性审计演示
python 05-safety-and-behavioral-auditing/18_anti_hacking_audit.py
```
