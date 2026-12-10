#!/usr/bin/env python3
import argparse
import fnmatch
import glob
import importlib.util
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_")[:-3], os.path.join(HERE, name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


kb = load("kb-check.py")
board = load("board.py")

LOGIC_DIR = "docs/logic"
REPORT = "docs/logic-review.html"
DRAFT = "docs/logic-draft.html"
TEST_RUN = "test-run.md"
NOT_ITEM_FILES = ("skip.md", "review.md", "pages.md", TEST_RUN)
SECTIONS = [
    ("OV", "Tổng quan"),
    ("ROLE", "Vai trò và quyền"),
    ("F", "Luồng nghiệp vụ"),
    ("PG", "Từng trang"),
    ("DB", "Dữ liệu"),
    ("ST", "Trạng thái"),
    ("BR", "Quy tắc"),
    ("JOB", "Việc tự động và kết nối bên ngoài"),
    ("X", "Chỗ chưa khớp nhau"),
    ("Q", "Câu hỏi cần bạn trả lời"),
]
REQUIRED_KINDS = ("OV", "ROLE", "F", "PG", "DB", "BR")
NO_LABEL_KINDS = ("X", "Q")
NO_SOURCE_KINDS = ("OV", "Q")
PARTS = {
    "PG": ("Mục đích", "Ai vào", "Thấy gì", "Làm được gì", "Kiểm tra nhập", "Sau khi làm", "Đi tới", "Trường hợp đặc biệt"),
    "BR": ("Khi nào", "Ngoại lệ", "Ví dụ"),
}
BY_TEST, BY_ACTION, BY_OPEN, NOT_POSSIBLE = "Test tự động", "Bấm thử trên app", "Mở trên app", "Không kiểm được"
WAYS = (BY_TEST, BY_ACTION, BY_OPEN, NOT_POSSIBLE)
VERIFY = {
    "BR": (BY_TEST, BY_ACTION),
    "ST": (BY_TEST, BY_ACTION),
    "F": (BY_TEST, BY_ACTION),
    "PG": (BY_ACTION,),
    "ROLE": (BY_TEST, BY_ACTION, BY_OPEN),
    "JOB": (BY_TEST, BY_ACTION, NOT_POSSIBLE),
}
VERIFY_RE = re.compile(r"(?m)^\**Đã kiểm\**\s*:\s*(.+)$")
NO_ACTION_RE = re.compile(r"\*\*Làm được gì:\*\*\s*Không có")
TEST_PATH_RE = re.compile(r"(^|/)(tests?|specs?|e2e|__tests__|cypress|playwright)/|\.(test|spec)\.\w+$|_(test|spec)\.\w+$")
EVIDENCE_RE = re.compile(r"[\w.-]*/testing/evidence/[\w./-]*\w")
DIAGRAM_KINDS = ("F", "ST")
TABLE_KINDS = ("DB",)
LABELS = ("Chắc chắn", "Suy đoán")
ITEM_RE = re.compile(
    r"(?m)^### ((?:%s)-[\w-]+) · (.+?)(?: \[(%s)\])?[ \t]*$" % ("|".join(k for k, _ in SECTIONS), "|".join(LABELS)))
HEADING_RE = re.compile(r"(?m)^#{1,3} ")
SOURCE_LINE_RE = re.compile(r"(?i)^\**nguồn\**\s*:")
CODE_EXT = {
    ".rb", ".erb", ".haml", ".slim", ".php", ".py", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte",
    ".go", ".java", ".kt", ".cs", ".ex", ".exs", ".rs", ".swift", ".dart",
}
NOISE_RE = re.compile(
    r"(^|/)(docs|\.claude|\.github|tests?|specs?|e2e|__tests__|cypress|playwright|migrations?|migrate)(/|$)"
    r"|\.(test|spec|d)\.\w+$|_(test|spec)\.\w+$")
