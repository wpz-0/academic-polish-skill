---
name: academic-polish
description: >-
  学术语言润色与最小编辑（Academic language polishing with minimal edits）。当用户要求润色、修改、校对、改写中英文学术文本
  （期刊论文、学位论文、基金申请书、英文摘要、审稿回复、中译英稿），或输入是"学术文本 + 润色/改稿/校对/翻译后润色"任务时使用。
  产出：完整润色稿、逐句 原文/改文/类型/理由 对照、冻结术语表、限定强度守恒检查与机器可校验的 result.json。
  不用于：纯内容问答（不要擅自改写）、以翻译为主且不要求润色的任务、从零撰写新研究发现、参考文献格式化工具类任务。
  触发词：润色、改稿、校对、proofread、polish、language editing、语言修正。
---

# 学术语言润色：最小编辑 · 逐句留痕 · 语义守恒

基础 Agent 润色时常整段重写，顺手改掉限定词（may→will、相关→因果）、漂移术语、动到数值与引用，而且说不清改了哪里。
本 Skill 的做法：**只改真正错的地方，每句话都留痕，改完必须过一道机器可校验的守恒门，状态由校验结果决定。**

四个验收问题（全部满足才算完成）：**改得对**（错误真正改掉，而非换说法掩盖）、**说得像**（符合目标文体与语域，术语全篇统一）、**没改坏**（原意、限定强度、数值单位、引用编号、图表指向、公式原样）、**讲得清**（每处修改有原文/改文/类型/理由，第三方可判断该不该改）。

三条纪律：**最小编辑**（能读懂且合规的句子不动，`no-change` 是合法且常见的结果）、**逐句留痕**（没改的句子也出现在 `edits` 里）、**语义守恒**（让结论变强或变弱的改动一律违规，除非原文别处有同等强度表述并写明出处）。

## Workflow（按顺序执行，不可跳过）

运行时输入是 `/input/case.json` 与 `/input/task.md`。**先读实际文件，不要根据标签猜内容。** 工作目录 `/app/work`，产物目录 `/app/output`。

### Step 0 · 读输入与定位（第 1 次请求）

```bash
mkdir -p /app/work/edits /app/output
cat /input/task.md; python3 -c "import json;d=json.load(open('/input/case.json'));print(json.dumps({k:(v if len(str(v))<300 else str(v)[:300]+'...') for k,v in d.items()},ensure_ascii=False,indent=1))"
```

从 `case.json` 中确认并在 Step 1 一并写入 `meta.json`：
1. **原文所在字段**（常见名 `text` / `source_text` / `manuscript` / `content` / `sections[]`）→ `source_field`；脚本据此取原文做比对基准，**不需要再抄一遍原文**。只有字段嵌套奇怪时才把原文逐字拷贝到 `/app/work/source.txt`。
2. **任务口径**：润色 / 校对 / 中译英后润色 / 术语统一 / 按期刊风格改写；逐项列出指定处理项（Step 1 的 `task_coverage` 逐项核对）。
3. **受众与文体**：期刊 / 学位论文 / 基金申请书 / 审稿回复 / 英文摘要 / 会议论文；不明则 `register=unknown`，按期刊处理并写入 `uncertainties`。
4. **格式与保护对象**：纯文本 / Markdown / LaTeX；识别 `$...$`、`$$...$$`、`\begin{...}`、`\cite{}`、`[12]`、`(Smith, 2020)`、`Fig. 2`、`Table 1`、`图 3`、`式 (4)`。
5. **已给约束**：案例给了术语表、风格规则、目标期刊要求、字数限制时**以提供为准**，不得自建冲突规则。
6. **`output_contract` 字段清单**：最终 `result.json` 必须包含其中每个字段 + `case_id`；多出的字段在 `meta.json` 同名键填好。

### Step 1 · 术语冻结 → `/app/work/meta.json`（第 2 次请求）

