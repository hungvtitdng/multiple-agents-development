#!/usr/bin/env python3
"""Test proof.py + cổng đo bằng máy trong guard.py: python3 tests/test_proof.py"""
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "plugins", "agent-team", "scripts", "proof.py")
GUARD = os.path.join(HERE, "..", "plugins", "agent-team", "hooks", "guard.py")
spec = importlib.util.spec_from_file_location("proof", SCRIPT)
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)
fail = total = 0
B, OK = 2, 0

STUB = """#!/usr/bin/env bash
[ "$1" = test ] || [ "$1" = e2e ] || exit 9
grep -q FIXED app/a.rb
"""


def check(desc, got, exp):
    global fail, total
    total += 1
    fail += got != exp
    print(f"{'PASS' if got == exp else 'FAIL'}  {desc}  (expect {exp}, got {got})")


def sh(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


def write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)


def project(extra=""):
    d = os.path.realpath(tempfile.mkdtemp())
    sh(d, "git", "init", "-q", "-b", "develop")
    sh(d, "git", "config", "user.email", "t@t")
    sh(d, "git", "config", "user.name", "t")
    write(d, ".claude/agent-team.config", f'BE_PATHS="app"\nTEST_PATHS="spec"\nTEST_CMD="stub"\n{extra}')
    write(d, ".claude/agent-team/agent-db.sh", STUB)
    write(d, ".gitignore", ".agent-team/\n")
    write(d, "app/a.rb", "x = 1\n")
    write(d, "docs/agent-tasks/T1/TASK.md", "- Loại: VỪA\n")
    write(d, "docs/testing/cases/T1.md", "| ID | AC | Loại | Ưu tiên |\n|---|---|---|---|\n| TC-1 | AC-1 | request | P1 |\n| TC-2 | AC-1 | E2E | P2 |\n")
    write(d, "docs/agent-tasks/T1/CONTEXT.md", "## Case sẽ bị kiểm\n| TC-1 | x | y | 404 |\n")
    sh(d, "git", "add", ".")
    sh(d, "git", "commit", "-qm", "init")
    sh(d, "git", "switch", "-q", "-c", "task/T1")
    write(d, "app/a.rb", "x = 1 # FIXED\n")
    write(d, "spec/a_spec.rb", "it 'fixed'\n")
    return d


def cli(root, *args):
    r = subprocess.run([sys.executable, SCRIPT, *args], cwd=root, capture_output=True, text=True)
    return r.returncode


def guard(root, tool, ti, role=None):
    data = {"tool_name": tool, "tool_input": ti, "cwd": root, "session_id": "p"}
    if role:
        data["agent_type"] = f"agent-team:{role}"
    r = subprocess.run([sys.executable, GUARD], input=json.dumps(data), capture_output=True, text=True)
    guard.err = r.stderr
    return r.returncode


TASK = ("- Loại: VỪA\n- Phương án chốt: B\n- File sẽ đổi: app/a.rb\n- E2E: N/A\n- Converge: N/A\n\n"
        "## 5. Bảng chấm điểm\n| Tiêu chí | Trọng số | A | B |\n|---|---|---|---|\n| Đáp ứng AC | ×3 | 2 | 4 |\n| Bảo mật | ×3 | 5 | 3 |\n")
ASSUME_HEAD = ("\n## 2. Giả định (Assumption) cần user xem lại\n| Điểm chưa rõ | Cách hiểu đã chọn (best solution) | Lý do | Phương án khác đã xét | Ưu | Nhược "
               "| Ảnh hưởng nếu sai | Mức ảnh hưởng (Cao / Trung bình / Thấp) | Ai đề xuất | Client xác nhận |\n|---|---|---|---|---|---|---|---|---|---|\n")
ASSUME_ROW = "| Huỷ đơn đã giao? | Không | ít rủi ro | Cho huỷ 24h | đơn giản | kém linh hoạt | sửa API | Cao | BA | |\n"


def assumed(line, rows="", kind="VỪA"):
    return f"- Loại: {kind}\n- Giả định: {line}\n{ASSUME_HEAD}{rows}"


p = project()
fp0 = proof.fingerprint(p)
write(p, "docs/agent-tasks/T1/TASK.md", "- Loại: VỪA\n- ghi thêm\n")
check("vân tay: sửa docs/ không đổi", proof.fingerprint(p), fp0)
write(p, "app/a.rb", "x = 2 # FIXED\n")
check("vân tay: sửa code thì đổi", proof.fingerprint(p) != fp0, True)
write(p, "app/a.rb", "x = 1 # FIXED\n")
check("vân tay: trả code về thì như cũ", proof.fingerprint(p), fp0)

