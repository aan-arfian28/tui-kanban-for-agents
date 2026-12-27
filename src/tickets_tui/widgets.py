from textual.message import Message
from textual.widgets import Static

from tickets_tui.parser import Ticket


class TicketSelected(Message):
    def __init__(self, ticket: Ticket) -> None:
        self.ticket = ticket
        super().__init__()


class TicketCard(Static):
    can_focus = True

    def __init__(self, ticket: Ticket, indent: bool = False, rollup: str = "") -> None:
        self.ticket = ticket
        lines = [f"{ticket.id} [{ticket.priority}]", ticket.title]
        if ticket.parent:
            lines.append(f"↓ {ticket.parent}")
        if rollup:
            lines.append(rollup)
        super().__init__(
            "\n".join(lines),
            classes="card child" if indent else "card",
            markup=False,
        )

    def on_key(self, event) -> None:
        if event.key == "enter":
            self.post_message(TicketSelected(self.ticket))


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
        lines.append("")
        lines.append(f"Deps: {', '.join(ticket.deps)}")
        lines.append("")
        lines.append("Log:")
        lines.extend(ticket.log)
        self.update("\n".join(lines))
