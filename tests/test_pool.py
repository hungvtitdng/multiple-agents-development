#!/usr/bin/env python3
"""Test pool.py (điều phối nhiều task, mỗi task 1 worktree): python3 tests/test_pool.py"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

POOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "agent-team", "scripts", "pool.py")
ENV = {k: v for k, v in os.environ.items() if k != "AGENT_TEAM_BOARD_DB"}
fail = total = 0


def check(desc, ok):
    global fail, total
    total += 1
    fail += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {desc}")


def sh(cwd, *cmd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, POOL, *args], capture_output=True, text=True, cwd=cwd or d, env=ENV)
    return r.returncode, r.stdout + r.stderr


def clean():
    """Thư mục chính không còn thay đổi (trừ config: đổi MAX_PARALLEL là sửa file này)."""
    return [l for l in sh(d, "git", "diff", "--name-only", "HEAD").splitlines() if l != ".claude/agent-team.config"] == []


def cfg(extra=""):
    with open(os.path.join(d, ".claude", "agent-team.config"), "w") as f:
        f.write('BE_PATHS="app"\nE2E_PORT_BASE=4100\nPROGRESS_LINES=table\n' + extra)


d = os.path.realpath(tempfile.mkdtemp())
sh(d, "git", "init", "-q", "-b", "master")
sh(d, "git", "config", "user.email", "t@t"), sh(d, "git", "config", "user.name", "t")
os.makedirs(os.path.join(d, ".claude")), os.makedirs(os.path.join(d, "app"))
open(os.path.join(d, ".gitignore"), "w").write(".agent-team/\n")
cfg("MAX_PARALLEL=2\n")
open(os.path.join(d, "app", "a.txt"), "w").write("base\n")
sh(d, "git", "add", "."), sh(d, "git", "commit", "-qm", "init")

code, out = run("fill")
check("fill khi còn ở master: không có task thì chỉ báo 0", code == 0 and "Đang chạy 0/2" in out)
sh(d, "git", "switch", "-qc", "task/20261124-app")

check("thêm task khi module chưa debate bị từ chối", run("add", "M-1/T-1", "--task-id", "x", "--title", "x")[0] == 1)
run("module", "M-1", "--kind", "NẶNG", "--state", "DESIGN")
cfg("MAX_PARALLEL=2\nMAX_DEBATE=1\n")
code, out = run("module", "M-2", "--state", "DESIGN")
check("MAX_DEBATE=1: debate module thứ 2 bị từ chối", code == 1 and "= MAX_DEBATE" in out)
cfg("MAX_PARALLEL=2\n")
run("module", "M-1", "--state", "SPLIT")
check("nhãn sai bị từ chối", run("add", "T-1", "--task-id", "x", "--title", "x")[0] == 1)
check("task-id có / bị từ chối", run("add", "M-1/T-1", "--task-id", "a/b", "--title", "x")[0] == 1)
run("add", "M-1/T-1", "--task-id", "20261124-m1-t1", "--title", "Auth API")
run("add", "M-1/T-2", "--task-id", "20261124-m1-t2", "--title", "Màn đăng nhập")
check("add --clarity lưu nhãn", run("add", "M-1/T-3", "--task-id", "20261124-m1-t3", "--title", "Menu quyền", "--deps", "M-1/T-1", "--clarity", "NHIỀU")[0] == 0
      and sqlite3.connect(os.path.join(d, ".agent-team", "board.db")).execute("SELECT clarity FROM pool WHERE label='M-1/T-3'").fetchone()[0] == "NHIỀU")
check("--clarity lạ bị từ chối", run("add", "M-1/T-3", "--task-id", "20261124-m1-t3", "--title", "x", "--clarity", "abc")[0] != 0)

code, out = run("fill")
check("fill: MAX_PARALLEL=2 → mở 2 task READY, T-3 chờ T-1", out.count("▶ ") == 2 and "M-1/T-3" not in out)
w1, w2 = os.path.join(d, ".worktrees", "20261124-m1-t1"), os.path.join(d, ".worktrees", "20261124-m1-t2")
check("worktree tạo từ branch phiên + branch task/<task-id>", os.path.isdir(w1) and sh(w1, "git", "rev-parse", "--abbrev-ref", "HEAD").strip() == "task/20261124-m1-t1")
check("mỗi worktree 1 cổng E2E riêng", open(os.path.join(w1, ".agent-team", "e2e_port")).read().strip() == "4100"
      and open(os.path.join(w2, ".agent-team", "e2e_port")).read().strip() == "4101")
check(".worktrees vào .git/info/exclude, không sửa .gitignore", "/.worktrees/" in open(os.path.join(d, ".git", "info", "exclude")).read()
      and ".worktrees" not in open(os.path.join(d, ".gitignore")).read())
check("thư mục chính vẫn sạch", sh(d, "git", "status", "--porcelain") == "")

cfg("MAX_PARALLEL=1\n")
code, out = run("fill")
check("giảm MAX_PARALLEL: không giết task đang chạy, không mở thêm", "Đang chạy 2/1" in out and "▶ " not in out)
cfg("MAX_PARALLEL=3\n")
code, out = run("fill")
check("tăng MAX_PARALLEL: vẫn không mở T-3 vì chờ T-1", "▶ " not in out and "Đang chạy 2/3" in out)

# T-1 code xong (Lead commit trong worktree), merge OK
open(os.path.join(w1, "app", "auth.txt"), "w").write("auth\n")
sh(w1, "git", "add", "."), sh(w1, "git", "commit", "-qm", "[backend-dev] 20261124-m1-t1: auth")
check("merge-begin khi chưa MERGE_WAIT bị từ chối", run("merge-begin", "M-1/T-1")[0] == 1)
run("set", "M-1/T-1", "MERGE_WAIT")
sh(d, "git", "commit", "-q", "--allow-empty", "-m", "[lead] 20261124-m1-t9: task khác cùng module vừa merge")
run("add", "M-1/T-4", "--task-id", "20261124-m1-t4", "--title", "Task không phụ thuộc")
code, out = run("merge-begin", "M-1/T-1")
w4 = os.path.join(d, ".worktrees", "20261124-m1-t4")
check("merge-begin chờ IT vẫn tự fill: mở task READY không phụ thuộc, không mở T-3 (chờ T-1)", "▶ M-1/T-4" in out and "M-1/T-3" not in out)
check("worktree mở lúc đang IT tạo từ commit trước commit đang merge", os.path.isdir(w4) and not os.path.isfile(os.path.join(w4, "app", "auth.txt")))
sh(d, "git", "worktree", "remove", "--force", w4), sh(d, "git", "branch", "-D", "task/20261124-m1-t4")
con = sqlite3.connect(os.path.join(d, ".agent-team", "board.db"))
con.execute("DELETE FROM pool WHERE label='M-1/T-4'"), con.commit(), con.close()
check("merge-begin: rebase + merge --ff-only, chạm task cùng module → chờ integration test",
      code == 0 and "merge-end" in out and "cùng module: 20261124-m1-t9" in out and os.path.isfile(os.path.join(d, "app", "auth.txt")))
check("đang MERGING fill không bị chặn", "Đang chạy" in run("fill")[1])
check("status: task đang merge có thời gian chạy (từ .git/MERGE_HEAD)", re.search(r"🧪 Integration test \d\d:\d\d", run("status")[1]) is not None)
code, out = run("merge-end", "M-1/T-1", "pass")
log = sh(d, "git", "log", "--oneline", "-1")
check("merge-end pass: rebase + ff, 1 commit của task (không commit merge), xoá worktree", "20261124-m1-t1 auth" in log and "merge" not in log and not os.path.isdir(w1))
check("branch task giữ lại (không xoá branch)", "task/20261124-m1-t1" in sh(d, "git", "branch"))
check("merge-end pass tự fill: T-1 merged → T-3 READY → được mở", "▶ M-1/T-3" in out)
w3 = os.path.join(d, ".worktrees", "20261124-m1-t3")
check("worktree T-3 có code của T-1 (tạo từ branch phiên sau merge)", os.path.isfile(os.path.join(w3, "app", "auth.txt")))

# T-2 conflict với thư mục chính
open(os.path.join(w2, "app", "a.txt"), "w").write("t2\n")
sh(w2, "git", "commit", "-qam", "[frontend-dev] 20261124-m1-t2: a")
open(os.path.join(w3, "app", "a.txt"), "w").write("t3\n")
sh(w3, "git", "commit", "-qam", "[backend-dev] 20261124-m1-t3: a")
run("set", "M-1/T-3", "MERGE_WAIT")
os.makedirs(os.path.join(d, "notes"))
open(os.path.join(d, "notes", "lead.md"), "w").write("ghi chú\n")
sh(d, "git", "add", "notes"), sh(d, "git", "commit", "-qm", "[lead] 20261124-app: ghi chú")
code, out = run("merge-begin", "M-1/T-3")
check("merge-begin: branch phiên chỉ có commit không chạm task → bỏ IT, tự merge-end pass, xoá worktree",
      code == 0 and "bỏ integration test" in out and not os.path.isdir(w3)
      and sqlite3.connect(os.path.join(d, ".agent-team", "board.db")).execute("SELECT state FROM pool WHERE label='M-1/T-3'").fetchone()[0] == "DONE")
check("bỏ IT: không còn MERGING nên fill không bị chặn", "Đang merge" not in run("fill")[1])
run("set", "M-1/T-2", "MERGE_WAIT")
code, out = run("merge-begin", "M-1/T-2")
check("conflict: --abort, task về FIX, báo file conflict", code == 2 and "CONFLICT" in out and "app/a.txt" in out)
check("sau conflict thư mục chính sạch", clean())

# IT fail
sh(w2, "git", "checkout", "-q", "HEAD~1", "--", "app/a.txt")
open(os.path.join(w2, "app", "login.txt"), "w").write("login\n")
sh(w2, "git", "add", "."), sh(w2, "git", "commit", "-qm", "[frontend-dev] 20261124-m1-t2: bỏ sửa a, thêm login")
run("set", "M-1/T-2", "MERGE_WAIT"), run("merge-begin", "M-1/T-2")
code, out = run("merge-end", "M-1/T-2", "fail", "--note", "E2E login 375")
check("IT fail: lùi commit, FIX kèm lý do", "FAIL" in out and clean())
run("set", "M-1/T-2", "MERGE_WAIT")
cfg("MAX_PARALLEL=3\nTEST_MODE=mvp\n")
check("TEST_MODE=mvp: IT chỉ TEST_CMD, E2E để M-E2E", "TEST_MODE=mvp: E2E để M-E2E" in run("merge-begin", "M-1/T-2")[1])
cfg("MAX_PARALLEL=3\n")
code, out = run("merge-end", "M-1/T-2", "pass")
check("T-2 có 2 commit → squash: branch phiên chỉ 1 commit của T-2, giữ commit trước đó", sh(d, "git", "log", "--format=%s").count("20261124-m1-t2 ") == 1
      and "20261124-m1-t3 a" in sh(d, "git", "log", "--format=%s"))
check("task cuối của module merged → module DONE + tag", "✅ M-1 xong" in out and "20261124-app-m1-done" in sh(d, "git", "tag"))

code, out = run("status")
check("status 1 module: không cột Module, tiêu đề M-1 · 3/3 task xong, module xong gộp 1 dòng", "M-1" in out.splitlines()[0] and "3/3 task xong" in out and "│ Module" not in out and "✅ Xong" in out)
code, out = run("wait", "--interval", "1", "--max", "2")
check("wait: hết việc trong pool", code == 0 and "HẾT VIỆC" in out)

# wait: agent DONE trong worktree
run("module", "M-2", "--state", "SPLIT")
run("add", "M-2/T-1", "--task-id", "20261124-m2-t1", "--title", "Nhật ký")
run("fill")
wb = os.path.join(d, ".worktrees", "20261124-m2-t1", ".agent-team", "board.db")
c = sqlite3.connect(wb)
c.execute("CREATE TABLE agent_runs (task TEXT, role TEXT, run TEXT, started_at INTEGER, last_seen INTEGER, last_tool TEXT, "
          "busy_since INTEGER, tool_timeout INTEGER, state TEXT, step TEXT, eta_min INTEGER, result TEXT, ended_at INTEGER)")
c.execute("INSERT INTO agent_runs VALUES('20261124-m2-t1','backend-dev','S3',1,strftime('%s','now'),NULL,NULL,NULL,'DONE',NULL,NULL,'ok',strftime('%s','now'))")
c.commit(); c.close()
code, out = run("wait", "--interval", "1", "--max", "3")
check("wait: agent DONE trong worktree → CÓ VIỆC", code == 0 and "M-2/T-1: backend-dev DONE" in out)
c = sqlite3.connect(wb)
c.execute("UPDATE agent_runs SET state='RUNNING', last_seen=last_seen-1200, ended_at=NULL")
c.commit(); c.close()
code, out = run("wait", "--interval", "1", "--max", "3")
check("wait: agent im quá HANG_MINUTES → exit 3", code == 3 and "⚠ backend-dev" in out)
check("status: agent im lâu hiện ⚠ <role> im Np ở dòng task", re.search(r"▶ Code · ⚠ backend-dev im 2\dp", run("status")[1]) is not None)
code, out = run("resume")
check("resume: liệt kê task đang chạy + worktree", "M-2/T-1: RUNNING" in out and ".worktrees/20261124-m2-t1" in out)

PROG = os.path.join(os.path.dirname(POOL), "progress.py")
out = subprocess.run([sys.executable, PROG], input="{}", capture_output=True, text=True, cwd=d).stdout
check("status line: task đang làm bên trái (M-2/T-1 ▶), M-1 xong sang bảng ✅ Done bên phải cùng dòng",
      "Module ✅ 1/2" in out and "chạy 1/3" in out and "✅ Done" in out
      and re.search(r"│ M-2\s*│ T-1 Nhật ký.*▶.*│ M-1\s*│", out) is not None and "│ M-1    │ (3 task)" not in out)

cfg("")
check("config không có MAX_PARALLEL → mặc định 8", "/8" in run("fill")[1])

# ---- v0.28.0: config riêng mỗi dev + worktree nhận script không commit ----
LOC = os.path.join(d, ".claude", "agent-team.local.config")
cfg("MAX_PARALLEL=3\n")
open(LOC, "w").write("MAX_PARALLEL=6\nE2E_PORT_BASE=\n")
check("local config ghi đè MAX_PARALLEL (6), để trống thì không ghi đè", "/6" in run("fill")[1])
open(LOC, "w").write("MAX_PARALLEL=\n")
check("local MAX_PARALLEL trống → dùng config chung (3)", "/3" in run("fill")[1])
os.makedirs(os.path.join(d, ".claude", "agent-team"), exist_ok=True)
open(os.path.join(d, ".claude", "agent-team", "board.py"), "w").write("# bản chép của plugin, không commit\n")
open(os.path.join(d, ".claude", "settings.json"), "w").write('{"permissions": {"allow": ["Bash(.claude/agent-team/agent-db-clone.sh:*)"]}}\n')
run("module", "M-3", "--state", "SPLIT")
run("add", "M-3/T-1", "--task-id", "20261124-hv-m3-t1", "--title", "Báo cáo")
run("fill")
w31 = os.path.join(d, ".worktrees", "20261124-hv-m3-t1")
check("worktree mới có script + local config chép từ thư mục chính (vì không commit)",
      os.path.isfile(os.path.join(w31, ".claude", "agent-team", "board.py")) and os.path.isfile(os.path.join(w31, ".claude", "agent-team.local.config")))
check("worktree mới có .claude/settings.json (quyền agent-db-clone) chép từ thư mục chính",
      "agent-db-clone.sh" in open(os.path.join(w31, ".claude", "settings.json")).read())
os.remove(LOC)

import importlib.util as _iu
_sp = _iu.spec_from_file_location("poolmod", POOL); _pm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_pm)
_wt = os.path.join(d, ".worktrees", "x-t1"); _wt2 = _wt + "0"
os.makedirs(_wt, exist_ok=True); os.makedirs(_wt2, exist_ok=True)
_sl = lambda p: subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", p + "/a"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
_p1, _p2 = _sl(_wt), _sl(_wt2)
time.sleep(0.3)
_out = _pm.cleanup_task(d, {"task_id": "x-t1", "worktree": ".worktrees/x-t1"})
time.sleep(0.3)
check("merge xong: kill process trong worktree, không đụng worktree tên gần giống", _p1.poll() is not None and _p2.poll() is None and "process" in _out)
_p2.kill()
_sq = sqlite3
_board = os.path.join(os.path.dirname(POOL), "board.py")
subprocess.run([sys.executable, _board, "reap", "x-t1"], cwd=d, capture_output=True)
_tdir = os.path.join("/tmp", f"claude-pooltest-{os.getpid()}", "s", "tasks"); os.makedirs(_tdir)
_bg = subprocess.Popen(["sleep", "60"], stdout=open(os.path.join(_tdir, "pt1.output"), "w"))
_c = _sq.connect(os.path.join(d, ".agent-team", "board.db"))
_c.execute("INSERT INTO agent_runs(task, role, run, started_at, last_seen, bg) VALUES('x-t1','test-executor','S4-1',0,0,'pt1')")
_c.commit(); _c.close()
_out = _pm.cleanup_task(d, {"task_id": "x-t1", "worktree": ".worktrees/x-t1"})
try:
    _bg.wait(timeout=5)
except subprocess.TimeoutExpired:
    pass
check("merge xong: tắt shell nền của agent chưa báo done", _bg.poll() is not None and "shell nền" in _out)
_bg.kill(); __import__("shutil").rmtree(os.path.dirname(os.path.dirname(_tdir)), ignore_errors=True)
# ---- v0.40.0: drain (rebuild container khi thêm gói hệ thống) ----
code, out = run("drain")
check("drain: bật, liệt kê task đang dùng container", code == 0 and "⏸ drain" in out and "Đang dùng container" in out)
code, out = run("merge-begin", "M-9/T-9")
check("drain: merge-begin bị chặn (IT dùng container)", code != 0 and "đang drain" in out)
code, out = run("wait", "--interval", "1", "--max", "2")
check("drain: wait báo DRAIN XONG khi không task nào đang test", "DRAIN XONG" in out or "CÓ AGENT TREO" in out)
code, out = run("drain", "--off")
check("drain --off: tắt", code == 0 and not os.path.isfile(os.path.join(d, ".agent-team", "drain")))

# ---- v0.40.0: task lẻ (pool.py side) — worktree + cổng riêng, STATUS.md có mục riêng ----
cfg("")
code, out = run("side", "FIX-12")
sp = os.path.join(d, ".worktrees", "FIX-12")
port = open(os.path.join(sp, ".agent-team", "e2e_port")).read().strip()
used = {open(f).read().strip() for f in __import__("glob").glob(os.path.join(d, ".worktrees", "*", ".agent-team", "e2e_port")) if not f.startswith(sp)}
check("side: tạo worktree + branch task/FIX-12 + cổng không trùng task khác", code == 0 and os.path.isdir(sp) and port not in used
      and "task/FIX-12" in out and os.path.isfile(os.path.join(sp, ".agent-team", "side")))
os.makedirs(os.path.join(sp, "docs", "agent-tasks", "FIX-12"), exist_ok=True)
open(os.path.join(sp, "docs", "agent-tasks", "FIX-12", "TASK.md"), "w").write("# FIX-12\n- Loại: NHỎ\n")
open(os.path.join(sp, ".agent-team", "stage"), "w").write("S3\n")
line = subprocess.run([sys.executable, PROG], input=json.dumps({"workspace": {"current_dir": sp}}), capture_output=True, text=True, cwd=sp).stdout
md = open(os.path.join(d, ".agent-team", "STATUS.md"), encoding="utf-8").read()
check("side: status line của task lẻ hiện task của nó; STATUS.md thư mục chính có mục ### FIX-12",
      "FIX-12" in line and "## Task lẻ" in md and "### FIX-12" in md)
code, out = run("side", "FIX-12", "--done")
check("side --done: còn file chưa commit (TASK.md) → không xoá", code != 0 and os.path.isdir(sp) and "chưa commit" in out)
sh(sp, "git", "add", "docs"), sh(sp, "git", "commit", "-qm", "fix")
code, out = run("side", "FIX-12", "--done")
check("side --done: đã commit → xoá worktree (file riêng .agent-team bỏ qua)", not os.path.isdir(sp) and "xoá worktree" in out)
code, out = run("side", "LP-01", "--branch", "task/LP-01-auth-register")
lp = os.path.join(d, ".worktrees", "LP-01")
check("side --branch: worktree theo mã thẻ, nhánh theo tên board đặt",
      code == 0 and sh(lp, "git", "branch", "--show-current").strip() == "task/LP-01-auth-register")
open(os.path.join(lp, "do.txt"), "w").write("dở\n")
code, out = run("side", "LP-01", "--done", "--force", "--branch", "task/LP-01-auth-register")
check("side --done --force: bỏ file dở, xoá worktree + nhánh ở máy",
      not os.path.isdir(lp) and "task/LP-01-auth-register" not in sh(d, "git", "branch", "--format=%(refname:short)").split())
fl = tempfile.mkdtemp()
seed, bare, mine, other = (os.path.join(fl, x) for x in ("seed", "o.git", "mine", "other"))
os.makedirs(os.path.join(seed, ".claude"))
open(os.path.join(seed, ".claude", "agent-team.config"), "w").write("BASE_BRANCH=develop\n")
open(os.path.join(seed, ".gitignore"), "w").write(".agent-team/\n.worktrees/\n")
GIT = ("git", "-c", "user.email=t@t", "-c", "user.name=t")
sh(seed, "git", "init", "-q", "-b", "develop"), sh(seed, "git", "add", "."), sh(seed, *GIT, "commit", "-qm", "init")
sh(fl, "git", "clone", "-q", "--bare", seed, bare), sh(fl, "git", "clone", "-q", bare, mine), sh(fl, "git", "clone", "-q", bare, other)
sh(other, "git", "checkout", "-qb", "task/LP-02-x"), sh(other, *GIT, "commit", "-q", "--allow-empty", "-m", "máy khác push"), sh(other, "git", "push", "-q", "origin", "task/LP-02-x")
sh(other, "git", "checkout", "-q", "develop"), sh(other, *GIT, "commit", "-q", "--allow-empty", "-m", "develop mới"), sh(other, "git", "push", "-q")
r = subprocess.run([sys.executable, POOL, "side", "LP-02", "--branch", "task/LP-02-x", "--fetch", "develop"], capture_output=True, text=True, cwd=mine, env=ENV)
check("side --fetch: tự kéo origin, thư mục chính về nhánh gốc mới nhất, nhánh thẻ đã có trên origin thì làm tiếp trên đó",
      r.returncode == 0 and "máy khác push" in sh(os.path.join(mine, ".worktrees", "LP-02"), "git", "log", "-1", "--format=%s")
      and "develop mới" in sh(mine, "git", "log", "-1", "--format=%s"))
r = subprocess.run([sys.executable, POOL, "side", "LP-03", "--branch", "task/LP-03-y", "--fetch", "khong-co"], capture_output=True, text=True, cwd=mine, env=ENV)
check("side --fetch: không có nhánh gốc trên origin thì từ chối", r.returncode != 0 and "không kéo được" in r.stdout + r.stderr)

# ---- v0.46.0: batch — nhiều task lẻ, mỗi task 1 phiên Claude nền ----
fake = os.path.join(d, ".agent-team", "fake-claude.py")
sess = os.path.join(d, ".agent-team", "fake-sessions.json")
open(sess, "w").write("[]")
open(fake, "w").write(f"""#!{sys.executable}
import json, os, sys
p = {sess!r}
rows = json.load(open(p))
if sys.argv[1:3] == ["agents", "--json"]:
    print(json.dumps(rows))
