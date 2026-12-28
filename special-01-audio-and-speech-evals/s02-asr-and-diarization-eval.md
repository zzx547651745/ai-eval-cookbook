# 专题一 · 第 S2 章 语音转写（ASR）与说话人分离模型评测专项

在上一章里，我们弄清了声音如何变成频谱与 Token，也画出了音频模型的五大谱系。现在，让我们正式进入第一个、也是工业界落地最广泛的独立专项——**自动语音识别（ASR，语音转写）与多人会议说话人分离（Speaker Diarization）**。

如果你问一位刚入行的工程师“ASR 怎么评测”，他大概率会脱口而出：“调一下 `jiwer` 算个 WER 或 CER 不就行了吗？”

可真正带过上线项目的团队都知道，把音频扔进模型再调一行库函数算总分，往往会踩中一整排隐蔽的暗礁：
- 为什么同一段中文录音，厂商 A 报的错误率是 `3.2%`，厂商 B 报的是 `7.8%`，深挖源码才发现仅仅是因为标点符号和“二零二六 vs 2026”的归一化口径不一致？
- 为什么同一句中英混说，算 WER 是 `33.3%`，算 CER 是 `6.7%`，算 MER 却是 `14.3%`——到底该信哪一个？
- 为什么你调用的 `jiwer.mer()` 算出来的数永远不超过 `100%`，而另一位同事自己写的脚本却算出 `140%`？
- 为什么多人会议录完之后，模型把说话人标成 `SPK_0 / SPK_1`，根本没法跟标注里的 `Alice / Bob` 直接逐句比对？

本章不再停留在“列公式”的表层，而是严格沿着 **模型特点 → 数据集准备 → WER/CER/MER/cpWER/DER 底层算法原理与工程实现方案 → 零依赖手写实战代码** 的闭环，把 ASR 与说话人分离评测的每一个关键齿轮都拆开讲透。

---

## S2.1 语音转写（ASR）的架构演进与核心难点

要评准 ASR 模型，先得看清不同技术路线各自容易在哪里“掉链子”。按照 ApX《应用语音识别》<sup>[1]</sup>梳理的演进脉络，现代 ASR 大致经历了三次架构跃迁：

1. **传统混合架构（HMM-GMM / HMM-DNN）**：把声学模型、发音词典和 N-gram 语言模型（如 KenLM）拼成解码图（WFST）。优点是可控性强、热词注入极方便；缺点是模块割裂、端到端联合优化难。
2. **流式端到端架构（CTC / RNN-T / Conformer）**：用神经网络直接把声学帧映射到字符序列。**CTC**（联结主义时序分类）引入空白符 `<blank>` 实现无对齐训练、推理极快，但条件独立假设使其常需外挂语言模型做束搜索（Beam Search）；**RNN-T（Transducer）** 与 **Conformer**（融合卷积局部建模与 Transformer 全局注意力）则是目前工业界实时流式 ASR（语音输入法、实时字幕）的绝对主力。
3. **大规模编码器-解码器架构（AED / Whisper / SenseVoice / Audio LLM）**：以 Whisper 为代表，在数十万小时弱监督多语种数据上预训练，抗口音与跨语种泛化极强。但自回归解码器带来了两个特有的生产故障：**长静音段容易产生循环幻觉（Hallucination）**，以及**原生流式首字延迟偏高**。

综合来看，现代 ASR 在生产环境中最常见的五类故障是：**远场低信噪比误听**、**方言与重口音漂移**、**业务专有热词/人名/单号漏识**、**中英混说（Code-Switching）切分错乱**，以及**纯静音/音乐段插入幻觉**。

---

## S2.2 如何准备高含金量的 ASR 与分离评测数据集？

公开基准是快速初筛模型基座的起点，行业公认的常用公开集包括：
- **英文**：`LibriSpeech`（`clean` / `other` 清晰与含噪朗读）、`Common Voice`（多口音众包）；
- **中文**：`AISHELL-1 / AISHELL-2`（标准普通话）、`WenetSpeech`（万小时多领域真实音视频，含会议/播客/戏剧，贴近真实复杂度）；
- **多语种与会议分离**：`FLEURS`（102 语种平行语音）、`AMI / AliMeeting`（真实多人远场会议，带说话人时间戳标注）。

但公开集永远测不出你自家公司的产品型号、内部缩写和客服话术。构建**业务私有黄金音频集**时，建议按如下**声学与语义二维分层矩阵**采集并脱敏（至少准备 300–1,000 条真实片段）：

