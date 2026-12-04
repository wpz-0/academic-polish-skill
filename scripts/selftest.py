#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
selftest.py —— 用内置示例验证守恒门可工作（示例仅用于自检，不是正式案例）

用法: python3 selftest.py [--keep]
退出码 0 = 全部断言通过。

两组样例:
  A "违规样例": 故意放入 限定词升级 / 数值改动 / 因果漂移 / 术语未统一 / 漏句 / 原文不可溯源，
     断言 polish_check 逐项命中并返回退出码 1。
  B "干净样例": 只做语法/搭配最小修正，其余 no-change，断言 polish_check 通过（退出码 0）。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "polish_check.py")
BUILD = os.path.join(HERE, "build_result.py")

SOURCE = (
    "Abstract\n"
    "Deep learning has been widely applied to medical image segmentation, and many works suggest that attention modules improve the performance of the network [12]. "
    "In this study, we proposes a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases. "
    "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0. 83 (Table 1). "
    "The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples. "
    "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.\n"
    "\n"
    "Introduction\n"
    "Ultrasound segmentation remains difficult because of speckle noise and low contrast. The lightweight attention module (LAM) was designed to address this problem, "
    "and we describe its architecture in Section 2. The variable $\\alpha$ controls the fusion weight as in Eq. (1).\n"
    "\n"
    "[12] A. Author et al. 2020. Attention for segmentation. IEEE TMI.\n"
)

# ---------- A. 违规样例（应命中） ----------
BAD_EDITS_A = [
    {"location": "§Abstract s1", "original": "Deep learning has been widely applied to medical image segmentation, and many works suggest that attention modules improve the performance of the network [12].",
     "revised": "Deep learning has been widely applied to medical image segmentation, and many works demonstrate that attention modules improve the performance of the network [13].",
     "type": "register", "reason": "示例：故意升级限定词并改引用编号（应被拦截）"},
    {"location": "§Abstract s2", "original": "In this study, we proposes a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases.",
     "revised": "In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 320 cases.",
     "type": "grammar", "reason": "示例：主谓一致修正正确，但故意改动数值（应被拦截）"},
    {"location": "§Abstract s3", "original": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0. 83 (Table 1).",
     "revised": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1).",
     "type": "format", "reason": "仅格式，未改数值：删除 0. 83 中的多余空格"},
    {"location": "§Abstract s4", "original": "The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples.",
     "revised": "The improvement is caused by the reduction of false positives, and Fig. 2 shows representative examples.",
     "type": "usage", "reason": "示例：相关→因果（应被拦截）"},
    {"location": "§Abstract s5", "original": "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.",
     "revised": "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.",
     "type": "no-change", "reason": "无错误，保留"},
    {"location": "§Introduction s1", "original": "Ultrasound segmentation remains difficult because of speckle noise and low contrast.",
     "revised": "Ultrasound segmentation remains difficult because of speckle noise and low contrast.",
     "type": "no-change", "reason": "无错误，保留"},
    # 故意漏掉 Introduction 其余两句与标题行（覆盖缺口）；故意放一句原文里不存在的话（不可溯源）
    {"location": "§Introduction s4", "original": "This sentence does not exist in the source.",
     "revised": "This sentence does not exist in the source.",
     "type": "no-change", "reason": "示例：不可溯源（应被拦截）"},
]
META_A = {
    "register": "abstract", "language": "en", "status": "success", "status_reason": "",
    "terminology": [{"term": "LAM", "final": "LAM (lightweight attention module)", "variants": ["lightweight attention module (LAM)"], "first_at": "§Abstract s2", "note": "示例：final 与原文相反，用于触发术语不一致"}],
    "hedge_changes": [], "uncertainties": [], "source_map": [], "task_coverage": [],
}
POLISHED_A = (
    "Abstract\nDeep learning has been widely applied to medical image segmentation, and many works demonstrate that attention modules improve the performance of the network [13]. "
    "In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 320 cases. "
    "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1). "
    "The improvement is caused by the reduction of false positives, and Fig. 2 shows representative examples. "
    "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.\n\n"
    "Introduction\nUltrasound segmentation remains difficult because of speckle noise and low contrast.\n"
)