check("split: code + test so với nhánh gốc", proof.split_changed(p), (["app/a.rb"], ["spec/a_spec.rb"]))
INTAKE = "- Vì sao: giảm hoàn tiền tay\n- Không làm: hoàn một phần\n- Thất bại khi: chậm hơn cách cũ\n- Đọc lại yêu cầu: OK\n"
check("S3: thiếu mục 0b + builder check + giả định", len(proof.missing(p, "T1", "S3", TASK)), 6)
check("plan-check: sai số lượng tham số", cli(p, "plan-check", "T1", "2", "1"), 2)
check("plan-check: ghi số câu", cli(p, "plan-check", "T1", "2", "1", "0"), 0)
check("S3: Thất bại khi còn TODO bị chặn", any("Thất bại khi" in m for m in proof.missing(p, "T1", "S3", TASK + INTAKE.replace("chậm hơn cách cũ", "TODO"))), True)
check("S3: fleet ghi FLEET cho qua", proof.missing(p, "T1", "S3", TASK + INTAKE.replace(": OK", ": FLEET") + "- Giả định: 1\n" + ASSUME_HEAD + ASSUME_ROW), [])
TASK += INTAKE + "- Giả định: 1\n" + ASSUME_HEAD + ASSUME_ROW
check("S3: phương án B đạt ngưỡng 3", proof.missing(p, "T1", "S3", TASK), [])
check("S3: thiếu File sẽ đổi", any("File sẽ đổi" in m for m in proof.missing(p, "T1", "S3", TASK.replace("- File sẽ đổi: app/a.rb\n", ""))), True)
check("S3: chọn A (Đáp ứng AC = 2) bị chặn", any("Đáp ứng AC" in m for m in proof.missing(p, "T1", "S3", TASK.replace("chốt: B", "chốt: A"))), True)
check("S3: không có cột cho phương án chốt", any("không có cột" in m for m in proof.missing(p, "T1", "S3", TASK.replace("chốt: B", "chốt: Gộp"))), True)
check("S3: NHỎ không cần bảng điểm, File sẽ đổi", proof.missing(p, "T1", "S3", "- Loại: NHỎ\n- Giả định: KHÔNG CÓ\n"), [])
write(p, "docs/agent-tasks/T1/CONTEXT.md", "## Case sẽ bị kiểm\n| TC-10 | x | y | 404 |\n")
check("S3: CONTEXT thiếu case P1 cho dev", any("thiếu case P1: TC-1" in m for m in proof.missing(p, "T1", "S3", TASK)), True)
write(p, "docs/testing/cases/T1.md", "| ID | AC | Loại | Ưu tiên |\n|---|---|---|---|\n| TC-2 | AC-1 | E2E | P2 |\n")
check("S3: test case chưa có P1", any("chưa có case ưu tiên P1" in m for m in proof.missing(p, "T1", "S3", TASK)), True)
os.remove(os.path.join(p, "docs/testing/cases/T1.md"))
check("S3: chưa có file test case", any("test-designer viết case P1" in m for m in proof.missing(p, "T1", "S3", TASK)), True)
check("S3: NHỎ không cần case P1 trong CONTEXT", proof.missing(p, "T1", "S3", "- Loại: NHỎ\n- Giả định: KHÔNG CÓ\n"), [])
write(p, "docs/testing/cases/T1.md", "| ID | AC | Loại | Ưu tiên |\n|---|---|---|---|\n| TC-1 | AC-1 | request | P1 |\n")
write(p, "docs/agent-tasks/T1/CONTEXT.md", "## Case sẽ bị kiểm\n| TC-1 | x | y | 404 |\n")