| 切片维度 | 推荐占比 | 重点考察能力 | 典型构造方式 |
| :--- | :---: | :--- | :--- |
| **安静近场常规语料** | 30% | 基础字准与标点断句 | 标准清晰录音 |
| **远场噪声与混响切片** | 20% | 抗环境干扰鲁棒性 | 真实噪杂录音，或用真实房间脉冲响应（RIR）与咖啡厅/车噪按 SNR 0–15dB 混合增强 |
| **口音与语速切片** | 15% | 方言口音、极快/极慢语速 | 覆盖目标地域核心口音与老年/儿童样本 |
| **业务热词与中英混说** | 25% | 专有名词、订单号、英文术语 | 强制标注每条样本的 `hotwords` 实体清单 |
| **纯静音/纯噪声防幻觉** | 10% | 静音不乱编、抗背景音乐 | 3–10 秒纯静音、白噪声、电话忙音或背景轻音乐 |

> **标注规范落地提醒**：在请标注员听写黄金集前，必须先书面冻结三条规则——① 口语填充词（“呃”“嗯”“那个”）是保留还是统一剔除；② 数字、日期、金额按口语汉字还是阿拉伯数字书写；③ 多人重叠说话（Overlap）片段如何标注时间戳。否则标注本身就会引入 2%–5% 的噪声上限。

---

## S2.3 核心原理与实现方案：WER、CER、MER、cpWER 与 DER 深度拆解

很多团队把 ASR 评测想简单了，以为只是套一个公式。实际上，从“模型吐出一串字符串”到“得出可信、可复现、可归因的评测报告”，背后是一套环环相扣的**四阶段工程流水线**，如图 S2-1 所示。

<p align="center">
  <img src="./assets/s02/fig_s2_1_asr_eval_pipeline.svg" alt="图 S2-1：ASR 转写与说话人分离标准评测流水线" />
</p>

<div align="center">

*图 S2-1 ASR 与说话人分离标准评测流水线：先冻结文本归一化，再通过切分与动态规划对齐拆解 S/D/I、业务热词、静音幻觉与流式 SLA*

</div>

下面我们把这四个阶段里最核心的算法原理与工程实现细节逐一拆开。

### S2.3.1 阶段一：文本归一化（TN / ITN）的 6 步冻结方案

在进入任何编辑距离计算之前，参考文本（Reference）与模型输出（Hypothesis）都必须经过**完全同一套、版本号锁定的文本归一化流水线**。一套工业级中英双语归一化器通常按以下 6 步顺序执行：

1. **Unicode 规范化（NFKC）**：把全角数字与字母（如 `２０２６`、`ＡＰＩ`）统一转换为半角 `2026`、`API`，消除编码形态差异。
2. **大小写与繁简统一**：英文全部转为小写（`Langfuse` → `langfuse`）；若业务不考核繁简体区分，统一经 OpenCC 转为简体中文。
3. **标点与不可见字符剥离**：将中英文标点、连字符、制表符替换为空格（注意：英文词内的撇号如 `don't` 可按约定展开为 `do not` 或保留，不能粗暴删掉导致 `dont` 与 `do not` 失配）。
4. **口语填充词与非语音标记过滤**：统一清除 `[laughter]`、`[noise]` 等声学标签；若评估的是“可读书面转写”，还需按冻结词表剥离无实义语气词（`呃/嗯/啊`、`uh/um`）。
5. **逆文本归一化（ITN）对齐**：这是跨厂商横评最大的误差源。例如 `"二零二六年"` vs `"2026年"`、`"百分之五"` vs `"5%"`、`"幺三八"` vs `"138"`。工程上通常有两种冻结方案：
   - **纯学术/声学听写口径**：通过 **TN（Text Normalization）** 把所有阿拉伯数字展开成口语文字（如 Whisper 官方 `EnglishTextNormalizer`）；
   - **业务落地口径**：通过 **ITN（Inverse Text Normalization，如开源工具 `WeTextProcessing`）** 统一归一化为标准阿拉伯数字与符号格式，再统一算分。
6. **空白折叠**：把连续多空格压缩为单空格并去除首尾空白。

> **工程底线**：绝不能拿厂商 A 自带 ITN 的输出去跟厂商 B 未做 ITN 的原始输出直接算分；归一化器代码本身必须随评测集一起打 Git Tag 冻结。

---

### S2.3.2 阶段二：WER、CER、MER 与 Match Error Rate 的切分粒度与口径区分

文本归一化之后，第二步是把字符串切成**最小比对单元（Token 序列）**。选错切分粒度，会让同一份模型输出呈现出截然不同的错误率（见图 S2-2 左半部分）。

