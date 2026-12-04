#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
polish_check.py —— 学术润色守恒门（Conservation Gate）

用法:
  python3 polish_check.py --work /app/work --result /app/output/result.json \
      [--case /input/case.json] [--report /app/output/check_report.json] [--finalize]

输入:
  原文      优先 work/source.txt；否则 meta.json 的 source_field 指定的 case.json 字段；否则自动探测最长字符串字段
  result.json            build_result.py 装配出的结果

检查项（硬违规 → 退出码 1；警告 → 需在 uncertainties / reason 中说明）:
  契约完整性、逐句覆盖、原文可溯源、改句在润色稿中、数值/单位、引用/图表/公式、
  限定词升降级、因果漂移、否定范围、术语一致性、类型一致、reason 必填；
  警告：量词变化、缩写首现未展开、口语词、中文第一人称。

--finalize: 把逐项检查结果写入 result.json 的 verification 字段（checks: name/status/count），
  并按校验结果决定状态——存在硬违规而 status=success 时降为 partial 并写明原因（状态由校验决定）。

只依赖 Python 3.8+ 标准库。
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TYPES = {"grammar", "usage", "register", "terminology", "clarity", "format", "translation", "no-change"}
DEFAULT_FIELDS = ["case_id", "register", "language", "status", "status_reason", "polished_text",
                  "edits", "terminology", "hedge_changes", "uncertainties", "source_map", "task_coverage"]

# ---------- 归一化 ----------
_WS = re.compile(r"\s+")


def norm(s):
    """去空白 + NFKC，用于包含关系与多重集比对。"""
    if s is None:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    return _WS.sub("", s)


# ---------- 分句 ----------
_REF_LINE = re.compile(r"^\s*(\[\d+\]\s*\S.*|\\bibitem.*|\d+\.\s+[A-Z][^\n]{20,}\.\s*[A-Z][^\n]*\d{4})$")
_EQ_LINE = re.compile(r"^\s*(\$\$.*\$\$|\\begin\{(equation|align|gather)\*?}.*\\end\{(equation|align|gather)\*?})\s*$")
# 不在其后切句的缩写（英文）
_ABBREV = ("et al.", "Eq.", "Eqs.", "Fig.", "Figs.", "e.g.", "i.e.", "vs.", "cf.", "No.", "Sec.", "Tab.", "Ref.", "Refs.", "Dr.", "etc.", "ca.", "al.", "Resp.", "Approx.")
_MATH_OPEN = re.compile(r"^\s*(\$\$|\\begin\{(equation|align|gather|eqnarray|multline)\*?})")
_STRUCT = re.compile(r"^(#{1,6}\s|\||```|---)")


def _split_prose(line):
    """单行内按 。！？；!?; 与句号切句；保护小数、缩写（et al./Eq./Fig.）。"""
    parts, buf, i, n = [], "", 0, len(line)
    while i < n:
        ch = line[i]
        buf += ch
        if ch in "。！？；!?;":
            parts.append(buf)
            buf = ""
            i += 1
            while i < n and line[i].isspace():
                i += 1
            continue
        if ch == ".":
            nxt = line[i + 1:i + 2]
            if nxt.isdigit():            # 3.0 / 0.87 / 2.1
                i += 1
                continue
            tail = buf[-8:]
            if any(tail.endswith(a) for a in _ABBREV):
                i += 1
                continue
            j = i + 1
            while j < n and line[j].isspace():
                j += 1
            if j < n and j > i + 1 and (line[j].isupper() or line[j].isdigit() or line[j] in "([\"'“‘"):
                parts.append(buf)
                buf = ""
                i = j
                continue
        i += 1
    if buf.strip():
        parts.append(buf)
    return parts