通读原文，先写 `meta.json`，此时只需填 `source_field`、`register`、`language`、`terminology`（其余字段 Step 4 补齐）：

```json
{"source_field": "text", "register": "journal", "language": "en",
 "terminology": [{"term": "lightweight attention module (LAM)", "final": "lightweight attention module (LAM)",
                  "variants": ["LAM module", "light-weight attention module"], "first_at": "§Abstract s2",
                  "zh": "", "en": "", "full": "", "note": "原文混用，按多数统一"}]}
```

术语规则：
- 缩写：首现 `全称 (ABBR)`，之后只用 `ABBR`；原文从未给全称的**不要凭记忆补**，记入 `uncertainties`。
- 同义混用（efficiency / performance 指同一量）：以原文**多数派**为准统一；无法确认是否同一概念则**不统一**，写入 `uncertainties`。
- 大小写与连字符：按原文多数派或领域惯例统一。
- 中译英稿必须建立 `中文术语 → 英文术语` 映射（`zh`/`en`），同一中文术语全篇只用一个译法。
- 术语表写出即**冻结**，后续只能引用，不得新造译名；发现跨章节漂移正是要修的点（类型 `terminology`）。

细则见 `references/terminology-guide.md`。

### Step 2 · 逐节写 `/app/work/edits/NN-节名.json`（主体工作，每节 1 次请求）

**每节只写一个文件**：JSON 数组，每句一条记录，按原文顺序，覆盖该节**所有**句子（标题行、公式块、表格行、列表项各算一个单元）：

```json
[
 {"location": "§Abstract s1", "original": "原句（与原文逐字一致）", "revised": "改后句",
  "type": "usage", "reason": "“performances”指模型性能时不可数，改为 performance；其余未动"},
 {"location": "§Abstract s2", "original": "...", "revised": "...同原句...", "type": "no-change", "reason": "无错误，保留"}
]
```

逐句判定：
1. 有**硬错误**或违反目标语域才改：主谓一致、时态、冠词、介词搭配、单复数、悬垂修饰、拼写、标点、中式英语、直译腔、口语化/宣传化/绝对化表述、人称误用、术语不一致、长句歧义。
2. 无错 → `type: no-change`，`revised` 与 `original` **逐字相同**。不要为了"更地道"而重写；被动/主动、名词化/动词化等风格性改动**不算错误**，除非原文因此产生歧义或违反文体。
3. 有错 → **只改错处**，保留信息结构、语序与实义词。
4. `type` 取：`grammar`（语法/拼写）、`usage`（用词/搭配）、`register`（语气/语域/人称）、`terminology`（术语统一/缩写首现）、`clarity`（切分长句/冗余/歧义）、`format`（标点/格式）、`translation`（仅中译英：只翻译、译文无需再润色）。多种错误并存取**最主要**的一个，其余写进 `reason`。
5. `reason` 一句话："错在哪 → 为什么这样改"。改动了数值/引用/图表/公式的**格式**时必须写"仅格式，未改数值/未改内容"。
6. `original` 必须能在原文中原样找到（守恒门检查）；定位格式 `§节 ¶段 s句`。

**润色稿不需要单独写**：`build_result.py` 会以原文为骨架，按顺序把每句 `original` 替换为 `revised`，自动生成 `polished_text`（标题、公式、参考文献、段落结构原样保留）。

各类型边界与反例见 `references/edit-types.md`；中译英直译腔模式见 `references/zh-en-style.md`。

### Step 3 · 装配 + 守恒门 + 定稿（2 条命令）

```bash
SK=/skills/weekly-skill
python3 $SK/scripts/build_result.py --work /app/work --case /input/case.json --out /app/output/result.json
python3 $SK/scripts/polish_check.py --work /app/work --result /app/output/result.json --case /input/case.json --report /app/output/check_report.json --finalize
```

