#!/usr/bin/env python3
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "plugins", "agent-team", "scripts", "trace-check.py")
fail = total = 0

TASK = "## 0. Yêu cầu gốc\nAC-9 chỉ nhắc tới\n\n## 1. Yêu cầu & Acceptance Criteria (BA)\n- AC-1: Given a When b Then c\n- **AC-2**: Given d When e Then f\n| AC-3 | Given g |\n\n## 2. Giả định\n\n## 10. Kết quả test\n| AC-7 | x | PASS |\n"
CASES = "| ID | AC | Loại |\n|---|---|---|\n| TC-1 | AC-1 | request |\n| TC-2 | AC-2, AC-3 | E2E |\n"
REPORT = "| T1 | AC-1 | t | PASS | x |\n| T1 | AC-2 | t | PASS | x |\n| T1 | AC-3 | t | FAIL | x |\n| T10 | AC-1 | t | PASS | x |\n"


def project(task=TASK, cases=CASES, report=None):
    root = tempfile.mkdtemp()
    for rel, text in (("docs/agent-tasks/T1/TASK.md", task), ("docs/testing/cases/T1.md", cases), ("docs/testing/test-report.md", report)):
        if text is None:
            continue
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        open(os.path.join(root, rel), "w", encoding="utf-8").write(text)
    return root


def run(root, *flags, task="T1"):
    r = subprocess.run([sys.executable, SCRIPT, *flags, task, root], capture_output=True, text=True)
    return r.returncode, r.stdout


def check(desc, got, exp):
    global fail, total
    total += 1
    fail += got != exp
    print(f"{'PASS' if got == exp else 'FAIL'}  {desc}  (expect {exp}, got {got})")


code, out = run(project())
check("đủ AC ↔ test case", (code, out.strip()), (0, "DU"))

code, out = run(project(cases="| TC-1 | AC-1 | request |\n"))
check("AC thiếu test case", (code, "AC chưa có test case: AC-2, AC-3" in out), (1, True))

code, out = run(project(cases="| TC-1 | AC-1..AC-3 | request |\n"))
check("khoảng AC-1..AC-3 phủ đủ", code, 0)

code, out = run(project(cases=CASES + "| TC-3 | AC-8 | unit |\n"))
check("test case dẫn AC lạ", (code, "không có trong TASK.md: AC-8" in out), (1, True))

code, out = run(project(cases=None))
check("chưa có file test case", (code, "chưa có docs/testing/cases/T1.md" in out), (1, True))

code, out = run(project(task=TASK.replace("Then c", "Then TODO")))
check("AC còn TODO", (code, "chưa rõ" in out and "AC-1" in out), (1, True))

code, out = run(project(task="## 1. Yêu cầu\n- AC-<n>: Given\n"))
check("mục 1 chưa có AC", (code, "chưa có AC-n" in out), (1, True))

code, out = run(project(report=REPORT), "--stage", "S5")
check("S5 đủ dòng kết quả", code, 0)

code, out = run(project(report="| T1 | AC-1 | t | PASS | x |\n| T10 | AC-2 | t | PASS | x |\n| T1 | AC-3 | t | PASS | x |\n"), "--stage", "S5")
check("S5 thiếu dòng kết quả, không nhận nhầm task T10", (code, "test-report.md: AC-2" in out), (1, True))

code, out = run(project(), "--stage", "S5")
check("S5 chưa có test-report", code, 1)

code, out = run(project(), task="T2")
check("không có TASK.md", code, 2)

ST = TASK + "- Security: ✅ C-own-dept\n"
code, out = run(project(task=ST))
check("C- chưa có case request trong phạm vi + hàng xóm", (code, "C-own-dept chưa có test case request" in out), (1, True))
SC = CASES + "| TC-3 | AC-1 | request | C-own-dept, trong phạm vi | x | y |\n"
code, out = run(project(task=ST, cases=SC))
check("C- thiếu case hàng xóm", (code, "'hàng xóm'" in out and "'trong phạm vi'" not in out), (1, True))
code, out = run(project(task=ST, cases=SC + "| TC-4 | AC-1 | E2E | C-own-dept, hàng xóm (phòng B) | x | y |\n"))
check("C- case hàng xóm bằng E2E không tính", code, 1)
code, out = run(project(task=ST, cases=SC + "| TC-4 | AC-1 | request | C-own-dept, hàng xóm (phòng B) | x | y |\n"))
check("C- đủ case request trong phạm vi + hàng xóm", (code, out.strip()), (0, "DU"))

kd = tempfile.mkdtemp()
for rel, text in ((".claude/agent-team.config", "DOCS_ROOT=kevin-docs\n"), ("kevin-docs/agent-tasks/T1/TASK.md", TASK), ("kevin-docs/testing/cases/T1.md", CASES)):
    os.makedirs(os.path.dirname(os.path.join(kd, rel)), exist_ok=True)
    open(os.path.join(kd, rel), "w", encoding="utf-8").write(text)
code, out = run(kd)
check("DOCS_ROOT=kevin-docs: đọc TASK + test case trong kevin-docs", (code, out.strip()), (0, "DU"))

print(f"\n{total - fail}/{total} pass")
sys.exit(1 if fail else 0)