def split_sentences(text):
    """返回 [(line_no, unit)]；空行跳过；标题/表格/代码围栏/参考文献/公式块作为整体单元。"""
    out = []
    lines = text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        raw = lines[i].strip()
        ln = i + 1
        if not raw:
            i += 1
            continue
        if _STRUCT.match(raw) or is_skippable(raw):
            out.append((ln, raw))
            i += 1
            continue
        m = _MATH_OPEN.match(raw)
        if m:
            # 多行公式块：从开头行收集到结束行
            opener = m.group(1)
            block = [raw]
            if opener == "$$":
                closed = raw.endswith("$$") and len(raw) > 2
            else:
                env = re.sub(r"\\begin\{|\*?}$", "", opener)
                closed = ("\\end{%s}" % env) in raw
            j = i
            while not closed and j + 1 < n:
                j += 1
                block.append(lines[j].strip())
                if opener == "$$" and lines[j].strip().endswith("$$"):
                    closed = True
                elif opener != "$$" and re.search(r"\\end\{%s\*?}" % env, lines[j]):
                    closed = True
            out.append((ln, "\n".join(block)))
            i = j + 1
            continue
        for s in _split_prose(raw):
            if len(norm(s)) >= 2:
                out.append((ln, s.strip()))
        i += 1
    return out


def is_skippable(sent):
    """参考文献条目 / 单行公式：只需在润色稿中原样存在即可，不强制逐句记录。"""
    return bool(_REF_LINE.match(sent) or _EQ_LINE.match(sent))


# ---------- 保护对象 ----------
_UNIT_LIST = [u for u in ("%|ppm|ppb|nm|μm|µm|mm|cm|dm|km|kg|mg|ng|g|mL|ml|μL|µL|L|fs|ps|ns|μs|µs|ms|min|h|d|yr|years|"
                         "°C|℃|K|GPa|MPa|kPa|Pa|THz|GHz|MHz|kHz|Hz|kV|mV|μV|µV|V|kA|mA|μA|µA|A|GW|kW|mW|μW|µW|W|kJ|mJ|eV|keV|MeV|GeV|J|"
                         "T|mT|G|kmol|mol|mM|μM|µM|nM|pM|M|kN|mN|N|m/s|km/h|mol/L|g/cm3|g/mL|cell/mm3|cells/μL").split("|")]
_UNITS = "|".join(sorted(set(_UNIT_LIST), key=len, reverse=True))
_NUM_RE = re.compile(r"\d+(?:[.,]\s*\d+)*(?:\s*(?:%s))?(?![A-Za-z])" % _UNITS, re.I)
_CITE_RE = re.compile(r"\[\d+(?:[,;\-–]\s*\d+)*\]|\(\s*[A-Z][A-Za-z\-']+(?:\s+et\s+al\.?)?(?:\s*(?:&|and)\s*[A-Z][A-Za-z\-']+)?,?\s*\d{4}[a-z]?(?:[,;]\s*\d{4}[a-z]?)*\s*\)|\\cite[a-zA-Z]*\{[^}]+\}|\\ref\{[^}]+\}|\\eqref\{[^}]+\}")
_POINTER_RE = re.compile(r"(Fig\.?|Figure|图)\s*(\d+[a-z]?)(?:\((\w)\))?|(Table|表)\s*(\d+)|(Eq\.?|式)\s*\(?(\d+[a-z]?)\)?|(Section|§)\s*(\d+(?:\.\d+)*)|(Appendix|附录)\s*([A-Z]\d*)|(Scheme)\s*(\d+)|(Algorithm)\s*(\d+)", re.I)
_PTR_CANON = {"fig": "Fig.", "figure": "Fig.", "图": "Fig.", "table": "Table", "表": "Table", "eq": "Eq.", "eq.": "Eq.", "式": "Eq.",
              "section": "Sec.", "§": "Sec.", "appendix": "App.", "附录": "App.", "scheme": "Scheme", "algorithm": "Algorithm"}


