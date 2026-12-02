#!/usr/bin/env python3
"""Test pool.py merge-check: python3 tests/test_merge_check.py"""
import json
import os
import subprocess
import sys
import tempfile

POOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "agent-team", "scripts", "pool.py")
ENV = {k: v for k, v in os.environ.items() if k != "AGENT_TEAM_BOARD_DB"}
fail = total = 0


def check(desc, got, want):
    global fail, total
    total += 1
    fail += got != want
    print(f"{'PASS' if got == want else 'FAIL'}  {desc}  (expect {want}, got {got})")


def sh(*cmd):
    return subprocess.run(cmd, cwd=d, capture_output=True, text=True, check=True).stdout


def put(path, text):
    os.makedirs(os.path.dirname(os.path.join(d, path)), exist_ok=True)
    open(os.path.join(d, path), "w").write(text)


def commit(msg):
    sh("git", "add", "."), sh("git", "commit", "-qm", msg)


def case(theirs, mine=(("app/order/a.txt", "mine\n"),)):
    """Nhánh task sửa `mine`, develop sửa `theirs` sau khi task tách nhánh → kết quả merge-check."""
    sh("git", "switch", "-q", "develop"), sh("git", "switch", "-qc", f"task/t{total}")
    for f, t in mine:
        put(f, t)
    commit("task")
    sh("git", "switch", "-q", "develop")
    for f, t in theirs:
        put(f, t)
    if theirs:
        commit("other")
    sh("git", "switch", "-q", f"task/t{total}")
    r = subprocess.run([sys.executable, POOL, "merge-check"], capture_output=True, text=True, cwd=d, env=ENV)
    out = json.loads(r.stdout)
    behind = sh("git", "rev-list", "--count", "HEAD..develop").strip()
    return out["result"], behind


d = tempfile.mkdtemp()
sh("git", "init", "-q", "-b", "develop")
sh("git", "config", "user.email", "t@t"), sh("git", "config", "user.name", "t")
put(".claude/agent-team.config", 'BASE_BRANCH=develop\nSHARED_PATHS="routes"\nMIGRATION_PATHS="db/migrate"\n')
put(".gitignore", ".agent-team/\n")
put("routes/api.txt", "GET /abc\n"), put("app/order/a.txt", "a\n"), put("app/order/b.txt", "b\n"), put("app/report/r.txt", "r\n")
commit("init")

check("develop không đổi -> merge ngay", case(()), ("MERGE_NGAY", "0"))
check("module khác -> merge ngay, đã rebase", case((("app/report/r.txt", "r2\n"),)), ("MERGE_NGAY", "0"))
check("cùng thư mục -> cần IT", case((("app/order/b.txt", "b2\n"),)), ("CAN_IT", "0"))
check("cùng file, khác dòng -> cần IT", case((("app/order/a.txt", "a\nx\ny\nz\n"),), (("app/order/a.txt", "top\na\n"),))[0] in ("CAN_IT", "CONFLICT"), True)
check("cùng dòng -> conflict, không rebase dở", case((("app/order/a.txt", "theirs\n"),), (("app/order/a.txt", "ours\n"),)), ("CONFLICT", "1"))
check("route chỉ thêm -> merge ngay", case((("routes/api.txt", open(os.path.join(d, "routes/api.txt")).read() + "POST /new\n"),)), ("MERGE_NGAY", "0"))
check("route bị sửa -> cần reviewer", case((("routes/api.txt", "GET /abcs\n"),)), ("CAN_REVIEWER", "0"))
check("migration thêm bảng -> merge ngay", case((("db/migrate/1_add.txt", "create_table :x\n"),)), ("MERGE_NGAY", "0"))
check("migration xoá cột -> cần IT", case((("db/migrate/2_rm.txt", "remove_column :x, :y\n"),)), ("CAN_IT", "0"))

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
