from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.content import Content
from textual.message import Message
from textual.style import Style
from textual.widget import Widget
from textual.widgets import Static

from tickets_tui.parser import Ticket


class TicketSelected(Message):
    def __init__(self, ticket: Ticket) -> None:
        self.ticket = ticket
        super().__init__()


class ChildrenToggled(Message):
    def __init__(self, ticket: Ticket) -> None:
        self.ticket = ticket
        super().__init__()


class TicketCard(Static):
    can_focus = True

    def __init__(
        self, ticket: Ticket, indent: bool = False, rollup: str = "", expanded: bool = True, dep_note: str = ""
    ) -> None:
        self.ticket = ticket
        self.dep_note = dep_note
        self.rollup = rollup
        self.children_marker = ""
        self.expanded = expanded
        super().__init__(
            self._text(),
            classes="card child" if indent else "card",
            markup=False,
        )
        self.set_class(indent and ticket.status == "done", "done")
        self.set_class(not expanded, "compact")

    def _text(self) -> Content:
        ticket = self.ticket
        mark = "✓ " if ticket.parent and ticket.status == "done" else ""
        if ticket.open_questions:
            mark = "? " + mark
        if not self.expanded:
            return Content(f"{mark}[{ticket.priority}] {ticket.title}")
        lines = [f"{mark}{ticket.id} [{ticket.priority}]", ticket.title]
        if ticket.parent:
            lines.append(f"↓ {ticket.parent}")
        if self.dep_note:
            lines.append(self.dep_note)
        text = Content("\n".join(lines))
        if self.rollup:
            rollup = Content(self.children_marker + self.rollup)
            if self.children_marker:
                rollup = rollup.stylize(Style.from_meta({"@click": "toggle_children"}))
            text = Content("\n").join([text, rollup])
        return text

    def set_expanded(self, expanded: bool) -> None:
        self.expanded = expanded
        self.set_class(not expanded, "compact")
        self.update(self._text())

    def set_children_open(self, is_open: bool) -> None:
        self.children_marker = "▾ " if is_open else "▸ "
        self.update(self._text())

    def on_key(self, event) -> None:
        if event.key == "enter":
            self.post_message(TicketSelected(self.ticket))
        elif event.key == "space" and self.children_marker:
            event.stop()
            self.action_toggle_children()

    def on_click(self, event) -> None:
        if "@click" not in event.style.meta:
            self.post_message(TicketSelected(self.ticket))

    def action_toggle_children(self) -> None:
        self.post_message(ChildrenToggled(self.ticket))


class TreeConnector(Widget):
    def __init__(self, card: TicketCard, last: bool) -> None:
        self.card = card
        self.last = last
        super().__init__()

    def render(self) -> Content:
        # Point at the card's first text line, which sits below the border when expanded.
        above = ["│  "] if self.card.expanded else []
        lines = above + ["└──" if self.last else "├──"]
        below = "   " if self.last else "│  "
        lines += [below] * (self.size.height - len(lines))
        return Content("\n".join(lines))


class ChildRow(Horizontal):
    def __init__(self, ticket: Ticket, last: bool, dep_note: str = "") -> None:
        self.card = TicketCard(ticket, indent=True, expanded=False, dep_note=dep_note)
        self.connector = TreeConnector(self.card, last)
        super().__init__(classes="last" if last else "")

    def compose(self) -> ComposeResult:
        yield self.connector
        yield self.card

    def set_expanded(self, expanded: bool) -> None:
        self.card.set_expanded(expanded)
        self.connector.refresh()


class DetailPanel(Static):
    def update_ticket(self, ticket: Ticket | None) -> None:
        if ticket is None:
            self.update("Select a ticket to see details.")
            return

        lines = [f"{ticket.id}: {ticket.title}", "", ticket.description, ""]
        for text, checked in ticket.acceptance_criteria:
            lines.append(f"[{'x' if checked else ' '}] {text}")
        if ticket.spec_plan_summary:
            lines.append("")
            lines.append(f"{ticket.spec_plan_heading}:")
            lines.append(ticket.spec_plan_summary)
        if ticket.questions:
            lines += ["", "Questions:", *ticket.questions]
        lines.append("")
        lines.append(f"Deps: {', '.join(ticket.deps)}")
        if ticket.session:
            lines.append(f"Session: {ticket.session}")
        lines.append("")
        lines.append("Log:")
        lines.extend(ticket.log)
        self.update("\n".join(lines))
