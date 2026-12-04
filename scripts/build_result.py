#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_result.py —— 从工作目录装配 result.json 与 polished_full.md

用法:
  python3 build_result.py --work /app/work --case /input/case.json --out /app/output/result.json

工作目录布局（由执行 Agent 分批写入，只有 edits/NN-*.json 与 meta.json 是必需的）:
  work/edits/NN-*.json          逐句记录数组 [{location, original, revised, type, reason}]（必需，按文件名排序）
  work/meta.json               register/language/status/status_reason/terminology/hedge_changes/
                               uncertainties/source_map/task_coverage 以及 output_contract 的其他字段（必需）
  work/source.txt              原文逐字拷贝（可选；缺省时从 case.json 读取，可用 meta.json 的 source_field 指定字段）
  work/polished/NN-*.md         润色后文本（可选；缺省时由 edits 的 revised 按原文结构自动回填生成）

行为:
  - polished_text 的生成顺序：有 work/polished/*.md → 按文件名排序拼接；
    否则 → 以原文为骨架，按 edits 顺序把每句 original 替换为 revised（标题/公式/参考文献/段落结构保持原样）。
    这样 edits 与 polished_text 天然一致，Agent 只需写一份文件。
  - case_id 一律取自 case.json（meta.json 中的 case_id 被忽略并告警）
  - output_contract 字段：来自 case.json（list / dict / {fields|required}），缺省用默认字段集
  - meta.json 缺的字段填 null 并打印提醒（守恒门会把 null 判为硬违规，便于发现）
  - 同时写出 polished_full.md（润色稿可编辑副本）与 build_report.json
只依赖 Python 3.8+ 标准库。
"""
import argparse
import glob
import json
import os
import re
import sys

DEFAULT_FIELDS = ["case_id", "register", "language", "status", "status_reason", "polished_text",
                  "edits", "terminology", "hedge_changes", "uncertainties", "source_map", "task_coverage"]
_WS = re.compile(r"\s+")


def norm(s):
    import unicodedata
    return _WS.sub("", unicodedata.normalize("NFKC", s or ""))


def contract_fields(case):
    oc = case.get("output_contract") if isinstance(case, dict) else None
    fields = None
    if isinstance(oc, list) and oc:
        fields = [str(x) for x in oc]
    elif isinstance(oc, dict):
        if isinstance(oc.get("fields"), list) and oc["fields"]:
            fields = [str(x) for x in oc["fields"]]
        elif isinstance(oc.get("required"), list):
            fields = [str(x) for x in oc["required"]] + [str(x) for x in oc.get("optional", []) if x]
        elif oc:
            fields = [str(k) for k in oc.keys() if not str(k).startswith("_")]
    if not fields:
        fields = list(DEFAULT_FIELDS)
        note = "case.json 未提供 output_contract，使用默认字段集"
    else:
        note = "字段来自 case.json output_contract"
    if "case_id" not in fields:
        fields.insert(0, "case_id")
    for f in ("polished_text", "edits"):
        if f not in fields:
            fields.append(f)
    return fields, note


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------- 源文本定位 ----------
def _get_path(obj, path):
    cur = obj
    for part in str(path).split("."):
        if not part:
            continue
        if isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except Exception:  # noqa
                return None
        elif isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def _walk_strings(obj, path="$"):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_strings(v, path + "." + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, path + "[%d]" % i)


def detect_source(case):
    """最长字符串字段（排除 task/instruction 类字段）。返回 (path, text)。"""
    best = ("", "")
    for p, s in _walk_strings(case):
        if len(s) > len(best[1]) and not p.rsplit(".", 1)[-1].lower() in (
                "instructions", "instruction", "task", "prompt", "description", "output_contract"):
            best = (p, s)
    return best


def resolve_source(work, case, meta, notes):
    """优先级: work/source.txt > meta.source_field(s) > case.json 自动探测。返回 (text, note)。"""
    src_path = os.path.join(work, "source.txt")
    if os.path.exists(src_path):
        return open(src_path, encoding="utf-8").read(), "source.txt"
    sf = meta.get("source_field") or meta.get("source_fields")
    if sf and isinstance(case, dict):
        parts = []
        paths = sf if isinstance(sf, list) else [sf]
        for p in paths:
            v = _get_path(case, p)
            if isinstance(v, str):
                parts.append(v)
            elif isinstance(v, list):
                parts += [x for x in v if isinstance(x, str)]
        if parts:
            return "\n\n".join(parts), "case.json:%s" % sf
    if case:
        p, s = detect_source(case)
        if len(s) > 20:
            return s, "case.json 自动探测 %s（可在 meta.json 用 source_field 指定）" % p
    notes.append("警告: 找不到原文（work/source.txt 不存在，case.json 也无法自动探测）")
    return "", "none"


# ---------- 润色稿回填 ----------
_ASCII_WORD = re.compile(r"[A-Za-z0-9)\]\}\"'.,;:?!]")


def _spacing(prev_ch, revised, nxt_ch):
    """中译英时中文原句间没有空格；换成英文后若两侧都是 ASCII 词字符则补空格。返回 (前补, 后补)。"""
    a = " " if (prev_ch and _ASCII_WORD.search(prev_ch) and revised and _ASCII_WORD.search(revised[0])) else ""
    b = " " if (revised and nxt_ch and _ASCII_WORD.search(revised[-1]) and _ASCII_WORD.search(nxt_ch)) else ""
    return a, b


def reconstruct_polished(source, edits):
    """以原文为骨架，按顺序把 original 替换为 revised。返回 (text, n_replaced, n_missed)。

    判定是否替换看原始字符串（去首尾空白后）是否不同；定位先精确、再按归一化（去空白）匹配。
    """
    text = source
    cursor = 0
    replaced = missed = 0
    for e in edits:
        o, r = (e.get("original") or "").strip(), e.get("revised")
        if not o or not isinstance(r, str):
            continue
        r = r.strip()
        pos = text.find(o, cursor)
        changed = o != r
        if pos < 0 and len(o) >= 20:
            # 归一化匹配：找前缀位置，再按归一化等长片段校验
            on = norm(o)
            for m in re.finditer(re.escape(o[:15]), text[cursor:]):
                cand = cursor + m.start()
                for end in range(cand + len(o) - 5, cand + len(o) + 12):
                    if on == norm(text[cand:end]):
                        pos, o = cand, text[cand:end]
                        break
                if pos >= 0:
                    break
        if pos < 0:
            if changed:
                missed += 1
            continue
        end = pos + len(o)
        if changed:
            a, b = _spacing(text[pos - 1:pos], r, text[end:end + 1])
            text = text[:pos] + a + r + b + text[end:]
            cursor = pos + len(a) + len(r)
            replaced += 1
        else:
            cursor = end
    return text, replaced, missed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    notes = []

    case = load_json(args.case) if os.path.exists(args.case) else {}
    fields, fnote = contract_fields(case)
    notes.append(fnote)

    meta_path = os.path.join(args.work, "meta.json")
    meta = load_json(meta_path) if os.path.exists(meta_path) else {}
    if not meta:
        notes.append("警告: work/meta.json 不存在")

    # edits：按文件名排序拼接，逐条校验基本结构
    edit_files = sorted(glob.glob(os.path.join(args.work, "edits", "*.json")))
    edits = []
    bad = 0
    for p in edit_files:
        try:
            arr = load_json(p)
        except Exception as e:  # noqa
            notes.append("错误: %s 不是合法 JSON (%s)，已跳过" % (os.path.basename(p), e))
            bad += 1
            continue
        if isinstance(arr, dict) and isinstance(arr.get("edits"), list):
            arr = arr["edits"]
        if not isinstance(arr, list):
            notes.append("错误: %s 不是数组，已跳过" % os.path.basename(p))
            bad += 1
            continue
        for e in arr:
            if isinstance(e, dict) and all(k in e for k in ("location", "original", "revised", "type", "reason")):
                edits.append(e)
            else:
                bad += 1
    if bad:
        notes.append("警告: %d 条 edits 记录结构不完整，已丢弃" % bad)

    # 润色稿：显式文件优先；否则由 edits 回填
    pol_files = sorted(glob.glob(os.path.join(args.work, "polished", "*.md")))
    source, src_note = resolve_source(args.work, case, meta, notes)
    if pol_files:
        sections = []
        for p in pol_files:
            txt = open(p, encoding="utf-8").read().strip("\n")
            if txt.strip():
                sections.append(txt)
        polished_text = "\n\n".join(sections)
        pol_note = "polished_text 来自 work/polished/*.md（%d 个文件）" % len(pol_files)
    else:
        polished_text, n_rep, n_miss = reconstruct_polished(source, edits)
        pol_note = "polished_text 由 edits 回填生成：%d 处替换，%d 处原句未在原文中定位（保持原样，守恒门会报）" % (n_rep, n_miss)
        if n_miss:
            notes.append("警告: " + pol_note)
    if not polished_text.strip():
        notes.append("警告: polished_text 为空（无 polished/*.md，edits 也无法回填）")

    case_id = case.get("case_id") if isinstance(case, dict) else None
    if "case_id" in meta and case_id is not None and str(meta["case_id"]) != str(case_id):
        notes.append("注意: meta.json 的 case_id 与 case.json 不一致，已以 case.json 为准")
    if case_id is None:
        case_id = meta.get("case_id")
        notes.append("警告: case.json 无 case_id，使用 meta.json 的值")

    result = {}
    for f in fields:
        if f == "case_id":
            result[f] = case_id
        elif f == "polished_text":
            result[f] = polished_text
        elif f == "edits":
            result[f] = edits
        elif f == "terminology":
            result[f] = meta.get("terminology") or meta.get("terms") or []
        elif f in meta:
            result[f] = meta[f]
        elif f in case and f not in ("output_contract",):
            result[f] = case[f]
        else:
            result[f] = None
            notes.append("提醒: 契约字段 '%s' 在 meta.json 中未提供，已填 null（守恒门将判为硬违规）" % f)
    if result.get("status") in (None, ""):
        result["status"] = "partial"
        notes.append("提醒: meta.json 未给 status，按诚实原则默认 partial")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    out_dir = os.path.dirname(os.path.abspath(args.out))
    with open(os.path.join(out_dir, "polished_full.md"), "w", encoding="utf-8") as fh:
        fh.write(polished_text + "\n")
    with open(os.path.join(out_dir, "build_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"notes": notes, "source": src_note, "polished_mode": pol_note,
                   "polished_files": [os.path.basename(p) for p in pol_files],
                   "edit_files": [os.path.basename(p) for p in edit_files], "edits": len(edits),
                   "fields": fields}, fh, ensure_ascii=False, indent=2)

    if not args.quiet:
        print("已写出 %s" % args.out)
        print("  字段 %d 个 | 原文来源: %s | %s | edits 文件 %d 个，记录 %d 条" % (
            len(fields), src_note, pol_note, len(edit_files), len(edits)))
        for n in notes:
            print("  - " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
