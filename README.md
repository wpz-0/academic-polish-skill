# academic-polish · 学术语言润色（最小编辑 · 逐句留痕 · 语义守恒）

一个可被 Agent 调用的 Skill：对中英学术文本做**最小编辑**润色，产出「润色后全文 + 逐句 原文/改文/类型/理由 + 冻结术语表 + 守恒检查报告」。
解决的具体问题：基础 Agent 润色时整段重写、限定词被改掉（may→will、相关→因果）、术语漂移、数值与引用被动、改了哪里说不清。

公开仓库：https://github.com/wpz-0/academic-polish-skill（MIT License；含 SKILL.md、references、scripts、evaluation 评分表与测试文本）

## 适用 / 不适用

- **适用**：期刊论文、学位论文、基金申请书、英文摘要、审稿回复、中译英稿的润色、校对、术语统一、按文体调整。
- **不适用**：纯内容问答（不擅自改写）、以翻译为主的任务、从零撰写研究发现、参考文献格式化。

## 调用步骤

```bash
SK=/skills/weekly-skill            # 本 Skill 的安装目录
mkdir -p /app/work/edits /app/output
# 0. 定位输入：读 /input/case.json 与 /input/task.md，确认原文所在字段与 output_contract
# 1. 术语表：写 /app/work/meta.json（source_field/register/language/terminology）
# 2. 逐节写 /app/work/edits/NN-节.json（逐句记录，唯一逐句产物；润色稿由脚本按原文结构回填）
# 3. 装配 + 守恒门 + 定稿（--finalize 把逐项检查写入 result.json 的 verification，并按校验决定 status）
python3 $SK/scripts/build_result.py --work /app/work --case /input/case.json --out /app/output/result.json
python3 $SK/scripts/polish_check.py --work /app/work --result /app/output/result.json --case /input/case.json --report /app/output/check_report.json --finalize
# 4. 按报告回退/修正，补齐 meta.json 其余字段，重复 3 直至通过；最终产物在 /app/output/
```

完整流程、判定规则与禁止事项见 `SKILL.md`；最小输入/调用/输出示例见 `examples/polish-examples.md`（示例，非正式案例）。

## 方法

1. **分句级最小编辑**：逐句判定是否真有错误；合规句记 `no-change`，不整段重写。六类标签（grammar/usage/register/terminology/clarity/format）+ 中译英专用 `translation`。
2. **术语表驱动**：先抽取并冻结术语表（缩写首现、同义混用、大小写、中英对齐），润色稿全篇回扫。
3. **守恒门（机器校验）**：`polish_check.py` 自动核对数值/单位、引用、图表公式指向、限定词等级集合、相关→因果漂移、否定范围、术语一致性、逐句覆盖、原文可溯源、契约字段完整性；硬违规阻止通过。
4. **三通道**：改（分句编辑）→ 审（守恒门）→ 回读（通读核对衔接与术语）。
5. **单份逐句产物 + 回填**：每节只写 `edits/*.json`，脚本以原文为骨架回填 `polished_text`，润色稿与修改记录天然一致，输出 token 约省三分之一，适配 64 请求 / 900 秒预算。
6. **状态由校验决定**：`--finalize` 把 12 项检查的 pass/fail 写进 `result.json.verification`，有硬违规时 `success` 自动降为 `partial`。

## 文件结构

```
SKILL.md                       入口：触发条件、5 步流程、输出契约、守恒门、故障处置、预算、禁止事项
references/edit-types.md        六类修改的判定边界与"不该改"的反例
references/hedge-lexicon.md     限定词强度分级（1–5）与守恒规则（人读版）
references/register-guide.md     六种文体的语域规则
references/terminology-guide.md 术语表字段、抽取、冻结、回扫
references/zh-en-style.md       中译英直译腔模式与禁区
scripts/build_result.py         从 /app/work 装配 result.json 与 polished_full.md（润色稿由 edits 回填，按 output_contract 补齐字段）
scripts/polish_check.py         守恒门：契约/覆盖/溯源/数值/引用/指向/限定词/因果/否定/术语/类型 检查；--finalize 写 verification 并定状态
scripts/hedge_lexicon.json     中英限定词词表（脚本内置）
scripts/selftest.py             内置示例自检（A/D 违规稿应命中、B/C 干净稿应通过、E/F 只写 edits 的回填稿应通过）
examples/polish-examples.md     最小调用示例（示例，非正式案例）
evaluation/scoring-sheet.md      A/B 盲评评分表（10 项，可复用）
evaluation/test-texts/            三份带埋点的测试文本 + 答案要点（示例）
evaluation/base-vs-skill-demo/    整段重写稿被守恒门拦截的真实报告 vs Skill 稿通过报告
src/reproduce.py                提交自检：frontmatter、资源清单、selftest、写入 results/*.json
```

## 评估与复用

- 对比两份润色结果：用 `evaluation/scoring-sheet.md` 做盲评（同一原文、同一术语表、同一评审）。
- 回归测试：`evaluation/test-texts/` 的埋点由 `scripts/selftest.py` 覆盖；换成自己的稿件即可复用整套流程。
- 守恒门对"整段重写"的拦截证据：`evaluation/base-vs-skill-demo/`。

## 依赖

Python 3.8+ 标准库，无第三方依赖（`requirements.txt` 为空）。润色本身由加载本 Skill 的 LLM 执行。

## 自检

```bash
python3 src/reproduce.py        # 校验 frontmatter / 资源完整性 / 运行 selftest / 写 results/
```

## 输出契约

`result.json`：`case_id` + 案例 `output_contract` 全部字段；默认字段：`register, language, status, status_reason, polished_text, edits[], terminology[], hedge_changes[], uncertainties[], source_map[], task_coverage[]`。
`edits[]` 每条：`location, original, revised, type, reason`，**逐句覆盖全文**（含 no-change）。

## 限制与维护

- 只做语言层编辑，不做研究内容判断；不凭记忆补缩写全称。
- 守恒门基于词表与正则，是**必要的下界**而非充分条件：它能拦住典型越界，不能替代人工对专业含义的判断；脚本报告与 `uncertainties` 一起交付。
- 词表与规则集中在 `scripts/hedge_lexicon.json` 与 `references/`，按学科扩展时只改这两处；修改后运行 `python3 scripts/selftest.py`。
- 对中文的分句以 `。！？；` 为界，对极长无标点段落可能切分不理想，此时以 `location` 人工定位。
