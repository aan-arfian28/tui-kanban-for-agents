from __future__ import annotations

import asyncio

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Input, Label, Static

from tickets_tui.alerts import AlertStack, Change, find_changes, send_desktop, summarise
from tickets_tui.clipboard import copy_with_tool
from tickets_tui.parser import PRIORITY_ORDER, STATUSES, Ticket, archived_ids, find_tickets_dir, index_by_id, load_board
from tickets_tui.validate import find_mismatches, in_sync, write_mismatch_alert
from tickets_tui.widgets import ChildRow, ChildrenToggled, DetailPanel, TicketCard, TicketSelected

COLUMN_IDS = {status: f"col-{status}" for status in STATUSES}


def nested_children(board: dict[str, list[Ticket]]) -> dict[str, list[Ticket]]:
    """Children to draw under each parent, by parent id.

    Nesting is one level deep: a ticket whose parent could itself be nested
    stays a card of its own, so no ticket is ever dropped from the board.
    """
    by_id = index_by_id(board)

    def can_nest(ticket: Ticket) -> bool:
        parent = by_id.get(ticket.parent)
        return parent is not None and in_sync(ticket, parent)

    nested: dict[str, list[Ticket]] = {}
    for ticket in sorted(by_id.values(), key=lambda t: (PRIORITY_ORDER.get(t.priority, 1), t.id)):
        if can_nest(ticket) and not can_nest(by_id[ticket.parent]):
            nested.setdefault(ticket.parent, []).append(ticket)
    return nested


def dep_note(ticket: Ticket, by_id: dict[str, Ticket], archived: set[str]) -> str:
    """Whether a todo ticket can be started, or empty if it depends on nothing."""
    if ticket.status != "todo" or not ticket.deps:
        return ""
    waiting = [
        dep if dep in by_id else f"{dep} (missing)"
        for dep in ticket.deps
        if dep not in archived and (dep not in by_id or by_id[dep].status != "done")
    ]
    return f"waits for {', '.join(waiting)}" if waiting else "ready"


