from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

STATUSES = ["todo", "doing", "blocked", "done"]
PRIORITY_ORDER = {"high": 0, "med": 1, "low": 2}

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)", re.S)
ACCEPTANCE_ITEM_RE = re.compile(r"^- \[([ x])\] (.*)$")
SECTION_RE = re.compile(r"^## (.+?)\n(.*?)(?=\n## |\Z)", re.S | re.M)
QUESTION_RE = re.compile(r"^([QA])(\d+): ")
KNOWN_HEADINGS = {"Description", "Acceptance criteria", "Questions", "Log"}


@dataclass
class Ticket:
    id: str
    title: str
    status: str
    priority: str
    deps: list[str]
    created: str
    updated: str
    description: str
    acceptance_criteria: list[tuple[str, bool]]
    log: list[str]
    spec_plan_heading: str = ""
    spec_plan_summary: str = ""
    parent: str = ""
    path: Path | None = None
    questions: list[str] = field(default_factory=list)
    session: str = ""

    @property
    def open_questions(self) -> int:
        marks = [m.groups() for m in map(QUESTION_RE.match, self.questions) if m]
        return sum(1 for kind, n in marks if kind == "Q" and ("A", n) not in marks)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def save_text(path: Path, text: str) -> None:
    """Replace the file in one step, so an error or a crash can't leave it empty."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        for attempt in range(10):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: another program is reading the file right now
                if attempt == 9:
                    raise
                time.sleep(0.05)
    finally:
        if tmp.exists():
            tmp.unlink()


def _sections(body: str) -> list[tuple[str, str]]:
    return [(heading.strip(), content.strip()) for heading, content in SECTION_RE.findall(body)]


def parse_ticket_file(path: Path) -> Ticket | None:
    try:
        text = read_text(path)
        m = FRONTMATTER_RE.match(text)
        if not m:
            return None
        meta = dict(
            line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line
        )
        body = m.group(2)

        deps = [d.strip() for d in meta.get("deps", "").split(",") if d.strip()]

        sections = _sections(body)
        section_map = dict(sections)
        extra_sections = [(h, c) for h, c in sections if h not in KNOWN_HEADINGS]
        spec_plan_heading, spec_plan_summary = extra_sections[0] if extra_sections else ("", "")

        acceptance_criteria = [
            (text_, checked == "x")
            for checked, text_ in (
                ACCEPTANCE_ITEM_RE.match(line).groups()
                for line in section_map.get("Acceptance criteria", "").splitlines()
                if ACCEPTANCE_ITEM_RE.match(line)
            )
        ]

        log = [
            line[2:]
            for line in section_map.get("Log", "").splitlines()
            if line.startswith("- ")
        ]

        return Ticket(
            id=meta["id"],
            title=meta["title"],
            status=meta["status"],
            priority=meta["priority"],
            deps=deps,
            created=meta.get("created", ""),
            updated=meta.get("updated", ""),
            description=section_map.get("Description", ""),
            acceptance_criteria=acceptance_criteria,
            log=log,
            spec_plan_heading=spec_plan_heading,
            spec_plan_summary=spec_plan_summary,
            parent=meta.get("parent", ""),
            path=path,
            session=meta.get("session", ""),
            questions=[
                line[2:]
                for line in section_map.get("Questions", "").splitlines()
                if line.startswith("- ")
            ],
        )
    except (OSError, KeyError, ValueError):
        return None


def index_by_id(board: dict[str, list["Ticket"]]) -> dict[str, "Ticket"]:
    return {t.id: t for status in STATUSES for t in board[status]}


def find_tickets_dir(cwd: Path | None = None) -> Path | None:
    tickets_dir = (cwd or Path.cwd()) / ".tickets"
    return tickets_dir if tickets_dir.is_dir() else None


def archived_ids(tickets_dir: Path | None) -> set[str]:
    """Ids of archived tickets, all of which were done."""
    if tickets_dir is None:
        return set()
    return {"-".join(p.name.split("-")[:2]) for p in (tickets_dir / "archive").glob("TKT-*.md")}


def load_board(tickets_dir: Path | None) -> dict[str, list[Ticket]]:
    board: dict[str, list[Ticket]] = {status: [] for status in STATUSES}
    if tickets_dir is None or not tickets_dir.is_dir():
        return board

    for path in sorted(tickets_dir.glob("TKT-*.md")):
        ticket = parse_ticket_file(path)
        if ticket is None or ticket.status not in STATUSES:
            continue
        board[ticket.status].append(ticket)

    for status in STATUSES:
        board[status].sort(key=lambda t: (PRIORITY_ORDER.get(t.priority, 1), t.id))

    return board


