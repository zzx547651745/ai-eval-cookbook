# AppWorld：面向交互式代码智能体的应用与人物可控世界基准

- **英文原标题**：AppWorld: A Controllable World of Apps and People for Benchmarking Interactive Coding Agents
- **作者 / 机构**：Harsh Trivedi, Tushar Khot, Mareike Hartmann, Ashish Sabharwal, Niranjan Balasubramanian 等（Stony Brook University / AllenAI）
- **发布日期**：2024-07-26
- **原文链接**：https://arxiv.org/abs/2407.18901
- **PDF 链接**：https://arxiv.org/pdf/2407.18901
- **项目主页**：https://appworld.dev/
- **对应教程章节**：Ch 10（工具调用与多轮交互任务 Agent 评测——副作用 Collateral Damage 校验）

---

## 一、摘要全文中文翻译

能够处理日常数字任务（例如为家庭采购日用品）的自主智能体，不仅需要通过 API 操作多个应用（如笔记、即时通讯、购物应用），还必须基于与环境的持续交互，以迭代方式编写带有复杂控制流的代码。然而，现有的工具使用基准远远不够，因为它们大多仅覆盖简单的顺序 API 调用。

为弥补这一鸿沟，我们构建了 **AppWorld Engine**——一个高质量的可执行模拟环境（6 万行代码），包含 **9 款日常应用、457 个可调用 API**，并填充了模拟约 100 名虚拟人物日常生活的真实数字活动数据。在此基础上，我们打造了 **AppWorld Benchmark**（4 万行代码），包含 **750 个自然、多样且极具挑战性的自主智能体任务**，要求智能体具备丰富的交互式代码生成能力。

该基准支持**稳健的程序化状态单元测试（State-based Unit Tests）**：既允许智能体通过不同合理路径完成任务，又严格检查是否产生了**非预期改动（即附带损害 / Collateral Damage）**。评测结果显示，当时的前沿模型 GPT-4o 仅能解决约 49% 的“常规（normal）”任务与约 30% 的“挑战（challenge）”任务，其他模型则至少落后 16 个百分点。这充分凸显了任务的难度以及 AppWorld 推动交互式代码智能体前沿发展的巨大潜力。

---

## 二、核心评测思想与工程启示

1. **终态等价 + 零附带损害（No Collateral Damage）**：验证 Agent 时不能只检查“应该新增/修改的记录对了”，还要检查**数据库里其他无关记录一条都没被误删误改**。
2. **代码作为工具编排语言（Code-as-Action）**：相比死板单步 JSON 函数调用，AppWorld 展示了跨多 App 复杂循环、条件过滤与多 API 协同任务的标准化沙箱评测范式。
