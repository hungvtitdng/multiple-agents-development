#!/usr/bin/env python3
"""proof - bằng chứng đo bằng máy cho cổng giai đoạn. Hook chỉ tin file này, không tin dòng PASS / APPROVED trong TASK.md.

Dùng (chạy ở thư mục của task: worktree hoặc thư mục chính):
  proof.py run <task-id> test|lint|e2e|mutation chạy lệnh (agent-db.sh test / e2e / mutation, FORMAT_CMD + LINT_CMD), ghi exit code;
                                                mutation: MUTATION_CMD trên file code task đổi ({files} = danh sách cách nhau dấu phẩy)
  proof.py attack <task-id> [file test...]      test tấn công (test-executor chế độ phá, issue của reviewer): thêm file vào bộ,
                                                chạy lại cả bộ; ĐỎ = lỗi đã chứng minh, sang S6 cả bộ phải XANH, không bị sửa / xoá
  proof.py base <task-id>                       test mới / sửa phải ĐỎ trên code nhánh gốc: code tạm về base, chạy, trả lại
  proof.py verdict <task-id> <role> APPROVED|BLOCK [ghi chú]
                                                code-reviewer / security / challenger tự ghi kết luận (hook kiểm đúng role gọi)
  proof.py plan-check <task-id> <đã có> <nhỏ> <user>
                                                challenger ghi số câu builder check (S2, đọc phương án chốt trước khi code)
  proof.py scope <task-id>                      mỗi dòng `- Scope C-<tên>: routes=<regex> deny=<test,..> allow=<test,..>` của TASK.md:
                                                deny + allow XANH trên code thật; áp bản vá gỡ bộ lọc
                                                (<docs>/security/mutants/<task-id>-C-<tên>.patch) thì deny ĐỎ, allow vẫn XANH;
                                                mọi route khớp `routes` (ROUTES_CMD) phải có trong test deny (k/N)
  proof.py show <task-id>                       bằng chứng đã có + còn khớp code hiện tại không
  proof.py files <task-id>                      file code đổi so với nhánh gốc, file nằm ngoài `File sẽ đổi` của TASK.md

Mỗi bằng chứng gắn vân tay code (cây file của mọi repo, bỏ DOCS_ROOT, .claude/, file gitignore).
Code đổi sau khi đo → bằng chứng hết hạn, đo lại. File: .agent-team/proof/<task-id>.json.
"""
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

KINDS = ("test", "lint", "e2e", "mutation")
REVIEWERS = ("code-reviewer", "security", "challenger")
VERDICTS = ("APPROVED", "BLOCK")


def die(msg, code=2):
    sys.stderr.write(f"proof: {msg}\n")
    sys.exit(code)


def find_root(start):
    d = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(d, ".claude", "agent-team.config")):
            return d
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


def cfg(root, key, default=""):
    for name in ("agent-team.local.config", "agent-team.config"):
        try:
            for line in open(os.path.join(root, ".claude", name), encoding="utf-8", errors="ignore"):
                m = re.match(rf"^\s*{re.escape(key)}=(.*)$", line)
                if m:
                    v = m.group(1).split("#")[0].strip().strip("'\"")
                    if v or name == "agent-team.config":
                        return v or default
        except OSError:
            pass
    return default


def git(cwd, *args, env=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout.strip()


def docs_dir(root):
    return cfg(root, "DOCS_ROOT", "docs").strip("/") or "docs"


def repos(root):
    names = cfg(root, "REPOS").split() or ["."]
    return [os.path.normpath(os.path.join(root, n)) for n in names if os.path.exists(os.path.join(root, n, ".git"))] or [root]


def prefix(root, repo):
    rel = os.path.relpath(repo, root).replace("\\", "/")
    return "" if rel == "." else rel + "/"


def fingerprint(root):
    parts = []
    for repo in repos(root):
        _, idx = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "index")
        fd, tmp = tempfile.mkstemp()
        os.close(fd)
        try:
            if os.path.isfile(idx):
                shutil.copyfile(idx, tmp)
            else:
                os.remove(tmp)
            env = {**os.environ, "GIT_INDEX_FILE": tmp}
            git(repo, "add", "-A", "--", ".", env=env)
            skip = [".claude"] + ([docs_dir(root)] if repo == root else [])
            git(repo, "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", *skip, env=env)
            parts.append(git(repo, "write-tree", env=env)[1])
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def base_ref(root, repo):
    branch = cfg(root, "BASE_BRANCH", "develop")
    for pair in cfg(root, "BASE_BRANCHES").split():
        name, _, b = pair.partition("=")
        if b and os.path.normpath(os.path.join(root, name)) == repo:
            branch = b
    for ref in (f"origin/{branch}", branch):
        code, mb = git(repo, "merge-base", "HEAD", ref)
        if code == 0 and mb:
            return mb
    return None


