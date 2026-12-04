# 术语表：抽取、冻结与回扫（Terminology Guide）

术语表是「说得像」的核心工具：同一概念全篇只用一种写法。它一旦写出就**冻结**，后续所有改动只能引用它。

## 字段（写入 `meta.json` 的 `terminology[]`）

| 字段 | 含义 | 必填 |
|---|---|---|
| `term` | 术语在原文中的一种写法（通常是首现形式） | 是 |
| `final` | 统一后的最终写法（缩写类用 `全称 (ABBR)` 作首现形式，`final` 填 `ABBR` 或 `全称 (ABBR)` 均可，但全篇一致） | 是 |
| `variants` | **不应再出现**的其他写法（守恒门会把润色稿中仍出现的 variant 判为硬违规） | 否 |
| `first_at` | 首现位置（`§节 ¶段 s句`） | 是 |
| `zh` / `en` | 双语术语的对齐写法（中译英稿必填） | 条件 |
| `full` | 缩写全称（当 `final` 只是缩写时填写，用于检查首现展开） | 否 |
| `note` | 冲突、多数派选择、待人工确认说明 | 否 |

示例：
```json
[
  {"term": "lightweight attention module (LAM)", "final": "lightweight attention module (LAM)", "variants": ["LAM module"], "first_at": "§Abstract ¶1 s2", "full": "lightweight attention module", "note": "首现已展开"},
  {"term": "state of the art", "final": "state-of-the-art", "variants": ["state of the art"], "first_at": "§1 ¶1 s3", "note": "原文 3 处连字符、2 处空格，按多数统一为连字符"},
  {"term": "轻量注意力模块（LAM）", "final": "lightweight attention module (LAM)", "variants": ["light-weight attention module"], "first_at": "§摘要 s2", "zh": "轻量注意力模块", "en": "lightweight attention module", "note": "中译英对齐"}
]
```

## 抽取规则

1. **领域术语**：出现 ≥2 次，或虽 1 次但属关键概念（标题 / 摘要 / 结论中）。
2. **缩写**：首现 `全称 (ABBR)`，之后只用 `ABBR`。原文首现未展开但全文有全称 → 在首现处补全（type=terminology）；原文从未给全称 → **不要凭记忆补**，写入 `uncertainties`。
3. **同义混用**（efficiency / performance 指同一量）：以原文**多数派**为准统一，`note` 写"原文混用，按多数统一"；无法确认是否同一概念 → 不统一，写入 `uncertainties`。
4. **大小写 / 连字符**：按原文多数派或领域惯例统一。
5. **中英对齐**：中译英稿必须建立 `中文 → 英文` 映射；同一中文术语全篇只用一个英文译法；同一英文译法不得对应两个中文术语（除非原文如此，写入 `uncertainties`）。
6. **跨章节漂移**：引言用 `LAM`、方法用 `the module`、结论又用 `attention unit` → 全部统一到 `final`，这是术语类修改的主要来源。

## 冻结与回扫

- 术语表写完后即冻结；润色稿每一句用词都回查本表。
- 守恒门会把 `variants` 中仍出现在润色稿里的写法判为硬违规（缩写全称作为首现出现 1 次除外）。
- 若案例提供了术语表 / 术语约束，**以提供为准**，不得自建冲突写法；原文与提供术语表冲突时改到提供写法，并在 `uncertainties` 说明。

## 注意事项

- 不擅自判断"哪个译名更对"，以多数派或案例提供为准。
- 术语表不要列得太泛（如列 "method"）：只列真正需要统一的术语与缩写。
- 符号（如 `α`、`$T$`）与单位写法也属于术语一致性范畴，首次出现写明含义，全篇符号不变。