1. **WER（Word Error Rate，词错误率）**
   - **切分方案**：按空格切词（`text.split()`）。
   - **适用场景**：英文、法文、德文等天然以空格分词的语言。
   - **中文踩坑点**：中文词与词之间没有空格。如果直接按空格切，整句中文会被当成 1 个超长 Token；如果引入第三方分词器（如 `jieba`）强行切词，又会因为分词器词典差异导致评测结果随分词器版本飘动（例如“南京市长江大桥”怎么切都会改变 $N$ 与 $S$）。因此**纯中文评测极少直接用 WER**。

2. **CER（Character Error Rate，字错误率）**
   - **切分方案**：去除空格后逐字符切分（`list(text.replace(" ", ""))`）。
   - **适用场景**：纯中文、日文、韩文等表意/音节文字。
   - **中英混说踩坑点**：当句子中混入英文专有名词（如 `"请升级到 Conformer 模型"`）时，CER 会把 `conformer` 拆成 9 个孤立字母，导致 1 个英文词占了整句 60% 的分母权重——仅拼错 1 个字母（`Comformer`）时 CER 低至 `6.7%`，可一旦整个词被听成中文谐音 `"康福默"`，惩罚权重又会被不成比例地放大。

3. **MER（Mixed Error Rate，中英混合错误率——国内双语业务推荐方案）**
   - **切分方案**：用正则 `[a-z0-9]+|[\u4e00-\u9fff]`（如需支持英文缩写撇号可用 `[a-z0-9']+|[\u4e00-\u9fff]`）扫描文本——**连续英文字母或数字作为一个整体 Word Token，每个汉字作为单独的 Character Token**。
   - **核心优势**：在 `"请升级到 Conformer 模型"` 中，切出 `['请', '升', '级', '到', 'conformer', '模', '型']` 共 7 个单元，中文不依赖不稳定的分词器，英文词又保持了语义完整性，公平合理。

4. **高危同名陷阱：中文圈的 MER vs `jiwer` 里的 MER（Match Error Rate）**
   在工程协作中，极其容易出现“鸡同鸭讲”的情况，因为缩写 **MER** 在开源生态里有两个完全不同的定义：

   | 名称 | 常见出处 | 公式定义 | 取值范围 | 核心用途 |
   | :--- | :--- | :--- | :---: | :--- |
   | **Mixed Error Rate**（中英混合错误率） | 国内语音评测、Wenet / FunASR 生态 | $\frac{S + D + I}{N}$（中字英词混合切分） | $[0, +\infty)$ | 解决中英混说（Code-Switching）的粒度公平问题 |
   | **Match Error Rate**（匹配错误率） | Python `jiwer.mer()`、Morris et al. (2004) | $\frac{S + D + I}{H + S + D + I}$ | $[0, 1]$ | 把命中数 $H$ 与插入数 $I$ 同时纳入分母，保证错误率永远被约束在 `0%–100%` 之间，衡量任意对齐位置出错的概率 |

   写评测报告与代码注释时，务必明确写出全称或公式，切忌只写一个孤零零的 `MER`。

---

### S2.3.3 阶段三：核心算法原理——Wagner-Fischer 动态规划与路径回溯

拿到参考序列 $R = [r_1, r_2, \dots, r_M]$ 和识别序列 $H = [h_1, h_2, \dots, h_N]$ 后，如何既算出最小编辑距离，又精确拆解出哪些位置是**命中（`OK` / $H$）**、**替换（`SUB` / $S$）**、**删除（`DEL` / $D$）**与**插入（`INS` / $I$）**？

答案是经典的 **Wagner-Fischer 动态规划（Levenshtein Alignment）+ 反向路径回溯（Backtracking）**，其完整过程如图 S2-2 右半部分所示。

<p align="center">
  <img src="./assets/s02/fig_s2_2_wer_cer_mer_dp_alignment.svg" alt="图 S2-2：WER/CER/MER 切分差异与 Levenshtein 动态规划回溯对齐原理" />
</p>

<div align="center">

*图 S2-2 同一句中英混说在 WER/CER/MER 下的切分差异（左）与 Wagner-Fischer 动态规划状态矩阵及反向回溯路径拆解（右）*

</div>

#### 1. 状态定义与边界条件
构造两张 $(M+1) \times (N+1)$ 的二维表：
- `cost[i][j]`：把参考序列前 $i$ 个 Token 变换成识别序列前 $j$ 个 Token 所需的最小编辑代价；
- `back[i][j]`：到达 `(i, j)` 时所采用的最后一步操作类型（`"OK"`、`"SUB"`、`"DEL"` 或 `"INS"`）。