def changed(root):
    out = []
    for repo in repos(root):
        mb = base_ref(root, repo)
        if not mb:
            continue
        files = git(repo, "diff", "--name-only", mb)[1].splitlines() + git(repo, "ls-files", "--others", "--exclude-standard")[1].splitlines()
        out += [prefix(root, repo) + f for f in files if f]
    return sorted(set(out))


def under(path, dirs):
    return any(path == d or path.startswith(d.rstrip("/") + "/") for d in dirs)


def split_changed(root):
    tests = [os.path.normpath(p) for p in cfg(root, "TEST_PATHS").split()]
    code, test = [], []
    for f in changed(root):
        if under(f, [docs_dir(root), ".claude"]):
            continue
        (test if under(f, tests) else code).append(f)
    return code, test


def field(text, name):
    m = re.search(rf"(?im)^[\s>*-]*{re.escape(name)}\s*:\s*(.*)$", text or "")
    v = re.sub(r"[`*_]", "", m.group(1)).strip() if m else ""
    return "" if v.upper().startswith("TODO") or v.startswith("<") else v


def first(text, name):
    return (field(text, name).split() or [""])[0].upper()


def planned(text):
    m = re.search(r"(?im)^[\s>*-]*File sẽ đổi\s*:\s*(.*)$", text or "")
    raw = m.group(1).replace("`", "") if m else ""
    if raw.strip().upper().startswith(("TODO", "N/A", "<")):
        return []
    return [p for p in re.split(r"[,\s]+", raw.split("(")[0]) if p]


def outside_plan(root, text):
    pats = planned(text)
    keep = cfg(root, "MIGRATION_PATHS").split()
    code, _ = split_changed(root)
    return [f for f in code if not under(f, keep) and not any(fnmatch.fnmatch(f, p) or under(f, [p]) for p in pats)]


def proof_path(root, task):
    return os.path.join(root, ".agent-team", "proof", f"{task}.json")