am = lambda text: proof.assumption_missing(p, "T1", text)
check("giả định: để trống bị chặn", any("chưa khai" in m for m in am("- Loại: VỪA\n")), True)
check("giả định: TODO bị chặn", any("chưa khai" in m for m in am(assumed("TODO (số dòng)"))), True)
check("giả định: giá trị lạ bị chặn", any("chưa khai" in m for m in am(assumed("vài cái", ASSUME_ROW))), True)
check("giả định: KHÔNG một mình bị chặn", any("chưa khai" in m for m in am(assumed("KHÔNG", ASSUME_ROW))), True)
check("giả định: khai 2, bảng 1 dòng", any("bảng mục 2 có 1" in m for m in am(assumed("2", ASSUME_ROW))), True)
check("giả định: KHÔNG CÓ nhưng bảng có dòng", any("bảng mục 2 có 1" in m for m in am(assumed("KHÔNG CÓ", ASSUME_ROW))), True)
check("giả định: KHÔNG CÓ nhưng Challenger đếm 1", any("Challenger" in m for m in am(assumed("KHÔNG CÓ"))), True)
check("giả định: khai khớp, đủ cột", am(assumed("1", ASSUME_ROW)), [])
check("giả định: thiếu Ảnh hưởng nếu sai", any("Ảnh hưởng nếu sai" in m for m in am(assumed("1", ASSUME_ROW.replace("sửa API", "-")))), True)
check("giả định: ô có dấu \\| không lệch cột", am(assumed("1", ASSUME_ROW.replace("ít rủi ro", "a \\| b"))), [])
check("giả định: NHỎ không đối chiếu Challenger", am(assumed("KHÔNG CÓ", kind="NHỎ")), [])
check("giả định: ĐÃ CHIA kế thừa module, không kiểm", am("- Loại: ĐÃ CHIA (M-1)\n"), [])
n = project()
cli(n, "plan-check", "T1", "3", "0", "0")
check("giả định: KHÔNG CÓ, Challenger 0 → qua", proof.assumption_missing(n, "T1", assumed("KHÔNG CÓ")), [])
with sqlite3.connect(os.path.join(n, ".agent-team/board.db")) as db:
    db.execute("CREATE TABLE whys (id INTEGER, task TEXT, status TEXT)")
    db.executemany("INSERT INTO whys VALUES (?,?,?)", [(7, "T1", "assumption"), (8, "T1", "agreed"), (9, "T2", "assumption")])
check("giả định: WHY chốt bằng assumption chưa vào bảng", [("WHY-7" in m, "WHY-8" in m, "WHY-9" in m) for m in proof.assumption_missing(n, "T1", assumed("KHÔNG CÓ"))], [(True, False, False)])
check("giả định: WHY đã dẫn trong bảng", proof.assumption_missing(n, "T1", assumed("1", ASSUME_ROW.replace("ít rủi ro", "WHY-7"))), [])

check("S5: chưa đo gì → thiếu test, lint, base", len(proof.missing(p, "T1", "S5", TASK)), 3)
check("run test: exit 0", cli(p, "run", "T1", "test"), 0)
check("run lint: LINT_CMD trống = N/A, exit 0", cli(p, "run", "T1", "lint"), 0)
check("base: test ĐỎ trên nhánh gốc", cli(p, "base", "T1"), 0)
check("base: trả code lại bản của task", open(os.path.join(p, "app/a.rb")).read(), "x = 1 # FIXED\n")
check("base: dọn thư mục sao lưu", os.path.exists(os.path.join(p, ".agent-team/proof/T1-base")), False)
check("S5: đủ bằng chứng", proof.missing(p, "T1", "S5", TASK), [])
write(p, "app/a.rb", "x = 3 # FIXED\n")
check("S5: sửa code sau khi đo → bằng chứng cũ", sum("code cũ" in m for m in proof.missing(p, "T1", "S5", TASK)), 3)
write(p, "app/a.rb", "x = 1 # FIXED\n")
write(p, "app/b.rb", "y\n")
check("S5: file ngoài File sẽ đổi bị chặn", any("ngoài `File sẽ đổi`" in m and "app/b.rb" in m for m in proof.missing(p, "T1", "S5", TASK)), True)
check("S5: glob trong File sẽ đổi cho qua", any("ngoài" in m for m in proof.missing(p, "T1", "S5", TASK.replace("app/a.rb", "app/*.rb"))), False)
os.remove(os.path.join(p, "app/b.rb"))

check("S6: thiếu kết luận code-reviewer + security", sum("chưa ghi kết luận" in m for m in proof.missing(p, "T1", "S6", TASK)), 2)
cli(p, "verdict", "T1", "code-reviewer", "APPROVED")
cli(p, "verdict", "T1", "security", "BLOCK", "SQL injection")
check("S6: security BLOCK chặn", any("security: BLOCK" in m for m in proof.missing(p, "T1", "S6", TASK)), True)
cli(p, "verdict", "T1", "security", "APPROVED")
check("S6: VỪA chưa có test tấn công", any("proof.py attack T1" in m for m in proof.missing(p, "T1", "S6", TASK)), True)
check("attack: file ngoài TEST_PATHS bị từ chối", cli(p, "attack", "T1", "app/a.rb"), 2)
write(p, "spec/attack_spec.rb", "it 'phá'\n")
check("attack: test XANH trên code task", cli(p, "attack", "T1", "spec/attack_spec.rb"), 0)
for args in (("run", "T1", "test"), ("run", "T1", "lint"), ("verdict", "T1", "code-reviewer", "APPROVED"), ("verdict", "T1", "security", "APPROVED")):
    cli(p, *args)