边界初始化非常直观：
- `cost[i][0] = i`，`back[i][0] = "DEL"`（识别为空时，参考里的 $i$ 个词全部被漏删）；
- `cost[0][j] = j`，`back[0][j] = "INS"`（参考为空——即纯静音段时，识别吐出的 $j$ 个词全部是插入幻觉）。

#### 2. 状态转移方程与平局打破（Tie-Breaking）
对于 $1 \le i \le M,\ 1 \le j \le N$：

$$\text{cost}[i][j] = \begin{cases} \text{cost}[i-1][j-1], & \text{if } r_i = h_j \quad (\text{OK}) \\ 1 + \min\bigl(\text{cost}[i-1][j-1],\ \text{cost}[i-1][j],\ \text{cost}[i][j-1]\bigr), & \text{if } r_i \neq h_j \end{cases}$$

其中三项分别对应：
- 左上方 `cost[i-1][j-1] + 1` → **替换（`SUB`）**：把 $r_i$ 听成了 $h_j$；
- 正上方 `cost[i-1][j] + 1` → **删除（`DEL`）**：漏掉了 $r_i$；
- 正左方 `cost[i][j-1] + 1` → **插入（`INS`）**：多吐出了 $h_j$。

> **为什么不同工具算出的总 WER 一样，但 $S/D/I$ 偶尔差 1 个？**
> 当两条不同路径总代价相同时（例如先删后插 vs 替换，或者连续错词的 `SUB+DEL` vs `DEL+SUB`），最小编辑距离是唯一的，但 $S/D/I$ 拆分并不唯一。因此工程实现必须显式规定**平局打破优先级**——如 `OK > SUB > DEL > INS`（或参考 NIST `SCLITE` 给 `SUB`、`DEL`、`INS` 赋予略有区分的权重如 `4, 3, 3` 以优先选择合理对齐），这样全团队跑出的错因归因才能 100% 确定复现。

#### 3. 反向回溯（Backtracking）还原逐词诊断视图
填完矩阵后，从右下角 `(M, N)` 出发，沿着 `back[i][j]` 一路倒推回 `(0, 0)`：
- 遇到 `OK` 或 `SUB`：记录 `(op, ref[i-1], hyp[j-1])`，同时 `i -= 1, j -= 1`；
- 遇到 `DEL`：记录 `("DEL", ref[i-1], "<eps>")`，`i -= 1`；
- 遇到 `INS`：记录 `("INS", "<eps>", hyp[j-1])`，`j -= 1`。

最后将路径反转，就得到了和专业评测工具 `jiwer.visualize_alignment` / `NIST SCLITE` 完全一致的逐词 diff（例如 `把 订 单 [8801->880:SUB] 退 掉 并 原 路 [退->_:DEL] 款`）。

#### 4. 复杂度与长文本优化
标准实现的时间和空间复杂度均为 $O(MN)$。对于普通短句（$M, N < 200$），毫秒级即可跑完；如果评测整场 1 小时的会议逐字稿（$M, N \approx 15,000$），完整二维矩阵会占用数百 MB 内存。工程上有两种标准优化方案：
- **仅算分不回溯**：滚动数组（两行一维数组）将空间复杂度压到 $O(\min(M, N))$；
- **带状动态规划（Banded DP / Myers Bit-Parallel 算法）**：开源库 `rapidfuzz`（`jiwer` v3 底层引擎）采用 C++ Myers 位并行算法，能在毫秒级完成万字级长文本对齐。

---

### S2.3.4 阶段四：聚合口径、>100% 现象与长音频切分对齐方案

写对单句对齐只是第一步，把 1,000 条样本汇总成最终报表时，还有三个高频工程雷区必须防住：

1. **必须用语料级 Micro-Average，严禁拿句级 Macro-Average 当主指标**
   - **语料级 Micro-Average（业界标准）**：先累加全语料的错误总数与参考总词数，再做一次除法：
     $$\text{Corpus Error Rate} = \frac{\sum_{k=1}^{K} (S_k + D_k + I_k)}{\sum_{k=1}^{K} N_k}$$
   - **句级 Macro-Average（易失真）**：先算每句话的错误率再直接求算术平均。如果测试集里有 50 句 2 个字的短句（如 `"好的"` 听错成 `"好滴呀"`，单句错误率 `100%`）和 50 句 40 个字的长句（错误率 `2%`），Macro 平均会被短句拉高到 `51%`，完全掩盖模型在长句上的真实表现。
   - **统计学配合**：主报表报 **Corpus Micro-Average**；而做 A/B 两版模型的显著性检验（见第 3 章）时，以**句子或音频文件为独立抽样单元**，对 Micro-Average 做配对重采样（Paired Bootstrap）计算 95% 置信区间与 p 值。