SCHEMA_FILE_RE = re.compile(r"(^|/)(schema\.rb|structure\.sql)$|\.prisma$")
MIGRATION_FILE_RE = re.compile(r"(^|/)(migrations?|migrate)/")
CREATE_TABLE_RES = [
    re.compile(r"create_table\s+[\"':](\w+)"),
    re.compile(r"Schema::create\(\s*['\"](\w+)"),
    re.compile(r"(?i)\bCREATE TABLE\s+(?:IF NOT EXISTS\s+)?[`\"]?(?:\w+\.)?[`\"]?(\w+)"),
    re.compile(r"(?m)^model\s+(\w+)\s*\{"),
]
DROP_TABLE_RES = [
    re.compile(r"drop_table\s+[\"':](\w+)"),
    re.compile(r"Schema::drop(?:IfExists)?\(\s*['\"](\w+)"),
    re.compile(r"(?i)\bDROP TABLE\s+(?:IF EXISTS\s+)?[`\"]?(\w+)"),
]
VERDICTS = {"dung": "Đúng", "sai": "Sai", "gopy": "Góp ý"}
SHOWN = 15
MERMAID_PRE = '<pre class="mermaid">'


def logic_files(root):
    paths = sorted(glob.glob(os.path.join(root, kb.real(root, LOGIC_DIR), "*.md")))
    return [p for p in paths if os.path.basename(p) not in NOT_ITEM_FILES]