class TicketsTuiApp(App):
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("slash", "filter", "Filter"),
        ("escape", "clear_filter", "Clear filter"),
        ("n", "toggle_alerts", "Alerts on/off"),
    ]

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

    .card {
        link-style: none;
        link-color: $foreground;
        link-background: transparent;
        link-style-hover: none;
        link-color-hover: $background;
        link-background-hover: $foreground;
    }

    .card.has-children, .card.child {
        margin: 0;
    }

    .card.child {
        width: 1fr;
    }

    .card.compact {
        border: none;
    }

    .card.done {
        text-opacity: 50%;
    }

    ChildRow {
        height: auto;
        padding-left: 1;
    }

    ChildRow.last {
        margin-bottom: 1;
    }

    TreeConnector {
        width: 3;
        height: 100%;
    }

    .placeholder {
        color: grey;
        text-style: italic dim;
        padding: 0 1;
    }

    Screen {
        layers: board alerts;
    }

    AlertStack {
        layer: alerts;
        dock: bottom;
        width: 1fr;
        height: auto;
        max-height: 100%;
        align: right bottom;
        visibility: hidden;  /* only the alerts themselves cover the board */
    }

    Alert {
        width: 60;
        max-width: 50%;
        height: auto;
        margin: 1 1 0 0;
        padding: 1 1;
        visibility: visible;
        background: $panel-lighten-1;
    }

    Alert > .alert--title { text-style: bold; }
    Alert.info { border-left: outer $success; }
    Alert.info > .alert--title { color: $text-success; }
    Alert.done { border-left: outer dodgerblue; }
    Alert.done > .alert--title { color: deepskyblue; }
    Alert.warn { border-left: outer yellow; }
    Alert.warn > .alert--title { color: yellow; }
    Alert.bad { border-left: outer red; }
    Alert.bad > .alert--title { color: $text-error; }

    #filter {
        dock: top;
        display: none;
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
    # Done parents start collapsed, with at most one open; other parents start open.
    open_parent_id: str | None = None
    _board: dict[str, list[Ticket]] | None = None

    def compose(self) -> ComposeResult:
        yield Input(placeholder="Filter by id or title (Esc to clear)", id="filter", disabled=True)
        with Horizontal():
            for status in STATUSES:
                with Vertical():
                    yield Label(status.upper(), id=f"header-{status}")
                    yield VerticalScroll(id=COLUMN_IDS[status])
        with VerticalScroll(id="detail-scroll"):
            yield DetailPanel("Select a ticket to see details.", markup=False)
        yield AlertStack()

    def __init__(self) -> None:
        super().__init__()
        self.collapsed_ids: set[str] = set()
        self._archived: set[str] = set()
        self.filter_text = ""
        self.alerts_on = True
        self._known: dict[str, Ticket] | None = None
        self._drawn: dict[str, tuple] = {}  # what each column shows now
        self._empty_message = "(empty)"

    async def on_mount(self) -> None:
        await self.poll_and_refresh()
        self.set_interval(1.0, self.poll_and_refresh)

    def on_text_selected(self) -> None:
        text = self.screen.get_selected_text()
        if text:
            self.copy_to_clipboard(text)
            self.screen.clear_selection()  # or the next click would copy it again

    def copy_to_clipboard(self, text: str) -> None:
        super().copy_to_clipboard(text)  # asks the terminal, which may ignore it
        self.run_worker(self._copy_with_tool(text))

    async def _copy_with_tool(self, text: str) -> None:
        if await asyncio.to_thread(copy_with_tool, text):
            message = f"copied {len(text)} chars to clipboard"
        else:
            message = f"sent {len(text)} chars to the terminal's clipboard"
        self.query_one(AlertStack).push(Change("info", message))

    def action_toggle_alerts(self) -> None:
        self.alerts_on = not self.alerts_on
        self.query_one(AlertStack).push(Change("info", f"Alerts {'on' if self.alerts_on else 'off'}"))

    def alert_changes(self, board: dict[str, list[Ticket]], archived: set[str]) -> None:
        now = index_by_id(board)
        if self._known is None:  # just opened: everything is old news
            self._known = now
            return
        for tid, ticket in self._known.items():
            # A file that is there but unreadable is being written; look again next time.
            if tid not in now and ticket.path.exists():
                now[tid] = ticket
        changes = find_changes(self._known, now, archived)
        self._known = now
        if not self.alerts_on:
            return
        for change in summarise(changes):
            self.query_one(AlertStack).push(change)
        for change in changes:
            if change.desktop:
                send_desktop(change.title, change.body)

    def action_filter(self) -> None:
        box = self.query_one("#filter", Input)
        box.disabled = False  # while hidden, it must not take the focus
        box.display = True
        box.focus()

    def action_clear_filter(self) -> None:
        box = self.query_one("#filter", Input)
        if box.display:
            box.value = ""  # on_input_changed redraws the board
            box.display = False
            box.disabled = True
            self.focus_card()

    async def on_input_changed(self, message: Input.Changed) -> None:
        self.filter_text = message.value.strip().casefold()
        if self._board is not None:
            await self.render_board(self._board, self._empty_message)
            if not self.query_one("#filter").has_focus:
                self.focus_card()

    def on_input_submitted(self) -> None:
        self.focus_card()

    def focus_card(self) -> None:
        """Focus the selected card, its parent if it is hidden, or else the first card."""
        cards = {card.ticket.id: card for card in self.query(TicketCard)}
        card = cards.get(self.selected_id)
        if card is not None and isinstance(card.parent, ChildRow) and not card.parent.display:
            card = cards[card.ticket.parent]
        card = card or next(iter(cards.values()), None)
        if card is not None:
            card.focus()

    def on_ticket_selected(self, message: TicketSelected) -> None:
        self.selected_id = message.ticket.id
        self.query_one(DetailPanel).update_ticket(message.ticket)
        if self.open_parent_id not in (message.ticket.id, message.ticket.parent):
            self.open_parent_id = None
        self.apply_selection()

    def on_children_toggled(self, message: ChildrenToggled) -> None:
        parent_id = message.ticket.id
        if message.ticket.status == "done":
            self.open_parent_id = None if self.open_parent_id == parent_id else parent_id
        else:
            self.collapsed_ids ^= {parent_id}
        self.apply_selection()

    def apply_selection(self) -> None:
        """Expand the selected child, and show or hide each parent's children."""
        rows_by_parent: dict[str, list[ChildRow]] = {}
        for row in self.query(ChildRow):
            rows_by_parent.setdefault(row.card.ticket.parent, []).append(row)
            expanded = row.card.ticket.id == self.selected_id
            if row.card.expanded != expanded:
                row.set_expanded(expanded)

        for card in self.query(TicketCard):
            rows = rows_by_parent.get(card.ticket.id)
            if not rows:
                continue
            if card.ticket.status == "done":
                is_open = card.ticket.id == self.open_parent_id
            else:
                is_open = card.ticket.id not in self.collapsed_ids
            is_open = is_open or bool(self.filter_text)
            card.set_class(is_open, "has-children")
            card.set_children_open(is_open)
            for row in rows:
                row.display = is_open

    async def poll_and_refresh(self) -> None:
        tickets_dir = find_tickets_dir()
        board = load_board(tickets_dir)
        archived = archived_ids(tickets_dir)

        for ticket, parent_status in find_mismatches(board):
            try:
                write_mismatch_alert(ticket, parent_status)
            except OSError:
                pass  # the file is busy or gone; the next look tries again

        self.alert_changes(board, archived)
        if board == self._board and archived == self._archived:
            return
        self._board = board
        self._archived = archived
        self._empty_message = "waiting for .tickets/..." if tickets_dir is None else "(empty)"
        with self.batch_update():  # draw once, when everything is in place
            await self.render_board(board, self._empty_message)

            selected_ticket = index_by_id(board).get(self.selected_id)
            if selected_ticket is not None:
                self.query_one(DetailPanel).update_ticket(selected_ticket)
                if not self.query_one("#filter").has_focus:
                    self.focus_card()

    async def render_board(self, board: dict[str, list[Ticket]], empty_message: str = "(empty)") -> None:
        by_id = index_by_id(board)
        children = nested_children(board)
        nested_ids = {child.id for group in children.values() for child in group}
        tickets_by_parent = [t.parent for tickets in board.values() for t in tickets]
        done_by_parent = [t.parent for t in board["done"]]

        if self.filter_text:
            matches = {t.id for t in by_id.values() if self.filter_text in f"{t.id} {t.title}".casefold()}
            children = {p: [c for c in group if c.id in matches] for p, group in children.items()}
            empty_message = "(no match)"
        else:
            matches = set(by_id)

        with self.batch_update():
            for status in STATUSES:
                tickets = [
                    t for t in board[status]
                    if t.id not in nested_ids and (t.id in matches or children.get(t.id))
                ]
                # The arguments of every card, in order; a child also has "last".
                cards: list[tuple[Ticket, dict]] = []
                for ticket in tickets:
                    total = tickets_by_parent.count(ticket.id)
                    rollup = f"({done_by_parent.count(ticket.id)}/{total} done)" if total else ""
                    cards.append((ticket, {"rollup": rollup, "dep_note": dep_note(ticket, by_id, self._archived)}))
                    group = children.get(ticket.id, [])
                    for child in group:
                        note = dep_note(child, by_id, self._archived)
                        cards.append((child, {"last": child is group[-1], "dep_note": note}))

                content = (cards, empty_message if not cards else "")
                if self._drawn.get(status) == content:
                    continue
                self._drawn[status] = content

                self.query_one(f"#header-{status}", Label).update(f"{status.upper()} ({len(cards)})")
                column = self.query_one(f"#{COLUMN_IDS[status]}")
                await column.remove_children()
                if cards:
                    await column.mount_all(
                        (ChildRow if "last" in options else TicketCard)(ticket, **options) for ticket, options in cards
                    )
                else:
                    await column.mount(Static(empty_message, classes="placeholder"))

            self.apply_selection()


def main() -> None:
    TicketsTuiApp().run()


if __name__ == "__main__":
    main()