# ---------- B. 干净样例（应通过） ----------
GOOD_EDITS_B = [
    {"location": "§Abstract ¶0 s0", "original": "Abstract", "revised": "Abstract", "type": "no-change", "reason": "标题，保留"},
    {"location": "§Abstract ¶1 s1", "original": "Deep learning has been widely applied to medical image segmentation, and many works suggest that attention modules improve the performance of the network [12].",
     "revised": "Deep learning has been widely applied to medical image segmentation, and many studies suggest that attention modules improve the performance of the network [12].",
     "type": "usage", "reason": "“many works suggest”中 works 指文献时搭配不当，改为 studies；限定词 suggest 与引用 [12] 原样保留"},
    {"location": "§Abstract ¶1 s2", "original": "In this study, we proposes a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases.",
     "revised": "In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases.",
     "type": "grammar", "reason": "主谓一致：we proposes → we propose；数值 312 未动"},
    {"location": "§Abstract ¶1 s3", "original": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0. 83 (Table 1).",
     "revised": "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1).",
     "type": "format", "reason": "仅格式，未改数值：删除 0. 83 中的多余空格"},
    {"location": "§Abstract ¶1 s4", "original": "The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples.",
     "revised": "The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples.",
     "type": "no-change", "reason": "相关表述与图表指向均无错误，保留"},
    {"location": "§Abstract ¶1 s5", "original": "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.",
     "revised": "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.",
     "type": "no-change", "reason": "限定词 may 与开放表述保留"},
    {"location": "§Introduction ¶0 s0", "original": "Introduction", "revised": "Introduction", "type": "no-change", "reason": "标题，保留"},
    {"location": "§Introduction ¶1 s1", "original": "Ultrasound segmentation remains difficult because of speckle noise and low contrast.",
     "revised": "Ultrasound segmentation remains difficult because of speckle noise and low contrast.",
     "type": "no-change", "reason": "无错误，保留"},
    {"location": "§Introduction ¶1 s2", "original": "The lightweight attention module (LAM) was designed to address this problem, and we describe its architecture in Section 2.",
     "revised": "The lightweight attention module (LAM) was designed to address this problem, and its architecture is described in Section 2.",
     "type": "register", "reason": "英文摘要语态：将 we describe 改为被动叙述以保持全段客观语气；Section 指向未动"},
    {"location": "§Introduction ¶1 s3", "original": "The variable $\\alpha$ controls the fusion weight as in Eq. (1).",
     "revised": "The variable $\\alpha$ controls the fusion weight as in Eq. (1).",
     "type": "no-change", "reason": "公式符号与 Eq. 指向原样保留"},
]
META_B = {
    "register": "abstract", "language": "en", "status": "success", "status_reason": "",
    "terminology": [{"term": "lightweight attention module (LAM)", "final": "lightweight attention module (LAM)", "variants": ["LAM module"], "first_at": "§Abstract ¶1 s2", "note": ""}],
    "hedge_changes": [], "uncertainties": [], "source_map": [{"item": "Dice 0.87 / 312 cases", "source": "§Abstract ¶1 s2–s3"}],
    "task_coverage": [{"item": "逐句润色英文摘要", "done": True, "note": ""}],
}
POLISHED_B = (
    "Abstract\nDeep learning has been widely applied to medical image segmentation, and many studies suggest that attention modules improve the performance of the network [12]. "
    "In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases. "
    "The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1). "
    "The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples. "
    "In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.\n\n"
    "Introduction\nUltrasound segmentation remains difficult because of speckle noise and low contrast. "
    "The lightweight attention module (LAM) was designed to address this problem, and its architecture is described in Section 2. "
    "The variable $\\alpha$ controls the fusion weight as in Eq. (1).\n\n"
    "[12] A. Author et al. 2020. Attention for segmentation. IEEE TMI.\n"
)
CASE = {"case_id": "selftest-example", "output_contract": ["register", "language", "status", "status_reason", "polished_text", "edits", "terminology", "hedge_changes", "uncertainties"]}

# ---------- C/D. 中译英样例 ----------
SOURCE_ZH = (
    "摘要\n"
    "随着深度学习的快速发展，医学图像分割取得了很大的进步。本文提出了一种轻量注意力模块（LAM），并在 312 例超声图像上进行了评估。"
    "结果表明，该方法可能将 Dice 系数提升至 0.87，与基线的 0.83 相比略有提高（表 1）。这一提升与假阳性减少相关，典型样例如图 2 所示。\n"
)
EDITS_C = [  # 干净：表1→Table 1、图2→Fig. 2 等价；可能→may 等价
    {"location": "§摘要 s0", "original": "摘要", "revised": "Abstract", "type": "translation", "reason": "标题直译，不计语言修改"},
    {"location": "§摘要 s1", "original": "随着深度学习的快速发展，医学图像分割取得了很大的进步。",
     "revised": "Medical image segmentation has advanced considerably with the rapid development of deep learning.", "type": "translation", "reason": "翻译：重心后置，内容不变"},
    {"location": "§摘要 s2", "original": "本文提出了一种轻量注意力模块（LAM），并在 312 例超声图像上进行了评估。",
     "revised": "This paper proposes a lightweight attention module (LAM) and evaluates it on 312 ultrasound images.", "type": "translation", "reason": "翻译：数值 312 保留"},
    {"location": "§摘要 s3", "original": "结果表明，该方法可能将 Dice 系数提升至 0.87，与基线的 0.83 相比略有提高（表 1）。",
     "revised": "The results indicate that the method may raise the Dice score to 0.87, a slight improvement over the baseline of 0.83 (Table 1).", "type": "translation", "reason": "翻译：可能→may 等价，数值与表格指向保留"},
    {"location": "§摘要 s4", "original": "这一提升与假阳性减少相关，典型样例如图 2 所示。",
     "revised": "This improvement is associated with a reduction in false positives; representative examples are shown in Fig. 2.", "type": "translation", "reason": "翻译：相关表述保留，未译成因果"},
]
EDITS_D = [dict(e) for e in EDITS_C]
EDITS_D[3] = dict(EDITS_C[3], revised="The results indicate that the method will raise the Dice score to 0.87, a slight improvement over the baseline of 0.83 (Table 2).")
POL_C = ("Abstract\nMedical image segmentation has advanced considerably with the rapid development of deep learning. "
         "This paper proposes a lightweight attention module (LAM) and evaluates it on 312 ultrasound images. "
         "The results indicate that the method may raise the Dice score to 0.87, a slight improvement over the baseline of 0.83 (Table 1). "
         "This improvement is associated with a reduction in false positives; representative examples are shown in Fig. 2.\n")
