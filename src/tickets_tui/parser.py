import re
from dataclasses import dataclass
from pathlib import Path

STATUSES = ["todo", "doing", "blocked", "done"]
PRIORITY_ORDER = {"high": 0, "med": 1, "low": 2}

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n(.*)", re.S)
ACCEPTANCE_ITEM_RE = re.compile(r"^- \[([ x])\] (.*)$")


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
    spec_plan_summary: str = ""


def _section(body: str, heading: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(heading)}\n(.*?)(?=\n## |\Z)", re.S | re.M
    )
    m = pattern.search(body)
    return m.group(1).strip() if m else ""


def parse_ticket_file(path: Path) -> Ticket | None:
    try:
        text = path.read_text()
        m = FRONTMATTER_RE.match(text)
        if not m:
            return None
        meta = dict(
            line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line
        )
        body = m.group(2)

        deps = [d for d in meta.get("deps", "").split(",") if d]

        acceptance_criteria = [
            (text_, checked == "x")
            for checked, text_ in (
                ACCEPTANCE_ITEM_RE.match(line).groups()
                for line in _section(body, "Acceptance criteria").splitlines()
                if ACCEPTANCE_ITEM_RE.match(line)
            )
        ]

        log = [
            line[2:]
            for line in _section(body, "Log").splitlines()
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
            description=_section(body, "Description"),
            acceptance_criteria=acceptance_criteria,
            log=log,
            spec_plan_summary=_section(body, "Ringkasan spec & plan"),
        )
    except (OSError, KeyError, ValueError):
        return None


def find_tickets_dir(cwd: Path | None = None) -> Path | None:
    tickets_dir = (cwd or Path.cwd()) / ".tickets"
    return tickets_dir if tickets_dir.is_dir() else None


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


