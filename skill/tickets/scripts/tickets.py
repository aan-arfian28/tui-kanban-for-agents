#!/usr/bin/env python3
"""File-based tickets for AI agents. Stdlib only. Tickets live in ./.tickets/TKT-NNN-slug.md"""
import argparse, json, os, re, sys, datetime, subprocess, time
from pathlib import Path

DIR = Path.cwd() / ".tickets"
ARCHIVE = DIR / "archive"
PRIO = {"high": 0, "med": 1, "low": 2}
STATUSES = ["todo", "doing", "blocked", "done"]

def now(): return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def read(path): return path.read_text(encoding="utf-8-sig")

def save(path, text):
    """Replace the file in one step, so an error or a crash can't leave it empty."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f: f.write(text)
        for attempt in range(10):
            try: return os.replace(tmp, path)
            except PermissionError:  # Windows: another program is reading the file right now
                if attempt == 9: raise
                time.sleep(0.05)
    finally:
        if tmp.exists(): tmp.unlink()

def parse(path):
    text = read(path)
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    meta = dict(l.split(": ", 1) for l in m.group(1).splitlines() if ": " in l)
    return meta, m.group(2)

def write(path, meta, body):
    head = "\n".join(f"{k}: {v}" for k, v in meta.items())
    save(path, f"---\n{head}\n---\n{body}")

def all_tickets():
    return sorted(DIR.glob("TKT-*.md")) if DIR.exists() else []

def archived_tickets():
    return sorted(ARCHIVE.glob("TKT-*.md")) if ARCHIVE.exists() else []

def find(tid, archived_ok=False):
    for p in all_tickets():
        if p.name.startswith(tid.upper() + "-"): return p
    for p in archived_tickets():
        if p.name.startswith(tid.upper() + "-"):
            if archived_ok: return p
            sys.exit(f"{tid.upper()} is archived")
    sys.exit(f"Ticket {tid} not found")

def git_exclude():
    """If inside a git repo, locally ignore .tickets/ via .git/info/exclude (not .gitignore)."""
    try:
        r = subprocess.run(["git", "rev-parse", "--git-path", "info/exclude"], cwd=DIR.parent,
                           capture_output=True, encoding="utf-8")
        if r.returncode != 0: return
        ex = (DIR.parent / r.stdout.strip()).resolve()
        ex.parent.mkdir(parents=True, exist_ok=True)
        cur = ex.read_text(encoding="utf-8") if ex.exists() else ""
        if ".tickets/" not in cur.splitlines():
            ex.write_text(cur + ("" if cur.endswith("\n") or not cur else "\n") + ".tickets/\n", encoding="utf-8")
            print(f"Added .tickets/ to {ex} (local git exclude)")
    except (OSError, FileNotFoundError):
        pass

def cmd_new(a):
    DIR.mkdir(exist_ok=True)
    git_exclude()
    nums = [int(p.name[4:7]) for p in all_tickets() + archived_tickets()]
    tid = f"TKT-{max(nums, default=0) + 1:03d}"
    slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:40]
    status = "todo"
    if a.parent:
        status = parse(find(a.parent))[0]["status"]
    meta = {"id": tid, "title": a.title, "status": status, "priority": a.priority,
            "deps": a.deps or "", "parent": a.parent or "", "created": now(), "updated": now()}
    ac = "\n".join(f"- [ ] {c}" for c in (a.accept or [])) or "- [ ] (define)"
    body = f"\n## Description\n{a.desc or ''}\n\n## Acceptance criteria\n{ac}\n\n## Log\n"
    write(DIR / f"{tid}-{slug}.md", meta, body)
    print(f"Created {tid}: {a.title}" + (f" (child of {a.parent}, status={status})" if a.parent else ""))

def line(meta): return f"{meta['id']}  [{meta['status']:<7}] ({meta['priority']:<4}) {meta['title']}" + (f"  deps:{meta['deps']}" if meta.get('deps') else "")

def print_json(data): print(json.dumps(data, indent=2, ensure_ascii=False))

def as_dict(meta, body):
    return {**{k: meta.get(k, "") for k in ("id", "title", "status", "priority")},
            "deps": [d.strip() for d in meta.get("deps", "").split(",") if d.strip()],
            "parent": meta.get("parent") or None, "created": meta.get("created", ""), "updated": meta.get("updated", ""),
            "session": meta.get("session") or None,
            "open_questions": len(open_questions(body))}

def cmd_list(a):
    rows = [parse(p) for p in (archived_tickets() if a.status == "archived" else all_tickets())]
    rows = [(m, b) for m, b in rows if a.status in ("all", "archived") or m["status"] == a.status or (a.status is None and m["status"] != "done")]
    if a.json: return print_json([as_dict(m, b) for m, b in rows])
    count = lambda body: f"  questions:{len(open_questions(body))}" if open_questions(body) else ""
    print("\n".join(line(m) + count(b) for m, b in rows) or "No tickets.")

def cmd_next(a):
    metas = [parse(p)[0] for p in all_tickets()]
    done = {m["id"] for m in metas if m["status"] == "done"} | {parse(p)[0]["id"] for p in archived_tickets()}
    ready = [m for m in metas if m["status"] == "todo" and all(d.strip() in done for d in m["deps"].split(",") if d.strip())]
    if not ready: return print_json(None) if a.json else print("Nothing ready.")
    ready.sort(key=lambda m: (PRIO.get(m["priority"], 1), m["id"]))
    if a.json: return print_json(as_dict(*parse(find(ready[0]["id"]))))
    print(line(ready[0]))

def section(body, heading):
    m = re.search(rf"^## {heading}\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    return m.group(1).strip() if m else ""

def cmd_show(a):
    p = find(a.id, archived_ok=True)
    if not a.json: return print(read(p))
    meta, body = parse(p)
    items = lambda heading: [l[2:] for l in section(body, heading).splitlines() if l.startswith("- ")]
    print_json({**as_dict(meta, body), "description": section(body, "Description"),
                "criteria": [{"text": t, "checked": c} for _, c, t in criteria(body)],
                "questions": items("Questions"), "log": items("Log")})

def cmd_archive(a):
    """Move done tickets out of the way. A parent and its children always move together."""
    paths = {parse(p)[0]["id"]: p for p in all_tickets()}
    metas = {tid: parse(p)[0] for tid, p in paths.items()}
    parent = lambda tid: metas[tid].get("parent", "").upper()
    def family(tid, seen=()):
        kids = [k for k in metas if parent(k) == tid and k not in (tid, *seen)]
        return [tid] + [x for k in kids for x in family(k, (*seen, tid))]
    ready = lambda tid: all(metas[t]["status"] == "done" for t in family(tid))
    if a.ids:
        chosen = [parse(find(i))[0]["id"] for i in a.ids]
        for tid in chosen:
            if parent(tid) in metas and parent(tid) not in chosen: sys.exit(f"{tid} is archived together with its parent {parent(tid)}")
            if not ready(tid): sys.exit(f"{tid} not archived: it or one of its children is not done")
    else:
        chosen = [tid for tid in metas if parent(tid) not in metas and ready(tid)]
    moving = sorted({t for tid in chosen for t in family(tid)})
    if moving: ARCHIVE.mkdir(exist_ok=True)
    for tid in moving: paths[tid].rename(ARCHIVE / paths[tid].name)
    print(f"Archived {', '.join(moving)}" if moving else "Nothing to archive.")

# Where each agent puts its session id. It is looked up by the name given with -b, because
# an agent started by another one sees both ids, and the user's own entries need none.
SESSION_VARS = {"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID"}

def session_id(by):
    var = next((v for name, v in SESSION_VARS.items() if name in (by or "").lower()), None)
    return "".join(os.environ.get(var, "").split()) if var else ""

def signature(by):
    session = session_id(by)
    return (f" — by {by}" + (f" ({session[:8]})" if session else "")) if by else ""

def update(tid, status=None, log=None, by=None):
    p = find(tid); meta, body = parse(p)
    if status: meta["status"] = status
    meta["updated"] = now()
    if session_id(by): meta["session"] = session_id(by)
    elif status == "doing": meta.pop("session", None)
    if log: body = body.rstrip("\n") + f"\n- {now()} {log}{signature(by)}\n"
    write(p, meta, body)
    print(f"{meta['id']} -> {meta['status']}")

def criteria(body):
    """Acceptance criteria as (start of its checkbox mark in body, is checked, text)."""
    m = re.search(r"^## Acceptance criteria\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    if not m: return []
    return [(m.start(1) + c.start(1), c.group(1) == "x", c.group(2))
            for c in re.finditer(r"^- \[([ x])\] (.*)$", m.group(1), re.M)]

def cmd_check(a):
    p = find(a.id); meta, body = parse(p); items = criteria(body)
    bad = [str(n) for n in a.numbers if not 1 <= n <= len(items)]
    if bad: sys.exit(f"{meta['id']} has {len(items)} criteria, no number {', '.join(bad)}")
    for n in a.numbers:
        i = items[n - 1][0]
        body = body[:i] + (" " if a.undo else "x") + body[i + 1:]
    meta["updated"] = now()
    write(p, meta, body)
    for n, (_, checked, text) in enumerate(criteria(body), 1): print(f"{n}. [{'x' if checked else ' '}] {text}")

QUESTIONS_RE = re.compile(r"^## Questions\n(.*?)(?=^## |\Z)", re.S | re.M)

def questions(body):
    """Lines of the Questions section, and the numbers asked and answered."""
    m = QUESTIONS_RE.search(body)
    lines = [l for l in m.group(1).splitlines() if l.strip()] if m else []
    nums = lambda kind: [int(n) for l in lines for n in re.findall(rf"^- {kind}(\d+): ", l)]
    return lines, nums("Q"), nums("A")

def open_questions(body):
    _, asked, answered = questions(body)
    return [n for n in asked if n not in answered]

def write_questions(p, meta, body, lines):
    body = QUESTIONS_RE.sub("", body)
    head, log, rest = body.rpartition("\n## Log\n")
    if not log: head, log, rest = body, "\n## Log\n", ""
    meta["updated"] = now()
    write(p, meta, head.rstrip("\n") + "\n\n## Questions\n" + "\n".join(lines) + "\n" + log + rest)

def one_line(text, by): return " ".join(text.split()) + signature(by)

def cmd_ask(a):
    p = find(a.id); meta, body = parse(p); lines, asked, _ = questions(body)
    n = max(asked, default=0) + 1
    write_questions(p, meta, body, lines + [f"- Q{n}: {one_line(a.text, a.by)}"])
    print(f"{meta['id']} Q{n} asked")

def cmd_answer(a):
    p = find(a.id); meta, body = parse(p); lines, _, _ = questions(body)
    if a.number not in open_questions(body): sys.exit(f"{meta['id']} has no open question {a.number}")
    i = next(i for i, l in enumerate(lines) if l.startswith(f"- Q{a.number}: "))
    lines.insert(i + 1, f"- A{a.number}: {one_line(a.text, a.by)}")
    write_questions(p, meta, body, lines)
    print(f"{meta['id']} Q{a.number} answered")

def cmd_done(a):
    tid = parse(find(a.id))[0]["id"]
    metas = [parse(p)[0] for p in all_tickets()]
    still_open = [m for m in metas if m.get("parent", "").upper() == tid and m["id"] != tid and m["status"] != "done"]
    if still_open:
        sys.exit(f"{tid} not closed: finish its open children first\n" + "\n".join(line(m) for m in still_open))
    # "(define)" is the placeholder `new` writes when no criteria were given
    unchecked = [(n, text) for n, (_, checked, text) in enumerate(criteria(parse(find(a.id))[1]), 1)
                 if not checked and text != "(define)"]
    if unchecked and not a.force:
        sys.exit(f"{tid} not closed: these criteria are unchecked (tick them with `check {tid} <number>`)\n"
                 + "\n".join(f"{n}. {text}" for n, text in unchecked))
    forced = f" (forced, unchecked: {', '.join(str(n) for n, _ in unchecked)})" if unchecked else ""
    update(a.id, "done", f"DONE: {a.summary}".strip() + forced, a.by)

def main():
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    n = sp.add_parser("new"); n.add_argument("title"); n.add_argument("-p", "--priority", default="med", choices=PRIO)
    n.add_argument("-d", "--desc"); n.add_argument("-a", "--accept", action="append"); n.add_argument("--deps")
    n.add_argument("-P", "--parent", help="parent ticket id; child starts at the parent's current status")
    n.set_defaults(f=cmd_new)
    l = sp.add_parser("list"); l.add_argument("--status", choices=STATUSES + ["all", "archived"]); l.add_argument("--json", action="store_true"); l.set_defaults(f=cmd_list)
    nx = sp.add_parser("next"); nx.add_argument("--json", action="store_true"); nx.set_defaults(f=cmd_next)
    s = sp.add_parser("show"); s.add_argument("id"); s.add_argument("--json", action="store_true"); s.set_defaults(f=cmd_show)
    st = sp.add_parser("start"); st.add_argument("id"); st.add_argument("-b", "--by"); st.set_defaults(f=lambda a: update(a.id, "doing", "started", a.by))
    b = sp.add_parser("block"); b.add_argument("id"); b.add_argument("reason"); b.add_argument("-b", "--by"); b.set_defaults(f=lambda a: update(a.id, "blocked", f"BLOCKED: {a.reason}", a.by))
    d = sp.add_parser("done"); d.add_argument("id"); d.add_argument("summary", nargs="?", default=""); d.add_argument("-b", "--by"); d.add_argument("--force", action="store_true", help="close even with unchecked criteria")
    d.set_defaults(f=cmd_done)
    c = sp.add_parser("check"); c.add_argument("id"); c.add_argument("numbers", nargs="+", type=int)
    c.add_argument("--undo", action="store_true"); c.set_defaults(f=cmd_check)
    no = sp.add_parser("note"); no.add_argument("id"); no.add_argument("text"); no.add_argument("-b", "--by"); no.set_defaults(f=lambda a: update(a.id, None, a.text, a.by))
    q = sp.add_parser("ask"); q.add_argument("id"); q.add_argument("text"); q.add_argument("-b", "--by"); q.set_defaults(f=cmd_ask)
    an = sp.add_parser("answer"); an.add_argument("id"); an.add_argument("number", type=int); an.add_argument("text")
    an.add_argument("-b", "--by"); an.set_defaults(f=cmd_answer)
    ar = sp.add_parser("archive"); ar.add_argument("ids", nargs="*"); ar.set_defaults(f=cmd_archive)
    a = ap.parse_args(); a.f(a)

if __name__ == "__main__": main()