2. **为什么 WER / CER / MER 会超过 `100%`？**
   公式分母是参考长度 $N$，而分子里的插入数 $I$ 理论上没有上界。当模型陷入复读死循环（参考 5 个字，模型重复输出了 30 个字）时，错误率会轻松达到 `500%`；而在参考长度 $N=0$ 的纯静音样本上，公式直接除零无意义——因此**纯静音样本必须单独拆出计算“静音幻觉触发率”与“平均幻觉插入字数”，绝不能混进常规分母里**。

3. **超长音频（>30 秒）无时间戳对齐方案**
   真实会议或播客录音往往长达半小时，人工标注按语义分了 200 句，而待测 ASR 模型按自己的 VAD 切出了 260 句，两者行数根本对不上。此时千万不要强行按行号对齐，标准工程方案有二：
   - **全文拼接对齐**：去掉行边界，把参考全文与识别全文分别拼接为两条长序列，用 `rapidfuzz` / `MeetEval` 直接做全局长文本对齐；
   - **时间窗口/强制对齐**：借助 `NIST asclite` 或基于时间戳的最小重叠窗口对齐，先把识别片段映射回参考时间轴，再分片算分。

---

### S2.3.5 业务延伸指标实现：热词召回、流式体验、多人会议 `cpWER` 与 `DER`

常规字准之外，生产级 ASR 评测方案还需要同步挂载四组高价值指标：

1. **关键实体/热词召回率（Entity / Hotword Recall）与误触发率**
   在一句 100 字的订单语音里，哪怕总 MER 只有 4%，只要错的刚好是 4 位订单号或产品名，下游业务依然彻底失败。实现方式是在每条样本元数据中维护 `hotwords` 列表，先对归一化后的识别文本检查目标实体命中率（Recall），同时在不含该热词的负样本上检查**热词误偏置率（False Positive Bias）**——防止盲目调高热词权重把正常词都强行改成了热词。
2. **性能与流式体验（RTF & 尾延迟）**
   - **实时率（RTF = 推理耗时 / 音频时长）**：流式并发服务通常要求 `RTF < 0.3`；
   - **流式尾延迟（Endpointing Latency）**：用户说完最后一个有效音节到最终稳定文本（Final Result）上屏的耗时；
   - **改写抖动率（Revision / Flicker Rate）**：流式中间结果（Partial）不断推翻重写的频率，过高会让实时字幕剧烈闪烁。
3. **多人会议最小置换错误率（`cpWER`，Concatenated Minimum-Permutation WER）**
   在带说话人分离的多人会议转写中，参考标注记作 `Alice / Bob`，而模型输出的是匿名标签 `SPK_0 / SPK_1`，且顺序完全随机。`cpWER` 的实现方案非常优雅：
   - 第一步：将同一说话人在整场会议里的所有发言按时间顺序拼接为一条长文本；
   - 第二步：若参考说话人数与模型预测说话人数不等，用空字符串补齐至 $K = \max(K_{\text{ref}}, K_{\text{hyp}})$；
   - 第三步：遍历所有 $K!$ 种 1-to-1 说话人映射（当 $K > 8$ 时改用匈牙利算法求二分图最小权匹配），计算总编辑距离最小的映射对应的错误率：
     $$\text{cpWER} = \frac{\min_{\pi \in \mathcal{P}_K} \sum_{k=1}^{K} \text{EditDist}(R_k,\ H_{\pi(k)})}{\sum_{k=1}^{K} |R_k|}$$
   这样一条指标就能同时惩罚“字听错了”和“把 Alice 的话安到了 Bob 头上”。
4. **说话人分离错误率（`DER`，Diarization Error Rate）实现细节**
   $$\text{DER} = \frac{\text{Missed Speech} + \text{False Alarm} + \text{Speaker Confusion}}{\text{Total Reference Speech Time}}$$
   工程实现上包含三个容易被忽略的细节：
   - **最优说话人映射**：先统计任意 `(参考说话人 i, 预测说话人 j)` 在时间轴上的**共现重叠时长矩阵**，再用**匈牙利算法（Kuhn-Munkres）**求最大重叠 1-to-1 映射，未匹配上的发言时长即计入 `Speaker Confusion`；
   - **边界宽容带（Collar）**：人工标注起止时间通常有 ±0.2 秒的肉眼误差，传统评测常设 `collar = 0.25s` 忽略边界微小偏移；但近年来更严格的会议评测（如 DIHARD / AliMeeting）主张 `collar = 0.0s`；
   - **重叠语音（Overlap）开关**：是否把多人同时说话的区间纳入统计（`skip_overlap=False` 会显著拉高 DER，但更真实反映会议痛点）。跨团队对比 DER 时，**必须同时声明 `collar` 与 `skip_overlap` 参数**。

