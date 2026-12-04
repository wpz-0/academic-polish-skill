# 修改类型判定边界（Edit Types）

六类标签 + `translation`（中译英专用）。**一个句子只标一个最主要类型**，其余写在 `reason`。判定顺序：先问"是不是错"，再问"错在哪一层"。

## 判定流程

```
句子里有术语写法不统一 / 缩写首现未展开？        → terminology
有语法、句法、拼写、单复数、时态、主谓一致错误？     → grammar
有搭配、介词、冠词、词义误用？                   → usage
有口语化 / 宣传化 / 绝对化 / 人称误用 / 语域不符？  → register
有一句话塞多个论断、冗余名词化、指代不清、歧义？   → clarity
只有标点、空格、全半角、斜体标记问题？            → format
什么都没错                                      → no-change（revised 必须与 original 逐字相同）
```

## 各类边界

### grammar
**算**：主谓一致（`we proposes`）、时态错用（方法部分用将来时）、冠词缺失/冗余（`a performance` 不可数）、介词搭配（`depend of`）、单复数（`two experiments`→`two experiments`≠`two experiment`）、悬垂修饰（`Using SEM, the structure was observed` 缺施动者）、拼写。
**不算**：被动 vs 主动；名词化 vs 动词化；`which` vs `that`（除非歧义）。

### usage
**算**：词义误用（`performances` 指模型性能；`effect/affect`；`compose/comprise`）、搭配不当（`make an improvement of` → `improve`）、中式直译（`has a good performance`）、介词搭配。
**不算**：同义替换"提升精确度"（efficiency → effectiveness）——这是术语问题，不是 usage。

### register
**算**：口语（`a lot of`, `things`, `非常`）、宣传化（`revolutionary`, `颠覆性`）、绝对化（`always`, `never`, `perfect` 无数据支撑 → 改为限定表达并记录 hedge_changes）、人称误用（中文"我"、英文 `you`）、基金申请书中把"拟开展"写成"已完成"。
**不算**：作者刻意的中性第一人称（`we`）在期刊论文中可接受，不改。

### terminology
**算**：同一概念多种写法（`state of the art` / `state-of-the-art`）、缩写首现未展开、引言 `LAM` 而方法 `lightweight attention module` 漂移、中英对齐不一致（同一中文术语译成两个英文词）。
**处理**：改到术语表的 `final`；首现补 `全称 (ABBR)`。

### clarity
**算**：一句 ≥3 个独立分句、冗余名词化（`perform the optimization of` → `optimize`）、指代不清（`this` 无明确先行词）、双重否定、歧义修饰。
**不算**：为了"简洁"删掉作者的解释性内容；把长句拆短但丢了信息。

### format
**算**：多余空格（`0. 83`）、全半角混用、标点误用、`Fig.`/`Figure` 体例（按目标期刊）、单位写法（`5 nm` vs `5nm`，按体例）。
**必须**：reason 写"仅格式，未改数值/未改内容"。

### translation（仅 zh2en / bilingual）
中文原句 → 英文改句，且译文无需再润色时标 `translation`；若译文还有语法/搭配/语域问题，标对应类型，reason 同时说明翻译选择。
`original` 放中文原句，`revised` 放英文句。

### no-change
合规句、公式行、引用条目、标题、专有名词。**"no-change" 是最常见的合法结果，不是偷懒**；它证明你看过这句且没有改坏。

## "不该改"的反例（基础 Agent 常犯）

| 原句 | 错误改法 | 为什么不该改 |
|---|---|---|
| The data suggest a trend. | The data clearly demonstrate a trend. | 升级限定词 |
| X is associated with Y. | X causes Y. | 相关→因果 |
| We observed 3 samples. | We observed three samples. | 体例偏好不是错误，除非期刊要求 |
| The method performs well (Dice 0.87). | The method performs excellently. | 删了数值、加了宣传词 |
| 图 2 展示了…… | 如图 2 所示，…… | 语序偏好，信息等价，不必改 |
| 采用该方法后精度提升了。 | 采用该方法后精度得到显著提升。 | 加了"显著"（统计含义） |

## reason 的写法

一句话，三要素：**错在哪 → 改成什么 → 为什么**。例：

- `主谓一致：we proposes → we propose；数值 312 未动`
- `“many works suggest”中 works 指文献时搭配不当，改为 studies；限定词 suggest 与引用 [12] 原样保留`
- `口语强化词 really 删除，保持学术中性；未改变"重要"评价`
- `仅格式，未改数值：删除 0. 83 中的多余空格`

不要写：`使表达更流畅`、`优化语句`、`提升可读性`（没有信息，第三方无法判断该不该改）。
