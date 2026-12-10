#!/usr/bin/env python3
import argparse
import os
import re
import sys

AC_RE = re.compile(r"\bAC-(\d+)\b")
RANGE_RE = re.compile(r"\bAC-(\d+)\s*(?:\.\.|–|→|->|đến)\s*(?:AC-)?(\d+)\b")
DEFINED_RE = re.compile(r"(?m)^[\s>*|-]*\**AC-(\d+)\b(.*)$")
SECTION_1_RE = re.compile(r"(?ms)^## 1\..*?(?=^## |\Z)")
UNCLEAR_RE = re.compile(r"TODO|TBD|\?\?\?")
SCOPE_RE = re.compile(r"\bC-[a-z][\w-]*")


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read() if os.path.isfile(path) else None


def ac_ids(text):
    ids = {int(n) for n in AC_RE.findall(text)}
    for first, last in RANGE_RE.findall(text):
        ids.update(range(int(first), int(last) + 1))
    return ids


def names(ids):
    return ", ".join(f"AC-{n}" for n in sorted(ids))


def task_lines(text, task):
    own = re.compile(rf"(?<![\w-]){re.escape(task)}(?![\w-])")
    return "\n".join(line for line in text.splitlines() if own.search(line))


def docs_dir(root):
    for name in ("agent-team.local.config", "agent-team.config"):
        try:
            m = re.search(r"(?m)^\s*DOCS_ROOT=['\"]?([^'\"#\s]*)", open(os.path.join(root, ".claude", name), encoding="utf-8", errors="ignore").read())
        except OSError:
            continue
        if m and m.group(1).strip("/"):
            return m.group(1).strip("/")
    return "docs"


def scope_missing(task_md, cases):
    rows = [ln.lower() for ln in cases.splitlines() if ln.strip().startswith("|") and "request" in ln.lower()]
    miss = []
    for code in sorted(set(SCOPE_RE.findall(task_md))):
        mine = [r for r in rows if code.lower() in r]
        lack = [k for k in ("trong phạm vi", "hàng xóm") if not any(k in r for r in mine)]
        if lack:
            miss.append(f"{code} chưa có test case request ghi '{code}' + {' / '.join(repr(k) for k in lack)}")
    return miss


def missing(root, task, stage):
    task_md = read(os.path.join(root, docs_dir(root), "agent-tasks", task, "TASK.md"))
    if task_md is None:
        return None
    section = SECTION_1_RE.search(task_md)
    defined = {int(n): rest for n, rest in DEFINED_RE.findall(section.group(0) if section else "")}
    if not defined:
        return ["TASK.md mục 1 chưa có AC-n"]
    miss = []
    unclear = {n for n, rest in defined.items() if UNCLEAR_RE.search(rest)}
    if unclear:
        miss.append(f"AC còn chỗ chưa rõ (TODO / TBD / ???): {names(unclear)}")
    cases = read(os.path.join(root, docs_dir(root), "testing", "cases", f"{task}.md"))
    if cases is None:
        return miss + [f"chưa có docs/testing/cases/{task}.md"]
    covered = ac_ids(cases)
    if set(defined) - covered:
        miss.append(f"AC chưa có test case: {names(set(defined) - covered)}")
    if covered - set(defined):
        miss.append(f"test case dẫn AC không có trong TASK.md: {names(covered - set(defined))}")
    miss += scope_missing(task_md, cases)
    if stage == "S5":
        reported = ac_ids(task_lines(read(os.path.join(root, docs_dir(root), "testing", "test-report.md")) or "", task))
        if set(defined) - reported:
            miss.append(f"AC chưa có dòng kết quả trong docs/testing/test-report.md: {names(set(defined) - reported)}")
    return miss


def main():
    parser = argparse.ArgumentParser(description="Kiểm chéo AC ↔ test case ↔ kết quả test của 1 task. Chỉ đọc.")
    parser.add_argument("task")
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--stage", choices=("S4", "S5"), default="S4", help="S5: kiểm thêm test-report.md")
    args = parser.parse_args()
    miss = missing(args.root, args.task, args.stage)
    if miss is None:
        print(f"không có docs/agent-tasks/{args.task}/TASK.md", file=sys.stderr)
        return 2
    for line in miss:
        print(f"THIEU {line}")
    if not miss:
        print("DU")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