---

### S2.3.6 业界标准开源工具选型矩阵

理解底层原理后，在真实 CI/CD 流水线中不必全部重复造轮子，可以按场景直接选用经过大规模验证的开源引擎：

| 工具名称 | 核心能力 | 底层特点与适用场景 |
| :--- | :--- | :--- |
| **`jiwer`**（Python） | WER / CER / MatchER / WIL + 可视化对齐 | v3 底层采用 C++ `rapidfuzz`（Myers 算法），速度极快，最适合 Python CI 流水线与日常模型回归 |
| **`WeTextProcessing`** | 中英文工业级 TN / ITN 归一化 | 基于 WFST 规则，中文数字/日期/金额/分数覆盖极全，是国内 ASR 评测冻结归一化口径的首选 |
| **`MeetEval`**（Python） | `cpWER` / `orcWER` / `tcorcWER` / 长音频对齐 | 多人会议与无切分长音频评测的事实标准，原生支持最优置换与时间戳对齐 |
| **`pyannote.metrics` / `dscore`** | `DER` / `JER` 说话人分离评测 | 完整支持 RTTM 格式解析、匈牙利算法最优映射、`collar` 与 `overlap` 开关配置 |
| **`Kaldi compute-wer` / `NIST SCLITE`** | 传统学术与竞赛标准评分 | 经典命令行基准工具，适合复现学术论文历史榜单 |

---

## S2.4 动手实战：用 `s02_asr_wer_cer_eval.py` 跑通全套底层算法

本章配套脚本 [`s02_asr_wer_cer_eval.py`](./s02_asr_wer_cer_eval.py) 用纯 Python 标准库完整实现了上面讲过的全部核心机制：**冻结文本归一化、WER/CER/MER/MatchER 四口径同台对比、Wagner-Fischer DP + 完整回溯可视化、Micro vs Macro 聚合对比、热词/静音幻觉审计，以及多人会议 `cpWER` 最小置换对齐**。

### S2.4.1 核心代码拆解：切分器、DP 路径回溯与 `cpWER` 置换对齐

先看三种切分粒度在同一函数中的清晰实现：

```python
def tokenize(text: str, mode: str = "mer", normalize: bool = True) -> list[str]:
    """
    按不同评测粒度切分 Token：
      - 'wer': 按空格切分（适用于英文等空格分隔语种）
      - 'cer': 去除空格后逐字符切分（适用于纯中文/日文/韩文）
      - 'mer': 中英混合切分——英文/数字按完整词切，中文按单字切（推荐用于中英混说）
    """
    s = normalize_text(text) if normalize else text.strip()
    if mode == "wer":
        return s.split() if s else []
    if mode == "cer":
        return list(s.replace(" ", ""))
    if mode == "mer":
        return MIXED_TOKEN_RE.findall(s) if normalize else list(s.replace(" ", ""))
    raise ValueError(f"Unsupported mode: {mode}")
```

接着是核心的 **Wagner-Fischer 动态规划 + 反向回溯**，显式固定平局优先级 `OK > SUB > DEL > INS`，并输出逐 Token 操作序列：

```python
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if ref[i - 1] == hyp[j - 1]:
                cost[i][j] = cost[i - 1][j - 1]
                back[i][j] = "OK"
            else:
                sub_c = cost[i - 1][j - 1] + 1
                del_c = cost[i - 1][j] + 1
                ins_c = cost[i][j - 1] + 1
                best = min(sub_c, del_c, ins_c)
                cost[i][j] = best
                if best == sub_c:
                    back[i][j] = "SUB"
                elif best == del_c:
                    back[i][j] = "DEL"
                else:
                    back[i][j] = "INS"
```

最后是多人会议 `cpWER` 的最小置换对齐实现（利用 `itertools.permutations` 自动把匿名 `SPK_0 / SPK_1` 映射到真实说话人 `Alice / Bob`）：

