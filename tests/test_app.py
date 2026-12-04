import pytest
from tickets_tui.app import TicketsTuiApp
from tickets_tui.widgets import DetailPanel, TicketCard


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
        # at least one TicketCard with this id is mounted under the todo column
        cards = todo_col.query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)


@pytest.mark.asyncio
async def test_card_shows_priority_tag_literally(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: Define scope\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        assert "[high]" in card.visual.plain


@pytest.mark.asyncio
async def test_bracketed_title_does_not_crash_app(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: Fix [/login] route\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\nUses list[int] and [/bold] in text.\n\n"
        "## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        assert app.selected_id == "TKT-001"
        panel = app.query_one(DetailPanel)
        assert "list[int]" in panel.visual.plain


@pytest.mark.asyncio
async def test_empty_column_shows_placeholder(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        for status in ("todo", "doing", "blocked", "done"):
            column = app.query_one(f"#col-{status}")
            assert len(column.query("TicketCard")) == 0
            placeholder = app.query_one(f"#col-{status} Static.placeholder")
            assert "empty" in placeholder.visual.plain.lower()


@pytest.mark.asyncio
async def test_focused_card_looks_different_from_unfocused(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: A\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        background_before = card.get_visual_style().background
        card.focus()
        await pilot.pause()
        background_after = card.get_visual_style().background
        assert background_before != background_after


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
        assert "[x] Register works" in text
        assert "TKT-002" in text


@pytest.mark.asyncio
async def test_detail_panel_shows_spec_plan_summary_when_present(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-047-mark-unpaid.md").write_text(
        "---\nid: TKT-047\ntitle: Tandai tagihan tidak dibayar\nstatus: todo\n"
        "priority: med\ndeps: TKT-046\ncreated: x\nupdated: x\n---\n"
        "\n## Description\nManajer menutup sesi meja yang belum dibayar.\n\n"
        "## Acceptance criteria\n- [ ] Meja Belum bayar bisa ditutup manajer\n\n"
        "## Ringkasan spec & plan\n\n"
        "**Sumber spec:** `docs/superpowers/specs/2026-12-04-order-flow-design.md`\n\n"
        "- Tamu yang pergi tanpa bayar meninggalkan meja Belum bayar.\n\n"
        "**Plan:** Tidak termasuk dalam plan; belum ada rencana kerja sendiri.\n\n"
        "## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        text = app.query_one(DetailPanel).visual.plain
        assert "Sumber spec" in text
        assert "docs/superpowers/specs/2026-12-04-order-flow-design.md" in text
        assert "Tidak termasuk dalam plan" in text


@pytest.mark.asyncio
async def test_detail_panel_has_no_spec_plan_heading_when_section_absent(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: A\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        text = app.query_one(DetailPanel).visual.plain
        assert "Ringkasan spec" not in text


@pytest.mark.asyncio
async def test_detail_panel_shows_spec_plan_heading_in_its_own_language(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-020-rate-limit.md").write_text(
        "---\nid: TKT-020\ntitle: Add rate limiting\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\nLimit login attempts.\n\n"
        "## Acceptance criteria\n- [ ] 5 attempts per minute per IP\n\n"
        "## Spec & Plan Summary\n\n"
        "**Spec source:** `docs/superpowers/specs/2026-01-01-auth-hardening.md`\n\n"
        "- Sliding window, 5 per minute per IP.\n\n"
        "**Plan:** No plan document exists for this work yet.\n\n"
        "## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        text = app.query_one(DetailPanel).visual.plain
        assert "Spec & Plan Summary:" in text
        assert "Spec source" in text
        assert "Sliding window" in text
        assert "Ringkasan spec & plan" not in text


@pytest.mark.asyncio
async def test_detail_panel_scrolls_to_reach_content_taller_than_panel(tmp_path, monkeypatch):
    log_lines = "\n".join(f"- entry {i}" for i in range(30))
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: Long ticket\nstatus: todo\n"
        "priority: high\ndeps: TKT-002\ncreated: x\nupdated: x\n---\n"
        "\n## Description\nSome text.\n\n## Acceptance criteria\n- [ ] x\n\n"
        f"## Log\n{log_lines}\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        card = app.query_one("#col-todo TicketCard")
        card.focus()
        await pilot.press("enter")
        await pilot.pause()
        scroller = app.query_one("#detail-scroll")
        # content (deps, log, 30 entries) is taller than the visible panel, so it must be scrollable
        assert scroller.virtual_size.height > scroller.size.height
        panel_text = app.query_one(DetailPanel).visual.plain
        assert "Deps: TKT-002" in panel_text
        assert "entry 29" in panel_text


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
        await app.poll_and_refresh()
        await pilot.pause()
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)


@pytest.mark.asyncio
async def test_selection_and_focus_preserved_across_poll_that_changes_board(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    t1 = d / "TKT-001-a.md"
    t1.write_text(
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

        # a second ticket appears, which changes the board and forces a re-render
        (d / "TKT-002-b.md").write_text(
            "---\nid: TKT-002\ntitle: Second\nstatus: todo\n"
            "priority: low\ndeps: \ncreated: x\nupdated: x\n---\n"
            "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
        )
        await app.poll_and_refresh()
        await pilot.pause()

        assert app.selected_id == "TKT-001"
        panel = app.query_one(DetailPanel)
        assert "TKT-001" in panel.visual.plain
        # the TKT-001 card (a fresh widget instance after remount) is still focused
        focused = app.focused
        assert isinstance(focused, TicketCard)
        assert focused.ticket.id == "TKT-001"


@pytest.mark.asyncio
async def test_poll_skips_file_that_fails_to_parse_then_picks_it_up_once_stable(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: New\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        mid_write = d / "TKT-002-mid-write.md"
        mid_write.write_text("garbage, not yet valid")  # simulates a partial write
        await app.poll_and_refresh()  # must not raise
        await pilot.pause()
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)
        assert not any(c.ticket.id == "TKT-002" for c in cards)

        # the write "finishes" — a later poll should pick it up
        mid_write.write_text(
            "---\nid: TKT-002\ntitle: Now valid\nstatus: todo\n"
            "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
            "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
        )
        await app.poll_and_refresh()
        await pilot.pause()
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-002" for c in cards)


@pytest.mark.asyncio
async def test_poll_skips_file_with_invalid_utf8_without_crashing(tmp_path, monkeypatch):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-001-a.md").write_text(
        "---\nid: TKT-001\ntitle: New\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    monkeypatch.chdir(tmp_path)
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        (d / "TKT-002-badbytes.md").write_bytes(b"---\nid: TKT-002\xff\xfe\n---\n")
        await app.poll_and_refresh()  # must not raise
        await pilot.pause()
        assert app.is_running
        cards = app.query_one("#col-todo").query("TicketCard")
        assert any(c.ticket.id == "TKT-001" for c in cards)
