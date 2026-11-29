#!/usr/bin/env python3
"""Test logic.py: python3 tests/test_logic.py"""
import json
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "plugins", "agent-team", "scripts", "logic.py")
fail = total = 0


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                       env={**os.environ, "AGENT_TEAM_NO_MMDC": "1"})
    return r.returncode, r.stdout + r.stderr


def check(desc, got, exp):
    global fail, total
    total += 1
    fail += got != exp
    print(f"{'PASS' if got == exp else 'FAIL'}  {desc}  (expect {exp}, got {got})")


def write(rel, text):
    p = os.path.join(proj, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def git(*args):
    subprocess.run(["git", "-C", proj, *args], capture_output=True, check=True)


PAGE = """**Ai vào:** khách đã đăng nhập.
**Thấy gì:** danh sách lịch.
**Làm được gì:** bấm Đặt lịch.
**Kiểm tra nhập:** ngày không ở quá khứ.
**Trường hợp đặc biệt:** chưa có lịch thì hiện trang trống.
"""
FULL = f"""## Tổng quan
### OV-1 · App đặt lịch [Chắc chắn]
Khách đặt lịch, nhân viên duyệt.

### ROLE-1 · Khách [Chắc chắn]
- Chỉ xem lịch của mình.
Nguồn: `app/policy.rb:1`

### F-1 · Đặt lịch [Chắc chắn]
```mermaid
flowchart LR
  A --> B
```
Nguồn: `app/booking.rb:2`

### PG-1 · Trang lịch [Suy đoán]
{PAGE}
Nguồn: `web/page.tsx:1`

### DB-1 · Lịch hẹn [Chắc chắn]
| Trường | Ý nghĩa |
|---|---|
| ngày | ngày hẹn |
Bảng `bookings`.
Nguồn: `db/schema.rb:1`

### BR-1 · Không đặt quá khứ [Chắc chắn]
Nguồn: `app/booking.rb:1`

### Q-1 · Vì sao giới hạn 3 lịch mỗi ngày?
"""

proj = tempfile.mkdtemp()
git("init", "-q")
write(".claude/agent-team.config", "REPOS=\n")
write("app/booking.rb", "class Booking\nend\n")
write("app/policy.rb", "class Policy\nend\n")
write("web/page.tsx", "export default 1\n")
write("spec/booking_spec.rb", "x\n")
write("db/schema.rb", 'create_table "bookings" do\nend\n')
git("add", "-A")

check("chưa có docs/logic → 2", run("check", proj)[0], 2)

write("docs/logic/all.md", FULL)
code, out = run("check", proj)
check("đủ → 0", (code, out.strip()), (0, "DU"))

write("app/mailer.rb", "class Mailer\nend\n")
git("add", "-A")
code, out = run("check", proj)
check("file code chưa dẫn → 1", (code, "app/mailer.rb" in out, "booking_spec" in out), (1, True, False))

write("docs/logic/skip.md", "| Đường dẫn | Lý do |\n|---|---|\n| `app/mailer.rb` | chỉ khung, chưa dùng |\n")
check("ghi skip kèm lý do → 0", run("check", proj)[0], 0)

write("docs/logic/skip.md", "| Đường dẫn | Lý do |\n|---|---|\n| `app/mailer.rb` | |\n")
check("skip không lý do → 1", run("check", proj)[0], 1)
write("docs/logic/skip.md", "| Đường dẫn | Lý do |\n|---|---|\n| `app/` | thư mục khung |\n")
check("skip theo thư mục → 0", run("check", proj)[0], 0)

write("db/schema.rb", 'create_table "bookings" do\nend\ncreate_table "payments" do\nend\n')
git("add", "-A")
code, out = run("check", proj)
check("bảng chưa có trong DB- → 1", (code, "payments" in out), (1, True))
write("db/schema.rb", 'create_table "bookings" do\nend\n')

write("docs/logic/all.md", FULL.replace("**Kiểm tra nhập:** ngày không ở quá khứ.\n", ""))
code, out = run("check", proj)
check("trang thiếu 1 phần → 1", (code, "PG-1 thiếu phần: Kiểm tra nhập" in out), (1, True))

write("docs/logic/all.md", FULL.replace("### BR-1 · Không đặt quá khứ [Chắc chắn]", "### BR-1 · Không đặt quá khứ"))
code, out = run("check", proj)
check("thiếu nhãn → 1", (code, "thiếu nhãn" in out), (1, True))

write("docs/logic/all.md", FULL.replace("Nguồn: `app/booking.rb:1`", "Nguồn: `app/booking.rb:99`"))
code, out = run("check", proj)
check("nguồn vượt cuối file → 1", (code, "nguồn sai" in out), (1, True))

write("docs/logic/all.md", FULL.replace("Nguồn: `app/policy.rb:1`", ""))
code, out = run("check", proj)
check("mục không nguồn → 1", (code, "thiếu nguồn file:dòng: ROLE-1" in out), (1, True))

write("docs/logic/all.md", FULL.replace("### F-1 · Đặt lịch [Chắc chắn]", "### BR-9 · Đặt lịch [Chắc chắn]"))
code, out = run("check", proj)
check("thiếu cả nhóm F- → 1", (code, "chưa có mục F-" in out), (1, True))

write("docs/logic/all.md", FULL)
code, out = run("build", "--title", "App đặt lịch", proj)
page = open(os.path.join(proj, "docs", "logic-review.html"), encoding="utf-8").read()
check("build đủ → 0", code, 0)
check("HTML có 7 mục + nút duyệt", (page.count("<article"), page.count('value="sai"')), (7, 7))
check("HTML có sơ đồ + bảng + tiêu đề", ('class="mermaid"' in page, "<table>" in page, "<title>App đặt lịch</title>" in page), (True, True, True))
check("nguồn nằm trong phần cho dev", page.count('<details class="dev">'), 5)
check("mục Suy đoán + câu hỏi được đánh dấu", page.count('class="is-guess"'), 2)

write("app/mailer.rb", "class Mailer\nend\n")
write("docs/logic/skip.md", "| Đường dẫn | Lý do |\n|---|---|\n")
code, out = run("build", proj)
page = open(os.path.join(proj, "docs", "logic-review.html"), encoding="utf-8").read()
check("build khi còn thiếu → 1, HTML ghi rõ chưa soi hết", (code, "chưa soi hết code" in page), (1, True))

result = os.path.join(proj, "result.json")
json.dump({"items": {"BR-1": {"verdict": "sai", "note": "được đặt | hôm nay"}, "PG-1": {"verdict": "dung"}, "ZZ-1": {"verdict": "dung"}}},
          open(result, "w", encoding="utf-8"))
code, out = run("import", result, proj)
review = open(os.path.join(proj, "docs", "logic", "review.md"), encoding="utf-8").read()
check("import → 0", code, 0)
check("review.md ghi Sai kèm góp ý", "| BR-1 | Không đặt quá khứ | Sai | được đặt \\| hôm nay |" in review, True)
check("review.md ghi Đúng / Chưa duyệt / mã lạ", ("| PG-1 | Trang lịch | Đúng | - |" in review, "| OV-1 | App đặt lịch | Chưa duyệt | - |" in review, "ZZ-1" in review), (True, True, True))
check("review.md không bị tính là mục logic", run("check", proj)[1].count("mã trùng"), 0)

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