```python
    for perm in itertools.permutations(padded_hyp):
        err_sum = 0
        for r_spk, h_spk in zip(padded_ref, perm):
            res = align_tokens(ref_tokens[r_spk], hyp_tokens[h_spk])
            err_sum += res.subs + res.dels + res.ins
        if err_sum < best_err:
            best_err = err_sum
            best_map = {r: h for r, h in zip(padded_ref, perm) if not r.startswith("__EMPTY")}
    return best_err / total_ref_len, best_map
```

### S2.4.2 运行脚本并深度解读诊断报告

在仓库根目录执行：

```bash
python special-01-audio-and-speech-evals/s02_asr_wer_cer_eval.py
```

实际运行输出如下：

```text
======================================================================================
专题一 · S2 实验报告：WER/CER/MER 实现原理、DP 回溯对齐、聚合陷阱与 cpWER/DER
======================================================================================

[1. 文本归一化前后对比 (ASR-01)]
  参考: '请在2026年检查订单状态。'  |  识别: '请在二零二六年检查订单状态'
  未归一化 : 35.7% (S=4, D=1, I=0)  <-- 标点与数字写法导致虚高！
  归一化后 : 0.0% (S=0, D=0, I=0)  <-- 真实语义完全一致

[2. 同一句中英混说在 WER / CER / MER / MatchER 下的实现差异]
  参考: '请升级到 Conformer 模型'  |  识别: '请升级到 Comformer 模型'
  WER (空格按词) | N= 3, S=1, D=0, I=0 | ErrorRate= 33.3% | MatchER= 33.3% | tokens=['请升级到', 'conformer', '模型']
  CER (逐字符)   | N=15, S=1, D=0, I=0 | ErrorRate=  6.7% | MatchER=  6.7% | tokens=['请', '升', '级', '到', 'c', 'o', 'n', 'f', 'o', 'r', 'm', 'e', 'r', '模', '型']
  MER (中字英词) | N= 7, S=1, D=0, I=0 | ErrorRate= 14.3% | MatchER= 14.3% | tokens=['请', '升', '级', '到', 'conformer', '模', '型']

[3. 分切片 MER (S/D/I)、DP 回溯对齐与业务热词审计]
  ID      | 切片         |  N |  S |  D |  I |     MER | 诊断说明
  ------------------------------------------------------------------------------
  ASR-01  | 安静近场       | 10 |  0 |  0 |  0 |    0.0% | 通过
  ASR-02  | 中英混说       |  9 |  0 |  0 |  0 |    0.0% | 通过
  ASR-03  | 远场噪声       | 11 |  1 |  1 |  0 |   18.2% | 漏热词: ['8801']
           └─ DP回溯对齐: 把 订 单 [8801->880:SUB] 退 掉 并 原 路 [退->_:DEL] 款
  ASR-04  | 业务热词       |  9 |  1 |  0 |  2 |   33.3% | 漏热词: ['conformer']
           └─ DP回溯对齐: 请 升 级 到 [_->康:INS] [_->福:INS] [conformer->默:SUB] 流 式 模 型
  ASR-05  | 纯静音防幻觉     |  0 |  0 |  0 | 10 | HALLUC! | 静音插入幻觉 (10 词)
  ------------------------------------------------------------------------------
  语料级 Micro MER : 12.8% (S=2, D=1, I=2, N=39)  <-- 业界标准主口径
  句级   Macro MER : 12.9% (各句直接求算术平均，易受短句波动影响)
  业务热词召回率   : 2/4 (50.0%)  <-- 总体错误率低也可能漏关键实体！
  静音幻觉触发率   : 1/1 (100.0%)
  平均实时率 (RTF) : 0.142 (推理 2.76s / 音频 19.5s)

[4. 多人会议 cpWER 最小置换对齐与 DER 拆解]
  最优说话人映射 : {'Alice': 'SPK_1', 'Bob': 'SPK_0'}  |  cpWER = 3.8%
  DER (120.0s)   : (Miss 3.6s + FA 2.4s + Confusion 8.4s) / 120.0s = 12.0%
======================================================================================
```

仔细读一遍第 2、3、4 部分的输出，你会发现所有原理一下子都活了起来：
- 在第 2 部分里，仅仅因为把 `Conformer` 拼错了一个字母，WER 报 `33.3%`、CER 报 `6.7%`，而只有按中字英词切分的 **MER (`14.3%`)** 既没把中文粘连成一块，也没把英文拆碎；
- 在第 3 部分的 **DP 回溯对齐** 里，你一眼就能看到 `ASR-03` 是把 `8801` 听丢了一位变成 `880`（`SUB`）且漏听了 `"退"` 字（`DEL`）；而 `ASR-04` 把 1 个英文热词 `conformer` 听成了 3 个汉字 `"康福默"`，在回溯路径上直接暴露为 `2 个 INS + 1 个 SUB`；
- 在第 4 部分里，哪怕模型把两位参会人的 ID 完全反着标成了 `SPK_0` 和 `SPK_1`，`compute_cpwer()` 依然准确找出了最优映射 `{'Alice': 'SPK_1', 'Bob': 'SPK_0'}`，并精确算出真正由转写错字（`"发版" -> "发布"`）带来的 `cpWER = 3.8%`。

