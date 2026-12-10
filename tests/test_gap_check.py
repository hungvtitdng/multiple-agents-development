#!/usr/bin/env python3
"""Test gap-check.py: python3 tests/test_gap_check.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "plugins", "agent-team", "scripts", "gap-check.py")
TPL = os.path.join(HERE, "..", "plugins", "agent-team", "templates", "product")
sys.path.insert(0, HERE)
fail = total = 0


def run(root, *flags):
    r = subprocess.run([sys.executable, SCRIPT, "--json", *flags, root], capture_output=True, text=True)
    rows = json.loads(r.stdout) if r.stdout.strip() else []
    return r.returncode, {x["item"]: x for x in rows}


def check(desc, got, exp):
    global fail, total
    total += 1
    fail += got != exp
    print(f"{'PASS' if got == exp else 'FAIL'}  {desc}  (expect {exp}, got {got})")


def bad(rows, prefix):
    """Mục có tên bắt đầu bằng prefix có đang THIEU không."""
    return any(not r["ok"] for k, r in rows.items() if k.startswith(prefix))


from product_fixture import GOOD, write_product  # noqa: E402


def fresh(overrides=None, drop=()):
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, ".claude"))
    open(os.path.join(root, ".claude", "agent-team.config"), "w").write('BE_PATHS="app"\n')
    write_product(root, overrides, drop)
    return root


# không có config / docs/product
nocfg = tempfile.mkdtemp()
check("không có config -> exit 2", run(nocfg)[0], 2)
noprod = tempfile.mkdtemp()
os.makedirs(os.path.join(noprod, ".claude"))
open(os.path.join(noprod, ".claude", "agent-team.config"), "w").write("")
check("chưa có docs/product -> exit 2", run(noprod)[0], 2)

# khung template chưa điền -> mọi mục thiếu
tpl = tempfile.mkdtemp()
os.makedirs(os.path.join(tpl, ".claude"))
open(os.path.join(tpl, ".claude", "agent-team.config"), "w").write("")
shutil.copytree(TPL, os.path.join(tpl, "docs", "product"))
code, rows = run(tpl)
check("khung template -> thiếu", code, 1)
check("khung template: ≥ 9 mục THIEU", sum(not r["ok"] for r in rows.values()) >= 9, True)

# bộ tài liệu đủ -> đạt
code, rows = run(fresh())
check("tài liệu đủ -> đạt", code, 0)
check("tài liệu đủ + --gate (owner đã duyệt) -> đạt", run(fresh(), "--gate")[0], 0)

# từng lỗ hổng
cases = [
    ("intake còn TODO", {"intake.md": GOOD["intake.md"] + "- Database: TODO\n"}, "intake"),
    ("intake chưa hỏi màu thương hiệu", {"intake.md": GOOD["intake.md"] + "- Màu thương hiệu: TODO (màu chính)\n"}, "intake"),
    ("ý owner B-3 chưa có yêu cầu", {"brief.md": GOOD["brief.md"] + "- B-3: báo cáo doanh thu\n"}, "truy vết"),
    ("câu hỏi CAO còn MỞ", {"questions.md": GOOD["questions.md"] + "| Q-3 | Cọc bao nhiêu? | CAO | MỞ | |\n"}, "questions"),
    ("câu hỏi CAO chỉ GIẢ ĐỊNH", {"questions.md": GOOD["questions.md"] + "| Q-3 | Cọc? | CAO | GIẢ ĐỊNH | 0đ |\n"}, "questions"),
    ("thiếu góc nhìn 12", {"coverage.md": GOOD["coverage.md"].rsplit("| 12 ", 1)[0]}, "coverage"),
    ("góc LOẠI không lý do", {"coverage.md": GOOD["coverage.md"].replace("app nhỏ, không cần", "")}, "coverage"),
    ("góc CHƯA BIẾT không trỏ Q-n", {"coverage.md": GOOD["coverage.md"].replace("| CHƯA BIẾT | Q-2 |", "| CHƯA BIẾT | hỏi sau |")}, "coverage"),
    ("default owner chưa chọn", {"defaults.md": GOOD["defaults.md"] + "| D-3 | Cọc | 30% | CHƯA | |\n"}, "defaults"),
    ("default GIỮ chưa có R-n", {"defaults.md": GOOD["defaults.md"] + "| D-3 | Cọc | 30% | GIỮ | |\n"}, "defaults"),
    ("default KHÁC không ghi cách", {"defaults.md": GOOD["defaults.md"].replace("| BỎ | |", "| KHÁC | |")}, "defaults"),
    ("yêu cầu không có nguồn", {"requirements.md": GOOD["requirements.md"] + "| R-4 | Thêm chat | | Khách | N/A | x |\n"}, "requirements"),
    ("yêu cầu trỏ màn không có", {"requirements.md": GOOD["requirements.md"].replace("| S-2 |", "| S-9 |")}, "requirements"),
    ("yêu cầu thiếu AC", {"requirements.md": GOOD["requirements.md"].replace("| job gửi SMS |", "| |")}, "requirements"),
    ("flow thiếu nhánh lỗi", {"flows.md": GOOD["flows.md"].replace("Không có: chỉ đọc", "")}, "flows"),
    ("màn mồ côi", {"screens.md": GOOD["screens.md"] + "| S-3 | Cài đặt | Chủ | F-2 | mockup-dat-lich.html |\n"}, "screens.md: màn"),
    ("phần tử không ghi làm gì", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("Lưu lịch hẹn, báo thành công", "")}, "screens.md: phần tử"),
    ("phần tử không ghi ai thấy", {"screens/S-2.md": GOOD["screens/S-2.md"].replace("| Lịch | Chủ |", "| Lịch | |")}, "screens.md: phần tử"),
    ("phần tử không gắn yêu cầu", {"screens/S-2.md": GOOD["screens/S-2.md"].replace("| N/A |", "| |")}, "screens.md: phần tử"),
    ("phần tử trỏ yêu cầu không có", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("chưa chọn giờ | R-1 |", "chưa chọn giờ | R-99 |")}, "screens.md: phần tử"),
    ("màn thiếu mục đích", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("- Mục đích: Khách chọn giờ và đặt lịch\n", "")}, "screens.md: logic"),
    ("nút chưa có dòng thao tác", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("| Huỷ lịch | lịch đang Đã đặt | Lịch sang Đã huỷ | Đã huỷ lịch | Ở lại | R-1 |\n", "")}, "screens.md: logic"),
    ("ô nhập chưa có dòng kiểm tra", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("| Giờ hẹn | bắt buộc, giờ chưa qua | Vui lòng chọn giờ còn trống |\n", "")}, "screens.md: logic"),
    ("ô nhập thiếu câu báo lỗi", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("Vui lòng chọn giờ còn trống", "")}, "screens.md: logic"),
    ("thao tác không ghi báo gì", {"screens/S-2.md": GOOD["screens/S-2.md"].replace("| Đã cập nhật |", "| |")}, "screens.md: logic"),
    ("màn thiếu trạng thái đang tải", {"screens/S-1.md": GOOD["screens/S-1.md"].replace("| Đang tải | Vòng xoay |\n", "")}, "screens.md: logic"),
    ("yêu cầu của màn không được màn dẫn tới", {"requirements.md": GOOD["requirements.md"] + "| R-4 | Khách xem lại lịch | B-1 | Khách | S-1 | thấy lịch đã đặt |\n"}, "screens.md: logic"),
    ("bước luồng không được màn dẫn tới", {"screens/S-2.md": GOOD["screens/S-2.md"].replace(" (F-2 bước 1)", "")}, "screens.md: logic"),
    ("trạng thái không có thao tác đổi sang", {"screens/S-2.md": GOOD["screens/S-2.md"].replace("Lịch sang Hoàn thành", "cập nhật lịch")}, "screens.md: logic"),
    ("bước luồng thiếu màn", {"flows.md": GOOD["flows.md"].replace("| Chủ | S-2 |", "| Chủ | |")}, "flows"),
    ("bước luồng trỏ màn không có", {"flows.md": GOOD["flows.md"].replace("| Chủ | S-2 |", "| Chủ | S-9 |")}, "flows"),
    ("màn chưa có file mockup", {"screens.md": GOOD["screens.md"].replace("mockup-lich-ngay", "mockup-khong-co")}, "screens"),
    ("vai trò không có trên màn", {"requirements.md": GOOD["requirements.md"].replace("| Chủ | S-2 |", "| Chủ, Lễ tân | S-2 |")}, "vai trò"),
    ("CRUD còn ô trống", {"data.md": GOOD["data.md"].replace("| KHÔNG: chỉ huỷ |", "| |")}, "data"),
    ("trạng thái trỏ tới trạng thái không có", {"data.md": GOOD["data.md"].replace("Đã huỷ, Hoàn thành", "Đã huỷ, Đang làm")}, "data"),
]
for desc, ov, item in cases:
    code, rows = run(fresh(ov))
    check(f"{desc} -> thiếu", (code, bad(rows, item)), (1, True))

code, rows = run(fresh(drop=("design/index.html",)))
check("không có index.html -> thiếu", (code, bad(rows, "prototype")), (1, True))
code, rows = run(fresh({"design/mockup-dat-lich.html": '<title>Đặt lịch</title><a href="mockup-khong-co.html">Đặt</a>'}))
check("link tới màn không có -> thiếu", (code, bad(rows, "prototype")), (1, True))
code, rows = run(fresh({"design/index.html": '<a href="mockup-dat-lich.html">Đặt lịch</a>'}))
check("index.html thiếu link tới màn -> thiếu", (code, bad(rows, "prototype")), (1, True))
code, rows = run(fresh({"design/mockup-dat-lich.html": '<a href="mockup-lich-ngay.html#loi">Lưu</a><a href="#rong">x</a><aside class="guide"></aside>'}))
check("link sang màn khác kèm #trạng thái -> đủ", code, 0)

code, rows = run(fresh(drop=("screens/S-2.md",)))
check("màn chưa có file spec riêng -> thiếu", (code, bad(rows, "screens.md: phần tử")), (1, True))
code, rows = run(fresh(drop=("screens.md",)))
check("không có screens.md -> thiếu", (code, bad(rows, "screens")), (1, True))
code, rows = run(fresh({"APP.md": GOOD["APP.md"].replace("APPROVED", "TODO")}), "--gate")
check("--gate: owner chưa duyệt -> thiếu", (code, bad(rows, "APP.md")), (1, True))
check("không --gate: bỏ qua APP.md", run(fresh({"APP.md": "- Owner duyệt: TODO\n"}))[0], 0)
code, rows = run(fresh({"APP.md": GOOD["APP.md"] + "- Mockup: CÓ SẴN https://claude.ai/artifact/x\n"}, drop=("design/index.html",)))
check("mockup có sẵn: bỏ kiểm index.html", (code, bad(rows, "prototype")), (0, False))

# ---- responsive: wireframe có tab Mobile ----
MOB = '<button data-s="mobile">Mobile</button><aside class="guide"></aside>'
RESP = {"intake.md": GOOD["intake.md"] + "- Responsive: CÓ (375 768 1280)\n"}
code, rows = run(fresh(RESP))
check("responsive CÓ, wireframe thiếu tab Mobile -> thiếu", (code, bad(rows, "responsive")), (1, True))
code, rows = run(fresh({**RESP, "design/mockup-dat-lich.html": MOB, "design/mockup-lich-ngay.html": MOB}))
check("responsive CÓ, mọi wireframe có tab Mobile -> đạt", code, 0)
code, rows = run(fresh({**RESP, "design/mockup-dat-lich.html": MOB}))
check("responsive CÓ, 1 màn thiếu tab Mobile -> thiếu", (code, bad(rows, "responsive")), (1, True))
code, rows = run(fresh({"intake.md": GOOD["intake.md"] + "- Responsive: KHÔNG (chỉ máy tính)\n"}))
check("responsive KHÔNG -> không đòi tab Mobile", (code, "responsive: wireframe có tab Mobile" in rows), (0, False))
vp = fresh()
open(os.path.join(vp, ".claude", "agent-team.config"), "a").write('VIEWPORTS="375 1280"\n')
code, rows = run(vp)
check("config VIEWPORTS có 375 -> đòi tab Mobile", (code, bad(rows, "responsive")), (1, True))

# ---- SPEC.md ----
root = fresh({"APP.md": "# Tiệm tóc\n" + GOOD["APP.md"] + "\n## Module\n| M | Module |\n|---|---|\n| M-0 | Khung |\n"})
spec = os.path.join(root, "docs", "product", "SPEC.md")
code, rows = run(root, "--spec-check")
check("--spec-check khi chưa có SPEC -> thiếu", (code, bad(rows, "SPEC")), (1, True))
code, rows = run(root, "--spec", "--spec-check")
check("--spec sinh SPEC, --spec-check đạt", (code, os.path.isfile(spec)), (0, True))
text = open(spec, encoding="utf-8").read()
check("SPEC có tên app", text.startswith("# SPEC: Tiệm tóc"), True)
check("SPEC có truy vết B-1 → R-1 → S-1", "| B-1: khách đặt lịch online | R-1 | S-1 |" in text, True)
check("SPEC có link wireframe", "[mockup-dat-lich.html](design/mockup-dat-lich.html)" in text, True)
check("SPEC có tiêu đề từng màn", "### S-1: Đặt lịch" in text, True)
check("SPEC chèn nội dung R-n dưới màn", "- R-2: Chủ xem lịch ngày. AC: thấy mọi lịch trong ngày" in text, True)
check("SPEC bỏ dòng hướng dẫn >", "\n>" not in text.split("\n", 3)[3], True)
check("SPEC có bảng module", "| M-0 | Khung |" in text, True)
write_product(root, {"requirements.md": GOOD["requirements.md"].replace("Khách đặt lịch", "Khách đặt lịch nhanh")})
code, rows = run(root, "--spec-check")
check("sửa tài liệu sau khi sinh SPEC -> SPEC cũ", (code, bad(rows, "SPEC")), (1, True))
check("chạy lại --spec -> đạt", run(root, "--spec", "--spec-check")[0], 0)
root2 = fresh({"brief.md": GOOD["brief.md"] + "- B-3: báo cáo doanh thu\n"})
run(root2, "--spec")
check("SPEC đánh dấu ý owner chưa có yêu cầu", "| B-3: báo cáo doanh thu | **CHƯA CÓ** |" in open(
    os.path.join(root2, "docs", "product", "SPEC.md"), encoding="utf-8").read(), True)

# ---- module mới: --dir=docs/product/modules/<tên>, cổng ở MODULE.md ----
OWNER = os.path.join(HERE, "..", "plugins", "agent-team", "scripts", "owner-form.py")
mroot = tempfile.mkdtemp()
os.makedirs(os.path.join(mroot, ".claude"))
open(os.path.join(mroot, ".claude", "agent-team.config"), "w").write('BE_PATHS="app"\n')
MD = os.path.join(mroot, "docs", "product", "modules", "thanh-toan")
for rel, text in GOOD.items():
    name = "MODULE.md" if rel == "APP.md" else rel
    os.makedirs(os.path.dirname(os.path.join(MD, name)), exist_ok=True)
    open(os.path.join(MD, name), "w", encoding="utf-8").write(text)
DIR = "--dir=docs/product/modules/thanh-toan"
code, rows = run(mroot, "--gate", DIR)
check("module: --dir đọc đúng thư mục module, cổng MODULE.md đạt", (code, [k for k, r in rows.items() if not r["ok"]]), (0, []))
check("module: dòng cổng ghi MODULE.md", any(k.startswith("MODULE.md") for k in rows), True)
check("module: không --dir thì đọc docs/product (trống) -> thiếu", run(mroot)[0], 1)
open(os.path.join(MD, "MODULE.md"), "w", encoding="utf-8").write(GOOD["APP.md"].replace("APPROVED", "TODO"))
code, rows = run(mroot, "--gate", DIR)
check("module: owner chưa duyệt -> cổng MODULE.md thiếu", bad(rows, "MODULE.md") and "Owner duyệt" in rows["MODULE.md: cổng"]["why"], True)
code, _ = run(mroot, "--spec", DIR)
check("module: --spec sinh SPEC.md trong thư mục module", os.path.isfile(os.path.join(MD, "SPEC.md")), True)
r = subprocess.run([sys.executable, OWNER, "build", DIR, mroot], capture_output=True, text=True)
check("owner-form --dir: chặn build khi MODULE.md chưa Debate DONE", (r.returncode != 0, "MODULE.md" in r.stdout + r.stderr), (True, True))

# ---- mockup gửi client: hướng dẫn bên phải, không lộ mã ----
code, rows = run(fresh({"design/mockup-dat-lich.html": '<title>Đặt lịch</title><main class="page">Đặt lịch</main>'}))
check("mockup thiếu bảng hướng dẫn bên phải -> thiếu", bad(rows, "mockup cho client"), True)
code, rows = run(fresh({"design/mockup-dat-lich.html": '<main class="page">Năm <span class="ac">R-60</span></main><aside class="guide">x</aside>'}))
check("mockup hiện mã R-60 cho client -> thiếu", bad(rows, "mockup cho client") and "R-60" in rows["mockup cho client: hướng dẫn bên phải, không lộ mã"]["why"], True)
code, rows = run(fresh())
check("mã để trong data-r (ẩn) -> đạt", bad(rows, "mockup cho client"), False)

# ---- mockup link _wf.css / _wf.js phải có file ----
code, rows = run(fresh({"design/mockup-dat-lich.html": '<link rel="stylesheet" href="_wf.css"><main class="page">x</main><aside class="guide"></aside><script src="_wf.js"></script>'}))
check("mockup link _wf.css / _wf.js chưa có file -> thiếu", bad(rows, "prototype") and "_wf.css" in rows["prototype: index.html + link giữa các màn"]["why"], True)
code, rows = run(fresh({"design/mockup-dat-lich.html": '<link rel="stylesheet" href="_wf.css"><main class="page">x</main><aside class="guide"></aside><script src="_wf.js"></script>',
                        "design/_wf.css": "body{}", "design/_wf.js": "1"}))
check("có _wf.css / _wf.js -> đạt", bad(rows, "prototype"), False)

base = run(fresh(), "--gate")
kd = fresh()
shutil.move(os.path.join(kd, "docs"), os.path.join(kd, "kevin-docs"))
open(os.path.join(kd, ".claude", "agent-team.config"), "a").write("DOCS_ROOT=kevin-docs\n")
got = run(kd, "--gate")
check("DOCS_ROOT=kevin-docs: cùng kết quả như docs/", (got[0], {k: r["ok"] for k, r in got[1].items()}), (base[0], {k: r["ok"] for k, r in base[1].items()}))
only_docs = fresh()
open(os.path.join(only_docs, ".claude", "agent-team.config"), "a").write("DOCS_ROOT=kevin-docs\n")
check("DOCS_ROOT=kevin-docs: product chỉ nằm ở docs/ -> exit 2", run(only_docs)[0], 2)

print(f"\n{total - fail}/{total} passed")
sys.exit(1 if fail else 0)