check("S6: đủ kết luận", proof.missing(p, "T1", "S6", TASK), [])
check("S6: NHỎ không cần test tấn công", any("attack" in m for m in proof.missing(p, "T1", "S6", TASK.replace("VỪA", "NHỎ"))), False)
check("S6: Converge CONVERGED thì cần challenger", any("challenger" in m for m in proof.missing(p, "T1", "S6", TASK.replace("Converge: N/A", "Converge: CONVERGED"))), True)

q = project()
write(q, "spec/a_spec.rb", "it 'x'\n")
write(q, "app/a.rb", "x = 1\n")
write(q, "app/a.rb", "x = 1 # FIXED\n")
sh(q, "git", "add", ".")
sh(q, "git", "commit", "-qm", "code")
write(q, ".claude/agent-team/agent-db.sh", "#!/usr/bin/env bash\nexit 0\n")
check("base: test XANH trên nhánh gốc → không chứng minh được", cli(q, "base", "T1"), 1)
check("base: code đã commit vẫn trả lại đúng", open(os.path.join(q, "app/a.rb")).read(), "x = 1 # FIXED\n")

r = project()
os.remove(os.path.join(r, "spec/a_spec.rb"))
check("base: task không có test mới → không chứng minh được", cli(r, "base", "T1"), 1)

o = project("PLAN_APPROVAL=owner\n")
cli(o, "plan-check", "T1", "0", "0", "0")
check("PLAN_APPROVAL=owner: thiếu Owner duyệt", any("Owner duyệt" in m for m in proof.missing(o, "T1", "S3", TASK)), True)
check("PLAN_APPROVAL=owner: user đã duyệt", proof.missing(o, "T1", "S3", TASK + "- Owner duyệt phương án: APPROVED\n"), [])
check("PROOF_GATE=0: tắt cổng", proof.missing(project("PROOF_GATE=0\n"), "T1", "S5", TASK), [])

t = project()
template = open(os.path.join(HERE, "..", "plugins", "agent-team", "templates", "TASK.md"), encoding="utf-8").read()
BOARD = os.path.join(HERE, "..", "plugins", "agent-team", "scripts", "board.py")
write(t, "docs/agent-tasks/T1/TASK.md", template)
write(t, ".agent-team/stage", "S1\n")
to_s3 = lambda: guard(t, "Bash", {"command": "echo S3 > .agent-team/stage"})
set_fields = lambda *kv: subprocess.run([sys.executable, BOARD, "field", "T1", *kv], cwd=t, capture_output=True, text=True).returncode
check("mẫu TASK.md: board.py field điền được", set_fields("Loại=NHỎ", "Tiêu chí nghiệm thu=sửa nhãn", "Workflow=N/A", "UI mockup=N/A"), 0)
check("guard: S3 chưa khai giả định bị chặn", (to_s3(), "Giả định: chưa khai" in guard.err), (B, True))
set_fields("Giả định=2")
check("guard: S3 khai 2 nhưng bảng mẫu trống bị chặn", (to_s3(), "bảng mục 2 có 0" in guard.err), (B, True))
set_fields("Giả định=KHÔNG CÓ")
check("guard: S3 khai KHÔNG CÓ thì hết lỗi giả định", (to_s3(), "Giả định" in guard.err), (OK, False))

