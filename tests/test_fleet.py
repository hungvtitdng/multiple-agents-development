#!/usr/bin/env python3
"""Test APP_BUILD=fleet + pool.py export: python3 tests/test_fleet.py"""
import json
import os
import subprocess
import sys
import tempfile

POOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "agent-team", "scripts", "pool.py")
ENV = {k: v for k, v in os.environ.items() if k not in ("AGENT_TEAM_BOARD_DB", "FLEET_TASK_ID", "FLEET_PROJECT_DIR")}
fail = total = 0


def check(desc, ok):
    global fail, total
    total += 1
    fail += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {desc}")


def sh(*cmd):
    return subprocess.run(cmd, cwd=d, capture_output=True, text=True, check=True).stdout


def run(*args, env=None):
    r = subprocess.run([sys.executable, POOL, *args], capture_output=True, text=True, cwd=d, env={**ENV, **(env or {})})
    return r.returncode, r.stdout + r.stderr


def cfg(text):
    open(os.path.join(d, ".claude", "agent-team.config"), "w").write(text)


d = os.path.join(tempfile.mkdtemp(), "api")
os.makedirs(os.path.join(d, ".claude"))
os.makedirs(os.path.join(d, "docs"))
open(os.path.join(d, "docs", "m1.md"), "w").write("""# M-1
## Chia task
| T | Mô tả | AC | File sẽ đụng |
|---|---|---|---|
| T-1 | API đăng nhập bằng email | AC-1: sai mật khẩu trả 401 | app/Http/Auth |
""")
open(os.path.join(d, ".gitignore"), "w").write(".agent-team/\n.worktrees/\n")
cfg("APP_BUILD=fleet\n")
sh("git", "init", "-q", "-b", "master"), sh("git", "config", "user.email", "t@t"), sh("git", "config", "user.name", "t")
sh("git", "add", "."), sh("git", "commit", "-qm", "init"), sh("git", "switch", "-qc", "task/20261202-app")
run("module", "M-1", "--state", "DESIGN", "--title", "Đăng nhập"), run("module", "M-1", "--state", "SPLIT")
run("add", "M-1/T-1", "--task-id", "20261202-m1-t1", "--title", "Auth API", "--clarity", "RÕ")
run("add", "M-1/T-2", "--task-id", "20261202-m1-t2", "--title", "Màn đăng nhập", "--deps", "M-1/T-1")

code, out = run("fill")
check("fleet: fill không mở task code của module", code == 0 and "▶ " not in out)
cfg("APP_BUILD=auto\n")
check("auto: cùng dữ liệu thì fill mở task", "▶ M-1/T-1" in run("fill")[1])
cfg("APP_BUILD=fleet\n")

check("export: module chưa có task bị từ chối", run("export", "M-9", "--design", "docs/m1.md")[0] == 1)
check("export: thiếu file thiết kế bị từ chối", run("export", "M-1", "--design", "docs/x.md")[0] == 1)
code, out = run("export", "M-1", "--design", "docs/m1.md")
check("export: task không có dòng trong bảng Chia task bị từ chối, nêu tên task", code == 1 and "M-1/T-2" in out and "M-1/T-1" not in out)
open(os.path.join(d, "docs", "m1.md"), "a").write("| M-1/T-2 | Màn đăng nhập | AC-2: có nút quên mật khẩu | |\n")
code, out = run("export", "M-1", "--design", "docs/m1.md")
data = json.load(open(os.path.join(d, ".agent-team", "fleet", "tasks-M-1.json")))
check("export không có fleet: ghi danh sách task trong repo", code == 0 and isinstance(data, list) and len(data) == 2)
check("task mang tên module để board gắn nhãn", {t["module_title"] for t in data} == {"Đăng nhập"})
check("task mang mô tả đủ cột của bảng Chia task, bỏ ô trống",
      [t["description"] for t in data] == ["Mô tả: API đăng nhập bằng email\nAC: AC-1: sai mật khẩu trả 401\nFile sẽ đụng: app/Http/Auth",
                                           "Mô tả: Màn đăng nhập\nAC: AC-2: có nút quên mật khẩu"])
check("mỗi phần tử là 1 task đủ thông tin, module chỉ là nhãn",
      [(t["type"], t["ref"], t["title"], t["module"], t["label"], t["deps"], t["clarity"], t["design"], t["branch"]) for t in data]
      == [("task", "20261202-m1-t1", "Auth API", "M-1", "M-1/T-1", [], "RÕ", "docs/m1.md", "task/20261202-app"),
          ("task", "20261202-m1-t2", "Màn đăng nhập", "M-1", "M-1/T-2", ["M-1/T-1"], "", "docs/m1.md", "task/20261202-app")])
