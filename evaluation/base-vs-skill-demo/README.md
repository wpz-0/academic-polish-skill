# 基础 Agent 整段重写 vs 本 Skill：守恒门对照演示

> 本目录是**创新点的可核验证据**，不是正式案例。`base_rewrite_edits.example.json` 是人为构造的"基础 Agent 典型整段重写稿"（按我们在题目描述里看到的失败模式构造：顺手升级限定词、改引用、改数值、相关改因果、删掉"可能"），**不是捕获的真实运行**。两份 `check_report_*.example.json` 都是脚本真实运行输出（`polish_check.py --finalize`）。

## 复现

```bash
SK=/skills/weekly-skill   # 或本目录上一级的 scripts/
mkdir -p /tmp/demo/{base,skill}/work/edits /tmp/demo/{base,skill}/output
cp case.example.json /tmp/demo/case.json
cp base_rewrite_edits.example.json /tmp/demo/base/work/edits/01-all.json
cp skill_edits.example.json       /tmp/demo/skill/work/edits/01-all.json
# meta.json：{"source_field":"text","register":"journal","language":"en","status":"success","terminology":[...见下文...]}
for n in base skill; do
  W=/tmp/demo/$n/work; O=/tmp/demo/$n/output
  python3 $SK/scripts/build_result.py --work $W --case /tmp/demo/case.json --out $O/result.json
  python3 $SK/scripts/polish_check.py --work $W --result $O/result.json --case /tmp/demo/case.json --report $O/check_report.json --finalize
done
```

`terminology`：`[{"term":"lightweight attention module (LAM)","final":"lightweight attention module (LAM)","variants":["attention unit","the module"],"first_at":"§Abstract ¶1 s2","note":""}]`

## 结果

| | 基础 Agent 式整段重写 | 本 Skill（最小编辑 + 守恒门） |
|---|---|---|
| 守恒门 | **未通过：7 项硬违规，1 项警告**；`--finalize` 把 `status` 由 success 降为 **partial** | **通过：0 硬违规 0 警告**；`verification.verdict=pass`，`status=success` |
| 限定强度 | `suggest → demonstrate`（L3→L5）；删去 `associated with`；删去 `may` 与 `further studies are needed` → 3 处 `hedge_upgrade` | 全部保留 |
| 引用 / 数值 | `[12] → [13]`；`312 → 320` → `protected_citation`、`protected_number` ×2 | 逐字不变 |
| 因果 | `is associated with → is caused by` → `causal_drift` | 保留相关表述 |
| 量词 | 新增 `substantially` → 警告 | 不变 |
| 真正修掉的错误 | `we proposes` 修了，但同时把 `0. 83` 等格式一起"润"掉；1 处格式修正 | `we proposes→propose`、`works→studies`、`0. 83→0.83`（仅格式）、`really important→important`、`attention unit→LAM` |
| 逐句留痕 | 有记录，但 `reason` 写"改得更学术/表达更直接/删去冗弱的 may"——第三方据此**无法判断该不该改** | 每条 reason 写"错在哪→为什么这样改" |

读法：基础 Agent 的稿子读起来"更顺"，但作者的三个保留（suggest / associated / may）全部消失、引用和样本量被改——这正是题目描述里的失败模式。守恒门把这些问题变成了**可见、可定位、可核验**的记录，并拒绝它以 `success` 交付。

## 与其他基线的边界

- **通用写作工具 / 翻译工具**：以"更地道"为目标，默认会做同义替换与句式重写，不区分"错误"与"风格偏好"，也不会报告改了哪句、为什么。本演示里的"基础 Agent 式重写"就是这类行为的代表。
- **人工润色**：能判断专业含义，但难以保证逐句留痕与全篇一致。守恒门是**必要的下界**：稳定拦住典型越界，不替代专业判断——因此 `uncertainties` 与报告一起交付。
- **幂等性**：对已合规文本再次润色应输出全量 `no-change`（`scripts/selftest.py` 的恒等润色不变性：0 硬违规 0 警告）。

## 用评分表盲评

拿 `scoring-sheet.md` 对两份 `polished_*.example.md` 打分：第 5、6 项（没改坏）与第 8 项（理由可判断）是分差最大的三项；第 1 项（硬错误清除）两者接近——这正是"最小编辑"的取舍：不为"看起来改得多"加分。
