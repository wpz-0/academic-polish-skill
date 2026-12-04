# 最小调用示例（标注为示例，非正式案例）

> 本页所有输入、调用与输出均为**示意**，用于说明接口与完整使用流程，不冒充正式评测案例结果。
> 示例全文由本 Skill 的脚本真实运行得到（`build_result.py` → `polish_check.py`），可用 `scripts/selftest.py` 复现同类检查。

## 1. 输入（示意）：`/input/case.json`

```json
{
  "case_id": "example-001",
  "register": "journal",
  "task": "润色下面摘要与引言的英文：修正语法与用词错误，统一术语，删除口语化表述；不得改变结论强度、数值、引用与图表指向。",
  "text": "Abstract\nDeep learning has been widely applied to medical image segmentation, and many works suggest that attention modules improve the performance of the network [12]. In this study, we proposes a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases. The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0. 83 (Table 1). This is a really important finding, and the improvement is associated with the reduction of false positives (Fig. 2).\n\n1 Introduction\nUltrasound segmentation remains difficult because of speckle noise and low contrast. The attention unit was designed to address this problem, and we describe its architecture in Section 2. The variable $\\alpha$ controls the fusion weight as in Eq. (1).",
  "output_contract": ["register", "language", "status", "status_reason", "polished_text", "edits", "terminology", "hedge_changes", "uncertainties"]
}
```

示例中埋设的典型问题：`we proposes`（主谓一致）、`many works suggest`（搭配）、`0. 83`（格式）、`really important`（口语）、`the module` / `attention unit`（术语漂移）。正确做法是**只改这五处**，其余句子记 `no-change`，并且不把 `suggest` 改成 `demonstrate`、不把 `associated with` 改成 `cause`。

## 2. 调用（示意）

```bash
# 第 0 步：定位输入（原文字段 text；output_contract 见 case.json）
mkdir -p /app/work/edits /app/output
# 第 1 步：写 work/meta.json（source_field/register/language/terminology，术语冻结）
# 第 2 步：逐节写 work/edits/01-*.json（逐句记录，不需要另写润色稿）
# 第 3 步：装配 + 守恒门 + 定稿（--finalize 写入 verification）
SK=/skills/weekly-skill
python3 $SK/scripts/build_result.py --work /app/work --case /input/case.json --out /app/output/result.json
python3 $SK/scripts/polish_check.py --work /app/work --result /app/output/result.json --case /input/case.json --report /app/output/check_report.json --finalize
```

## 3. 中间文件（示意）：`work/edits/01-abstract.json` 节选

```json
[
 {"location": "Abstract ¶1 s1",
  "original": "Deep learning has been widely applied to medical image segmentation, and many works suggest that attention modules improve the performance of the network [12].",
  "revised": "Deep learning has been widely applied to medical image segmentation, and many studies suggest that attention modules improve the performance of the network [12].",
  "type": "usage", "reason": "works 指文献时搭配不当，改为 studies；限定词 suggest 与引用 [12] 原样保留"},
 {"location": "Abstract ¶1 s2",
  "original": "In this study, we proposes a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases.",
  "revised": "In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the LAM was evaluated on a dataset of 312 cases.",
  "type": "grammar", "reason": "主谓一致：we proposes → we propose；同句 the module 改为 LAM（术语统一，次要类型 terminology）；数值 312 未动"},
 {"location": "Abstract ¶1 s3",
  "original": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0. 83 (Table 1).",
  "revised": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1).",
  "type": "format", "reason": "仅格式，未改数值：删除 0. 83 中的多余空格"},
 {"location": "Abstract ¶1 s4",
  "original": "This is a really important finding, and the improvement is associated with the reduction of false positives (Fig. 2).",
  "revised": "This is an important finding, and the improvement is associated with a reduction in false positives (Fig. 2).",
  "type": "register", "reason": "删除口语强化词 really，保持学术中性；相关表述 associated with 与 Fig. 2 指向保留"}
]
```

引言中的 `The attention unit was designed ...` 改为 `The lightweight attention module (LAM) was designed ...`，type 标 `terminology`；`$\alpha$`、`Eq. (1)`、`Section 2` 所在句记 `no-change`。

## 4. 输出（示意）：`/app/output/result.json` 节选

```json
{
  "case_id": "example-001",
  "register": "journal",
  "language": "en",
  "status": "success",
  "status_reason": "",
  "terminology": [
    {"term": "lightweight attention module (LAM)", "final": "lightweight attention module (LAM)",
     "variants": ["attention unit", "the module"], "first_at": "Abstract ¶1 s2",
     "note": "引言中的 attention unit 与方法中的 the module 均指 LAM，统一为 LAM"}
  ],
  "hedge_changes": [],
  "uncertainties": []
}
```

`polished_text` 为两节拼接的完整润色稿；`edits` 共 9 条（5 条改动 + 4 条 `no-change`），覆盖原文全部 12 个句子单元。

## 5. 守恒门输出（示意）：`/app/output/check_report.json` 摘要

```
守恒门结果: 通过 | 硬违规 0 | 警告 0
检查项: contract pass | coverage pass | traceability pass | numbers_units pass | citations_pointers pass | formulas pass | hedge_strength pass | causal_direction pass | negation pass | terminology pass | edit_type pass | source pass
  契约字段 10 个 | 原文句子 12，已覆盖 12 | edits 9（改动 5 / no-change 4）| 术语 1
```

若把 `suggest` 改成 `demonstrate`、把 `[12]` 写成 `[13]`、把 `associated with` 改成 `caused by`、把 `the module` 留在润色稿里，或漏记一句，守恒门会分别报 `hedge_upgrade` / `protected_citation` / `causal_drift` / `term_inconsistent` / `coverage_gap`，并以退出码 1 阻止"通过"。

## 6. 中译英示意（仅说明 type=translation 的用法）

| original（中文） | revised（英文） | type | reason |
|---|---|---|---|
| 结果表明，该方法可能将 Dice 系数提升至 0.87（表 1）。 | The results indicate that the method may raise the Dice score to 0.87 (Table 1). | translation | 表明→indicate（4 级）、可能→may（2 级）等级对齐；表 1→Table 1 等价 |
| 这一提升与假阳性减少相关。 | This improvement is associated with a reduction in false positives. | translation | 相关→associated with，未译成因果 |
| 该方法的精度得到了很大的提升。 | The accuracy of the method is considerably improved. | translation | 删除口语化"很大的"，不补"显著（significant）" |
