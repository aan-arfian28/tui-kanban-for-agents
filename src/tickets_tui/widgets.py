from textual.widgets import Static

from tickets_tui.parser import Ticket


class TicketCard(Static):
    def __init__(self, ticket: Ticket) -> None:
        self.ticket = ticket
        super().__init__(f"{ticket.id} [{ticket.priority}]\n{ticket.title}", classes="card")