g = project()
write(g, "docs/agent-tasks/T1/TASK.md", TASK)
write(g, ".agent-team/stage", "S4\n")
check("guard: S5 khi chưa đo bị chặn, báo lệnh proof.py", (guard(g, "Bash", {"command": "echo S5 > .agent-team/stage"}), "proof.py run T1 test" in guard.err), (B, True))
check("guard: Lead ghi verdict thay reviewer bị chặn", guard(g, "Bash", {"command": ".claude/agent-team/proof.py verdict T1 code-reviewer APPROVED"}), B)
check("guard: security ghi verdict của code-reviewer bị chặn", guard(g, "Bash", {"command": ".claude/agent-team/proof.py verdict T1 code-reviewer APPROVED"}, "security"), B)
check("guard: Lead ghi plan-check thay challenger bị chặn", guard(g, "Bash", {"command": ".claude/agent-team/proof.py plan-check T1 1 2 0"}), B)
check("guard: challenger ghi plan-check", guard(g, "Bash", {"command": ".claude/agent-team/proof.py plan-check T1 1 2 0"}, "challenger"), OK)
check("guard: code-reviewer ghi verdict của mình", guard(g, "Bash", {"command": ".claude/agent-team/proof.py verdict T1 code-reviewer APPROVED"}, "code-reviewer"), OK)
check("guard: sửa tay file bằng chứng bị chặn", guard(g, "Write", {"file_path": os.path.join(g, ".agent-team/proof/T1.json"), "content": "{}"}), B)
check("guard: echo vào file bằng chứng bị chặn", guard(g, "Bash", {"command": "echo '{}' > .agent-team/proof/T1.json"}), B)
check("guard: đọc file bằng chứng được", guard(g, "Read", {"file_path": os.path.join(g, ".agent-team/proof/T1.json")}), OK)
check("guard: Claude ghi Owner duyệt phương án bị chặn", guard(g, "Edit", {"file_path": "docs/agent-tasks/T1/TASK.md", "old_string": "x", "new_string": "- Owner duyệt phương án: APPROVED"}), B)
check("guard: Claude ghi PROOF_GATE=0 bị chặn", guard(g, "Bash", {"command": "echo 'PROOF_GATE=0' >> .claude/agent-team.config"}), B)
cli(g, "run", "T1", "test")
cli(g, "run", "T1", "lint")
cli(g, "base", "T1")
guard(g, "Bash", {"command": "echo S5 > .agent-team/stage"})
check("guard: S5 khi đủ bằng chứng thì không còn thiếu bằng chứng", "proof.py" in guard.err, False)

SCOPE_STUB = """#!/usr/bin/env bash
[ "$1" = test ] || exit 9
shift 2
for f in "$@"; do
  case "$f" in *deny*) grep -q FILTER app/a.rb || exit 1;; *allow*) grep -q APP app/a.rb || exit 1;; esac
done
"""
ROUTES = "GET api/products/{id} products.show\nGET api/products/export products.export\nGET api/users users.index\n"


def scope_project():
    d = project('ROUTES_CMD="cat routes.txt"\n')
    write(d, "routes.txt", ROUTES)
    write(d, ".claude/agent-team/agent-db.sh", SCOPE_STUB)
    write(d, "app/a.rb", "APP FILTER\n")
    write(d, "spec/deny_spec.rb", "get '/api/products/1'\nget '/api/products/export'\n")
    write(d, "spec/allow_spec.rb", "get '/api/products/2'\n")
    sh(d, "git", "add", ".")
    sh(d, "git", "commit", "-qm", "task")
    return d


def mutant(d, body):
    write(d, "app/a.rb", body)
    patch = subprocess.run(["git", "diff", "app/a.rb"], cwd=d, capture_output=True, text=True).stdout
    sh(d, "git", "checkout", "app/a.rb")
    write(d, "docs/security/mutants/T1-C-own-dept.patch", patch)