`--finalize` 会把逐项检查结果写进 `result.json` 的 `verification` 字段，并在存在硬违规时自动把 `status=success` 降为 `partial`。退出码 0 = 通过，1 = 有硬违规，2 = 脚本错误。

### Step 4 · 修复 → 回读 → 补齐 `meta.json`

- 按报告里的 `[硬]` 条目回到对应句子：回退为 `no-change` 或修正改法；**不得**改 `original` 或删记录来过检。修完重跑 Step 3。
- 回读润色稿：术语与术语表一致、公式/引用/指向完整、段落顺序与原文一致；发现"为改而改"（改前改后等价）回退为 `no-change`。
- 补齐 `meta.json` 其余字段（见 Output contract），再跑一次 Step 3 定稿。

### Step 5 · 收尾核对

`/app/output/` 下应有：`result.json`（必需，含全部契约字段 + `case_id` + `verification`）、`check_report.json`（必需）、`polished_full.md`（可编辑副本，脚本自动写出）。

**脚本不可用**（路径不存在 / 无 python3 / 报错）：按 Validation 表逐项手动核对，把结果写成 `/app/output/check_report.json`（`tool: "manual"`，逐项 pass/fail），在 `uncertainties` 写明"守恒门脚本未运行，已手动核对"；手动核对也无法完成时 `status=partial`。此时需自己按原文结构拼出 `polished_text`。

## Output contract（result.json）

`meta.json` 由你填写，脚本合并进 `result.json`：

```json
{
  "source_field": "text",
  "register": "journal", "language": "en", "status": "success", "status_reason": "",
  "terminology": [{"term": "...", "final": "...", "variants": ["..."], "first_at": "§1 ¶1", "note": ""}],
  "hedge_changes": [], "uncertainties": [],
  "source_map": [{"item": "Dice 0.87 / 312 cases", "source": "§Abstract s2–s3"}],
  "task_coverage": [{"item": "指定处理项", "done": true, "note": ""}]
}
```

| 字段 | 要求 |
|---|---|
| `status` | `success`（全部完成且守恒门通过）/ `partial`（部分完成）/ `unable`）；`partial`/`unable` 必填 `status_reason`（完成到哪一节、什么受阻）。**不要虚报。** |
| `polished_text` / `edits` | 由脚本从 `edits/*.json` 生成 |
| `terminology` | 冻结后的术语表 |
| `hedge_changes` | 只记录确有原文依据的强度变化：`{location, from_level, to_level, justification, source_quote}`，并同步写入 `uncertainties` |
| `uncertainties` | 需人工确认的事项：术语冲突、文体不明、材料缺口、无法判断的缩写全称、建议人工确认的表达 |
| `source_map` | 数字、术语、引用、图表、关键论断的原文定位；**不得新增材料外事实** |
| `task_coverage` | 逐项对应任务说明中的处理项（指定章节、术语表、缩写首现、双语对照、修改清单…） |
| `verification` | 脚本自动写入：逐项 pass/fail、硬违规明细、覆盖率 |

`language` 取 `en | zh | zh2en | bilingual | mixed`。默认字段集（案例未给 `output_contract` 时）：`case_id, register, language, status, status_reason, polished_text, edits, terminology, hedge_changes, uncertainties, source_map, task_coverage`；案例给了契约时以其为准，多出的字段填在 `meta.json` 同名键，不得留空。

## Validation（守恒门：硬违规必须修复，警告需在 `uncertainties`/`reason` 中说明）

