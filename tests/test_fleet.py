#!/usr/bin/env python3
"""Test APP_BUILD=fleet + pool.py export: python3 tests/test_fleet.py"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

POOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "agent-team", "scripts", "pool.py")
ENV = {k: v for k, v in os.environ.items() if k not in ("AGENT_TEAM_BOARD_DB", "FLEET_URL", "FLEET_TOKEN")}
fail = total = 0
got = {}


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


class Board(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        got.update(path=self.path, auth=self.headers["Authorization"], body=json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200), self.end_headers(), self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


d = tempfile.mkdtemp()
os.makedirs(os.path.join(d, ".claude"))
os.makedirs(os.path.join(d, "docs"))
open(os.path.join(d, "docs", "m1.md"), "w").write("# M-1\n")
open(os.path.join(d, ".gitignore"), "w").write(".agent-team/\n.worktrees/\n")
cfg("APP_BUILD=fleet\n")
sh("git", "init", "-q", "-b", "master"), sh("git", "config", "user.email", "t@t"), sh("git", "config", "user.name", "t")
sh("git", "add", "."), sh("git", "commit", "-qm", "init"), sh("git", "switch", "-qc", "task/20261202-app")
run("module", "M-1", "--state", "DESIGN"), run("module", "M-1", "--state", "SPLIT")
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
data = json.load(open(os.path.join(d, ".agent-team", "fleet", "M-1.json")))
check("export không có FLEET_URL: chỉ ghi file", code == 0 and "chưa đẩy" in out and not got)
check("file có đủ task, phụ thuộc, nhãn độ rõ, nhánh",
      [(t["label"], t["deps"], t["clarity"]) for t in data["tasks"]] == [("M-1/T-1", [], "RÕ"), ("M-1/T-2", ["M-1/T-1"], "")]
      and data["branch"] == "task/20261202-app" and data["design"] == "docs/m1.md")

srv = http.server.HTTPServer(("127.0.0.1", 0), Board)
threading.Thread(target=srv.serve_forever, daemon=True).start()
fleet = {"FLEET_URL": f"http://127.0.0.1:{srv.server_port}/", "FLEET_TOKEN": "tok", "FLEET_TASK_ID": "A-7"}
code, out = run("export", "M-1", "--design", "docs/m1.md", env=fleet)
check("export có FLEET_URL: POST đúng đường dẫn, token, thẻ cha",
      code == 0 and got.get("path") == "/api/machine/subtasks" and got.get("auth") == "Bearer tok"
      and got["body"]["parent"] == "A-7" and len(got["body"]["tasks"]) == 2)
srv.shutdown()
code, out = run("export", "M-1", "--design", "docs/m1.md", env=fleet)
check("board không trả lời: báo lỗi, giữ file", code == 1 and "chạy lại" in out and os.path.isfile(os.path.join(d, ".agent-team", "fleet", "M-1.json")))

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