def pointer_tokens(s):
    """图表/公式/章节指向 → 规范化 (kind, number)，中英写法等价。"""
    out = Counter()
    for m in _POINTER_RE.finditer(s):
        g = [x for x in m.groups() if x]
        kind_raw = g[0]
        kind = _PTR_CANON.get(kind_raw.lower(), _PTR_CANON.get(kind_raw, kind_raw))
        rest = "".join(g[1:])
        out["%s%s" % (kind, norm(rest))] += 1
    return out
_MATH_RE = re.compile(r"\$\$[^$]+\$\$|\$[^$\n]+\$|\\\(.+?\\\)|\\\[.+?\\\]|\\begin\{(equation|align|gather|eqnarray)\*?}[\s\S]*?\\end\{\1\*?}")


def protected_tokens(s):
    """返回 (Counter, detail dict) —— 原文/改句须一致。"""
    s = unicodedata.normalize("NFKC", s or "")
    nums = Counter(norm(m.group(0)) for m in _NUM_RE.finditer(s))
    cites = Counter(norm(m.group(0)) for m in _CITE_RE.finditer(s))
    ptrs = pointer_tokens(s)
    maths = Counter(norm(m.group(0)) for m in _MATH_RE.finditer(s))
    return {"number": nums, "citation": cites, "pointer": ptrs, "math": maths}