| 检查项 | 判定 | 级别 |
|---|---|---|
| 契约完整性 | 缺 `case_id` 或 `output_contract` 任一字段 / 字段为 null / `status` 非法 | 硬 |
| 逐句覆盖 | 原文有句子未被任何 `edits[].original` 覆盖（含标题行） | 硬 |
| 可溯源 | `original` 在原文中找不到；`revised` 不在润色稿中 | 硬 |
| 数值/单位 | 原句与改句的数字多重集不一致 | 硬 |
| 引用/图表/公式 | `[12]`、`(Smith, 2020)`、`Fig. 2`、`Table 1`/`表 1`、`式 (4)`、`$...$` 多重集不一致（中英写法等价） | 硬 |
| 限定强度 | 改句限定词等级集合与原句不一致（升级/降级/某等级被移除或新增）且未记入 `hedge_changes` | 硬 |
| 因果漂移 | 原句为相关（associated/相关）而改句出现因果（cause/导致） | 硬 |
| 否定范围 | 原句有否定词而改句没有；或改句新增否定 | 硬 |
| 术语一致 | 术语表 `variants` 中的写法仍出现在润色稿里 | 硬 |
| 类型一致 | `type≠no-change` 但原句=改句；`type=no-change` 但原句≠改句；有改动无 `reason` | 硬 |
| 量词 / 缩写首现 / 口语词 / 中文第一人称 | 量词多重集变化；缩写首现未展开；出现 very/huge/非常；出现"我" | 警告 |

限定强度等级（判定依据 `references/hedge-lexicon.md`，脚本内置同一份词表）：

| 等级 | 中文 | English |
|---|---|---|
| 5 强断言 | 证明、证实、必然、总是 | prove, demonstrate, always, necessarily |
| 4 较强 | 表明、显著、强烈支持 | show, indicate, significantly, strongly suggest |
| 3 中等 | 提示、支持、相关于 | suggest, support, is associated/correlated with |
| 2 较弱 | 可能、似乎、或许 | may, might, could, appears, seems |
| 1 最弱 | 尚不清楚、有待研究、初步 | remains unclear, warrants further study, preliminary |

守恒优先级：**数值/引用/图表/公式 > 否定与量词 > 因果方向 > 限定强度 > 措辞风格**。任何"让文本更漂亮"的改动与左侧对象冲突时，放弃该改动。

## 中译英稿（language = zh2en / bilingual）

- `edits[].original` 放中文原句，`revised` 放英文句；只翻译、译文无需再润色的句子标 `translation`；译文还有语言问题时标对应类型并在 `reason` 同时说明翻译选择。
- 信息重心按英文习惯重排（主语承载已知信息，句末承载新信息），**但不得改变论断内容**。禁止用同义替换"提升"术语精度（efficiency → effectiveness），除非术语表规定。
- 基金申请书语域：允许"拟、预期、有望"，**不得**把"拟开展"写成"已完成"，不得把假设写成结论。

## Failure modes（症状 → 动作）

| 症状 | 动作 |
|---|---|
| `coverage_gap`：漏句 | 补该句记录；无错就记 `no-change` |
| `original_not_in_source` | `original` 必须逐字拷贝原文，不得改写后再贴 |
| `protected_*`：数值/引用/指向/公式变了 | 回退该改动；只是格式差异则在 `reason` 写"仅格式，未改数值" |
| `hedge_*` / `causal_drift` / `negation_*` | 回退为 `no-change`；确有原文依据才记 `hedge_changes` 并写入 `uncertainties` |
| `term_inconsistent` | 把残留写法改到术语表的 `final` |
| 同一违规反复出现 | 该改动与守恒规则冲突，回退为 `no-change`，在 `uncertainties` 记录"建议人工确认的表达" |
| 超长输入（> 8000 词） | 分节分批；先保存已完成节的 `edits`，`status=partial` 并写明完成范围 |
| 编码混乱 / 乱码 | 定位乱码区段记 `no-change` 并在 `uncertainties` 标注；全篇乱码则 `status=unable` |
| 公式与引用混排 | 公式、`\cite{}`、`[12]` 块原样保留，只改外围叙述 |
| 中英日混排 | 仅处理任务指定的语言对；其余句子 `no-change` 并说明 |
| 术语表冲突 / 文体不明 / 材料不足 | 以案例提供为准；无提供时按多数派；冲突与缺口写入 `uncertainties` |
| 脚本失败 | 手动核对并写出 `tool: manual` 的报告；不得伪造"已通过" |
| 单节写不下（输出接近上限） | 把该节按段落拆成 `03a-...`、`03b-...` 两个文件，文件名保持有序 |
| 同一段落重复润色 | 已无错的句子再次输出 `no-change`，结论不漂移（幂等） |
| 任务要求**双语对照稿 / 修改清单 / 按类型统计** | 契约里有对应字段（如 `bilingual_text`、`change_log`、`summary`）→ 在 `meta.json` 同名键填好：双语对照按段落"中文原段 + 英文改段"，修改清单按 `edits` 的 type 计数并列出改动句；契约没有对应字段 → 写到 `/app/output/bilingual.md` 或 `/app/output/change_summary.md`，并在 `task_coverage` 标注该处理项的产物位置 |

