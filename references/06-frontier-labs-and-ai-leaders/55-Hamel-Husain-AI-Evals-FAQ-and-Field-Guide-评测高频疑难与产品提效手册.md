# AI 评测高频疑难全解答与产品提效实战手册（Hamel Husain & Shreya Shankar 中文精译）

- **英文原标题**：Frequently Asked Questions About AI Evals & A Field Guide to Rapidly Improving AI Products
- **作者**：Hamel Husain & Shreya Shankar（业界影响力最大的 Applied AI Evals 课程联合主讲人）
- **原文链接**：
  - AI Evals FAQ：https://hamel.dev/blog/posts/evals-faq/
  - 产品快速提效实战手册：https://hamel.dev/blog/posts/field-guide/
- **对应教程章节**：Ch 05（Error Analysis 与黄金集）、Ch 06–07（Judge 校准与实操避坑）

---

## 一、核心方法论总纲：Analyze → Measure → Improve

Hamel Husain 与 Shreya Shankar 将无数团队的成败经验浓缩为一套极简但威力巨大的三步工作流：
1. **Analyze（深度错误分析）**：在写任何自动化评分器之前，先由领域核心负责人（Domain Expert / Benevolent Dictator）亲自通读 50–100 条真实 Trace，做 **Open Coding（自由记笔记）→ Axial Coding（归类互斥失败模式）**；
2. **Measure（构建并校准度量体系）**：只为高频且高痛点的失败模式建指标——能写代码断言的绝不用 LLM Judge；必须用 LLM Judge 时坚持 **二分类（Pass/Fail）+ Critique**，并拿专家盲标集反复测 **TPR / TNR** 直到高度对齐；
3. **Improve（精准修复与回归闭环）**：针对占比最高的失败簇修 Prompt、修检索、修工具或微调，跑回归集验证是否真改善且未引入新退化，然后开启下一轮飞轮。

---

## 二、工程师最常问的 6 大评测痛点直击（FAQ 核心精译）

1. **问：我应该直接买/用评测平台自带的“通用幻觉分 / 相关性分 / 礼貌分”吗？**
   - *答*：**不要！** 通用开箱即用指标定义模糊，极易带来虚假安全感。花 2 小时做 Error Analysis 写出的 5 条业务专属二分类检查项，价值远胜 20 个花哨的通用 0–1 分数。
2. **问：什么时候该用合成数据（Synthetic Data）？怎么防同质化？**
   - *答*：冷启动没真实流量、或补齐长尾高危边界场景时非常有用；但绝不能只写一句“帮我生成 50 条测试用例”，必须先列**多维特征组合表（Dimensions × Values，如用户角色 × 业务场景 × 异常噪声类型）**再按组合逐条生成并人工抽检。
3. **问：应该让多少人一起标注金标集？**
   - *答*：早期不要拉一群外包或委员会投票吵架！指定一位最懂业务的首席裁决者（Benevolent Dictator）先定出统一锐利的标准，等标准稳定后再扩展多人标注并计算标注员间一致性（Cohen's $\kappa$）。
4. **问：非确定性模型跑测试集每次结果都变怎么办？**
   - *答*：关键用例跑多次 Trial 统计均值与一致性（`pass^k`），对比改动时用配对统计检验判断是否为显著变化，并把温度（`temperature`）控制在合理区间。
5. **问：测试集到底需要多大才够？**
   - *答*：不要被“必须上千条”吓退——**50–100 条高信噪比真实失败与边界用例**就已经能支撑极高效的早期迭代，再通过线上 Badcase 持续滚雪球壮大。
6. **问：怎么评估多轮对话或长链路 Agent？**
   - *答*：将 Trace 拆解为“**首次出错的转折点（First Failure Point）**”做归因统计——多数长链路崩溃都是前面第 2 步检索或工具参数错引发的多米诺骨牌效应，抓住首个失效节点就能一击治本。