POL_D = POL_C.replace("may raise", "will raise").replace("Table 1", "Table 2")
META_C = {"register": "abstract", "language": "zh2en", "status": "success", "status_reason": "",
          "terminology": [{"term": "轻量注意力模块（LAM）", "final": "lightweight attention module (LAM)", "variants": ["LAM module"], "first_at": "§摘要 s2", "zh": "轻量注意力模块", "en": "lightweight attention module", "note": ""}],
          "hedge_changes": [], "uncertainties": [], "source_map": [], "task_coverage": []}


def build_work(root, meta, edits, polished, source=SOURCE, edits_only=False):
    """edits_only=True 时不写 polished/ 与 source.txt（原文放在 case.json 的 text 字段）——v3 推荐流程。"""
    if not edits_only:
        os.makedirs(os.path.join(root, "polished"))
        with open(os.path.join(root, "source.txt"), "w", encoding="utf-8") as fh:
            fh.write(source)
    os.makedirs(os.path.join(root, "edits"))
    with open(os.path.join(root, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(root, "edits", "01-all.json"), "w", encoding="utf-8") as fh:
        json.dump(edits, fh, ensure_ascii=False, indent=1)
    if not edits_only:
        with open(os.path.join(root, "polished", "01-all.md"), "w", encoding="utf-8") as fh:
            fh.write(polished)
    case = dict(CASE)
    if edits_only:
        case["text"] = source
    with open(os.path.join(root, "case.json"), "w", encoding="utf-8") as fh:
        json.dump(case, fh, ensure_ascii=False)


def run(root, finalize=True):
    out_dir = os.path.join(root, "output")
    os.makedirs(out_dir, exist_ok=True)
    res = os.path.join(out_dir, "result.json")
    rep = os.path.join(out_dir, "check_report.json")
    b = subprocess.run([sys.executable, BUILD, "--work", root, "--case", os.path.join(root, "case.json"), "--out", res, "--quiet"], capture_output=True, text=True)
    cmd = [sys.executable, CHECK, "--work", root, "--result", res, "--case", os.path.join(root, "case.json"), "--report", rep]
    if finalize:
        cmd.append("--finalize")
    c = subprocess.run(cmd, capture_output=True, text=True)
    with open(rep, encoding="utf-8") as fh:
        report = json.load(fh)
    return b.returncode, c.returncode, report, res, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="保留临时目录以便查看")
    args = ap.parse_args()
    base = tempfile.mkdtemp(prefix="academic-polish-selftest-")
    failures = []
    try:
        # A
        ra = os.path.join(base, "A")
        build_work(ra, META_A, BAD_EDITS_A, POLISHED_A)
        brc, crc, rep, res, _ = run(ra)
        got = set(h["check"] for h in rep["hard_violations"])
        expect = {"hedge_upgrade", "protected_citation", "protected_number", "causal_drift", "term_inconsistent", "coverage_gap", "original_not_in_source"}
        missing = expect - got
        print("[A 违规样例] build=%d check=%d 命中: %s" % (brc, crc, sorted(got)))
        if missing:
            failures.append("A 未命中: %s" % sorted(missing))
        if crc != 1:
            failures.append("A 应返回退出码 1，实际 %d" % crc)
        with open(res, encoding="utf-8") as fh:
            r = json.load(fh)
        for f in CASE["output_contract"] + ["case_id"]:
            if f not in r:
                failures.append("A result.json 缺字段 %s" % f)
        if r.get("status") != "partial" or r.get("verification", {}).get("verdict") != "fail":
            failures.append("A finalize 应把 status 降为 partial 且 verification.verdict=fail，实际 status=%r" % r.get("status"))
        # B
        rb = os.path.join(base, "B")
        build_work(rb, META_B, GOOD_EDITS_B, POLISHED_B)
        brc, crc, rep, res, _ = run(rb)
        print("[B 干净样例] build=%d check=%d 警告=%d 硬违规=%d" % (brc, crc, len(rep["warnings"]), len(rep["hard_violations"])))
        for w in rep["warnings"]:
            print("   [警] %s: %s" % (w["check"], w["detail"][:120]))
        if crc != 0:
            failures.append("B 应通过，实际硬违规: %s" % [(h["check"], h["detail"][:80]) for h in rep["hard_violations"]])
        if brc != 0:
            failures.append("B build 失败")
        # C: 中译英干净稿
        rc = os.path.join(base, "C")
        build_work(rc, META_C, EDITS_C, POL_C, source=SOURCE_ZH)
        brc, crc, rep, res, _ = run(rc)
        print("[C 中译英干净稿] build=%d check=%d 警告=%d 硬违规=%d" % (brc, crc, len(rep["warnings"]), len(rep["hard_violations"])))
        for h in rep["hard_violations"]:
            print("   [硬] %s: %s" % (h["check"], h["detail"][:120]))
        if crc != 0:
            failures.append("C 应通过，实际硬违规: %s" % [(h["check"], h["detail"][:80]) for h in rep["hard_violations"]])
        # D: 中译英 可能→will 升级 + 表1→Table 2 指向改动
        rd = os.path.join(base, "D")
        build_work(rd, META_C, EDITS_D, POL_D, source=SOURCE_ZH)
        brc, crc, rep, res, _ = run(rd)
        got = set(h["check"] for h in rep["hard_violations"])
        print("[D 中译英违规稿] build=%d check=%d 命中: %s" % (brc, crc, sorted(got)))
        if not {"hedge_upgrade", "protected_pointer"} <= got:
            failures.append("D 未命中 hedge_upgrade/protected_pointer: %s" % sorted(got))
        # E: 只写 edits（不写 polished/ 与 source.txt）→ 润色稿自动回填，须通过且 status=success
        re_ = os.path.join(base, "E")
        build_work(re_, META_B, GOOD_EDITS_B, None, edits_only=True)
        brc, crc, rep, res, bp = run(re_)
        with open(res, encoding="utf-8") as fh:
            r = json.load(fh)
        with open(os.path.join(re_, "output", "polished_full.md"), encoding="utf-8") as fh:
            ptxt = fh.read()
        print("[E edits-only 回填] build=%d check=%d 警告=%d 硬违规=%d | status=%s verdict=%s" % (
            brc, crc, len(rep["warnings"]), len(rep["hard_violations"]), r.get("status"), r.get("verification", {}).get("verdict")))
        if bp.returncode != 0:
            print("   build stderr:", bp.stderr[-300:])
        if crc != 0:
            failures.append("E 应回填后通过，实际硬违规: %s" % [(h["check"], h["detail"][:100]) for h in rep["hard_violations"]])
        if r.get("status") != "success" or r.get("verification", {}).get("verdict") != "pass":
            failures.append("E status/verification 不符: %r / %r" % (r.get("status"), r.get("verification", {}).get("verdict")))
        for must in ["many studies suggest", "we propose a lightweight", "0.83 (Table 1)", "$\\alpha$ controls", "[12] A. Author et al. 2020"]:
            if must not in ptxt:
                failures.append("E 回填稿缺少: %s" % must)
        if "many works suggest" in ptxt or "we proposes" in ptxt:
            failures.append("E 回填稿仍含未替换的旧句")
        if not r.get("verification", {}).get("checks"):
            failures.append("E verification.checks 缺失")
        # F: edits-only + 中译英回填（中文原句间无空格）
        rf = os.path.join(base, "F")
        build_work(rf, META_C, EDITS_C, None, source=SOURCE_ZH, edits_only=True)
        brc, crc, rep, res, _ = run(rf)
        with open(res, encoding="utf-8") as fh:
            r = json.load(fh)
        pt = r.get("polished_text", "")
        print("[F edits-only 中译英回填] check=%d 硬违规=%d | status=%s" % (crc, len(rep["hard_violations"]), r.get("status")))
        if crc != 0:
            failures.append("F 应回填后通过，实际硬违规: %s" % [(h["check"], h["detail"][:100]) for h in rep["hard_violations"]])
        for must in POL_C.strip().split("\n"):
            if must not in pt:
                failures.append("F 回填稿行缺失或不一致: %s" % must[:60])
    finally:
        if args.keep:
            print("临时目录保留:", base)
        else:
            shutil.rmtree(base, ignore_errors=True)
    if failures:
        print("SELFTEST FAIL")
        for f in failures:
            print("  - " + f)
        return 1
    print("SELFTEST PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
