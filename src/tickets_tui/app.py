from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Label, Static

from tickets_tui.parser import STATUSES, Ticket, find_tickets_dir, load_board
from tickets_tui.widgets import DetailPanel, TicketCard, TicketSelected

COLUMN_IDS = {status: f"col-{status}" for status in STATUSES}


class TicketsTuiApp(App):
    BINDINGS = [("q", "quit", "Quit")]

    CSS = """
    #header-todo { color: blue; text-style: bold; }
    #header-doing { color: yellow; text-style: bold; }
    #header-blocked { color: red; text-style: bold; }
    #header-done { color: green; text-style: bold; }

    .card {
        border: round white;
        padding: 0 1;
        margin: 0 0 1 0;
    }

    .card:focus {
        border: round $accent;
        background: $accent 30%;
    }

    .placeholder {
        color: grey;
        text-style: italic dim;
        padding: 0 1;
    }

    #detail-scroll {
        dock: bottom;
        height: 10;
        border: solid white;
    }

    DetailPanel {
        padding: 0 1;
    }
    """

    selected_id: str | None = None
    _board: dict[str, list[Ticket]] | None = None

    def compose(self) -> ComposeResult:
        with Horizontal():
            for status in STATUSES:
                with Vertical():
                    yield Label(status.upper(), id=f"header-{status}")
                    yield VerticalScroll(id=COLUMN_IDS[status])
        with VerticalScroll(id="detail-scroll"):
            yield DetailPanel("Select a ticket to see details.", markup=False)

    async def on_mount(self) -> None:
        await self.poll_and_refresh()
        self.set_interval(1.0, self.poll_and_refresh)

    def on_ticket_selected(self, message: TicketSelected) -> None:
        self.selected_id = message.ticket.id
        self.query_one(DetailPanel).update_ticket(message.ticket)

    async def poll_and_refresh(self) -> None:
        tickets_dir = find_tickets_dir()
        board = load_board(tickets_dir)
        if board == self._board:
            return
        self._board = board
        await self.render_board(
            board, empty_message="waiting for .tickets/..." if tickets_dir is None else "(empty)"
        )

        if self.selected_id is not None:
            selected_ticket = next(
                (t for tickets in board.values() for t in tickets if t.id == self.selected_id),
                None,
            )
            if selected_ticket is not None:
                self.query_one(DetailPanel).update_ticket(selected_ticket)
                for card in self.query(TicketCard):
                    if card.ticket.id == self.selected_id:
                        card.focus()
                        break

    async def render_board(self, board: dict[str, list[Ticket]], empty_message: str = "(empty)") -> None:
        for status in STATUSES:
            column = self.query_one(f"#{COLUMN_IDS[status]}")
            await column.remove_children()
            tickets = board[status]
            self.query_one(f"#header-{status}", Label).update(
                f"{status.upper()} ({len(tickets)})"
            )
            if not tickets:
                await column.mount(Static(empty_message, classes="placeholder"))
            else:
                for ticket in tickets:
                    await column.mount(TicketCard(ticket))


def main() -> None:
    TicketsTuiApp().run()


if __name__ == "__main__":
    main()
