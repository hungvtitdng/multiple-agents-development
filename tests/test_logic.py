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


PAGE = """**Mục đích:** khách xem và đặt lịch hẹn.
**Ai vào:** khách đã đăng nhập.
**Thấy gì:** danh sách lịch.
**Làm được gì:** bấm Đặt lịch.
**Kiểm tra nhập:** ngày không ở quá khứ.
**Sau khi làm:** lưu lịch, gửi email xác nhận.
**Đi tới:** trang chi tiết lịch.
**Trường hợp đặc biệt:** chưa có lịch thì hiện trang trống.
"""
FULL = f"""## Tổng quan
### OV-1 · App đặt lịch [Chắc chắn]
Khách đặt lịch, nhân viên duyệt.

### ROLE-1 · Khách [Chắc chắn]
- Chỉ xem lịch của mình.
Đã kiểm: Mở trên app · `docs/testing/evidence/logic/ROLE-1.png`
Nguồn: `app/policy.rb:1`

### F-1 · Đặt lịch [Chắc chắn]
```mermaid
flowchart LR
  A --> B
```
Đã kiểm: Bấm thử trên app · `docs/testing/evidence/logic/F-1.png`
Nguồn: `app/booking.rb:2`

### PG-1 · Trang lịch [Suy đoán]
{PAGE}
Đã kiểm: Bấm thử trên app · `docs/testing/evidence/logic/PG-1.png`
Nguồn: `web/page.tsx:1`

### DB-1 · Lịch hẹn [Chắc chắn]
| Trường | Ý nghĩa |
|---|---|
| ngày | ngày hẹn |
Bảng `bookings`.
Nguồn: `db/schema.rb:1`

### BR-1 · Không đặt quá khứ [Chắc chắn]
**Khi nào:** lúc bấm Đặt lịch.
**Ngoại lệ:** không có.
**Ví dụ:** hôm nay 29/11, chọn 28/11 thì bị từ chối.
Đã kiểm: Test tự động · `spec/booking_spec.rb:1`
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
for name in ("ROLE-1", "F-1", "PG-1"):
    write(f"docs/testing/evidence/logic/{name}.png", "x")
RUN = "Lệnh: `rspec`\nKết quả: PASS\n"

check("chưa có docs/logic → 2", run("check", proj)[0], 2)

PAGES = "| Route | Trang | Mã |\n|---|---|---|\n| `/lich` | Trang lịch | PG-1 |\n"
write("docs/logic/all.md", FULL)
code, out = run("check", proj)
check("chưa có pages.md → 1", (code, "pages.md" in out), (1, True))
write("docs/logic/pages.md", PAGES)
code, out = run("check", proj)
check("chưa có test-run.md PASS → 1", (code, "test-run.md" in out), (1, True))
write("docs/logic/test-run.md", RUN)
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

write("docs/logic/all.md", FULL.replace("**Mục đích:** khách xem và đặt lịch hẹn.\n", ""))
check("trang thiếu Mục đích → 1", "PG-1 thiếu phần: Mục đích" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("**Ví dụ:** hôm nay 29/11, chọn 28/11 thì bị từ chối.\n", ""))
check("quy tắc thiếu Ví dụ → 1", "BR-1 thiếu phần: Ví dụ" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("```mermaid\nflowchart LR\n  A --> B\n```\n", ""))
check("luồng thiếu sơ đồ → 1", "thiếu sơ đồ mermaid: F-1" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("| Trường | Ý nghĩa |\n|---|---|\n| ngày | ngày hẹn |\n", ""))
check("dữ liệu thiếu bảng trường → 1", "thiếu bảng trường dữ liệu: DB-1" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL)
write("docs/logic/pages.md", PAGES + "| `/lich/moi` | Tạo lịch | PG-2 |\n")
check("trang trong danh sách chưa có mục → 1", "chưa có mục: PG-2" in run("check", proj)[1], True)
write("docs/logic/pages.md", PAGES + "| `/lich/moi` | Tạo lịch | PG-1 |\n")
check("2 trang gộp 1 mục → 1", "gộp chung 1 mục" in run("check", proj)[1], True)
write("docs/logic/pages.md", PAGES.replace("PG-1", "PG-7"))
check("mục PG- không có trong danh sách → 1", "chưa có trong pages.md: PG-1" in run("check", proj)[1], True)
write("docs/logic/pages.md", PAGES)

write("docs/logic/all.md", FULL.replace("Đã kiểm: Test tự động · `spec/booking_spec.rb:1`\n", ""))
code, out = run("check", proj)
check("quy tắc chỉ đọc code → 1", (code, "chưa kiểm thật" in out and "BR-1" in out), (1, True))
check("todo in mục chưa kiểm", "KIEM BR-1" in run("todo", proj)[1], True)
write("docs/logic/all.md", FULL.replace("Test tự động · `spec/booking_spec.rb:1`", "Test tự động · `app/booking.rb:1`"))
check("Test tự động mà không dẫn file test → 1", "thiếu file test:dòng: BR-1" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("docs/testing/evidence/logic/PG-1.png", "docs/testing/evidence/logic/khong-co.png"))
check("bằng chứng không tồn tại → 1", "thiếu file bằng chứng" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("Đã kiểm: Bấm thử trên app · `docs/testing/evidence/logic/PG-1.png`", "Đã kiểm: Mở trên app · `docs/testing/evidence/logic/PG-1.png`"))
check("trang có nút mà chỉ mở xem → 1", "PG-1" in run("check", proj)[1], True)
write("docs/logic/all.md", FULL.replace("Đã kiểm: Bấm thử trên app · `docs/testing/evidence/logic/PG-1.png`", "Đã kiểm: Mở trên app · `docs/testing/evidence/logic/PG-1.png`").replace("**Làm được gì:** bấm Đặt lịch.", "**Làm được gì:** Không có."))
check("trang không có nút, mở xem là đủ → 0", run("check", proj)[0], 0)
write("docs/logic/all.md", FULL + "\n### JOB-1 · Gửi email nhắc lịch [Chắc chắn]\nĐã kiểm: Không kiểm được · cần tài khoản gửi mail thật của client\nNguồn: `app/booking.rb:1`\n")
check("việc tự động không kiểm được, có lý do → 0", run("check", proj)[0], 0)
write("docs/logic/all.md", FULL + "\n### JOB-1 · Gửi email nhắc lịch [Chắc chắn]\nĐã kiểm: Không kiểm được\nNguồn: `app/booking.rb:1`\n")
check("không kiểm được mà thiếu lý do → 1", "thiếu lý do: JOB-1" in run("check", proj)[1], True)

write("docs/logic/all.md", FULL.replace("### BR-1 · Không đặt quá khứ [Chắc chắn]", "### BR-1 · Không đặt quá khứ"))
code, out = run("check", proj)
check("thiếu nhãn → 1", (code, "thiếu nhãn" in out), (1, True))

write("docs/logic/all.md", FULL.replace("Nguồn: `app/booking.rb:1`", "Nguồn: `app/booking.rb:99`"))
code, out = run("check", proj)
check("nguồn vượt cuối file → 1", (code, "nguồn sai" in out), (1, True))

write("docs/logic/all.md", FULL.replace("Nguồn: `app/policy.rb:1`", ""))
code, out = run("check", proj)
check("mục không nguồn → 1", (code, "thiếu nguồn file:dòng: ROLE-1" in out), (1, True))

write("docs/logic/all.md", FULL.replace("### F-1 · Đặt lịch [Chắc chắn]", "### OV-9 · Đặt lịch [Chắc chắn]"))
code, out = run("check", proj)
check("thiếu cả nhóm F- → 1", (code, "chưa có mục F-" in out), (1, True))

write("docs/logic/all.md", FULL)
code, out = run("build", "--title", "App đặt lịch", proj)
page = open(os.path.join(proj, "docs", "logic-review.html"), encoding="utf-8").read()
check("build đủ → 0", code, 0)
check("HTML có 7 mục + nút duyệt", (page.count("<article"), page.count('value="sai"')), (7, 7))
check("HTML có sơ đồ + bảng + tiêu đề", ('class="mermaid"' in page, "<table>" in page, "<title>App đặt lịch</title>" in page), (True, True, True))
check("nguồn nằm trong phần cho dev", page.count('<details class="dev">'), 5)
check("mỗi mục ghi đã kiểm bằng gì", (page.count("Đã kiểm: Test tự động</span>"), page.count("Đã kiểm: Bấm thử trên app</span>")), (1, 2))
check("đủ thì ra file gửi client, không có bản nháp", (os.path.isfile(os.path.join(proj, "docs", "logic-review.html")), os.path.isfile(os.path.join(proj, "docs", "logic-draft.html"))), (True, False))
check("mục Suy đoán + câu hỏi được đánh dấu", page.count('class="is-guess"'), 2)

write("app/mailer.rb", "class Mailer\nend\n")
write("docs/logic/skip.md", "| Đường dẫn | Lý do |\n|---|---|\n")
code, out = run("build", proj)
page = open(os.path.join(proj, "docs", "logic-draft.html"), encoding="utf-8").read()
check("build khi còn thiếu → 1, chỉ ra bản nháp", (code, "KHÔNG GỬI CLIENT" in page), (1, True))
check("file gửi client cũ bị gỡ", os.path.isfile(os.path.join(proj, "docs", "logic-review.html")), False)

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
