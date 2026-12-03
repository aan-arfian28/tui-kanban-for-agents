from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Label, Static

from tickets_tui.parser import STATUSES, Ticket, find_tickets_dir, load_board
from tickets_tui.widgets import TicketCard

COLUMN_IDS = {status: f"col-{status}" for status in STATUSES}


class TicketsTuiApp(App):
    BINDINGS = [("q", "quit", "Quit")]

    def compose(self) -> ComposeResult:
        with Horizontal():
            for status in STATUSES:
                with Vertical():
                    yield Label(status.upper(), id=f"header-{status}")
                    yield VerticalScroll(id=COLUMN_IDS[status])

    def on_mount(self) -> None:
        self.render_board(load_board(find_tickets_dir()))

    def render_board(self, board: dict[str, list[Ticket]]) -> None:
        for status in STATUSES:
            column = self.query_one(f"#{COLUMN_IDS[status]}")
            column.remove_children()
            tickets = board[status]
            self.query_one(f"#header-{status}", Label).update(
                f"{status.upper()} ({len(tickets)})"
            )
            if not tickets:
                column.mount(Static("(empty)", classes="placeholder"))
            else:
                for ticket in tickets:
                    column.mount(TicketCard(ticket))


def main() -> None:
    TicketsTuiApp().run()