## Budget（64 次请求 / 900 秒 / 单次回复 ≤ 16384 token）

- 请求数 ≈ 2（读输入、写 meta）+ 节数（写 edits）+ 2–5（装配、修复、定稿）。**不要**把时间花在复述规则上，推理简短，token 留给逐句编辑。
- 每完成一节立即落盘；先保存诚实的部分成果，再逐步完善。
- 单节超过约 1500 词时按段落拆分文件。

## 触发边界与禁止事项

- **触发**：润色/修改/校对/改写学术文本、统一术语、按目标文体调整、中译英后润色。
- **不触发、不改写**：纯内容问答、文献检索、数据分析——只回答问题。翻译为主的请求：先翻译再进入本流程，`reason` 中区分"翻译选择"与"语言修正"。本 Skill 只做语言层编辑，"这句话是否科学正确"交给用户。
- **任何一条出现即视为未完成**：整段重写合规句；改动数值、单位、显著性水平、引用编号、图表编号、公式；升降级限定强度；新增材料外事实或凭记忆补缩写全称；删改 `original` 或只列改过的句子来过检；用写作建议代替润色全文或用预制答案代替实际处理；虚报 `status=success`。

## Resources

- `scripts/build_result.py` — 装配 `result.json` 与 `polished_full.md`（润色稿由 edits 回填），按 `output_contract` 补齐字段。
- `scripts/polish_check.py` — 守恒门，`--finalize` 写入 `verification` 并按校验决定 `status`；退出码 0/1/2。
- `scripts/hedge_lexicon.json` — 中英限定词词表（与 `references/hedge-lexicon.md` 同源）。
- `scripts/selftest.py` — 内置示例自检（示例，非正式案例）。
- `references/edit-types.md` — 六类修改的边界、典型模式与"不该改"的反例。
- `references/hedge-lexicon.md` — 强度分级、升降级与因果漂移判定。
- `references/register-guide.md` — 六种文体的语域规则（人称、时态、前瞻性表述、禁忌）。
- `references/terminology-guide.md` — 术语表字段、抽取与冻结规则、中英对齐。
- `references/zh-en-style.md` — 中译英直译腔模式与修正手法。
- `examples/polish-examples.md` — 输入/调用/示意输出（均标注为示例）。
- `evaluation/scoring-sheet.md` — 可复用的 A/B 盲评评分表（10 项，对应"改得对/说得像/没改坏/讲得清"）。
- `evaluation/test-texts/` — 三份带埋点的测试文本与答案要点（英文润色 / 中译英 / 基金语域）。
- `evaluation/base-vs-skill-demo/` — "整段重写稿"被守恒门拦截的真实报告 vs Skill 稿通过的报告（创新点的可核验证据）。
- `README.md` — 用途、调用步骤、方法、适用范围、限制、维护。

脚本只依赖 Python 3.8+ 标准库；运行时按实际安装位置调用（评测环境 `/skills/weekly-skill`）。
