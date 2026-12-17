#!/usr/bin/env python3
"""Test pool.py merge-check: python3 tests/test_merge_check.py"""
import json
import os
import subprocess
import sys
import tempfile

POOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "agent-team", "scripts", "pool.py")
ENV = {k: v for k, v in os.environ.items() if k not in ("AGENT_TEAM_BOARD_DB", "FLEET_MODULE")}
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


def case(theirs, mine=(("app/order/a.txt", "mine\n"),), branch=None, msg="other", env=None):
    """Nhánh task sửa `mine`, develop sửa `theirs` sau khi task tách nhánh → kết quả merge-check."""
    sh("git", "switch", "-q", "develop"), sh("git", "switch", "-qc", branch or f"task/t{total}")
    for f, t in mine:
        put(f, t)
    commit("task")
    sh("git", "switch", "-q", "develop")
    for f, t in theirs:
        put(f, t)
    if theirs:
        commit(msg)
    sh("git", "switch", "-q", branch or f"task/t{total}")
    r = subprocess.run([sys.executable, POOL, "merge-check"], capture_output=True, text=True, cwd=d, env={**ENV, **(env or {})})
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
far = (("lib/x/far.txt", "x\n"),)
check("cùng module (mã task trên nhánh đích) -> cần IT", case(far, branch="task/20261203-m1-t2", msg="20261203-m1-t1: API"), ("CAN_IT", "0"))
check("cùng module, mã không có ngày -> cần IT", case((("lib/z/a.txt", "x\n"),), branch="task/m1-t2", msg="m1-t1 API"), ("CAN_IT", "0"))
check("module khác, mã không có ngày -> merge ngay", case((("lib/z2/a.txt", "x\n"),), branch="task/m1-t4", msg="m11-t1 API"), ("MERGE_NGAY", "0"))
check("cùng module, nhãn có slug -> cần IT", case((("lib/z3/a.txt", "x\n"),), branch="task/m-san-pham-t2", msg="m-san-pham-t1 API"), ("CAN_IT", "0"))
check("module khác -> merge ngay", case((("lib/x/far2.txt", "x\n"),), branch="task/20261203-m1-t3", msg="20261203-m2-t1: API"), ("MERGE_NGAY", "0"))
check("fleet: thẻ cùng module (nhãn M-1/T-n ở tiêu đề PR trên nhánh đích) -> cần IT",
      case((("lib/y/far.txt", "x\n"),), branch="task/LP-9-dang-nhap", msg="LP-4: M-1/T-1 Auth API", env={"FLEET_MODULE": "M-1"}), ("CAN_IT", "0"))
check("fleet: thẻ module khác -> merge ngay",
      case((("lib/y/far2.txt", "x\n"),), branch="task/LP-10-gio-hang", msg="LP-4: M-1/T-1 Auth API", env={"FLEET_MODULE": "M-2"}), ("MERGE_NGAY", "0"))
check("fleet: thẻ tắt test tích hợp -> chỉ rebase, merge ngay dù cùng module",
      case((("lib/y/far3.txt", "x\n"),), branch="task/LP-11-sua-chu", msg="LP-4: M-1/T-1 Auth API", env={"FLEET_MODULE": "M-1", "FLEET_IT": "0"}), ("MERGE_NGAY", "0"))
check("hai bên cùng đụng 1 bảng DB -> cần IT", case((("db/migrate/3_a.txt", "add_column :orders, :note\n"),), (("db/migrate/4_b.txt", "add_index :orders, :code\n"),)), ("CAN_IT", "0"))
check("hai bên đụng 2 bảng khác nhau -> merge ngay", case((("db/migrate/5_a.txt", "create_table :coupons\n"),), (("db/migrate/6_b.txt", "create_table :refunds\n"),)), ("MERGE_NGAY", "0"))
check("code mới import file task sửa -> cần IT", case((("lib/pay/charge.py", "from app.billing import invoice_total\n"),), (("app/billing/invoice_total.py", "x = 1\n"),)), ("CAN_IT", "0"))
check("task import file nhánh đích vừa sửa -> cần IT", case((("lib/tax/vat_rate.py", "r = 2\n"),), (("app/cart/sum.py", "import vat_rate\n"),)), ("CAN_IT", "0"))
check("không import nhau -> merge ngay", case((("lib/ship/fee_calc.py", "r = 2\n"),), (("app/cart2/sum2.py", "import os\n"),)), ("MERGE_NGAY", "0"))

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