SC = TASK + "- Security: ô ✅ C-own-dept\n- Scope C-own-dept: routes=api/products deny=spec/deny_spec.rb allow=spec/allow_spec.rb\n"
s1 = scope_project()
check("S6: nhắc C- mà không có dòng Scope bị chặn", any("thiếu dòng `- Scope C-own-dept" in m for m in proof.missing(s1, "T1", "S6", TASK + "- ✅ C-own-dept\n")), True)
check("S6: có Scope nhưng chưa chạy scope", any("proof.py scope T1" in m for m in proof.missing(s1, "T1", "S6", SC)), True)
write(s1, "docs/agent-tasks/T1/TASK.md", SC)
check("scope: thiếu bản vá gỡ bộ lọc → fail", cli(s1, "scope", "T1"), 1)
mutant(s1, "APP\n")
check("scope: deny đỏ khi gỡ bộ lọc, allow xanh, đủ route → OK", cli(s1, "scope", "T1"), 0)
check("scope: trả code về nguyên trạng", open(os.path.join(s1, "app/a.rb")).read(), "APP FILTER\n")
check("scope: dọn thư mục sao lưu", os.path.exists(os.path.join(s1, ".agent-team/proof/T1-scope")), False)
check("S6: scope OK thì không còn thiếu", [m for m in proof.missing(s1, "T1", "S6", SC) if "C-own-dept" in m], [])
mutant(s1, "FILTER\n")
check("scope: bản vá phá app (allow đỏ) → fail", cli(s1, "scope", "T1"), 1)
check("S6: báo bản vá phá app", any("allow ĐỎ" in m for m in proof.missing(s1, "T1", "S6", SC)), True)
mutant(s1, "APP FILTER # comment\n")
check("scope: gỡ bộ lọc mà deny vẫn xanh → fail", cli(s1, "scope", "T1"), 1)
mutant(s1, "APP\n")
write(s1, "spec/deny_spec.rb", "get '/api/products/1'\n")
cli(s1, "scope", "T1")
check("scope: route export chưa có test deny → báo 1/2", proof.load(s1, "T1")["scope:C-own-dept"]["routes"], "1/2")
write(s1, "spec/deny_spec.rb", "get '/api/products/1'\nget '/api/products/export'\n")
write(s1, "docs/agent-tasks/T1/TASK.md", SC.replace("spec/deny_spec.rb", "e2e/deny_spec.rb"))
write(s1, "e2e/deny_spec.rb", "x\n")
cli(s1, "scope", "T1")
check("scope: test E2E không được tính (phải test API)", any("ngoài TEST_PATHS" in m or "E2E" in m for m in proof.load(s1, "T1")["scope:C-own-dept"]["problems"]), True)
write(s1, "docs/agent-tasks/T1/TASK.md", SC)
cli(s1, "scope", "T1")
write(s1, "app/a.rb", "APP FILTER v2\n")
check("S6: code đổi sau scope → đo lại", any("C-own-dept: chứng minh phạm vi đo trên code cũ" in m for m in proof.missing(s1, "T1", "S6", SC)), True)
s2 = scope_project()
write(s2, ".claude/agent-team.config", 'TEST_PATHS="spec"\nTEST_CMD="stub"\n')
write(s2, "docs/agent-tasks/T1/TASK.md", SC)
mutant(s2, "APP\n")
cli(s2, "scope", "T1")
check("scope: ROUTES_CMD trống → không cho qua", any("ROUTES_CMD" in m for m in proof.load(s2, "T1")["scope:C-own-dept"]["problems"]), True)
check("constitution C-1 không bị coi là phạm vi", proof.SCOPE_RE.findall("- C-1 nguyên tắc"), [])

a = project('MUTATION_CMD="infection --filter={files}"\n')
write(a, "docs/agent-tasks/T1/TASK.md", TASK)
write(a, ".claude/agent-team/agent-db.sh", "#!/usr/bin/env bash\n[ \"$1\" = mutation ] && { [ \"$3\" = app/a.rb ]; exit; }\ngrep -q FIXED app/a.rb && ! grep -q BUG \"$3\"\n")
write(a, "spec/attack_spec.rb", "BUG\n")
check("attack: test tấn công ĐỎ = lỗi đã chứng minh", cli(a, "attack", "T1", "spec/attack_spec.rb"), 1)
check("S6: lỗi đã chứng minh còn ĐỎ chặn", any("lỗi đã chứng minh" in m for m in proof.missing(a, "T1", "S6", TASK)), True)
check("show: đếm lỗi đã chứng minh", proof.load(a, "T1")["attack"]["files"]["spec/attack_spec.rb"]["ever_red"], True)
os.remove(os.path.join(a, "spec/attack_spec.rb"))
check("S6: xoá test tấn công bị chặn", any("bị xoá" in m for m in proof.missing(a, "T1", "S6", TASK)), True)
write(a, "spec/attack_spec.rb", "ok\n")
check("S6: sửa test tấn công sau khi ghi bị chặn", any("bị sửa sau khi ghi" in m for m in proof.missing(a, "T1", "S6", TASK)), True)
check("attack: ghi lại sau khi sửa test, XANH", cli(a, "attack", "T1", "spec/attack_spec.rb"), 0)
check("attack: vẫn nhớ lỗi từng ĐỎ", proof.load(a, "T1")["attack"]["files"]["spec/attack_spec.rb"]["ever_red"], True)
check("S5: có MUTATION_CMD thì cần đo mutation", any("run T1 mutation" in m for m in proof.missing(a, "T1", "S5", TASK)), True)
check("mutation: truyền file code task đổi", cli(a, "run", "T1", "mutation"), 0)
check("S5: mutation đã đo", any("mutation" in m for m in proof.missing(a, "T1", "S5", TASK)), False)
check("mutation: thiếu MUTATION_CMD thì báo", cli(project(), "run", "T1", "mutation"), 2)

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