def read_file(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def items_of(root):
    out = []
    for path in logic_files(root):
        text = read_file(path)
        for m in ITEM_RE.finditer(text):
            rest = text[m.end():]
            stop = HEADING_RE.search(rest)
            out.append({"id": m.group(1), "kind": m.group(1).split("-")[0], "title": m.group(2).strip(),
                        "label": m.group(3), "body": rest[:stop.start()] if stop else rest})
    return out


def rows_of(root, name):
    text = kb.read(root, f"{LOGIC_DIR}/{name}") or ""
    rows = [[c.strip().strip("`") for c in ln.strip().strip("|").split("|")]
            for ln in text.splitlines() if ln.strip().startswith("|")]
    return rows[2:]


def skipped(root):
    return [r[0] for r in rows_of(root, "skip.md") if len(r) > 1 and r[0] and r[1]]


def page_list_problems(root, items):
    rows = [r for r in rows_of(root, "pages.md") if len(r) > 2 and r[0]]
    if not rows:
        return [f"chưa có {LOGIC_DIR}/pages.md (bảng Route | Trang | Mã: mọi trang của app, mỗi trang 1 mã PG-)"]
    listed = [r[2] for r in rows]
    pages = {i["id"] for i in items if i["kind"] == "PG"}
    miss = []
    if set(listed) - pages:
        miss.append(f"trang trong pages.md chưa có mục: {some(set(listed) - pages)}")
    if pages - set(listed):
        miss.append(f"mục PG- chưa có trong pages.md: {some(pages - set(listed))}")
    shared = {x for x in listed if listed.count(x) > 1}
    if shared:
        miss.append(f"nhiều trang gộp chung 1 mục (mỗi trang 1 mục riêng): {some(shared)}")
    return miss


def is_skipped(name, patterns):
    return any(name == p or name.startswith(p.rstrip("/") + "/") or fnmatch.fnmatch(name, p) for p in patterns)


def tracked(root):
    return [(repo, f) for repo in kb.repos(root) for f in (kb.git(repo, "ls-files") or "").splitlines()]


def code_files(root):
    return sorted({f for _, f in tracked(root) if os.path.splitext(f)[1] in CODE_EXT and not NOISE_RE.search(f) and kb.canon(root, f) == f})


def names_in(files, patterns):
    found = set()
    for repo, f in files:
        text = read_file(os.path.join(repo, f)) if os.path.isfile(os.path.join(repo, f)) else ""
        for rx in patterns:
            found.update(rx.findall(text))
    return found


def tables(root):
    files = tracked(root)
    schema = [x for x in files if SCHEMA_FILE_RE.search(x[1])]
    if schema:
        return names_in(schema, CREATE_TABLE_RES)
    migrations = [x for x in files if MIGRATION_FILE_RE.search(x[1])]
    return names_in(migrations, CREATE_TABLE_RES) - names_in(migrations, DROP_TABLE_RES)


def some(names):
    names = sorted(names)
    more = f" … (+{len(names) - SHOWN})" if len(names) > SHOWN else ""
    return ", ".join(names[:SHOWN]) + more


def verified(item):
    m = VERIFY_RE.search(item["body"])
    text = m.group(1).strip() if m else ""
    way = next((w for w in WAYS if text.startswith(w)), None)
    return way, text[len(way):].lstrip(" ·:-") if way else text


def verify_problem(root, item):
    allowed = VERIFY.get(item["kind"])
    if not allowed:
        return None
    if item["kind"] == "PG" and NO_ACTION_RE.search(item["body"]):
        allowed += (BY_OPEN,)
    way, proof = verified(item)
    if way not in allowed:
        return f"chưa kiểm thật (cần dòng 'Đã kiểm: {' / '.join(allowed)} · <bằng chứng>')"
    if way == BY_TEST and not any(TEST_PATH_RE.search(path) for path, _ in kb.CITE_RE.findall(proof)):
        return "ghi Test tự động nhưng thiếu file test:dòng"
    if way in (BY_ACTION, BY_OPEN) and not any(os.path.isfile(os.path.join(root, kb.real(root, e))) for e in EVIDENCE_RE.findall(proof)):
        return "thiếu file bằng chứng trong docs/testing/evidence/"
    if way == NOT_POSSIBLE and len(proof) < 10:
        return "ghi Không kiểm được nhưng thiếu lý do"
    return None


def todo(root):
    skip = skipped(root)
    everything = "\n".join(i["body"] for i in items_of(root))
    cited = {path for path, _ in kb.CITE_RE.findall(everything)}
    files = [f for f in code_files(root) if f not in cited and not is_skipped(f, skip)]
    names = sorted(t for t in tables(root) if not is_skipped(t, skip))
    return files, names, [i["id"] for i in items_of(root) if verify_problem(root, i)]


def missing(root):
    items = items_of(root)
    if not items:
        return [f"{LOGIC_DIR}/ chưa có mục nào dạng '### PG-1 · Tên [Chắc chắn]'"]
    miss = []
    ids = [i["id"] for i in items]
    repeated = {x for x in ids if ids.count(x) > 1}
    if repeated:
        miss.append(f"mã trùng: {some(repeated)}")
    kinds = {i["kind"] for i in items}
    for kind, title in SECTIONS:
        if kind in REQUIRED_KINDS and kind not in kinds:
            miss.append(f"chưa có mục {kind}- ({title})")
    no_label = {i["id"] for i in items if not i["label"] and i["kind"] not in NO_LABEL_KINDS}
    if no_label:
        miss.append(f"thiếu nhãn [Chắc chắn] / [Suy đoán]: {some(no_label)}")
    no_source = {i["id"] for i in items if i["kind"] not in NO_SOURCE_KINDS and not kb.CITE_RE.search(i["body"])}
    if no_source:
        miss.append(f"thiếu nguồn file:dòng: {some(no_source)}")
    for item in items:
        gone = [p for p in PARTS.get(item["kind"], ()) if f"**{p}:**" not in item["body"]]
        if gone:
            miss.append(f"{item['id']} thiếu phần: {', '.join(gone)}")
    no_diagram = {i["id"] for i in items if i["kind"] in DIAGRAM_KINDS and "```mermaid" not in i["body"]}
    if no_diagram:
        miss.append(f"thiếu sơ đồ mermaid: {some(no_diagram)}")
    no_table = {i["id"] for i in items if i["kind"] in TABLE_KINDS and not re.search(r"(?m)^\s*\|", i["body"])}
    if no_table:
        miss.append(f"thiếu bảng trường dữ liệu: {some(no_table)}")
    miss += page_list_problems(root, items)
    unverified = {}
    for item in items:
        problem = verify_problem(root, item)
        if problem:
            unverified.setdefault(problem, set()).add(item["id"])
    miss += [f"{problem}: {some(ids)}" for problem, ids in unverified.items()]
    by_test = any(verified(i)[0] == BY_TEST for i in items)
    if by_test and "Kết quả: PASS" not in (kb.read(root, f"{LOGIC_DIR}/{TEST_RUN}") or ""):
        miss.append(f"có mục ghi Test tự động nhưng {LOGIC_DIR}/{TEST_RUN} chưa có dòng 'Kết quả: PASS' (chạy bộ test, ghi lệnh + kết quả)")
    everything = "\n".join(i["body"] for i in items)
    bad, _ = kb.cite_problems(root, everything, kb.repos(root))
    miss += [f"nguồn sai: {b}" for b in bad[:SHOWN]]
    skip = skipped(root)
    cited = {path for path, _ in kb.CITE_RE.findall(everything)}
    unread = [f for f in code_files(root) if f not in cited and not is_skipped(f, skip)]
    if unread:
        miss.append(f"{len(unread)} file code chưa mục nào dẫn tới (dẫn nguồn, hoặc ghi vào {LOGIC_DIR}/skip.md kèm lý do): {some(unread)}")
    data = "\n".join(i["body"] + " " + i["title"] for i in items if i["kind"] == "DB")
    lost = {t for t in tables(root) if not re.search(rf"(?<![\w-]){re.escape(t)}(?![\w-])", data) and not is_skipped(t, skip)}
    if lost:
        miss.append(f"bảng chưa có trong mục DB-: {some(lost)}")
    return miss


def table_html(lines):
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]
    body = [[board.md_inline(c) for c in r] for r in rows[2:]]
    return "<table><tr>" + "".join(f"<th>{board.md_inline(h)}</th>" for h in rows[0]) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body) + "</table>"


