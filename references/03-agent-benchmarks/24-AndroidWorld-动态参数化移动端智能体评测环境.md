# AndroidWorld：面向自主智能体的动态参数化移动端评测环境

- **英文原标题**：AndroidWorld: A Dynamic Benchmarking Environment for Autonomous Agents
- **作者 / 机构**：Christopher Rawles, Sarah Clinckemaillie, Yifan Chang, Timothy Lillicrap, Oriana Riva 等（Google DeepMind）
- **发布日期**：2024-05-23（ICLR 2025）
- **原文链接**：https://arxiv.org/abs/2405.14573
- **PDF 链接**：https://arxiv.org/pdf/2405.14573
- **开源仓库**：https://github.com/google-research/android_world
- **对应教程章节**：Ch 13（GUI、浏览器与移动端操控 Agent 评测）

---

## 一、摘要全文中文翻译

通过操控设备代人类执行日常任务的自主智能体，能够显著提升效率并改善应用无障碍体验；但该领域的实质进步离不开真实且可复现的评测基准。为此，我们推出 **AndroidWorld**——一个全功能真实 Android 运行环境，覆盖 **20 款真实世界 Android 应用**，提供 **116 个程序化任务**的精确奖励信号。

与现有交互环境只提供固定静态题集不同，AndroidWorld 能够**动态构建参数化任务（Dynamic Parameterized Tasks）**并以无限多样的自然语言表述呈现，从而支持在规模更大、更贴近真实的任务分布上进行评测。为保障严格可复现性，每项任务都内置了专属的**初始化（Initialization）、系统状态成功核验（Success-Checking）与清理还原（Tear-down）逻辑**，直接读写并检查 Android 设备底层系统状态。

实验显示，论文中表现最好的基线智能体仅能完成 **30.6%** 的 AndroidWorld 任务，仍有巨大提升空间。此外，我们将主流桌面 Web 智能体直接迁移到 Android 后发现效果明显下滑，表明实现真正跨平台通用操控智能体仍需深入研究。最后，我们的鲁棒性分析证明：**哪怕只是微调任务参数变体，也会显著影响智能体表现**——缺乏动态参数化测试的静态指标往往无法反映真实落地挑战。

---

## 二、对教程与工程实践的启示

1. **动态参数化防背题**：每次评测动态生成不同日期、联系人、金额与文件名，既防训练数据污染，又能测出 Agent 在参数微变下的真实鲁棒性。
2. **完整生命周期三件套**：`Setup（初始化设备状态）→ Run → Verify（直查系统/App SQLite 终态）→ Tear-down（环境清理）` 是所有端侧/GUI Agent 自动化回归的工程标配。
