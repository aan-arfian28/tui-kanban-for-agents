import pytest
from tickets_tui.app import TicketsTuiApp
from tickets_tui.widgets import DetailPanel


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


@pytest.mark.asyncio
async def test_selecting_card_shows_detail(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-003-auth.md").write_text(
        "---\nid: TKT-003\ntitle: Implement auth\nstatus: todo\n"
        "priority: high\ndeps: TKT-002\ncreated: x\nupdated: x\n---\n"
        "\n## Description\nHash passwords.\n\n## Acceptance criteria\n"
        "- [x] Register works\n\n## Log\n- note one\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        assert app.selected_id == "TKT-003"
        panel = app.query_one(DetailPanel)
        text = panel.visual.plain
        assert "Hash passwords." in text
        assert "Register works" in text
        assert "TKT-002" in text


@pytest.mark.asyncio
async def test_ticket_created_after_mount_appears_on_poll(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no .tickets/ yet
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        placeholder = app.query_one("#col-todo Static.placeholder")
        text = placeholder.visual.plain.lower()
        assert "empty" in text or "waiting" in text
        d = tmp_path / ".tickets"; d.mkdir()
        (d / "TKT-001-a.md").write_text(
            "---\nid: TKT-001\ntitle: New\nstatus: todo\n"
            "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
            "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
        )
        app.poll_and_refresh()
        await pilot.pause()
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)


@pytest.mark.asyncio
async def test_selection_preserved_across_poll(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: New\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        assert app.selected_id == "TKT-001"
        app.poll_and_refresh()
        await pilot.pause()
        assert app.selected_id == "TKT-001"
        panel = app.query_one(DetailPanel)
        assert "TKT-001" in panel.visual.plain


@pytest.mark.asyncio
async def test_poll_skips_file_that_fails_to_parse(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: New\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        (d / "TKT-002-mid-write.md").write_text("garbage, not yet valid")
        app.poll_and_refresh()  # must not raise
        await pilot.pause()
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)
