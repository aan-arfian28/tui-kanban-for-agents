from tickets_tui.parser import find_tickets_dir, load_board, parse_ticket_file


def test_parse_ticket_file_full(tmp_path):
    p = tmp_path / "TKT-003-auth.md"
    p.write_text(
        "---\nid: TKT-003\ntitle: Implement auth\nstatus: doing\n"
        "priority: high\ndeps: TKT-001,TKT-002\n"
        "created: 2026-11-15 16:40\nupdated: 2026-11-15 16:40\n---\n"
        "\n## Description\nHash passwords.\n\n## Acceptance criteria\n"
        "- [x] Register works\n- [ ] Logout works\n\n## Log\n"
        "- 2026-11-15 16:40 started\n"
    )
    t = parse_ticket_file(p)
    assert t.id == "TKT-003"
    assert t.status == "doing"
    assert t.deps == ["TKT-001", "TKT-002"]
    assert t.acceptance_criteria == [("Register works", True), ("Logout works", False)]
    assert t.log == ["2026-11-15 16:40 started"]


def test_parse_ticket_file_missing_deps(tmp_path):
    p = tmp_path / "TKT-011-search.md"
    p.write_text(
        "---\nid: TKT-011\ntitle: Add search\nstatus: todo\n"
        "priority: low\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] (define)\n\n## Log\n"
    )
    t = parse_ticket_file(p)
    assert t.deps == []


def test_parse_ticket_file_no_deps_line_at_all(tmp_path):
    p = tmp_path / "TKT-012-nodeps.md"
    p.write_text(
        "---\nid: TKT-012\ntitle: No deps line\nstatus: todo\n"
        "priority: low\ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] (define)\n\n## Log\n"
    )
    t = parse_ticket_file(p)
    assert t.deps == []


def test_parse_ticket_file_spec_plan_summary(tmp_path):
    p = tmp_path / "TKT-047-mark-unpaid.md"
    p.write_text(
        "---\nid: TKT-047\ntitle: Tandai tagihan tidak dibayar\nstatus: todo\n"
        "priority: med\ndeps: TKT-046\ncreated: x\nupdated: x\n---\n"
        "\n## Description\nManajer menutup sesi meja yang belum dibayar.\n\n"
        "## Acceptance criteria\n- [ ] Meja Belum bayar bisa ditutup manajer\n\n"
        "## Ringkasan spec & plan\n\n"
        "**Sumber spec:** `docs/superpowers/specs/2026-12-04-order-flow-design.md`, "
        "bagian \"Keterbatasan yang diterima\"\n\n"
        "- Tamu yang pergi tanpa bayar meninggalkan meja Belum bayar.\n"
        "- Perbaikan: tombol manajer \"Tandai tidak dibayar\".\n\n"
        "**Plan:** Tidak termasuk dalam `docs/superpowers/plans/2026-12-04-order-flow.md`; "
        "belum ada rencana kerja sendiri.\n\n"
        "## Log\n"
    )
    t = parse_ticket_file(p)
    assert t.spec_plan_heading == "Ringkasan spec & plan"
    assert "Sumber spec" in t.spec_plan_summary
    assert "docs/superpowers/specs/2026-12-04-order-flow-design.md" in t.spec_plan_summary
    assert "Tidak termasuk dalam" in t.spec_plan_summary


def test_parse_ticket_file_spec_plan_summary_heading_in_other_language(tmp_path):
    p = tmp_path / "TKT-020-rate-limit.md"
    p.write_text(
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
    t = parse_ticket_file(p)
    assert t.spec_plan_heading == "Spec & Plan Summary"
    assert "Spec source" in t.spec_plan_summary
    assert "Sliding window" in t.spec_plan_summary


def test_parse_ticket_file_no_spec_plan_summary_section(tmp_path):
    p = tmp_path / "TKT-001-a.md"
    p.write_text(
        "---\nid: TKT-001\ntitle: A\nstatus: todo\n"
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    t = parse_ticket_file(p)
    assert t.spec_plan_summary == ""
    assert t.spec_plan_heading == ""


def test_parse_ticket_file_malformed_returns_none(tmp_path):
    p = tmp_path / "TKT-999-broken.md"
    p.write_text("not a ticket file at all")
    assert parse_ticket_file(p) is None


def test_parse_ticket_file_invalid_utf8_returns_none(tmp_path):
    p = tmp_path / "TKT-998-badbytes.md"
    p.write_bytes(b"---\nid: TKT-998\ntitle: Bad \xff\xfe bytes\nstatus: todo\n"
                  b"priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
                  b"\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n")
    assert parse_ticket_file(p) is None


def test_find_tickets_dir_present(tmp_path, monkeypatch):
    (tmp_path / ".tickets").mkdir()
    monkeypatch.chdir(tmp_path)
    assert find_tickets_dir() == tmp_path / ".tickets"


def test_find_tickets_dir_absent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert find_tickets_dir() is None


def _write(tmp_path, name, status, priority, tid):
    (tmp_path / name).write_text(
        f"---\nid: {tid}\ntitle: T\nstatus: {status}\n"
        f"priority: {priority}\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )


def test_load_board_groups_and_sorts(tmp_path):
    d = tmp_path / ".tickets"; d.mkdir()
    _write(d, "TKT-001-a.md", "todo", "low", "TKT-001")
    _write(d, "TKT-002-b.md", "todo", "high", "TKT-002")
    board = load_board(d)
    assert list(board.keys()) == ["todo", "doing", "blocked", "done"]
    assert [t.id for t in board["todo"]] == ["TKT-002", "TKT-001"]  # high before low
    assert board["doing"] == [] and board["blocked"] == [] and board["done"] == []


def test_load_board_skips_unknown_status(tmp_path):
    d = tmp_path / ".tickets"; d.mkdir()
    _write(d, "TKT-003-c.md", "weird", "high", "TKT-003")
    _write(d, "TKT-006-f.md", "todo", "high", "TKT-006")
    board = load_board(d)
    assert all(t.id != "TKT-003" for tickets in board.values() for t in tickets)
    assert [t.id for t in board["todo"]] == ["TKT-006"]


def test_parse_ticket_file_missing_frontmatter_key_returns_none(tmp_path):
    p = tmp_path / "TKT-997-nokey.md"
    p.write_text(
        "---\nid: TKT-997\nstatus: todo\n"  # no title
        "priority: high\ndeps: \ncreated: x\nupdated: x\n---\n"
        "\n## Description\n\n\n## Acceptance criteria\n- [ ] x\n\n## Log\n"
    )
    assert parse_ticket_file(p) is None


def test_load_board_skips_malformed_file(tmp_path):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-004-broken.md").write_text("garbage")
    _write(d, "TKT-005-e.md", "todo", "high", "TKT-005")
    board = load_board(d)
    assert [t.id for t in board["todo"]] == ["TKT-005"]


def test_load_board_none_dir_returns_empty_columns():
    board = load_board(None)
    assert board == {"todo": [], "doing": [], "blocked": [], "done": []}