def diagram_html(code, root):
    svg = board.mermaid_svg(code, root)
    return f'<div class="diagram">{svg}</div>' if svg else f"{MERMAID_PRE}{board.esc(code)}</pre>"


def body_html(body, root):
    out, sources, lines, k = [], [], body.strip("\n").splitlines(), 0
    while k < len(lines):
        line = lines[k].rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            end = next((j for j in range(k + 1, len(lines)) if lines[j].strip().startswith("```")), len(lines))
            code = "\n".join(lines[k + 1:end])
            out.append(diagram_html(code, root) if stripped[3:].strip() == "mermaid" else f"<pre>{board.esc(code)}</pre>")
            k = end + 1
            continue
        block = []
        for kind, test in (("table", lambda s: s.startswith("|")), ("ul", lambda s: s.startswith("- ")),
                           ("ol", lambda s: re.match(r"\d+\. ", s))):
            while k < len(lines) and test(lines[k].strip()):
                block.append(lines[k].strip())
                k += 1
            if block:
                if kind == "table":
                    out.append(table_html(block) if len(block) > 2 else "")
                else:
                    cut = (lambda s: s[2:]) if kind == "ul" else (lambda s: s.split(". ", 1)[1])
                    out.append(f"<{kind}>" + "".join(f"<li>{board.md_inline(cut(b))}</li>" for b in block) + f"</{kind}>")
                break
        if block:
            continue
        if VERIFY_RE.match(stripped):
            sources.append(stripped)
        elif SOURCE_LINE_RE.match(stripped):
            sources.append(stripped.split(":", 1)[1].strip())
        elif stripped.startswith("#### "):
            out.append(f"<h4>{board.md_inline(stripped[5:])}</h4>")
        elif stripped:
            out.append(f"<p>{board.md_inline(stripped)}</p>")
        k += 1
    if sources:
        out.append("<details class=\"dev\"><summary>Cho dev: nguồn trong code</summary><p>"
                   + "<br>".join(board.md_inline(s) for s in sources) + "</p></details>")
    return "\n".join(out)


CSS = """
body{font:15px/1.6 -apple-system,Segoe UI,Roboto,sans-serif;margin:0;color:#101828;background:#f6f7f9}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #e4e7ec;padding:10px 24px;display:flex;gap:16px;align-items:center;flex-wrap:wrap;z-index:2}
header h1{font-size:17px;margin:0;flex:1}
main{max-width:980px;margin:0 auto;padding:16px 24px 80px}
nav a{margin-right:12px;color:#175cd3;text-decoration:none;white-space:nowrap}
section>h2{margin:32px 0 8px}
article{background:#fff;border:1px solid #e4e7ec;border-radius:10px;padding:14px 18px;margin:12px 0}
article h3{margin:0 0 6px;font-size:16px}
.id{color:#667085;font-weight:400;font-size:13px;margin-right:6px}
.tag{font-size:12px;border-radius:10px;padding:1px 8px;margin-left:6px;background:#ecfdf3;color:#067647}
.tag.guess{background:#fffaeb;color:#b54708}
.tag.way{background:#eff8ff;color:#175cd3}.tag.none{background:#fef3f2;color:#b42318}
table{border-collapse:collapse;margin:8px 0;width:100%}
th,td{border:1px solid #e4e7ec;padding:6px 9px;text-align:left;vertical-align:top}th{background:#eef4ff}
code{background:#f2f4f7;padding:1px 4px;border-radius:4px;font-size:13px}
pre{background:#f2f4f7;padding:10px;border-radius:8px;overflow:auto}
.diagram{overflow:auto}.diagram svg{max-width:100%;height:auto}
.dev{color:#667085;font-size:13px;margin-top:8px}
.review{border-top:1px dashed #d0d5dd;margin-top:10px;padding-top:8px;display:flex;gap:14px;align-items:flex-start;flex-wrap:wrap}
.review textarea{flex:1;min-width:240px;height:38px;font:inherit;padding:6px;border:1px solid #d0d5dd;border-radius:6px}
article[data-v=dung]{border-left:4px solid #17b26a}article[data-v=sai]{border-left:4px solid #f04438}article[data-v=gopy]{border-left:4px solid #f79009}
button{font:inherit;padding:6px 14px;border-radius:8px;border:1px solid #175cd3;background:#175cd3;color:#fff;cursor:pointer}
.warn{background:#fffaeb;border:1px solid #fedf89;border-radius:10px;padding:10px 16px;margin:12px 0}
body.guess-only article:not(.is-guess){display:none}
@media print{header button,.review textarea{display:none}}
"""

