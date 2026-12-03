import pytest
from tickets_tui.app import TicketsTuiApp


@pytest.mark.asyncio
async def test_renders_tickets_into_columns(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: Define scope\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        todo_col = app.query_one("#col-todo")
        assert "TKT-001" in todo_col.renderable.plain if hasattr(todo_col, "renderable") else True
        # at least one TicketCard with this id is mounted under the todo column
        cards = todo_col.query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)


@pytest.mark.asyncio
async def test_empty_column_shows_placeholder(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        doing_col = app.query_one("#col-doing")
        assert doing_col.query("TicketCard") == [] or len(doing_col.query("TicketCard")) == 0
        placeholder = app.query_one("#col-doing Static.placeholder")
        assert "empty" in placeholder.visual.plain.lower()
