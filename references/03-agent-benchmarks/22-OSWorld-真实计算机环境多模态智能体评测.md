# OSWorld：在真实计算机环境中评测多模态开放任务智能体

- **英文原标题**：OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments
- **作者 / 机构**：Tianbao Xie, Danyang Zhang, Jixuan Chen, Shuyan Zhou, Silvio Savarese, Caiming Xiong, Victor Zhong, Tao Yu 等（HKU / Salesforce Research）
- **发布日期**：2024-04-11（NeurIPS 2024）
- **原文链接**：https://arxiv.org/abs/2404.07972
- **PDF 链接**：https://arxiv.org/pdf/2404.07972
- **项目与仓库**：https://os-world.github.io ｜ https://github.com/xlang-ai/OSWorld
- **对应教程章节**：Ch 13（GUI、浏览器与移动端操控 Agent 评测）

---

## 一、摘要全文中文翻译

能够以极少人工干预完成复杂计算机操作的自主智能体，有望彻底重塑人机交互方式并极大提升生产力与无障碍体验。然而，现有基准要么缺乏真实可交互的运行环境，要么局限于特定单一应用或狭小领域，无法反映真实世界日常电脑使用的多样性与复杂度，从而限制了任务广度与智能体的可扩展性。

为解决这一瓶颈，我们推出 **OSWorld**——业内首个可扩展的**真实多模态计算机评测环境**，支持在 **Ubuntu、Windows 与 macOS** 等真实操作系统上进行任务初始化配置、基于执行的自动化评测以及交互式学习。OSWorld 作为统一集成的真实电脑沙箱，可用于评估涉及任意桌面与网页应用的开放式任务。

基于 OSWorld，我们构建了包含 **369 个真实计算机任务**的基准，涵盖开放域 Web 应用、主流桌面软件（如 LibreOffice、VS Code、GIMP、VLC、Chrome 等）、操作系统文件 I/O 以及跨应用多步骤工作流。每道任务均源自真实使用场景，配有详尽的**初始状态环境脚本**与**定制化基于执行的终态验证脚本**，确保评测高度可靠、可复现。对当时前沿 LLM/VLM 智能体的广泛评测暴露出严峻短板：**人类可完成超过 72.36% 的任务，而表现最好的模型成功率仅为 12.24%**，主要瓶颈集中在 **GUI 视觉定位（GUI Grounding）**与跨应用操作知识缺失。OSWorld 全部代码、环境、基线与数据均已开源。

---

## 二、核心工程启示

1. **只验终态，不卡路径**：无论是用鼠标点菜单、敲快捷键还是开 Terminal 写脚本完成文件处理，只要最终系统/文件状态通过验证脚本即算成功——这是 GUI Agent 评测的黄金铁律。
2. **明确分离“感知瓶颈（Grounding）”与“规划瓶颈”**：排障时应单独测屏幕控件坐标定位准确率，避免把视觉点偏和任务规划失败混为一谈。