else:
    rows.append({{"id": "bg" + str(len(rows)), "kind": "background", "status": "busy", "cwd": os.getcwd(), "prompt": sys.argv[-1]}})
    json.dump(rows, open(p, "w"))
    print("backgrounded · bg" + str(len(rows) - 1))
""")
os.chmod(fake, 0o755)
ENV["AGENT_TEAM_CLAUDE"] = fake
ENV["AGENT_TEAM_NO_NOTIFY"] = "1"
check("batch: thiếu file ticket, chưa có TICKET_CMD → từ chối", run("batch", "JR-1")[0] != 0)
os.makedirs(os.path.join(d, ".agent-team", "tickets"), exist_ok=True)
for t in ("JR-1", "JR-2"):
    open(os.path.join(d, ".agent-team", "tickets", t + ".md"), "w").write(f"yêu cầu {t}\n")
cfg("MAX_PARALLEL=2\nJIRA_TOKEN=abc\nTICKET_CMD=echo noi dung {id}\n")
check("batch: token nằm trong config chung → từ chối", run("batch", "JR-9")[0] != 0 and "coi như lộ" in run("batch", "JR-9")[1])
cfg("MAX_PARALLEL=2\nTICKET_CMD=echo noi dung {id} $JIRA_URL\n")
lc = os.path.join(d, ".claude", "agent-team.secret")
open(lc, "w").write("JIRA_URL=site-x\nJIRA_TOKEN=abc\n")
check("batch: agent-team.secret chưa gitignore → từ chối", run("batch", "JR-9")[0] != 0 and "chưa được gitignore" in run("batch", "JR-9")[1])
open(os.path.join(d, ".git", "info", "exclude"), "a").write(".claude/agent-team.secret\n")


def stop_watch():
    try:
        os.kill(int(open(os.path.join(d, ".agent-team", "batch.pid")).read()), 15)
    except (OSError, ValueError):
        pass


code, out = run("batch", "JR-1", "JR-2", "JR-3", "--base", "HEAD")
stop_watch()
rows = json.load(open(sess))
check("batch: mở MAX_PARALLEL=2 phiên nền trong 2 worktree, task thứ 3 chờ", code == 0 and len(rows) == 2 and "○ chờ chỗ trống · JR-3" in out
      and os.path.realpath(rows[0]["cwd"]) == os.path.realpath(os.path.join(d, ".worktrees", "JR-1")) and "/agent-team:task JR-1" in rows[0]["prompt"])
check("batch: chép ticket vào worktree", open(os.path.join(d, ".worktrees", "JR-2", ".agent-team", "ticket.md")).read() == "yêu cầu JR-2\n")
check("batch: TICKET_CMD lấy nội dung ticket chưa có file", open(os.path.join(d, ".agent-team", "tickets", "JR-3.md")).read() == "noi dung JR-3 site-x\n")
rows[0]["status"] = "idle"; rows[1]["status"] = "idle"; json.dump(rows, open(sess, "w"))
open(os.path.join(d, ".worktrees", "JR-1", ".agent-team", "stage"), "w").write("S6\n")
open(os.path.join(d, ".worktrees", "JR-2", ".agent-team", "stage"), "w").write("S3\n")
code, out = run("batch")
stop_watch()
check("batch (không id): có chỗ trống → tự mở task đang chờ", len(json.load(open(sess))) == 3 and "▶ đang chạy · JR-3" in out)
check("batch: phân biệt xong (S6) với đang dừng cần trả lời + lệnh attach", "✅ xong · JR-1" in out and "⏸ ĐANG DỪNG, cần bạn trả lời · JR-2 → claude attach bg1" in out)
check("batch --mine: có JIRA_TOKEN trong secret → tự dùng lệnh Jira mặc định (site giả nên lỗi gọi, không đòi config)",
      run("batch", "--mine")[0] != 0 and "TICKET_LIST_CMD lỗi" in run("batch", "--mine")[1])
cfg("MAX_PARALLEL=2\nTICKET_CMD=echo noi dung {id}\nTICKET_LIST_CMD=echo '{\"issues\":[{\"key\":\"JR-1\"},{\"key\":\"JR-7\"}]}' | cat\n")
code, out = run("batch", "--mine", "--dry")
check("batch --mine --dry: in danh sách, chỉ JR-7 chưa mở, không mở phiên", code == 0 and "chưa mở: JR-7" in out and len(json.load(open(sess))) == 3)
cfg("MAX_PARALLEL=2\nTICKET_CMD=echo noi dung {id}\nTICKET_LIST_CMD=echo '{\"issues\":[],\"isLast\":true}' | cat\n")
code, out = run("batch", "--mine", "--dry")
check("batch --mine: không có ticket → không lấy JSON làm id", code == 0 and "chưa làm: 0" in out)
tfile = lambda t: os.path.join(d, ".agent-team", "tickets", t + ".md")
code, out = run("ticket", "JR-20")
check("ticket: không cờ → lấy bằng nguồn đã cấu hình, in đường dẫn file", code == 0 and ".agent-team/tickets/JR-20.md" in out and open(tfile("JR-20")).read() == "noi dung JR-20\n")
check("ticket: nhận link Jira, tự tách mã", run("ticket", "https://x.atlassian.net/browse/JR-21")[0] == 0 and os.path.isfile(tfile("JR-21")))
code, out = run("ticket", "--git", "45")
check("ticket --git: ép nguồn GitHub dù config đang là nguồn khác", code != 0 and "không lấy được 45" in out and not os.path.isfile(tfile("45")))
check("ticket: mã lạ → từ chối", run("ticket", "a b")[0] != 0 and "không hợp lệ" in run("ticket", "a b")[1])
open(lc, "w").write("JIRA_URL=site-x\nJIRA_TOKEN=\n")
check("ticket --jira: chưa có token → từ chối, chỉ chỗ điền", run("ticket", "--jira", "JR-22")[0] != 0 and "điền JIRA_URL" in run("ticket", "--jira", "JR-22")[1])
cfg("MAX_PARALLEL=2\n")
check("ticket: không cờ, không có nguồn → từ chối", run("ticket", "JR-23")[0] != 0 and "chưa biết lấy ticket từ đâu" in run("ticket", "JR-23")[1])
open(lc, "w").write("JIRA_URL=site-x\nJIRA_TOKEN=abc\n")
code, out = run("ticket", "JR-24")
check("ticket: không cờ, có JIRA_TOKEN → tự chọn Jira (site giả nên lỗi gọi)", code != 0 and "không lấy được JR-24" in out)
cfg("MAX_PARALLEL=2\nTICKET_CMD=echo noi dung {id}\nTICKET_LIST_CMD=echo '{\"issues\":[],\"isLast\":true}' | cat\n")
ENV["AGENT_TEAM_CLAUDE"] = "/khong/co/claude"
code, out = run("batch", "JR-8", "--base", "HEAD")
stop_watch()
check("batch: không mở được phiên nền → báo rõ, không hiện đang chạy", "✗ KHÔNG mở được phiên nền · JR-8" in out and "▶ đang chạy · JR-8" not in out)
ENV["AGENT_TEAM_CLAUDE"] = fake
cfg("")
os.remove(lc)
check("batch --mine: không có secret, không có nguồn → hướng dẫn điền key", "agent-team.secret" in run("batch", "--mine")[1])
del ENV["AGENT_TEAM_CLAUDE"]

# ---- v0.44.0: reconcile — user merge tay branch task vào branch phiên ----
cfg("MAX_PARALLEL=8\n")
run("add", "M-2/T-30", "--task-id", "m2-t30", "--title", "Mã không có ngày")
run("fill")
sh(d, "git", "commit", "-q", "--allow-empty", "-m", "20261101-m2-t30 task của app cũ")
check("reconcile: mã cũ có ngày không làm m2-t30 thành DONE", "M-2/T-30" not in run("reconcile")[1])
w30 = os.path.join(d, ".worktrees", "m2-t30")
sh(w30, "git", "commit", "-q", "--allow-empty", "-m", "m2-t30 ca task")
sh(d, "git", "merge", "-q", "--no-edit", "task/m2-t30")
check("reconcile: commit `task-id mô tả` đã merge → DONE", "M-2/T-30" in run("reconcile")[1])
run("add", "M-2/T-20", "--task-id", "20261126-m2-t20", "--title", "Merge tay")
run("add", "M-2/T-21", "--task-id", "20261126-m2-t21", "--title", "Chưa làm gì")
code, out = run("fill")
w20, w21 = os.path.join(d, ".worktrees", "20261126-m2-t20"), os.path.join(d, ".worktrees", "20261126-m2-t21")
open(os.path.join(w20, "app", "r20.txt"), "w").write("x\n")
sh(w20, "git", "add", "app/r20.txt"), sh(w20, "git", "commit", "-qm", "[backend-dev] 20261126-m2-t20: r20")
sh(d, "git", "merge", "-q", "--no-edit", "task/20261126-m2-t20")
code, out = run("reconcile")
check("reconcile: task đã merge tay → DONE + xoá worktree", code == 0 and "M-2/T-20" in out and not os.path.isdir(w20))
check("reconcile: task chưa có commit nào không bị đánh DONE", os.path.isdir(w21) and "M-2/T-21" not in out)
_bin = os.path.join(d, ".agent-team", "fakebin"); os.makedirs(_bin)
_dlog = os.path.join(d, ".agent-team", "docker.log")
open(os.path.join(_bin, "docker"), "w").write(f"#!/bin/sh\necho \"$@\" >> {_dlog}\n"); os.chmod(os.path.join(_bin, "docker"), 0o755)
_cl = os.path.join(d, ".agent-team", "clones"); os.makedirs(_cl, exist_ok=True)
for _n in ("agent-clone-20261126-m2-t21", "agent-clone-old-task"):
    open(os.path.join(_cl, _n + ".state"), "w").write("x")
open(os.path.join(d, ".agent-team", "merging"), "w").close()
_env0 = dict(ENV); ENV["PATH"] = _bin + os.pathsep + ENV["PATH"]
code, out = run("reconcile")
ENV.clear(); ENV.update(_env0)
check("reconcile dọn container clone của task không còn, giữ task đang chạy",
      "agent-clone-old-task" in out and "rm -f agent-clone-old-task" in open(_dlog).read()
      and "t21" not in open(_dlog).read() and os.path.isfile(os.path.join(_cl, "agent-clone-20261126-m2-t21.state")))
check("reconcile xoá file khoá merging khi không task nào MERGING", not os.path.isfile(os.path.join(d, ".agent-team", "merging")))
cfg("MAX_PARALLEL=8\nCLONE_MODE=schema\nDB_NAME=app\nDB_ENGINE=mysql\nDB_SERVICE=db\n")
_old, _live = os.path.join(d, ".agent-team", "db_app_old_task"), os.path.join(w21, ".agent-team", "db_app_20261126_m2_t21")
os.makedirs(os.path.dirname(_live), exist_ok=True)
open(_old, "w").close(), open(_live, "w").close(), open(_dlog, "w").close()
ENV["PATH"] = _bin + os.pathsep + ENV["PATH"]
code, out = run("reconcile")
ENV.clear(); ENV.update(_env0)
check("reconcile (schema) xoá DB của task không còn, giữ DB task đang chạy",
      "app_old_task" in out and "DROP DATABASE IF EXISTS `app_old_task`" in open(_dlog).read()
      and not os.path.isfile(_old) and os.path.isfile(_live) and "m2_t21" not in open(_dlog).read())

# ---- v0.45.0: commit — agent xong, 1 lệnh add + commit file vùng của role ----
cfg('MAX_PARALLEL=8\nFE_PATHS="web"\nTEST_PATHS="tests"\n')
os.makedirs(os.path.join(w21, "web")), os.makedirs(os.path.join(w21, "docs"))
for f in ("app/c.txt", "web/c.tsx", "docs/kb.md", ".env", "app/c.test.ts"):
    open(os.path.join(w21, f), "w").write("x\n")
code, out = run("commit", "M-2/T-21", "agent-team:backend-dev", "them c")
names = sh(w21, "git", "show", "--name-only", "--format=%s", "HEAD").split()
check("commit: backend-dev → chỉ file vùng be + file ngoài mọi vùng, message `<task-id> <title>`",
      code == 0 and "20261126-m2-t21 them c" in sh(w21, "git", "log", "-1", "--format=%s") and "app/c.txt" in names and "docs/kb.md" in names
      and "web/c.tsx" not in names and "app/c.test.ts" not in names)
check("commit: báo file vùng role khác còn lại, bỏ qua .env", "vùng role khác" in out and "BỎ QUA" in out and ".env" not in names)
code, out = run("commit", "M-2/T-21", "test-executor", "test c", "--set", "merge_wait")
check("commit --set: test-executor commit file test + đổi trạng thái 1 lần gọi",
      code == 0 and "app/c.test.ts" in sh(w21, "git", "show", "--name-only", "--format=", "HEAD") and "MERGE_WAIT" in out)
code, out = run("commit", "M-2/T-21", "backend-dev", "khong co gi")
check("commit: không có file của role → báo, không lỗi", code == 0 and "không có file" in out)
open(os.path.join(w21, "app", "all.txt"), "w").write("x\n")
open(os.path.join(w21, "app", "all.test.ts"), "w").write("x\n")
code, out = run("commit", "M-2/T-21", "all", "ca task")
stA = sh(w21, "git", "status", "--porcelain")
check("commit all: 1 commit `task-id mô tả` gom mọi vùng (code + FE + test), vẫn bỏ .env",
      code == 0 and sh(w21, "git", "log", "-1", "--format=%s").strip() == "20261126-m2-t21 ca task"
      and "all.txt" not in stA and "all.test.ts" not in stA and "c.tsx" not in stA and ".env" in stA)
code, out = run("commit", "M-2/T-21", "all", "thêm bộ lọc")
check("commit: mô tả tiếng Việt có dấu → từ chối", code == 1 and "tiếng Anh" in out)
check("side: task-id tiếng Việt có dấu → từ chối", run("side", "20261217-lọc")[0] == 1 and not os.path.isdir(os.path.join(d, ".worktrees", "20261217-lọc")))
sq = tempfile.mkdtemp()
sh(sq, "git", "init", "-q", "-b", "develop")
os.makedirs(os.path.join(sq, ".claude"))
open(os.path.join(sq, ".claude", "agent-team.config"), "w").write("BASE_BRANCH=develop\n")
open(os.path.join(sq, ".gitignore"), "w").write(".agent-team/\n")
sh(sq, "git", "add", "."), sh(sq, "git", "commit", "-qm", "init")
for first in ("20261217-t2 ca task", "[team] 20261217-t2: ca task"):
    sh(sq, "git", "switch", "-q", "-C", "task/t2", "develop")
    sh(sq, "git", "commit", "-q", "--allow-empty", "-m", first)
    open(os.path.join(sq, "a.txt"), "w").write("x\n")
    r2 = subprocess.run([sys.executable, POOL, "commit", "20261217-t2", "all", "sua theo review"], capture_output=True, text=True, cwd=sq)
    check(f"commit all lần 2: squash về 1 commit, title mới thay `{first}`", r2.returncode == 0
          and sh(sq, "git", "log", "--format=%s", "develop..HEAD").strip() == "20261217-t2 sua theo review")
sh(sq, "git", "switch", "-q", "-C", "task/t2", "develop")
sh(sq, "git", "commit", "-q", "--allow-empty", "-m", "[team] 20261217-t2: thêm bộ lọc")
open(os.path.join(sq, "a.txt"), "w").write("z\n")
subprocess.run([sys.executable, POOL, "commit", "20261217-t2", "all", "add filter"], capture_output=True, text=True, cwd=sq)
check("squash: commit cũ tiếng Việt → lấy message tiếng Anh mới", sh(sq, "git", "log", "--format=%s", "develop..HEAD").strip() == "20261217-t2 add filter")
sh(sq, "git", "switch", "-q", "-C", "task/t2", "develop")
sh(sq, "git", "commit", "-q", "--allow-empty", "-m", "20261217-t21 task khac")
open(os.path.join(sq, "a.txt"), "w").write("y\n")
r2 = subprocess.run([sys.executable, POOL, "commit", "20261217-t2", "all", "x"], capture_output=True, text=True, cwd=sq)
subjects = lambda repo, base="develop": sh(repo, "git", "log", "--format=%s", f"{base}..HEAD").strip().splitlines()
check("t2 không nhận nhầm commit của t21", r2.returncode == 0 and subjects(sq) == ["20261217-t2 x", "20261217-t21 task khac"])


def lone(branch="task/T-1", base="develop", repo=sq):
    sh(repo, "git", "checkout", "-q", "-f", "-B", branch, base)


def put(name, msg=None, repo=sq):
    open(os.path.join(repo, name), "w").write(name + "\n")
    if msg:
        sh(repo, "git", "add", name), sh(repo, "git", "commit", "-qm", msg)


def fold(title="Add filter", cwd=sq):
    return subprocess.run([sys.executable, POOL, "commit", "T-1", "all", title], capture_output=True, text=True, cwd=cwd)


sys.path.insert(0, os.path.dirname(POOL))
import pool as pool_mod
issues = lambda repo=sq: pool_mod.commit_issues(sq, repo)
lone()
put("f1", "fix typo"), put("f2", "T-1 Add filter"), put("f3", "T-1 fix review"), put("f4")
check("hook: nhánh nhiều commit + sai format bị báo", issues() == ["T-1 có 2 commit", "sai format `fix typo`"])
r3 = fold()
check("gộp cả commit tay không mã task, đủ file", r3.returncode == 0 and subjects(sq) == ["T-1 Add filter"]
      and {"f1", "f2", "f3", "f4"} <= set(sh(sq, "git", "ls-tree", "--name-only", "HEAD").split()) and sh(sq, "git", "status", "--porcelain") == "")
check("hook: đúng 1 commit thì cho qua", issues() == [])
lone()
put("f1", "T-1 a"), put("f2", "T-1 b")
check("không còn file mới vẫn gộp", fold().returncode == 0 and subjects(sq) == ["T-1 Add filter"])
fold("Add order filter")
check("title lấy theo lần commit cuối", subjects(sq) == ["T-1 Add order filter"])
sh(sq, "git", "switch", "-q", "develop"), put("dev", "T-9 other"), sh(sq, "git", "switch", "-q", "task/T-1")
sh(sq, "git", "merge", "-q", "--no-edit", "develop")
check("hook: commit merge develop bị báo", any("commit merge" in x for x in issues()))
put("f5")
check("đã merge develop vào nhánh: gộp 1 commit, không cuốn file của develop", fold().returncode == 0 and subjects(sq) == ["T-1 Add filter"]
      and sorted(sh(sq, "git", "show", "--name-only", "--format=", "HEAD").split()) == ["f1", "f2", "f5"])
lone()
put("f1", "T-1 a"), put("g", "T-8 other task"), put("f2", "T-1 b")
before = sh(sq, "git", "rev-parse", "HEAD")
r3 = fold()
check("commit task khác nằm xen giữa: báo lỗi, không viết lại", r3.returncode == 1 and "T-8 other task" in r3.stderr and sh(sq, "git", "rev-parse", "HEAD") == before)
lone("production"), put("p1", "hotfix by hand"), put("p2", "release notes")
lone(base="production"), put("f1", "T-1 a"), put("f2")
check("nhánh tách từ production: không cuốn commit của production", fold().returncode == 0 and subjects(sq, "production") == ["T-1 Add filter"]
      and "hotfix by hand" in subjects(sq))
lone(), put("f1", "fix typo"), put("f2", "T-1 a"), sh(sq, "git", "branch", "-f", "staging"), put("f3")
check("nhánh đã merge lên staging vẫn gộp đủ", fold().returncode == 0 and subjects(sq) == ["T-1 Add filter"])
fe = os.path.join(os.path.realpath(tempfile.mkdtemp()), "fe")
sh(sq, "git", "init", "-q", "-b", "develop", fe), sh(fe, "git", "commit", "-q", "--allow-empty", "-m", "init")
def multi():
    open(os.path.join(sq, ".claude", "agent-team.config"), "w").write(f"BASE_BRANCH=develop\nREPOS=\". {os.path.relpath(fe, os.path.realpath(sq))}\"\n")


lone(), lone(repo=fe), multi(), put("f1"), put("x", "wip", fe), put("y", None, fe)
check("nhiều repo: mỗi repo 1 commit", fold().returncode == 0 and subjects(sq) == subjects(fe) == ["T-1 Add filter"] and issues(fe) == [])
lone("develop", "develop", fe), put("z", None, fe), lone(), multi(), put("f1")
r3 = fold()
check("repo khác không đứng ở branch task: không đụng, có báo", "BỎ QUA" in r3.stdout and "z" in sh(fe, "git", "status", "--porcelain"))
open(os.path.join(sq, ".claude", "agent-team.config"), "w").write("BASE_BRANCH=develop\n")
lone("task/20261217-app"), put("f1", "20261217-app Write docs"), put("f2", "20261217-m1-t1 Add login"), put("f3", "20261217-app Update APP.md")
os.makedirs(os.path.join(sq, ".agent-team"), exist_ok=True)
con = sqlite3.connect(os.path.join(sq, ".agent-team", "board.db"))
con.executescript(pool_mod.SCHEMA)
con.execute("INSERT INTO pool(label, task_id, module, title, state) VALUES('M-1/T-1', '20261217-m1-t1', 'M-1', 'x', 'DONE')"), con.commit(), con.close()
check("branch phiên của app: commit điều phối không bị chặn", issues() == [])
put("f4")
r3 = subprocess.run([sys.executable, POOL, "commit", "20261217-app", "all", "Update docs"], capture_output=True, text=True, cwd=sq)
check("branch phiên của app: không viết lại lịch sử", r3.returncode == 0 and len(subjects(sq)) == 4)
put("f5", "20261217-m1-t1 Fix login")
check("branch phiên: task con có 2 commit bị báo", issues() == ["20261217-m1-t1 có 2 commit"])
sh(d, "git", "switch", "-q", "master")
open(os.path.join(d, "app", "m.txt"), "w").write("x\n")
code, out = run("commit", "20261126-le", "backend-dev", "x")
check("commit: từ chối trên master", code == 1 and "master" in out)
sh(d, "git", "switch", "-q", "task/20261124-app")
code, out = run("commit", "20261126-le", "backend-dev", "task le")
check("commit: task lẻ (task-id) commit ở thư mục chính, không cuốn theo .claude/",
      code == 0 and sh(d, "git", "show", "--name-only", "--format=%s", "HEAD").split("\n")[:3] == ["20261126-le task le", "", "app/m.txt"])

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
