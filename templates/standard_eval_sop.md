# 标准 AI 评测执行 SOP（6 步闭环模板）

适用于任何大模型应用、RAG 或多步 Agent 的系统化评测立项与回归验收：

1. **Step 1 · 明确范围与基准（Spec & Baseline）**
   - 明确被测对象（SUT）版本指纹（`Artifact Bundle`：Prompt + Model + 超参 + Tool Schema + Retriever 配置）；
   - 区分本次属于 **Capability Eval（拉上限）** 还是 **Regression Eval（守底线）**，设定可量化通过基线。
2. **Step 2 · 设计分层指标与评分器（Metrics & Graders）**
   - 优先使用确定性代码/状态断言（Schema、AST、DB 终态、单元测试）；
   - 开放语义维度使用原子化 Rubric + 二分类 Pass/Fail + Critique Judge，并在 ≥ 50 条人工金标上验证校准（TPR / TNR ≥ 85%）。
3. **Step 3 · 构建数据集与沙箱（Dataset & Sandbox）**
   - 从真实 Badcase 的 Error Analysis（Open/Axial Coding）起家，按正常 / 边界 / 拒答 / 对抗安全配比；
   - 严格隔离 `dev / val / holdout` 三份切分，有状态 Agent 每次运行重置干净环境快照。
4. **Step 4 · 通过 Harness 标准化执行（Execution）**
   - 控制单变量变更；关键任务跑多次独立 Trial（如 $k=3$ 或 $k=5$），完整录制 Transcript 与 Outcome。
5. **Step 5 · 统计学检验与错误归因（Stats & Error Analysis）**
   - 汇报 95% 置信区间、配对显著性检验 p-value 与 `pass^k`，人工抽读失败轨迹归类根因（检索 / 规划 / 工具 / 生成 / 评分器误判）。
6. **Step 6 · 固化 CI 门禁与线上回流（Gate & Flywheel）**
   - 将已攻克核心用例晋升至回归集接入 CI/CD；线上异常/低分 Trace 脱敏审核后持续回流迭代黄金集。