# ---------- 限定词 ----------
def load_lexicon():
    path = os.path.join(HERE, "hedge_lexicon.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _count_terms(text, terms, lang):
    """英文按整词、不区分大小写；中文按子串。"""
    text_n = unicodedata.normalize("NFKC", text or "")
    hits = []
    for t in terms:
        if lang == "en":
            n = len(re.findall(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", text_n, flags=re.I))
        else:
            n = text_n.count(t)
        if n:
            hits.append((t, n))
    return hits


def hedge_profile(text, lex):
    prof = {}
    for lvl in ("5", "4", "3", "2", "1"):
        en = _count_terms(text, lex["levels"][lvl]["en"], "en")
        zh = _count_terms(text, lex["levels"][lvl]["zh"], "zh")
        if en or zh:
            prof[lvl] = {"en": en, "zh": zh}
    return prof


def max_level(prof):
    """无限定词的句子视为无保留断言（5 级）。"""
    return max((int(k) for k in prof.keys()), default=5)


def hedge_compare(po, pr):
    """返回 None 或 (kind, message)。kind ∈ upgrade / downgrade / shift。"""
    lo, lr = set(int(k) for k in po), set(int(k) for k in pr)
    if lo == lr:
        return None
    mo, mr = max_level(po), max_level(pr)
    fmt = lambda p: "{" + ", ".join("L%s:%s" % (k, [t for t, _ in p[k]["zh"]] + [t for t, _ in p[k]["en"]]) for k in sorted(p, key=int)) + "}"
    if mr > mo:
        return "upgrade", "限定强度升级（原 %s → 改 %s）" % (fmt(po), fmt(pr))
    if mr < mo:
        return "downgrade", "限定强度降级（原 %s → 改 %s）" % (fmt(po), fmt(pr))
    removed, added = lo - lr, lr - lo
    if removed and not added:
        return "upgrade", "较弱限定词被移除（原 %s → 改 %s），该部分主张被加强" % (fmt(po), fmt(pr))
    if added and not removed:
        return "downgrade", "新增较弱限定词（原 %s → 改 %s），该部分主张被削弱" % (fmt(po), fmt(pr))
    return "shift", "限定词集合变化但最高等级相同（原 %s → 改 %s）：某一等级的限定词被移除或新增" % (fmt(po), fmt(pr))


def _presence(text, key, lex):
    return bool(_count_terms(text, lex[key]["en"], "en") or _count_terms(text, lex[key]["zh"], "zh"))


def _count(text, terms):
    return sum(n for _, n in terms)


# ---------- 契约字段 ----------
def contract_fields(case):
    oc = case.get("output_contract") if isinstance(case, dict) else None
    fields = None
    if isinstance(oc, list):
        fields = [str(x) for x in oc]
    elif isinstance(oc, dict):
        if isinstance(oc.get("fields"), list):
            fields = [str(x) for x in oc["fields"]]
        elif isinstance(oc.get("required"), list):
            fields = [str(x) for x in oc["required"]]
            fields += [str(x) for x in oc.get("optional", []) if x]
        else:
            fields = [str(k) for k in oc.keys() if not str(k).startswith("_")]
    if not fields:
        fields = list(DEFAULT_FIELDS)
        note = "case.json 未提供 output_contract，使用默认字段集"
    else:
        note = "字段来自 case.json output_contract"
    if "case_id" not in fields:
        fields.insert(0, "case_id")
    return fields, note


# ---------- 源文本探测 ----------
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
    best = ("", "")
    for p, s in _walk_strings(case):
        if len(s) > len(best[1]) and p.rsplit(".", 1)[-1].lower() not in (
                "instructions", "instruction", "task", "prompt", "description", "output_contract"):
            best = (p, s)
    return best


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


def resolve_source(work, case, meta):
    """返回 (source, note, warned)。优先级: source.txt > meta.source_field(s) > 自动探测。"""
    src_path = os.path.join(work, "source.txt")
    if os.path.exists(src_path):
        return open(src_path, encoding="utf-8").read(), "source.txt", False
    sf = meta.get("source_field") or meta.get("source_fields")
    if sf and isinstance(case, dict):
        parts = []
        for p in (sf if isinstance(sf, list) else [sf]):
            v = _get_path(case, p)
            if isinstance(v, str):
                parts.append(v)
            elif isinstance(v, list):
                parts += [x for x in v if isinstance(x, str)]
        if parts:
            return "\n\n".join(parts), "case.json:%s" % sf, False
    if case:
        p, s = detect_source(case)
        if len(s) > 20:
            return s, "自动探测 %s（建议在 meta.json 用 source_field 指定）" % p, True
    return "", "none", False


# 检查项分组（verification.checks 的名称）
CHECK_GROUPS = [
    ("contract", "契约完整性：case_id 与 output_contract 字段齐全、非 null、status 合法", (
        "contract_missing_field", "contract_null_field", "case_id_mismatch", "status_invalid", "status_reason_required")),
    ("coverage", "逐句覆盖：原文每个句子都有 edits 记录（含 no-change）", ("coverage_gap",)),
    ("traceability", "可溯源：original 逐字来自原文，revised 出现在润色稿", (
        "original_not_in_source", "revised_not_in_polished", "original_empty", "edit_not_object", "edit_missing_key", "edit_string_type", "edits_not_list")),
    ("numbers_units", "数值与单位多重集一致", ("protected_number",)),
    ("citations_pointers", "引用编号与图表/章节指向一致（中英写法等价）", ("protected_citation", "protected_pointer")),
    ("formulas", "公式原样保留", ("protected_math",)),
    ("hedge_strength", "限定强度守恒：无升级/降级/移除，变化须记入 hedge_changes", ("hedge_upgrade", "hedge_downgrade", "hedge_shift")),
    ("causal_direction", "相关不改成因果", ("causal_drift",)),
    ("negation", "否定范围不变", ("negation_dropped", "negation_added")),
    ("terminology", "术语表 variants 不再残留", ("term_inconsistent",)),
    ("edit_type", "修改类型与 reason 一致", ("type_mismatch", "edit_type_invalid", "reason_required")),
    ("source", "原文可用", ("source_missing",)),
]


# ---------- 主流程 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--result", required=True)
    ap.add_argument("--case")
    ap.add_argument("--report")
    ap.add_argument("--finalize", action="store_true",
                    help="把 verification 写入 result.json，并按校验结果决定 status")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    hard, warns, stats = [], [], {}

    def H(check, location, detail):
        hard.append({"check": check, "location": location, "detail": detail})

    def W(check, location, detail):
        warns.append({"check": check, "location": location, "detail": detail})

    # 读 result
    try:
        with open(args.result, encoding="utf-8") as fh:
            result = json.load(fh)
    except Exception as e:  # noqa
        print("[FATAL] 无法读取 result.json: %s" % e)
        return 2
    if not isinstance(result, dict):
        print("[FATAL] result.json 不是 JSON 对象")
        return 2

    case = {}
    if args.case and os.path.exists(args.case):
        try:
            with open(args.case, encoding="utf-8") as fh:
                case = json.load(fh)
        except Exception as e:  # noqa
            W("case_unreadable", "-", "case.json 解析失败: %s" % e)
    meta_path = os.path.join(args.work, "meta.json")
    meta = {}
    if os.path.exists(meta_path):
        try:
            meta = json.load(open(meta_path, encoding="utf-8")) or {}
        except Exception:  # noqa
            meta = {}

    # 1. 契约
    fields, fnote = contract_fields(case)
    stats["contract_fields"] = fields
    for f in fields:
        if f not in result:
            H("contract_missing_field", "-", "result.json 缺少字段 '%s'（%s）" % (f, fnote))
        elif result[f] is None:
            H("contract_null_field", "-", "字段 '%s' 为 null，必须填写（无内容填 [] 或 \"\"）" % f)
    if result.get("case_id") is not None and case.get("case_id") is not None:
        if str(result["case_id"]) != str(case["case_id"]):
            H("case_id_mismatch", "-", "case_id='%s' 与 case.json 的 '%s' 不一致" % (result["case_id"], case["case_id"]))
    status = result.get("status")
    if status not in ("success", "partial", "unable"):
        H("status_invalid", "-", "status 必须为 success|partial|unable，当前 %r" % status)
    if status in ("partial", "unable") and not (result.get("status_reason") or "").strip():
        H("status_reason_required", "-", "status=%s 时必须填写 status_reason" % status)

    # 2. 源文本
    source, src_note, src_warned = resolve_source(args.work, case, meta)
    if src_warned:
        W("source_auto_detected", "-", src_note)
    if not source:
        H("source_missing", "-", "找不到 work/source.txt，也无法从 case.json 自动探测原文")
        source = ""
    stats["source"] = src_note
    src_n = norm(source)
    sents = split_sentences(source)
    stats["sentences_total"] = len(sents)

    polished = result.get("polished_text") or ""
    pol_n = norm(polished)
    edits = result.get("edits") or []
    if not isinstance(edits, list):
        H("edits_not_list", "-", "edits 必须是数组")
        edits = []
    stats["edits_total"] = len(edits)
    stats["changed"] = sum(1 for e in edits if isinstance(e, dict) and e.get("type") != "no-change")
    stats["no_change"] = sum(1 for e in edits if isinstance(e, dict) and e.get("type") == "no-change")

    lex = load_lexicon()
    hedge_changes = result.get("hedge_changes") or []
    hc_locs = [norm(h.get("location")) for h in hedge_changes if isinstance(h, dict) and h.get("location")]

    # 3. 逐条 edits 检查
    orig_norms = []
    for idx, e in enumerate(edits):
        loc = "-"
        if not isinstance(e, dict):
            H("edit_not_object", "-", "edits[%d] 不是对象" % idx)
            continue
        loc = str(e.get("location") or "-")
        for k in ("location", "original", "revised", "type", "reason"):
            if k not in e:
                H("edit_missing_key", loc, "edits[%d] 缺少 '%s'" % (idx, k))
        o, r, t = e.get("original") or "", e.get("revised") or "", e.get("type") or ""
        if t not in DEFAULT_TYPES:
            H("edit_type_invalid", loc, "type='%s' 不在允许集合 %s" % (t, sorted(DEFAULT_TYPES)))
            continue
        if not isinstance(o, str) or not isinstance(r, str):
            H("edit_string_type", loc, "original/revised 必须是字符串")
            continue
        on, rn = norm(o), norm(r)
        same_raw = o.strip() == r.strip()
        if t == "no-change" and not same_raw:
            H("type_mismatch", loc, "type=no-change 但改句与原句不同（no-change 必须逐字相同）")
        if t != "no-change":
            if same_raw:
                H("type_mismatch", loc, "type=%s 但改句与原句完全相同（应记为 no-change）" % t)
            elif on == rn and "仅格式" not in (e.get("reason") or ""):
                W("format_only_change", loc, "改句与原句仅空白/全半角差异，type 应为 format 且 reason 需写“仅格式”")
            if not (e.get("reason") or "").strip():
                H("reason_required", loc, "有改动的句子必须填写 reason")
        if not on:
            H("original_empty", loc, "original 为空")
            continue
        if src_n and on not in src_n:
            H("original_not_in_source", loc, "original 在 source.txt 中找不到（必须逐字拷贝原文）: %s" % o[:60])
        orig_norms.append(on)
        if rn and rn not in pol_n:
            H("revised_not_in_polished", loc, "改句在 polished_text 中找不到，润色稿与 edits 不一致: %s" % r[:60])
        # 保护对象
        po = protected_tokens(o)
        pr = protected_tokens(r)
        for kind in ("number", "citation", "pointer", "math"):
            if po[kind] != pr[kind]:
                detail = "原句→改句的 %s 多重集不一致；原多出: %s ; 改多出: %s" % (
                    kind, dict(po[kind] - pr[kind]), dict(pr[kind] - po[kind]))
                if kind == "number" and norm(re.sub(r"[^\d.,]", "", o)) == norm(re.sub(r"[^\d.,]", "", r)) and "仅格式" in (e.get("reason") or ""):
                    W("number_format_only", loc, detail + "（reason 已注明仅格式）")
                else:
                    H("protected_" + kind, loc, detail)
        # 限定词
        cmp = hedge_compare(hedge_profile(o, lex), hedge_profile(r, lex))
        recorded = any(hl and (hl in norm(loc) or norm(loc) in hl) for hl in hc_locs)
        if cmp and not recorded:
            kind, msg = cmp
            H("hedge_" + kind, loc, msg + "；回退该改动，或在 hedge_changes 记录并给出原文依据")
        # 因果漂移
        ao, co = _presence(o, "associative", lex), _presence(o, "causal", lex)
        ar, cr = _presence(r, "associative", lex), _presence(r, "causal", lex)
        if ao and not co and cr and not ar:
            H("causal_drift", loc, "原文为相关表述，改句变成因果表述（相关 ≠ 因果）")
        # 否定
        no = _count(o, _count_terms(o, lex["negation"]["en"], "en") + _count_terms(o, lex["negation"]["zh"], "zh"))
        nr = _count(r, _count_terms(r, lex["negation"]["en"], "en") + _count_terms(r, lex["negation"]["zh"], "zh"))
        if no > 0 and nr == 0:
            H("negation_dropped", loc, "原句含否定词而改句没有，否定范围可能被改变")
        if no == 0 and nr > 0:
            H("negation_added", loc, "改句新增否定，改变了原意")
        # 量词
        qo = Counter(norm(t) for t, n in _count_terms(o, lex["quantifiers"]["en"], "en") + _count_terms(o, lex["quantifiers"]["zh"], "zh") for _ in range(n))
        qr = Counter(norm(t) for t, n in _count_terms(r, lex["quantifiers"]["en"], "en") + _count_terms(r, lex["quantifiers"]["zh"], "zh") for _ in range(n))
        if qo != qr and "量词" not in (e.get("reason") or ""):
            W("quantifier_changed", loc, "量词多重集变化 原 %s → 改 %s；若非等价请回退，等价则在 reason 写“量词”说明" % (dict(qo), dict(qr)))
        # 口语词 / 人称
        col = _count_terms(r, lex["colloquial"]["en"], "en") + _count_terms(r, lex["colloquial"]["zh"], "zh")
        if col and t not in ("no-change",):
            W("colloquial_in_revised", loc, "改句含口语/宣传/绝对化词 %s，请确认是否符合目标语域" % col)
        if re.search(r"我(?!们)|你", r) and t != "no-change":
            W("first_person_zh", loc, "改句出现中文第一/第二人称（我/你），学术文本建议改为“本文/本研究”")
    # 重复 original
    dup = [k for k, v in Counter(orig_norms).items() if v > 1]
    if dup:
        W("duplicate_original", "-", "%d 个 original 重复出现（同一句被记录多次），请核对定位" % len(dup))

    # 4. 逐句覆盖
    uncovered = []
    covered_auto = 0
    for ln, s in sents:
        sn = norm(s)
        hit = any(sn in on or (len(on) >= max(6, len(sn) // 2) and on in sn) for on in orig_norms)
        if hit:
            continue
        if is_skippable(s) and sn in pol_n:
            covered_auto += 1
            continue
        uncovered.append({"line": ln, "text": s[:80]})
    stats["sentences_covered"] = len(sents) - len(uncovered)
    stats["sentences_auto_verified_unchanged"] = covered_auto
    if uncovered:
        H("coverage_gap", "-", "%d 个原文句子未被任何 edits[].original 覆盖（含 no-change）；首批: %s" % (len(uncovered), [u["text"] for u in uncovered[:5]]))

    # 5. 术语一致性
    terms = result.get("terminology") or []
    if not isinstance(terms, list):
        terms = []
    stats["terms_total"] = len(terms)
    for tm in terms:
        if not isinstance(tm, dict):
            continue
        final = tm.get("final") or tm.get("term") or ""
        fn = norm(final)
        variants = [v for v in (tm.get("variants") or []) if isinstance(v, str)]
        if tm.get("term") and norm(tm["term"]) != fn:
            variants.append(tm["term"])
        for v in variants:
            vn = norm(v)
            if len(vn) < 2 or vn == fn:
                continue
            cnt = pol_n.count(vn)
            if cnt == 0:
                continue
            m = re.match(r"^([A-Z][A-Za-z0-9\-]{1,9})\s*\((.+)\)$", final.strip())
            if m and (vn == norm(m.group(2)) or vn == norm("%s (%s)" % (m.group(2), m.group(1)))):
                if cnt <= 1:
                    W("term_fullform_once", str(tm.get("first_at") or "-"), "“%s”在润色稿出现 1 次，作为 “%s” 的首现全称，可接受" % (v, final))
                    continue
            H("term_inconsistent", str(tm.get("first_at") or "-"), "术语表规定统一为 “%s”，但润色稿仍出现 “%s” ×%d" % (final, v, cnt))
        if final and fn and fn not in pol_n and not any(norm(v) in pol_n for v in variants):
            W("term_final_absent", str(tm.get("first_at") or "-"), "术语表中的 “%s” 未出现在润色稿中，请确认术语表是否应删除该行" % final)
        # 缩写首现
        if tm.get("full") and re.match(r"^[A-Z][A-Z0-9\-]{1,7}$", final.strip()):
            if not re.search(re.escape(tm["full"]) + r"\s*[（(]\s*" + re.escape(final.strip()) + r"\s*[)）]", polished):
                W("abbrev_first_use", str(tm.get("first_at") or "-"), "缩写 %s 首现应写 “%s (%s)”" % (final, tm["full"], final))

    # 6. 结果
    ok = len(hard) == 0
    counts = Counter(h["check"] for h in hard)
    checks = []
    grouped = set()
    for name, desc, keys in CHECK_GROUPS:
        n = sum(counts[k] for k in keys)
        w = sum(1 for x in warns if x["check"] in keys)
        grouped.update(keys)
        checks.append({"name": name, "description": desc, "status": "fail" if n else ("warn" if w else "pass"),
                       "hard_violations": n, "warnings": w})
    other = [k for k in counts if k not in grouped]
    if other:
        checks.append({"name": "other", "description": "其他硬违规", "status": "fail",
                       "hard_violations": sum(counts[k] for k in other), "warnings": 0, "checks": other})
    verification = {
        "tool": "polish_check.py",
        "version": "1.1",
        "verdict": "pass" if ok else "fail",
        "summary": "守恒门 %s：%d 项检查通过 / %d 项失败；硬违规 %d，警告 %d" % (
            "通过" if ok else "未通过", sum(1 for c in checks if c["status"] == "pass"), sum(1 for c in checks if c["status"] == "fail"),
            len(hard), len(warns)),
        "checks": checks,
        "hard_violations": hard[:50],
        "warnings": [w["check"] + " @ " + str(w["location"]) for w in warns[:30]],
        "coverage": {"sentences_total": stats.get("sentences_total", 0), "sentences_covered": stats.get("sentences_covered", 0),
                     "edits_total": stats.get("edits_total", 0), "changed": stats.get("changed", 0),
                     "no_change": stats.get("no_change", 0), "source": src_note},
        "report": "check_report.json",
    }
    report = {
        "tool": "polish_check.py",
        "version": "1.1",
        "result_path": os.path.abspath(args.result),
        "verdict": "pass" if ok else "fail",
        "summary": {"hard_violations": len(hard), "warnings": len(warns), **stats},
        "hard_violations": hard,
        "warnings": warns,
        "counts_by_check": dict(counts),
        "verification": verification,
    }
    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)

    # 7. finalize：verification 写回 result.json；状态由校验决定
    status_note = ""
    if args.finalize:
        result["verification"] = verification
        st = result.get("status")
        if not ok and st == "success":
            top = ", ".join("%s×%d" % (k, v) for k, v in counts.most_common(5))
            prev = (result.get("status_reason") or "").strip()
            result["status"] = "partial"
            result["status_reason"] = ("守恒门未通过（硬违规 %d：%s），未能确认全部改动满足语义守恒；详见 verification 与 check_report.json" % (
                len(hard), top) + ("；" + prev if prev else ""))
            status_note = "status 已由校验降为 partial"
        elif ok and st in ("partial", "unable") and not (result.get("status_reason") or "").strip():
            result["status_reason"] = "守恒门通过；partial/unable 原因来自执行侧（如材料缺口、分批未完成），需在 uncertainties 说明"
        with open(args.result, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)

    if not args.quiet:
        print("守恒门结果: %s | 硬违规 %d | 警告 %d%s" % ("通过" if ok else "未通过", len(hard), len(warns),
                                                          " | " + status_note if status_note else ""))
        print("检查项: " + " | ".join("%s %s" % (c["name"], c["status"]) for c in checks))
        print("  契约字段 %d 个 | 原文句子 %d，已覆盖 %d（其中 %d 条参考文献/公式行自动核对原样）| edits %d（改动 %d / no-change %d）| 术语 %d" % (
            len(fields), stats.get("sentences_total", 0), stats.get("sentences_covered", 0), stats.get("sentences_auto_verified_unchanged", 0),
            stats.get("edits_total", 0), stats.get("changed", 0), stats.get("no_change", 0), stats.get("terms_total", 0)))
        for h in hard[:40]:
            print("  [硬] %s @ %s: %s" % (h["check"], h["location"], h["detail"][:160]))
        for w in warns[:20]:
            print("  [警] %s @ %s: %s" % (w["check"], w["location"], w["detail"][:160]))
        if len(hard) > 40:
            print("  ... 还有 %d 条硬违规，见报告" % (len(hard) - 40))
        if not ok:
            print("处置：回到对应句子回退为 no-change 或修正改法；不得修改 original 或删除记录来通过检查。")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