JS = """
const KEY = 'logic-review:' + document.title + ':' + document.body.dataset.built;
const state = JSON.parse(localStorage.getItem(KEY) || '{}');
const articles = [...document.querySelectorAll('article')];
function paint() {
  let done = 0;
  for (const a of articles) {
    const s = state[a.id] || {};
    a.dataset.v = s.verdict || '';
    done += s.verdict ? 1 : 0;
  }
  document.getElementById('count').textContent = 'Đã duyệt ' + done + '/' + articles.length;
}
for (const a of articles) {
  const s = state[a.id] || {};
  for (const r of a.querySelectorAll('input[type=radio]')) {
    r.checked = r.value === s.verdict;
    r.onchange = () => { state[a.id] = {...state[a.id], verdict: r.value}; save(); };
  }
  const t = a.querySelector('textarea');
  t.value = s.note || '';
  t.oninput = () => { state[a.id] = {...state[a.id], note: t.value}; save(); };
}
function save() { localStorage.setItem(KEY, JSON.stringify(state)); paint(); }
document.getElementById('guess').onchange = e => document.body.classList.toggle('guess-only', e.target.checked);
document.getElementById('export').onclick = () => {
  const blob = new Blob([JSON.stringify({title: document.title, built: document.body.dataset.built, items: state}, null, 2)], {type: 'application/json'});
  const a = Object.assign(document.createElement('a'), {href: URL.createObjectURL(blob), download: 'logic-review-result.json'});
  a.click();
};
paint();
"""

MERMAID_CDN = ('<script type="module">import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
               "mermaid.initialize({startOnLoad:true});</script>")


def article_html(item, root):
    guess = item["label"] == "Suy đoán" or item["kind"] in NO_LABEL_KINDS
    tag = f'<span class="tag{" guess" if item["label"] == "Suy đoán" else ""}">{item["label"]}</span>' if item["label"] else ""
    way, proof = verified(item)
    if way == NOT_POSSIBLE:
        tag += f'<span class="tag none">Chưa kiểm được: {board.esc(proof)}</span>'
    elif way:
        tag += f'<span class="tag way">Đã kiểm: {way}</span>'
    radios = "".join(f'<label><input type="radio" name="{item["id"]}" value="{v}"> {text}</label>' for v, text in VERDICTS.items())
    return (f'<article id="{item["id"]}" class="{"is-guess" if guess else ""}">'
            f'<h3><span class="id">{item["id"]}</span>{board.md_inline(item["title"])}{tag}</h3>'
            f'{body_html(item["body"], root)}'
            f'<div class="review">{radios}<textarea placeholder="Góp ý / sửa lại cho đúng"></textarea></div></article>')