proj = os.path.dirname(d)
fleet_env = {"FLEET_TASK_ID": "A-7", "FLEET_PROJECT_DIR": proj}
check("có fleet: còn file chưa commit thì không đưa thẻ lên board", run("export", "M-1", "--design", "docs/m1.md", env=fleet_env)[0] == 1)
sh("git", "add", "."), sh("git", "commit", "-qm", "thiết kế M-1")
check("có fleet: branch chưa push thì không đưa thẻ lên board", "chưa push" in run("export", "M-1", "--design", "docs/m1.md", env=fleet_env)[1])
sh("git", "init", "-q", "--bare", os.path.join(proj, "origin.git")), sh("git", "remote", "add", "origin", os.path.join(proj, "origin.git"))
sh("git", "push", "-q", "origin", "HEAD")
code, out = run("export", "M-1", "--design", "docs/m1.md", env=fleet_env)
data = json.load(open(os.path.join(proj, ".fleet", "tasks", "tasks-M-1.json")))
check("có fleet: file nằm ở thư mục dự án, task tự mang dự án + repo + thẻ cha",
      {(t["project"], t["repo_dir"], t["parent"]) for t in data} == {(os.path.basename(proj), os.path.basename(d), "A-7")})

check("export modules: chưa có bảng Module bị từ chối", run("export", "modules")[0] == 1)
os.makedirs(os.path.join(d, "docs", "product"))
open(os.path.join(d, "docs", "product", "APP.md"), "w").write("""## Module
| M | Module | Gồm R | Phụ thuộc | Loại | Ưu tiên | Tag | Task-id | Người chạy | Trạng thái |
|---|---|---|---|---|---|---|---|---|---|
| M-0 | Khung | | | VỪA | | | | | DONE |
| M-DB | Nền dữ liệu | | M-0 | NHẸ | | | | | DONE |
| M-1 | Đăng nhập | R-1 | M-DB | NẶNG | | | | | DONE |
| M-2 | Giỏ hàng | R-2 | M-DB, M-3 | VỪA | | | | | TODO |
| M-3 | Sản phẩm | R-3 | M-DB | NHẸ | Thấp | | | | TODO |
| M-4 | Thanh toán | R-4 | M-DB | NẶNG | cao | | | | TODO |
| M-E2E | E2E toàn app | tất cả | mọi module | VỪA | | | | | TODO |
""")
code, out = run("export", "modules")
check("export modules: yêu cầu của module không có trong requirements.md bị từ chối", code == 1 and "R-2" in out)
open(os.path.join(d, "docs", "product", "requirements.md"), "w").write("""| R | Yêu cầu | Nguồn | Vai trò | Màn | AC |
|---|---|---|---|---|---|
| R-2 | Thêm sản phẩm vào giỏ | B-1 | Khách | S-3 | 2 AC |
| R-3 | Xem danh sách sản phẩm | B-2 | Khách | S-1 | |
| R-4 | Thanh toán thẻ | B-3 | Khách | S-4 | 3 AC |
""")
code, out = run("export", "modules")
data = json.load(open(os.path.join(d, ".agent-team", "fleet", "modules.json")))
check("thẻ module mang mô tả: dòng đầu là mã module, kèm loại, ưu tiên, phụ thuộc, từng yêu cầu",
      data[0]["description"] == "Module của app: M-2\nLoại: VỪA · Ưu tiên: Thường · Phụ thuộc: M-DB, M-3\nYêu cầu:\n"
      "- R-2: Yêu cầu: Thêm sản phẩm vào giỏ · Nguồn: B-1 · Vai trò: Khách · Màn: S-3 · AC: 2 AC")
check("thẻ M-E2E liệt kê mọi yêu cầu", [l[:5] for l in data[-1]["description"].splitlines()[3:]] == ["- R-2", "- R-3", "- R-4"])
check("export modules: mỗi module chưa xong 1 thẻ loại module, bỏ nền tảng và module đã DONE",
      [(m["type"], m["module"], m["module_title"], m["kind"], m["deps"]) for m in data]
      == [("module", "M-2", "Giỏ hàng", "VỪA", ["M-3"]), ("module", "M-3", "Sản phẩm", "NHẸ", []), ("module", "M-4", "Thanh toán", "NẶNG", []),
          ("module", "M-E2E", "E2E toàn app", "VỪA", ["M-2", "M-3", "M-4"])])
check("thẻ module mang ưu tiên, ô trống = Thường", [m["priority"] for m in data] == ["Thường", "Thấp", "Cao", "Thường"])
check("thẻ module: tiêu đề bắt đầu bằng mã module, mã không trùng",
      [m["title"] for m in data] == ["M-2 Giỏ hàng", "M-3 Sản phẩm", "M-4 Thanh toán", "M-E2E E2E toàn app"] and len({m["ref"] for m in data}) == 4)
check("fleet: fill không mở thiết kế module (máy nhận thẻ Module mới thiết kế)", "M-3" not in run("fill")[1])
cfg("APP_BUILD=auto\n")
out = run("fill")[1]
check("auto: cùng dữ liệu thì fill mở thiết kế module", "M-3" in out)
check("fill xếp module ưu tiên Cao trước module Thấp", "M-4" in out and out.index("M-4") < out.index("M-3"))
cfg("APP_BUILD=fleet\n")
sh("git", "add", "."), sh("git", "commit", "-qm", "tài liệu app"), sh("git", "push", "-q", "origin", "HEAD")
code, out = run("export", "modules", env=fleet_env)
data = json.load(open(os.path.join(proj, ".fleet", "tasks", "modules.json")))
check("có fleet: thẻ module nằm ở thư mục dự án, mang thẻ cha", {(m["project"], m["parent"]) for m in data} == {(os.path.basename(proj), "A-7")})

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
