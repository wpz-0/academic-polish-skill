# 中译英：直译腔模式与修正（zh-en-style）

适用于 `language = zh2en / bilingual`。目标：译稿"像同行写的英文"，同时**不改变论断内容、限定强度与术语**。每一处修正都要在 `reason` 注明对应的中文源表达。

## 高频直译腔模式

| 模式 | 中文源 | 直译腔 | 修正 | 注意 |
|---|---|---|---|---|
| 冗余名词化 | 对……进行了优化 | make the optimization of | optimize | 只改结构，不动宾语术语 |
| 冗余名词化 | ……的精度得到了提升 | the precision of ... obtained an improvement | the precision of ... improved | 不得加 "significantly" |
| 系动词滥用 | 该方法是很有效的 | the method is very effective | the method is effective | 去掉 very；若原文"很有效"是强表述，保留 effective |
| 连接词滥用 | 首先……其次……最后 | first, second, finally + moreover, furthermore, in addition 堆叠 | 保留逻辑关系，删冗余连接 | 不改变论断顺序 |
| "的"字结构直译 | ……的 ……的 ……的 | the ... of the ... of | 拆成两句或用名词短语 | 不丢信息 |
| 主语错位 | 通过实验，验证了…… | Through experiments, verified ...（缺主语） | We verified ... / Experiments verified ... | 基金申请避免 I，用 this project / we |
| 信息重心倒置 | 新信息放在句首 | 新信息在主语位 | 英文句末承载新信息，可调整语序 | 不得改变内容 |
| 量词 / 单位直译 | 三组 | three groups | three groups | 数字体例按期刊（3 vs three），属 format |
| 中式被动 | 被广泛地应用于 | is widely applied in | is widely used in | usage 微调，留痕 |
| "可以"直译 | 可以提升…… | can promote | improves / can improve | **can 是 2 级限定词**：原文"可以"对应 can/may，不可译成 will |
| "相关"直译 | 与……有关 | is related to | is associated with | 相关≠因果，不得译成 cause |
| "基于"堆叠 | 基于深度学习的方法 | the method based on deep learning | a deep-learning-based method | 结构调整，术语不变 |

## 禁区

1. **不得用同义替换"提升术语精度"**：efficiency / performance / effectiveness 若原文是同一术语，按术语表统一，不得"顺手"换成"更准确的词"。
2. **不得升级或降级限定词**：可能 → may（不是 will）；表明 → indicate（不是 prove）；有望 → may hold promise（不是 will achieve）。
3. **不得增删内容**：中文的"较大幅度"不等于具体百分比，不要补数字；中文没有的因果关系不要补。
4. **不得改变否定与量词**：部分 → some（不是 all）；尚未 → has not yet / remains unclear。
5. **不得改变信息归属**：中文"研究表明"是谁的研究就译谁（`Studies have shown` vs `Our results show`）。

## 基金申请书的特殊语域

- "拟" / "将" → will / plans to（前瞻性表述可接受，不视为升级）；"预期" → is expected to；"有望" → may / holds promise。
- **不得**把"拟开展"写成"has been completed"，不得把"预期"写成"can achieve"。
- 常用主语：本项目 → this project；申请人 → the applicant；项目组 → the project team。

## 修正时的 type 选择

- 语法 / 搭配错误 → grammar / usage
- 语域问题（宣传腔、口语、人称） → register
- 冗余名词化、长句切分、主语与重心重排 → clarity
- 术语对齐 → terminology
- 仅翻译、译文无需再润色 → translation