def build(root, title):
    items, miss = items_of(root), missing(root)
    used = [(kind, name, [i for i in items if i["kind"] == kind]) for kind, name in SECTIONS]
    used = [u for u in used if u[2]]
    nav = "".join(f'<a href="#s-{kind}">{board.esc(name)} ({len(rows)})</a>' for kind, name, rows in used)
    warn = ('<div class="warn"><strong>BẢN NHÁP, KHÔNG GỬI CLIENT: chưa soi hết code hoặc chưa kiểm thật.</strong><ul>'
            + "".join(f"<li>{board.esc(m)}</li>" for m in miss) + "</ul></div>") if miss else ""
    sections = "".join(f'<section id="s-{kind}"><h2>{board.esc(name)}</h2>' + "".join(article_html(i, root) for i in rows) + "</section>"
                       for kind, name, rows in used)
    page = (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{board.esc(title)}</title><style>{CSS}</style></head>"
            f'<body data-built="{time.strftime("%Y%m%d%H%M")}"><header><h1>{board.esc(title)}</h1>'
            f'<label><input type="checkbox" id="guess"> Chỉ xem mục cần xác nhận</label><span id="count"></span>'
            f'<button id="export">Xuất kết quả</button></header><main>'
            f"<p>Mỗi mục: chọn <strong>Đúng</strong>, <strong>Sai</strong> hoặc <strong>Góp ý</strong>. Xong bấm <strong>Xuất kết quả</strong> và gửi lại file tải về. "
            f"Mục có nhãn <span class=\"tag guess\">Suy đoán</span> là chỗ code không nói rõ ý đồ, cần bạn xem trước.</p>"
            f"<nav>{nav}</nav>{warn}{sections}</main><script>{JS}</script>"
            f"{MERMAID_CDN if MERMAID_PRE in sections else ''}</body></html>")
    out = os.path.join(root, kb.real(root, DRAFT if miss else REPORT))
    stale = os.path.join(root, kb.real(root, REPORT if miss else DRAFT))
    if os.path.isfile(stale):
        os.remove(stale)
    open(out, "w", encoding="utf-8").write(page)
    return out, miss


def import_result(root, path):
    answers = json.load(open(path, encoding="utf-8")).get("items", {})
    items = items_of(root)
    clean = lambda s: " ".join(str(s or "").split()).replace("|", "\\|")
    lines = [f"# Kết quả client duyệt ({time.strftime('%d/%m/%Y')})", "", "| Mã | Mục | Kết quả | Góp ý |", "|---|---|---|---|"]
    count = {}
    for item in items:
        answer = answers.get(item["id"], {})
        verdict = VERDICTS.get(answer.get("verdict"), "Chưa duyệt")
        count[verdict] = count.get(verdict, 0) + 1
        lines.append(f"| {item['id']} | {clean(item['title'])} | {verdict} | {clean(answer.get('note')) or '-'} |")
    unknown = sorted(set(answers) - {i["id"] for i in items})
    if unknown:
        lines += ["", f"Mã trong file kết quả không còn trong {LOGIC_DIR}/: {', '.join(unknown)}"]
    out = os.path.join(root, kb.real(root, LOGIC_DIR), "review.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return out, count


def main():
    parser = argparse.ArgumentParser(description="Báo cáo logic sản phẩm cho client duyệt, dựng từ docs/logic/*.md.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, text in (("todo", "in đủ file code chưa mục nào dẫn tới, mọi bảng, mục chưa kiểm thật"),
                       ("check", "kiểm độ phủ: mọi file code, mọi bảng đều có mục dẫn tới; in THIEU / DU"),
                       ("build", f"dựng {REPORT}; còn THIEU thì chỉ ra {DRAFT}"), ("import", f"ghi file kết quả của client vào {LOGIC_DIR}/review.md")):
        p = sub.add_parser(name, help=text)
        if name == "import":
            p.add_argument("result")
        if name == "build":
            p.add_argument("--title", default="Logic sản phẩm")
        p.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    root = kb.find_root(args.root) or os.path.abspath(args.root)
    if args.cmd == "todo":
        files, names, unverified = todo(root)
        print("\n".join([f"FILE {f}" for f in files] + [f"BANG {t}" for t in names] + [f"KIEM {i}" for i in unverified]))
        return 0
    if not os.path.isdir(os.path.join(root, kb.real(root, LOGIC_DIR))):
        print(f"chưa có {LOGIC_DIR}/", file=sys.stderr)
        return 2
    if args.cmd == "import":
        out, count = import_result(root, args.result)
        print(out)
        print(", ".join(f"{k}: {v}" for k, v in count.items()))
        return 0
    if args.cmd == "build":
        out, miss = build(root, args.title)
        print(out)
    else:
        miss = missing(root)
    for line in miss:
        print(f"THIEU {line}")
    if not miss:
        print("DU")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