def load(root, task):
    try:
        return json.load(open(proof_path(root, task), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(root, task, key, rec):
    data = load(root, task)
    data[key] = {**rec, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    os.makedirs(os.path.dirname(proof_path(root, task)), exist_ok=True)
    json.dump(data, open(proof_path(root, task), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return data[key]


def run_sh(root, cmd):
    r = subprocess.run(cmd, cwd=root, shell=isinstance(cmd, str), capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    sys.stdout.write("\n".join(out[-40:]) + "\n")
    return r.returncode, out[-20:]


def agent_db(root):
    return os.path.join(root, ".claude", "agent-team", "agent-db.sh")


def cmd_run(root, task, kind):
    if kind == "lint":
        cmds = [c for c in (cfg(root, "FORMAT_CMD"), cfg(root, "LINT_CMD")) if c]
        code, tail = 0, ["LINT_CMD, FORMAT_CMD trống: N/A"]
        for c in cmds:
            code, tail = run_sh(root, c)
            if code:
                break
        shown = " && ".join(cmds)
    else:
        if kind == "test" and not cfg(root, "TEST_CMD"):
            die("thiếu TEST_CMD trong config: không đo được test")
        if kind == "e2e" and not cfg(root, "E2E_CMD"):
            die("thiếu E2E_CMD trong config: không đo được E2E")
        if kind == "mutation" and not cfg(root, "MUTATION_CMD"):
            die("thiếu MUTATION_CMD trong config: không đo được mutation")
        args = [",".join(mutation_files(root))] if kind == "mutation" else []
        shown = f"agent-db.sh {kind} {task} {' '.join(args)}".strip()
        if kind == "mutation" and not args[0]:
            code, tail = 0, ["task không đổi file code: N/A"]
        else:
            code, tail = run_sh(root, ["bash", agent_db(root), kind, task, *args])
    rec = save(root, task, kind, {"cmd": shown, "exit": code, "fp": fingerprint(root), "tail": tail})
    print(f"{'✅' if code == 0 else '❌'} {kind}: exit {code} · vân tay {rec['fp']}")
    return 0 if code == 0 else 1


def mutation_files(root):
    keep = cfg(root, "MIGRATION_PATHS").split()
    return [f for f in split_changed(root)[0] if not under(f, keep)]


def sha_of(root, rel):
    try:
        return hashlib.sha1(open(os.path.join(root, rel), "rb").read()).hexdigest()[:12]
    except OSError:
        return None


def cmd_attack(root, task, files):
    test_dirs = [os.path.normpath(p) for p in cfg(root, "TEST_PATHS").split()]
    known = dict((load(root, task).get("attack") or {}).get("files") or {})
    for f in files:
        f = os.path.normpath(f)
        if not os.path.isfile(os.path.join(root, f)):
            die(f"không có file test {f}")
        if not under(f, test_dirs):
            die(f"{f} nằm ngoài TEST_PATHS")
        known[f] = {"sha": sha_of(root, f), "ever_red": (known.get(f) or {}).get("ever_red", False)}
    if not known:
        die("chưa có test tấn công: proof.py attack <task-id> <file test...>")
    for f, rec in sorted(known.items()):
        code = run_tests(root, task, [f]) if sha_of(root, f) else None
        rec.update(exit=code, ever_red=rec["ever_red"] or code != 0)
        state = "BỊ XOÁ" if code is None else ("ĐỎ: lỗi đã chứng minh" if code else "XANH")
        print(f"{'✅' if code == 0 else '❌'} {f}: {state}" + ("" if sha_of(root, f) in (rec["sha"], None) else " · ĐÃ SỬA sau khi ghi"))
    save(root, task, "attack", {"files": known, "fp": fingerprint(root)})
    return 0 if attack_why(root, known) == [] else 1


def attack_why(root, files):
    why = []
    for f, rec in sorted(files.items()):
        now = sha_of(root, f)
        if now is None:
            why.append(f"test tấn công {f} bị xoá")
        elif now != rec.get("sha"):
            why.append(f"test tấn công {f} bị sửa sau khi ghi (sửa đúng thì `proof.py attack <task> {f}` lại + lý do ở mục 8)")
        elif rec.get("exit") != 0:
            why.append(f"lỗi đã chứng minh: {f} còn ĐỎ")
    return why


def backup_dir(root, task, kind="base"):
    return os.path.join(root, ".agent-team", "proof", f"{task}-{kind}")


def stash(root, task, kind, files):
    bd = backup_dir(root, task, kind)
    os.makedirs(bd, exist_ok=True)
    for i, f in enumerate(files):
        if os.path.isfile(os.path.join(root, f)):
            shutil.copy2(os.path.join(root, f), os.path.join(bd, str(i)))
    json.dump(files, open(os.path.join(bd, "manifest.json"), "w", encoding="utf-8"))


def restore(root, task, kind="base"):
    bd = backup_dir(root, task, kind)
    try:
        manifest = json.load(open(os.path.join(bd, "manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return
    for i, f in enumerate(manifest):
        dst = os.path.join(root, f)
        src = os.path.join(bd, str(i))
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        elif os.path.exists(dst):
            os.remove(dst)
    shutil.rmtree(bd)
    print(f"↩ trả lại {len(manifest)} file code về bản của task")


def cmd_base(root, task):
    restore(root, task)
    mb = base_ref(root, root)
    if not mb:
        die("không tìm thấy nhánh gốc (BASE_BRANCH) để so")
    other = [prefix(root, r) for r in repos(root) if r != root]
    own = lambda f: not f.startswith("..") and not any(f.startswith(o) for o in other)
    code, tests = split_changed(root)
    tests = [t for t in tests if own(t)]
    if not tests:
        save(root, task, "base", {"red": False, "exit": None, "tests": [], "fp": fingerprint(root), "tail": ["không có file test mới / sửa"]})
        print("❌ base: task không thêm / sửa test nào → không chứng minh được thay đổi")
        return 1
    keep = cfg(root, "MIGRATION_PATHS").split()
    code = [f for f in code if own(f) and not under(f, keep)]
    stash(root, task, "base", code)
    try:
        for f in code:
            dst = os.path.join(root, f)
            if git(root, "cat-file", "-e", f"{mb}:{f}")[0] == 0:
                body = subprocess.run(["git", "show", f"{mb}:{f}"], cwd=root, capture_output=True).stdout
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, "wb").write(body)
            elif os.path.exists(dst):
                os.remove(dst)
        print(f"▶ code tạm về nhánh gốc ({len(code)} file), chạy {len(tests)} file test của task")
        exit_code, tail = run_sh(root, ["bash", agent_db(root), "test", task, *tests])
    finally:
        restore(root, task)
    red = exit_code != 0
    rec = save(root, task, "base", {"red": red, "exit": exit_code, "tests": tests, "fp": fingerprint(root), "tail": tail})
    print(f"{'✅' if red else '❌'} base: test {'ĐỎ' if red else 'XANH'} trên nhánh gốc · vân tay {rec['fp']}"
          + ("" if red else " → test không bắt được thay đổi của task, viết test chạm đúng hành vi mới"))
    return 0 if red else 1


SCOPE_RE = re.compile(r"\bC-[a-z][\w-]*")


def scopes(text):
    out = {}
    for m in re.finditer(r"(?im)^[\s>*-]*Scope\s+(C-[a-z][\w-]*)\s*:\s*(.*)$", text or ""):
        out[m.group(1)] = dict(re.findall(r"(\w+)=(\S+)", m.group(2).replace("`", "")))
    return out


def route_keys(line):
    path = next((t for t in line.split() if "/" in t), "")
    keys = ["/".join(s for s in path.strip("/").split("/") if s and not re.search(r"[{}:<>*()]", s))]
    keys += re.findall(r"\b[\w-]+[.#][\w.#-]+\b", line)
    return [k for k in keys if len(k) > 2]


def routes_list(root):
    cmd = cfg(root, "ROUTES_CMD")
    if not cmd:
        return None
    r = subprocess.run(cmd, cwd=root, shell=True, capture_output=True, text=True)
    return [ln for ln in r.stdout.splitlines() if ln.strip()] if r.returncode == 0 else None


def run_tests(root, task, tests):
    return run_sh(root, ["bash", agent_db(root), "test", task, *tests])[0]


def scope_one(root, task, name, kv, routes):
    deny, allow = [kv.get(k, "").split(",") for k in ("deny", "allow")]
    deny, allow = [f for f in deny if f], [f for f in allow if f]
    test_dirs = [os.path.normpath(p) for p in cfg(root, "TEST_PATHS").split()]
    patch = os.path.join(root, docs_dir(root), "security", "mutants", f"{task}-{name}.patch")
    problems = []
    if not deny or not allow:
        problems.append("thiếu deny= hoặc allow=")
    for f in deny + allow:
        if not os.path.isfile(os.path.join(root, f)):
            problems.append(f"không có file test {f}")
        elif not under(os.path.normpath(f), test_dirs):
            problems.append(f"{f} nằm ngoài TEST_PATHS")
        elif "e2e" in f.lower().split("/"):
            problems.append(f"{f} là E2E: phạm vi dữ liệu phải chứng minh bằng test gọi API")
    touched = []
    if not os.path.isfile(patch):
        problems.append(f"thiếu bản vá gỡ bộ lọc {os.path.relpath(patch, root)} (security viết)")
    else:
        code, out = git(root, "apply", "--numstat", patch)
        touched = [ln.split("\t")[-1] for ln in out.splitlines() if ln.strip()]
        if code or not touched:
            problems.append("bản vá gỡ bộ lọc không đọc được hoặc rỗng")
        elif any(under(f, test_dirs) for f in touched):
            problems.append("bản vá gỡ bộ lọc sửa file test: chỉ được sửa code")
    if routes is None:
        problems.append("ROUTES_CMD trống hoặc lỗi: không đếm được route")
        matched = []
    else:
        matched = [ln for ln in routes if kv.get("routes") and re.search(kv["routes"], ln)]
        if not matched:
            problems.append(f"routes={kv.get('routes', '')} không khớp route nào của ROUTES_CMD")
    rec = {"ok": False, "problems": problems, "fp": fingerprint(root)}
    if problems:
        return rec
    deny_text = "\n".join(open(os.path.join(root, f), encoding="utf-8", errors="ignore").read() for f in deny)
    uncovered = [ln.strip() for ln in matched if not any(k in deny_text for k in route_keys(ln))]
    green = run_tests(root, task, deny + allow)
    stash(root, task, "scope", touched)
    try:
        applied = git(root, "apply", patch)[0] == 0
        red = applied and run_tests(root, task, deny) != 0
        control = applied and run_tests(root, task, allow) == 0
    finally:
        restore(root, task, "scope")
    if not applied:
        problems.append("bản vá gỡ bộ lọc không áp được lên code hiện tại")
    rec.update(green=green == 0, red=red, control=control, routes=f"{len(matched) - len(uncovered)}/{len(matched)}",
               uncovered=uncovered, problems=problems)
    rec["ok"] = rec["green"] and red and control and not uncovered and not problems
    return rec


def scope_why(rec):
    why = list(rec.get("problems") or [])
    if why:
        return why
    if not rec.get("green"):
        why.append("test deny/allow ĐỎ trên code thật")
    if not rec.get("red"):
        why.append("gỡ bộ lọc mà test deny vẫn XANH: test không chặn rò rỉ")
    if not rec.get("control"):
        why.append("gỡ bộ lọc làm test allow ĐỎ: bản vá phá app chứ không chỉ gỡ bộ lọc")
    if rec.get("uncovered"):
        why.append(f"route chưa có test deny {rec['routes']}: {', '.join(rec['uncovered'][:5])}")
    return why


def cmd_scope(root, task):
    sc = scopes(read_task(root, task))
    if not sc:
        die("TASK.md chưa có dòng `- Scope C-<tên>: routes=<regex> deny=<test,..> allow=<test,..>`")
    restore(root, task, "scope")
    routes = routes_list(root)
    ok = True
    for name, kv in sorted(sc.items()):
        rec = save(root, task, f"scope:{name}", scope_one(root, task, name, kv, routes))
        why = scope_why(rec)
        print(f"{'✅' if rec['ok'] else '❌'} {name}: routes {rec.get('routes', '?')} · vân tay {rec['fp']}"
              + "".join(f"\n   - {w}" for w in why))
        ok = ok and rec["ok"]
    return 0 if ok else 1


def cmd_verdict(root, task, role, verdict, note):
    if role not in REVIEWERS:
        die(f"role phải là {' / '.join(REVIEWERS)}")
    if verdict not in VERDICTS:
        die(f"kết luận phải là {' / '.join(VERDICTS)}")
    rec = save(root, task, f"verdict:{role}", {"verdict": verdict, "note": note, "fp": fingerprint(root)})
    print(f"{role}: {verdict} · vân tay {rec['fp']}")
    return 0


def cmd_plan_check(root, task, counts):
    if len(counts) != 3 or not all(c.isdigit() for c in counts):
        die("proof.py plan-check <task-id> <đã có> <nhỏ> <user> (3 số)")
    answered, minor, user = map(int, counts)
    save(root, task, "plan-check", {"answered": answered, "minor": minor, "user": user, "fp": fingerprint(root)})
    print(f"builder check: {answered} đã có · {minor} nhỏ · {user} chỉ user trả lời được")
    return 0


TC_RE = re.compile(r"\bTC-\d+\b")


def p1_cases(text):
    out = []
    for ln in (text or "").splitlines():
        m = TC_RE.search(ln) if ln.strip().startswith("|") and re.search(r"\|\s*P1\s*\|", ln) else None
        if m:
            out.append(m.group())
    return out


def context_missing(root, task):
    base = os.path.join(root, docs_dir(root))
    cases = os.path.join(base, "testing", "cases", f"{task}.md")
    if not os.path.isfile(cases):
        return [f"chưa có docs/testing/cases/{task}.md: test-designer viết case P1 trước S3"]
    ids = p1_cases(open(cases, encoding="utf-8", errors="ignore").read())
    if not ids:
        return [f"docs/testing/cases/{task}.md chưa có case ưu tiên P1"]
    ctx = os.path.join(base, "agent-tasks", task, "CONTEXT.md")
    text = open(ctx, encoding="utf-8", errors="ignore").read() if os.path.isfile(ctx) else ""
    lack = [i for i in ids if not re.search(rf"\b{i}\b", text)]
    return [f"CONTEXT.md mục 'Case sẽ bị kiểm' thiếu case P1: {', '.join(lack)}"] if lack else []


def intake_missing(root, task, text):
    miss = [f"{k}: mục 0b (hỏi user câu mở nếu yêu cầu không nói)" for k in ("Vì sao", "Không làm", "Thất bại khi")
            if first(text, k) in ("", "TODO")]
    if first(text, "Đọc lại yêu cầu") not in ("OK", "FLEET"):
        miss.append("Đọc lại yêu cầu: OK (user đã xác nhận bản đọc lại ở mục 0b) hoặc FLEET")
    if "plan-check" not in load(root, task):
        miss.append(f"builder check chưa chạy: gọi challenger đọc phương án chốt, nó tự ghi `proof.py plan-check {task} ...`")
    return miss


ASSUMPTION_COLS = ("Điểm chưa rõ", "Cách hiểu đã chọn", "Lý do", "Phương án khác", "Ưu", "Nhược", "Ảnh hưởng nếu sai", "Mức ảnh hưởng", "Ai đề xuất")
EMPTY_CELLS = ("", "-", "TODO")


def assumption_rows(text):
    m = re.search(r"(?ms)^##\s+2\.[^\n]*\n(.*?)(?=^##\s|\Z)", text or "")
    lines = [ln.strip() for ln in (m.group(1) if m else "").splitlines() if ln.strip().startswith("|")]
    split = lambda ln: [re.sub(r"[`*]", "", c).strip() for c in re.split(r"(?<!\\)\|", ln)[1:]]
    if len(lines) < 3:
        return []
    rows = [dict(zip(split(lines[0]), split(ln))) for ln in lines[2:]]
    return [r for r in rows if any(v not in EMPTY_CELLS for v in r.values())]


def assumed_whys(root, task):
    path = os.environ.get("AGENT_TEAM_BOARD_DB") or os.path.join(root, ".agent-team", "board.db")
    if not os.path.isfile(path):
        return []
    db = sqlite3.connect(path)
    try:
        return [r[0] for r in db.execute("SELECT id FROM whys WHERE task=? AND status='assumption' ORDER BY id", (task,))]
    except sqlite3.Error:
        return []
    finally:
        db.close()


def assumption_missing(root, task, text):
    kind = first(text, "Loại")
    if kind not in ("NHỎ", "VỪA", "LỚN"):
        return []
    m = re.match(r"(?i)(\d+)\b|KHÔNG CÓ\b", field(text, "Giả định"))
    if not m:
        return ["Giả định: chưa khai (ghi số dòng ở bảng mục 2, hoặc KHÔNG CÓ)"]
    declared, rows = int(m.group(1) or 0), assumption_rows(text)
    miss = []
    if declared != len(rows):
        miss.append(f"Giả định: khai {m.group(0)} nhưng bảng mục 2 có {len(rows)} dòng")
    for n, row in enumerate(rows, 1):
        lack = [c for c in ASSUMPTION_COLS if next((v for k, v in row.items() if k.startswith(c)), "") in EMPTY_CELLS]
        if lack:
            miss.append(f"Giả định dòng {n} ở mục 2 còn trống: {', '.join(lack)}")
    cells = " ".join(v for r in rows for v in r.values())
    lost = [f"WHY-{i}" for i in assumed_whys(root, task) if not re.search(rf"\bWHY-{i}\b", cells)]
    if lost:
        miss.append(f"{', '.join(lost)} đã chốt bằng giả định nhưng bảng mục 2 chưa dẫn mã WHY")
    minor = load(root, task).get("plan-check", {}).get("minor", 0) if kind != "NHỎ" else 0
    if len(rows) < minor:
        miss.append(f"Giả định: Challenger thấy {minor} điểm phải đoán (nhóm nhỏ) nhưng bảng mục 2 có {len(rows)} dòng")
    return miss


def stale(rec, fp):
    return rec.get("fp") != fp


def missing(root, task, stage, text):
    if cfg(root, "PROOF_GATE", "1") == "0":
        return []
    kind = first(text, "Loại")
    skel = "(M-SKEL" in field(text, "Loại").upper()
    big = kind in ("VỪA", "LỚN")
    miss = assumption_missing(root, task, text) if stage == "S3" else []
    if stage == "S3" and big:
        if not planned(text):
            miss.append("File sẽ đổi: danh sách file / thư mục / glob code mà phương án chốt sẽ sửa (hook so với diff ở S5, S6)")
        miss += score_missing(root, text)
        miss += intake_missing(root, task, text)
        miss += context_missing(root, task)
        if cfg(root, "PLAN_APPROVAL", "none") == "owner" and first(text, "Owner duyệt phương án") != "APPROVED":
            miss.append("Owner duyệt phương án: APPROVED (PLAN_APPROVAL=owner: user tự ghi dòng này sau khi đọc phương án, bạn không được ghi)")
    if stage not in ("S5", "S6") or kind in ("APP", "MODULE"):
        return miss
    data, fp = load(root, task), fingerprint(root)
    need = lambda key, why: miss.append(f"{why} (chạy `proof.py {key}`)")

    def check(key, cmd, label):
        rec = data.get(key)
        if not rec:
            need(cmd, f"chưa đo {label}")
        elif rec.get("exit") != 0:
            need(cmd, f"{label} exit {rec.get('exit')}")
        elif stale(rec, fp):
            need(cmd, f"{label} đo trên code cũ (code đổi sau khi đo)")

    if not skel:
        check("test", f"run {task} test", "test")
    check("lint", f"run {task} lint", "lint/format")
    if stage == "S5" and first(text, "E2E") == "PASS":
        check("e2e", f"run {task} e2e", "E2E")
    if stage == "S5" and cfg(root, "MUTATION_CMD") and not skel:
        check("mutation", f"run {task} mutation", "mutation")
    if stage == "S5" and kind in ("VỪA", "LỚN", "ĐÃ") and not skel:
        rec = data.get("base")
        if not rec or not rec.get("red"):
            need(f"base {task}", "chưa chứng minh test mới ĐỎ trên nhánh gốc")
        elif stale(rec, fp):
            need(f"base {task}", "bằng chứng ĐỎ trên nhánh gốc đo trên code cũ")
    if big:
        out = outside_plan(root, text)
        if out:
            miss.append(f"{len(out)} file code ngoài `File sẽ đổi` của phương án chốt ({', '.join(out[:5])}): "
                        "gỡ khỏi diff, hoặc thêm vào dòng `File sẽ đổi` kèm lý do ở mục 8")
    if stage == "S6" and not skel and big:
        rec = data.get("attack")
        if not rec or not rec.get("files"):
            need(f"attack {task} <file test>", "chưa có test tấn công (gọi test-executor `Chế độ phá`)")
        else:
            miss.extend(attack_why(root, rec["files"]))
            if stale(rec, fp) and not attack_why(root, rec["files"]):
                need(f"attack {task}", "test tấn công đo trên code cũ")
    if stage == "S6" and not skel:
        declared = scopes(text)
        for name in sorted(set(SCOPE_RE.findall(text))):
            rec = data.get(f"scope:{name}")
            if name not in declared:
                miss.append(f"{name}: thiếu dòng `- Scope {name}: routes=<regex> deny=<test,..> allow=<test,..>`")
            elif not rec:
                need(f"scope {task}", f"{name}: chưa chứng minh phạm vi dữ liệu")
            elif not rec.get("ok"):
                miss.append(f"{name}: " + "; ".join(scope_why(rec)))
            elif stale(rec, fp):
                need(f"scope {task}", f"{name}: chứng minh phạm vi đo trên code cũ")
        roles = ["code-reviewer", "security"] + (["challenger"] if first(text, "Converge") == "CONVERGED" else [])
        for r in roles:
            rec = data.get(f"verdict:{r}")
            if not rec:
                miss.append(f"{r} chưa ghi kết luận (`proof.py verdict {task} {r} APPROVED|BLOCK`, do chính {r} chạy)")
            elif rec.get("verdict") != "APPROVED":
                miss.append(f"{r}: {rec.get('verdict')} ({rec.get('note') or 'xem board'})")
            elif stale(rec, fp):
                miss.append(f"{r} APPROVED trên code cũ: code đổi sau review, gọi {r} review lại phần đổi")
    return miss


def score_missing(root, text):
    low = int(cfg(root, "SCORE_MIN", "3") or 3)
    chosen = (field(text, "Phương án chốt").split() or [""])[0].strip(".:,")
    head, rows = None, {}
    for ln in (text or "").splitlines():
        cells = [re.sub(r"[`*]", "", c).strip() for c in ln.strip().strip("|").split("|")] if ln.strip().startswith("|") else []
        if cells and cells[0] == "Tiêu chí":
            head = cells
        elif head and cells:
            rows[cells[0]] = cells
    if not head:
        return ["mục 5 Bảng chấm điểm chưa có (dòng tiêu đề `| Tiêu chí | Trọng số | A | ...`)"]
    if chosen not in head:
        return [f"mục 5 không có cột cho phương án chốt '{chosen}' (tên cột = từ đầu của `Phương án chốt`, gộp thì thêm cột cho bản gộp)"]
    col = head.index(chosen)
    miss = []
    for crit in ("Đáp ứng AC", "Bảo mật"):
        row = rows.get(crit, [])
        cell = row[col] if len(row) > col else ""
        m = re.match(r"\d+", cell)
        if not m or int(m.group()) < low:
            miss.append(f"phương án {chosen}: '{crit}' = {cell or 'trống'} < {low} (SCORE_MIN): sửa phương án, debate lại")
    return miss


def cmd_show(root, task):
    data, fp = load(root, task), fingerprint(root)
    print(f"Vân tay code hiện tại: {fp}")
    for key, rec in sorted(data.items()):
        state = "khớp" if not stale(rec, fp) else "CŨ"
        val = rec.get("verdict") or (f"{sum(r.get('exit') != 0 for r in rec['files'].values())} ĐỎ / {len(rec['files'])} test, {sum(r.get('ever_red', False) for r in rec['files'].values())} lỗi đã chứng minh" if key == "attack" else None) or (f"{'OK' if rec.get('ok') else 'FAIL'} routes {rec.get('routes', '?')}" if key.startswith("scope:") else None) or (f"{rec['user']} câu user" if key == "plan-check" else None) or (("ĐỎ" if rec.get("red") else "XANH") if key == "base" else f"exit {rec.get('exit')}")
        print(f"- {key}: {val} · {rec.get('at')} · {state}")
    return 0


def cmd_files(root, task):
    text = read_task(root, task)
    code, test = split_changed(root)
    print(f"Code đổi ({len(code)}): " + ", ".join(code))
    print(f"Test đổi ({len(test)}): " + ", ".join(test))
    out = outside_plan(root, text) if planned(text) else []
    print(f"Ngoài `File sẽ đổi` ({len(out)}): " + ", ".join(out))
    return 1 if out else 0


def read_task(root, task):
    p = os.path.join(root, docs_dir(root), "agent-tasks", task, "TASK.md")
    return open(p, encoding="utf-8", errors="ignore").read() if os.path.isfile(p) else ""


def main(argv):
    if len(argv) < 2 or argv[0] not in ("run", "base", "scope", "attack", "verdict", "plan-check", "show", "files"):
        sys.stderr.write(__doc__)
        return 2
    root = find_root(os.getcwd()) or die("không thấy .claude/agent-team.config")
    cmd, task = argv[0], argv[1]
    if cmd == "run":
        if len(argv) < 3 or argv[2] not in KINDS:
            die(f"proof.py run <task-id> {'|'.join(KINDS)}")
        return cmd_run(root, task, argv[2])
    if cmd == "base":
        return cmd_base(root, task)
    if cmd == "scope":
        return cmd_scope(root, task)
    if cmd == "attack":
        return cmd_attack(root, task, argv[2:])
    if cmd == "verdict":
        if len(argv) < 4:
            die("proof.py verdict <task-id> <role> APPROVED|BLOCK [ghi chú]")
        return cmd_verdict(root, task, argv[2], argv[3].upper(), " ".join(argv[4:]))
    if cmd == "plan-check":
        return cmd_plan_check(root, task, argv[2:])
    if cmd == "show":
        return cmd_show(root, task)
    return cmd_files(root, task)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
