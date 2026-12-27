from __future__ import annotations

import re

from tickets_tui.parser import STATUSES, FRONTMATTER_RE, Ticket, index_by_id, read_text, save_text

LAST_LOG_TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} ")


def _now() -> str:
    import datetime

    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def in_sync(child: Ticket, parent: Ticket) -> bool:
    """A child may finish before its parent; otherwise their statuses must match."""
    return child.status in (parent.status, "done")


def find_mismatches(board: dict[str, list[Ticket]]) -> list[tuple[Ticket, str]]:
    by_id = index_by_id(board)
    mismatches = []
    for status in STATUSES:
        for ticket in board[status]:
            if not ticket.parent:
                continue
            parent = by_id.get(ticket.parent)
            if parent is None:
                continue
            if not in_sync(ticket, parent):
                mismatches.append((ticket, parent.status))
    return mismatches


def _alert_message(ticket: Ticket, parent_status: str) -> str:
    return (
        f"INVALID: status '{ticket.status}' differs from parent "
        f"{ticket.parent} ('{parent_status}') — by tickets-tui"
    )


def write_mismatch_alert(ticket: Ticket, parent_status: str) -> bool:
    message = _alert_message(ticket, parent_status)

    if ticket.log:
        last = LAST_LOG_TIMESTAMP_RE.sub("", ticket.log[-1])
        if last == message:
            return False

    text = read_text(ticket.path)
    m = FRONTMATTER_RE.match(text)
    meta_block, body = m.group(1), m.group(2)
    new_body = body.rstrip("\n") + f"\n- {_now()} {message}\n"
    save_text(ticket.path, f"---\n{meta_block}\n---\n{new_body}")
    return True
