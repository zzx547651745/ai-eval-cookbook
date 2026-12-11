# The FACTS Leaderboard：大语言模型四维全景事实性评测套件（Google DeepMind）

- **英文原标题**：The FACTS Leaderboard: A Comprehensive Benchmark for Large Language Model Factuality
- **作者 / 机构**：Aileen Cheng, Alon Jacovi, Amir Globerson, Fernando Pereira, Slav Petrov, Tulsee Doshi, Sasha Goldshtein, Dipanjan Das 等（Google DeepMind / Google）
- **发布日期**：2025-12-11
- **原文链接**：https://arxiv.org/abs/2512.10791
- **PDF 链接**：https://arxiv.org/pdf/2512.10791
- **官方榜单**：https://www.kaggle.com/benchmarks/google/facts
- **对应教程章节**：Ch 08–09（多模态与事实性全景评测）、Ch 12（搜索与 Grounding 评测）

---

## 一、摘要全文中文翻译

我们推出 **The FACTS Leaderboard**——一个全面的在线排行榜套件与基准体系，旨在跨多种真实应用场景系统评估大语言模型生成事实准确文本的能力。该套件通过聚合模型在**四个独立子榜单**上的表现，提供立体、均衡的事实性全景度量：
1. **FACTS Multimodal（多模态事实性）**：衡量模型回答基于图像输入问题时的事实准确度，打击视觉幻觉；
2. **FACTS Parametric（参数化知识事实性）**：通过闭卷事实问答评估模型自身内部权重存储的世界知识准确性；
3. **FACTS Search（联网搜索事实性）**：评估在信息检索场景下，模型调用搜索 API 查找并综合外部信息的事实准确度；
4. **FACTS Grounding v2（长文档忠实度 v2）**：采用全面升级的高精度裁判模型，评估长篇回复是否完全扎根于给定参考文档。

每个子榜单均使用经严格校准的自动裁判模型打分，最终综合得分为四大分项的均值，从而提供稳健且均衡的整体事实性画像。该榜单套件持续维护并采用**公开集与私有盲测集**结合机制以守护榜单公信力。

---

## 二、对教程与工程实践的启示

- **事实性（Factuality）绝不是单一维度**：企业做防幻觉评测时，应按 Google DeepMind FACTS 套件的四分法明确区分：**参数记忆事实性、给定文档忠实度、联网搜索事实性、看图说话多模态事实性**——四者对应完全不同的模型短板与工程治本手段。