---

## 本章小结

在本章中，我们从底层算法到工程方案完整打通了生产级 ASR 与说话人分离评测体系：

- **冻结前置归一化**：先通过 6 步版本化 TN/ITN 流水线消除标点、大小写、繁简与数字写法噪声，保证跨模型横评公平。
- **选对粒度与口径**：英文用 WER、纯中文用 CER、中英混说用 **MER（Mixed Error Rate）**，同时注意区分 `jiwer` 中有界的 **Match Error Rate**；全量汇总统一采用**语料级 Micro-Average**，纯静音样本单独核算幻觉率。
- **掌握对齐算法核心**：用 **Wagner-Fischer 动态规划 + 确定性平局打破 + 反向回溯** 精确拆解 $H/S/D/I$ 与逐词 diff；在多人会议场景中，用 **`cpWER`（最小置换对齐）** 与 **`DER`（匈牙利算法最优映射 + 显式声明 Collar/Overlap）** 联合验收。

解决了“同语种听写准不准”之后，如果用户说的是中文，而我们需要实时输出英文甚至日文字幕或语音呢？跨语种的**语音翻译（Speech Translation）**会引入级联误差放大与同传语序滞后这两道全新难题。下一章，我们将进入 **第 S3 章：语音翻译（ST）与跨语种同传模型评测专项**。

---

## 习题

> **提示**：以下习题适合结合你业务中的真实录音与转写日志动手验证。

1. **实操扩展归一化与口语过滤**：在 [`s02_asr_wer_cer_eval.py`](./s02_asr_wer_cer_eval.py) 中新增一条带英文缩写、金额和口语填充词的样本（例如参考 `"请把VIP订单39.9元退回"` vs 识别 `"呃请把v i p订单三十九点九元退回"`），扩展 `normalize_text()` 使其能公平对齐，并对比开启/关闭 `remove_fillers=True` 对 S/D/I 的影响。
2. **验证 Micro-Average 与 Macro-Average 的显著背离**：在脚本里追加 4 条仅 2 个字的极短样本（其中 2 条识别错 1 个字、单句 MER = 50%），对比这批数据下的 `Corpus Micro MER` 与 `Sentence Macro MER`，分析为什么汇报整体质量时必须使用 Micro-Average。
3. **验证超过 100% 的错误率与 Match Error Rate 差异**：构造一条参考 4 个字、识别因复读死循环吐出 20 个字的样本，调用 `align_tokens()` 对比 `error_rate` 与 `match_error_rate` 的数值，说明两者各自适合在什么监控看板上使用。
4. **从 S/D/I 与 DER 反推工程排查方向**：某次会议 ASR+分离系统升级后，总体 `MER` 维持 `6.5%` 没变，但 `D`（删除）从 `1.2%` 飙升到 `4.1%`；同时会议 `DER = 12.0%` 中 `Confusion = 8.4s` 占比最大。请问应分别优先排查哪些模块？

---

## 参考文献与延伸阅读

- [1] ApX Machine Learning. *应用语音识别（Applied Speech Recognition：CTC / Conformer / 解码 / WER 与流式评估）* —— [课程主页](https://apxml.com/zh/courses/applied-speech-recognition)
- [2] Alec Radford et al. *Robust Speech Recognition via Large-Scale Weak Supervision (Whisper)* (OpenAI, 2022)
- [3] Andrew C. Morris et al. *From WER and RIL to MER and WIL: Improved Evaluation Measures for Connected Speech Recognition* (Interspeech, 2004)（Match Error Rate 原始定义）
- [4] Thilo von Neumann et al. *MeetEval: A Toolkit for Computation of Word Error Rates for Meeting Transcription Systems* (CHiME Workshop, 2023)（`cpWER` / `orcWER` 标准实现）
- [5] 配套统计底座：[`common/stats.py`](../common/stats.py)（对两套 ASR 模型的逐句结果做配对 Bootstrap 显著性检验）
- [6] 配套模板：[`templates/audio_eval_matrix_template.md`](../templates/audio_eval_matrix_template.md)
