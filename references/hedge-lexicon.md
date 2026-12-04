# 限定词强度分级与守恒规则（Hedge Lexicon）

本表是「没改坏」的判定依据，与 `scripts/hedge_lexicon.json` 同源（脚本据此自动判定升降级）。
润色时，改句的限定词集合应与原句**等级一一对应**；任何等级的限定词被移除或新增，都是对作者主张的改变。

## 强度分级（1 最弱 → 5 最强；无限定词 = 无保留断言，按 5 处理）

| 等级 | 含义 | 中文典型词 | English markers |
|---|---|---|---|
| 5 | 断言 / 证明 | 证明、证实、确证、必然、总是、恒为、不可能、肯定是 | prove, demonstrate, establish, confirm, definitely, certainly, always, never, necessarily, impossible, cannot |
| 4 | 较强（证据性论断） | 表明、显示、揭示、显著、强烈支持、一致地、明显 | show, indicate, reveal, significantly, will, strongly support, consistently, clearly |
| 3 | 中等（提示 / 相关） | 提示、支持、相关、倾向于、一般认为、中等程度、一定程度 | suggest, support, associated with, correlate(d) with, linked to, tend to, is generally thought, moderately |
| 2 | 较弱（可能） | 可能、似乎、或许、大概、在某些条件下、有望 | may, might, could, can, appear, seem, possibly, likely, potentially, under certain conditions, in some cases |
| 1 | 最弱（开放 / 未知） | 尚不清楚、有待研究、初步、尚未确定、尚无定论、需要进一步 | remains unclear, warrants further study, preliminary, has not been established, is not yet known, further studies are needed |

## 守恒规则（逐条执行，脚本会检查）

1. **等级集合一致**：原句 {4, 2}（"表明……可能"），改句不能变成 {4}（删掉"可能"= 加强）或 {4, 2, 3}（加了一个中等限定 = 削弱）。
2. **相关 ≠ 因果**：`associated with / correlated with / 相关` 不得改为 `cause / lead to / 导致`；反向也需记录。
3. **升级禁止**：`suggest → demonstrate`、`may → will`、`possible → confirmed`、`提示 → 证实` 一律禁止，**除非**原文别处对同一论断本就用了更强表述——此时记入 `hedge_changes` 并引用那句原文（`source_quote`）。
4. **降级需记录**：`demonstrate → suggest` 等弱化同样改变主张，必须记入 `hedge_changes` 并说明依据。
5. **否定范围**：`not all / few / rarely / only if / unless / 未 / 非 / 并非` 的否定范围必须等价；不得增删否定词。
6. **量词**：`some / most / all / a subset of / at least / up to / 部分 / 多数 / 所有` 保留原量级。
7. **条件与限定**：`under X`、`in vitro`、`for n = 3`、`assuming Y`、`在……条件下` 必须保留。
8. **数值与单位**：数字、单位、显著性（`p < 0.05`、置信区间）**一字不改**。
9. **引用与图表**：`[12]`、`(Smith, 2020)`、`Fig. 2`、`Table 1`、`图 3`、`式 (4)` 指向不可变；中译英时 `表 1 → Table 1`、`图 2 → Fig. 2` 为等价写法。

## 守恒优先级

**数值/引用/图表/公式 > 否定与量词 > 因果方向 > 限定强度 > 措辞风格**

任何"让文本更漂亮"的改动，一旦与左侧对象冲突，放弃该改动。

## hedge_changes 的记录格式

```json
{"location": "§3 ¶2 s4", "from_level": 5, "to_level": 4, "justification": "原文 §3 ¶5 对同一结果用 suggest，作者表述不一致，统一为 4 级", "source_quote": "These results suggest that ..."}
```

没有 `source_quote`（原文依据）的强度变化一律不做。

## 判定冲突时的处理

- 作者在文中对同一结果用了不同强度（一处 demonstrate、一处 suggest）→ **不擅自统一**，两处都保留为 no-change，写入 `uncertainties` 请作者确认。
- 编辑认为原文"言过其实" → 不得降级；可在 `uncertainties` 提示"建议作者核实该表述的证据强度"。
- 审稿回复中引用审稿人的强表述 → 原样保留，不弱化。
