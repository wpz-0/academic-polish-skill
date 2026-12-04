#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
提交自检入口（src/reproduce.py）

校验 SKILL.md frontmatter、盘点资源文件、运行 scripts/selftest.py（内置示例，非正式案例），
写入 results/skill_manifest.json、results/selftest_report.json 与 results/run_report.json（纯 JSON，避免 .log 文件进入 Skill 树）。
运行: python3 src/reproduce.py     退出码 0 = 全部通过
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = [
    "SKILL.md",
    "README.md",
    "references/edit-types.md",
    "references/hedge-lexicon.md",
    "references/register-guide.md",
    "references/terminology-guide.md",
    "references/zh-en-style.md",
    "examples/polish-examples.md",
    "scripts/build_result.py",
    "scripts/polish_check.py",
    "scripts/hedge_lexicon.json",
    "scripts/selftest.py",
    "requirements.txt",
    "evaluation/scoring-sheet.md",
    "evaluation/test-texts/README.md",
    "evaluation/test-texts/en-abstract-with-errors.example.txt",
    "evaluation/test-texts/en-abstract-with-errors.key.md",
    "evaluation/test-texts/zh-abstract-for-translation.example.txt",
    "evaluation/test-texts/zh-grant-for-translation.example.txt",
    "evaluation/base-vs-skill-demo/README.md",
    "evaluation/base-vs-skill-demo/check_report_base.example.json",
    "evaluation/base-vs-skill-demo/check_report_skill.example.json",
]


def check_frontmatter(path):
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---\n"):
        return False, "缺少 YAML frontmatter"
    end = text.find("\n---", 4)
    if end < 0:
        return False, "frontmatter 未闭合"
    fm = text[4:end]
    has_name = any(l.startswith("name:") for l in fm.splitlines())
    has_desc = any(l.startswith("description:") for l in fm.splitlines())
    return has_name and has_desc, "name/description 齐全" if has_name and has_desc else "缺 name 或 description"


def utf8_ok(path):
    try:
        open(path, encoding="utf-8").read()
        return True
    except Exception:  # noqa
        return False


def main():
    log = ["Skill 自检开始 (academic-language-polish)"]
    missing = [p for p in REQUIRED if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        log.append("缺失文件: %s" % missing)
        print("\n".join(log))
        return 1
    bad_enc = [p for p in REQUIRED if not utf8_ok(os.path.join(ROOT, p))]
    if bad_enc:
        log.append("非 UTF-8 文件: %s" % bad_enc)
        print("\n".join(log))
        return 1
    total = sum(os.path.getsize(os.path.join(ROOT, p)) for p in REQUIRED)
    log.append("文件盘点: %d 个资源文件齐全，均为 UTF-8，合计 %.1f KB" % (len(REQUIRED), total / 1024))

    ok, msg = check_frontmatter(os.path.join(ROOT, "SKILL.md"))
    log.append("SKILL.md frontmatter 校验: %s" % msg)
    if not ok:
        print("\n".join(log))
        return 1

    res = os.path.join(ROOT, "results")
    os.makedirs(res, exist_ok=True)
    st = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "selftest.py")], capture_output=True, text=True)
    with open(os.path.join(res, "selftest_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"returncode": st.returncode, "stdout": st.stdout, "stderr": st.stderr}, fh, ensure_ascii=False, indent=1)
    passed = st.returncode == 0 and "SELFTEST PASS" in st.stdout
    log.append("selftest（内置示例）: %s" % ("PASS" if passed else "FAIL，见 results/selftest_report.json"))
    for line in st.stdout.splitlines():
        if line.startswith("["):
            log.append("  " + line)

    manifest = {
        "skill": "academic-polish",
        "challenge_id": "product-arena-02-7051d92d",
        "entry": "SKILL.md",
        "files": REQUIRED,
        "total_bytes": total,
        "dependencies": "Python 3.8+ 标准库（requirements.txt 为空）",
        "runtime_layout": {
            "input": "/input/case.json, /input/task.md",
            "work": "/app/work/{meta.json, edits/*.json}（source.txt 与 polished/*.md 可选）",
            "output": "/app/output/{result.json, check_report.json, polished_full.md, build_report.json}"
        },
        "selftest_passed": passed,
    }
    with open(os.path.join(res, "skill_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    log.append("已写入 results/skill_manifest.json")
    with open(os.path.join(res, "run_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"steps": log, "passed": passed}, fh, ensure_ascii=False, indent=1)
    print("\n".join(log))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
