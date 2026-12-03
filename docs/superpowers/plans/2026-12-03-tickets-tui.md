# tickets-tui Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a read-only, realtime Textual TUI that renders any project's `.tickets/` board (from the `tickets` skill) as a 4-column kanban board.

**Architecture:** A pure-parsing module (`parser.py`) reads and groups `.tickets/*.md` files into a `Ticket` dataclass per status, independent of any UI. A Textual `App` (`app.py`) owns two custom widgets (`TicketCard`, `DetailPanel` in `widgets.py`), renders the board from the parser's output, and re-polls + re-renders every second while preserving the current selection.

**Tech Stack:** Python 3.11+, Textual (pulls in Rich), pytest, pytest-asyncio (for Textual's `run_test()` pilot).

**Spec:** `docs/superpowers/specs/2026-12-03-tickets-tui-design.md`

## Global Constraints

- Tickets dir resolution is exactly `Path.cwd() / ".tickets"` — no upward directory search (matches `tickets.py`'s `DIR = Path.cwd() / ".tickets"`).
- Strictly read-only: no code path may write, move, or delete anything under `.tickets/`.
- Only runtime dependency is `textual` (and its own transitive deps) — no filesystem-watcher library.
- Poll interval is 1.0 second, implemented with Textual's `set_interval`.
- Ticket frontmatter keys: `id, title, status, priority, deps, created, updated`. Body sections: `## Description`, `## Acceptance criteria` (items `- [ ] text` / `- [x] text`), `## Log`.
- Valid `status` values, in column order: `todo, doing, blocked, done`.
- Priority sort order: `high` (0) < `med` (1) < `low` (2), then by ticket id.
- Selection and scroll position must survive every auto-refresh (no jump-to-top).
- v1 has no keybinding that changes a ticket's status/content or creates/deletes files.

## Review Focus

- A ticket file with malformed frontmatter (no `---` delimiters, or unparsable) should be skipped, not crash the app or the board load.
- A ticket with a `status` outside `todo/doing/blocked/done` should be left out of all columns, not raise `KeyError` or hide the rest of the board.
- A `.tickets/` directory that exists but has zero ticket files should render all 4 columns with an explicit empty-state (e.g. "(empty)"), not an exception or a blank screen.
- A ticket with a missing or empty `deps` field should parse to an empty list, not raise on `split(",")`.
- A file mid-write (partially written) during a poll tick should be skipped for that tick only — the rest of the board still renders, and the ticket appears once the file stabilizes on a later poll.

---

### Task 1: Project scaffolding and packaging

**Files:**
- Create: `pyproject.toml`
- Create: `src/tickets_tui/__init__.py`
- Create: `.gitignore`
- Create: `README.md`

**Interfaces:**
- Produces: an installable package `tickets_tui` and a console-script `tickets-tui` that later tasks wire up to `tickets_tui.app:main`.

- [ ] **Step 1: Write `pyproject.toml`**

Package name `tickets-tui`, `src/` layout, Python `>=3.11`, single runtime dependency `textual`, dev dependency group with `pytest` and `pytest-asyncio`. Console script entry: `tickets-tui = "tickets_tui.app:main"`.

- [ ] **Step 2: Create `src/tickets_tui/__init__.py`** (empty, just makes the package importable)

- [ ] **Step 3: Write `.gitignore`** for `__pycache__/`, `*.egg-info/`, `.venv/`, `.pytest_cache/`

- [ ] **Step 4: Write `README.md`** with: what it is, install (`pipx install .` or `pip install --user -e .` from this directory), usage (`cd <project-with-.tickets>` then `tickets-tui`), keybindings (`q` quit, arrows/Tab navigate, Enter select).

- [ ] **Step 5: Install in editable mode and verify the package imports**

Run: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
Expected: install succeeds; `.venv/bin/python -c "import tickets_tui"` exits 0.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/tickets_tui/__init__.py .gitignore README.md
git commit -m "chore: scaffold tickets-tui package"
```

---

### Task 2: Ticket parsing and board grouping

**Files:**
- Create: `src/tickets_tui/parser.py`
- Test: `tests/test_parser.py`

**Interfaces:**
- Consumes: nothing beyond the filesystem and `Path.cwd()`.
- Produces (used by Task 3+):
  - `Ticket` dataclass with fields `id: str, title: str, status: str, priority: str, deps: list[str], created: str, updated: str, description: str, acceptance_criteria: list[tuple[str, bool]], log: list[str]`
  - `STATUSES: list[str] = ["todo", "doing", "blocked", "done"]`
  - `PRIORITY_ORDER: dict[str, int] = {"high": 0, "med": 1, "low": 2}`
  - `find_tickets_dir(cwd: Path | None = None) -> Path | None`
  - `parse_ticket_file(path: Path) -> Ticket | None` (returns `None` on any parse failure, never raises)
  - `load_board(tickets_dir: Path | None) -> dict[str, list[Ticket]]` — always returns all 4 `STATUSES` keys, each a sorted `list[Ticket]`; skips files that fail to parse or whose status isn't in `STATUSES`

- [ ] **Step 1: Write failing tests for `parse_ticket_file`**

```python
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

def test_parse_ticket_file_malformed_returns_none(tmp_path):
    p = tmp_path / "TKT-999-broken.md"
    p.write_text("not a ticket file at all")
    assert parse_ticket_file(p) is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_parser.py -v`
Expected: FAIL with `ImportError`/`AttributeError` (`parse_ticket_file` not defined)

- [ ] **Step 3: Implement `Ticket`, `STATUSES`, `PRIORITY_ORDER`, and `parse_ticket_file(path: Path) -> Ticket | None` in `src/tickets_tui/parser.py`**

Reuse the same frontmatter regex approach as `tickets.py`'s `parse()` (`^---\n(.*?)\n---\n(.*)` with `re.S`), wrapped in `try/except` so any failure (no match, bad split) returns `None` instead of raising. Parse `deps` by `.split(",")` filtering empty strings. Parse acceptance criteria lines matching `^- \[([ x])\] (.*)$` under `## Acceptance criteria` into `(text, checked: bool)` tuples. Parse `## Log` lines starting with `- ` into a plain list of strings (strip the leading `- `).

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_parser.py -v`
Expected: PASS

- [ ] **Step 5: Write failing tests for `find_tickets_dir` and `load_board`**

```python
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
    board = load_board(d)
    assert all(t.id != "TKT-003" for tickets in board.values() for t in tickets)

def test_load_board_skips_malformed_file(tmp_path):
    d = tmp_path / ".tickets"; d.mkdir()
    (d / "TKT-004-broken.md").write_text("garbage")
    _write(d, "TKT-005-e.md", "todo", "high", "TKT-005")
    board = load_board(d)
    assert [t.id for t in board["todo"]] == ["TKT-005"]

def test_load_board_none_dir_returns_empty_columns():
    board = load_board(None)
    assert board == {"todo": [], "doing": [], "blocked": [], "done": []}
```

- [ ] **Step 6: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_parser.py -v`
Expected: FAIL (`find_tickets_dir`/`load_board` not defined)

- [ ] **Step 7: Implement `find_tickets_dir(cwd=None) -> Path | None` and `load_board(tickets_dir) -> dict[str, list[Ticket]]` in `src/tickets_tui/parser.py`**

`find_tickets_dir` checks `(cwd or Path.cwd()) / ".tickets"`, returns it only if `.is_dir()`, else `None`. `load_board` always returns a dict keyed by all of `STATUSES`; if `tickets_dir` is `None` or doesn't exist, all lists are empty; otherwise glob `TKT-*.md`, call `parse_ticket_file` on each, drop `None`s and tickets whose `status not in STATUSES`, then sort each status's list by `(PRIORITY_ORDER.get(t.priority, 1), t.id)`.

- [ ] **Step 8: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_parser.py -v`
Expected: PASS, all tests in the file green

- [ ] **Step 9: Commit**

```bash
git add src/tickets_tui/parser.py tests/test_parser.py
git commit -m "feat: parse .tickets/ files into a grouped, sorted board"
```

---

### Task 3: Static kanban rendering

**Files:**
- Create: `src/tickets_tui/widgets.py`
- Create: `src/tickets_tui/app.py`
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `Ticket`, `STATUSES`, `load_board`, `find_tickets_dir` from Task 2 (`src/tickets_tui/parser.py`).
- Produces (used by Task 4+):
  - `class TicketCard(Static)` in `widgets.py`, constructed as `TicketCard(ticket: Ticket)`, exposes `.ticket: Ticket`
  - `class TicketsTuiApp(App)` in `app.py` with:
    - `COLUMN_IDS: dict[str, str]` mapping status to the DOM id of its card container (e.g. `{"todo": "col-todo", ...}`)
    - `render_board(self, board: dict[str, list[Ticket]]) -> None` — clears and repopulates each column's card container from `board`
    - `def main() -> None` — `TicketsTuiApp().run()`

- [ ] **Step 1: Write a failing test that the board renders tickets into the right columns**

```python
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
        assert "empty" in placeholder.renderable.lower()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_app.py -v`
Expected: FAIL (`tickets_tui.app` doesn't exist yet)

- [ ] **Step 3: Implement `TicketCard(Static)` in `src/tickets_tui/widgets.py`**

`__init__(self, ticket: Ticket)` stores `self.ticket = ticket`, calls `super().__init__(f"{ticket.id} [{ticket.priority}]\n{ticket.title}")`. Give it CSS class `"card"`.

- [ ] **Step 4: Implement `TicketsTuiApp(App)` in `src/tickets_tui/app.py`**

`COLUMN_IDS = {"todo": "col-todo", "doing": "col-doing", "blocked": "col-blocked", "done": "col-done"}`. `compose()` yields a `Horizontal` of 4 `Vertical` containers (one per status, in `STATUSES` order), each with a `Label` header (text = status name + count, e.g. `"TODO (3)"`) and a `VerticalScroll(id=COLUMN_IDS[status])` to hold cards. `on_mount()` calls `self.render_board(load_board(find_tickets_dir()))`. `render_board(self, board)` for each status: `remove_children` on the column container, then `mount` a `Static("(empty)", classes="placeholder")` if the list is empty, else mount one `TicketCard` per ticket in order. `BINDINGS = [("q", "quit", "Quit")]`. Module-level `def main(): TicketsTuiApp().run()`.

- [ ] **Step 5: Wire `pyproject.toml` console-script to `tickets_tui.app:main`** (confirm Task 1's entry already points here; fix if not)

- [ ] **Step 6: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_app.py -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add src/tickets_tui/widgets.py src/tickets_tui/app.py tests/test_app.py pyproject.toml
git commit -m "feat: render ticket board as a static 4-column kanban"
```

---

### Task 4: Card selection and detail panel

**Files:**
- Modify: `src/tickets_tui/widgets.py`
- Modify: `src/tickets_tui/app.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `TicketCard`, `TicketsTuiApp.render_board`, `COLUMN_IDS` from Task 3.
- Produces (used by Task 5):
  - `class TicketSelected(Message)` in `widgets.py`, carrying `.ticket: Ticket`, posted by a `TicketCard` when focused/activated
  - `class DetailPanel(Static)` in `widgets.py` with `update_ticket(self, ticket: Ticket | None) -> None`
  - `TicketsTuiApp.selected_id: str | None` — id of the currently selected ticket (or `None`)

- [ ] **Step 1: Write a failing test that selecting a card updates the detail panel**

```python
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
        text = panel.renderable if isinstance(panel.renderable, str) else str(panel.renderable)
        assert "Hash passwords." in text
        assert "Register works" in text
        assert "TKT-002" in text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_app.py -k selecting_card -v`
Expected: FAIL (`DetailPanel`/`selected_id` not defined, Enter does nothing)

- [ ] **Step 3: Implement `TicketSelected(Message)` and make `TicketCard` focusable and post it on Enter in `src/tickets_tui/widgets.py`**

`TicketCard.can_focus = True`. Add `def on_key(self, event)`: if `event.key == "enter"`, `self.post_message(TicketSelected(self.ticket))`. `TicketSelected` carries `ticket: Ticket` as a constructor arg/attribute (standard Textual `Message` subclass).

- [ ] **Step 4: Implement `DetailPanel(Static)` in `src/tickets_tui/widgets.py`**

`update_ticket(self, ticket: Ticket | None)`: if `None`, set placeholder text ("Select a ticket to see details."); else render `id`, `title`, `description`, acceptance criteria as `"[x] text"`/`"[ ] text"` lines, `deps` joined by `", "`, and `log` lines, and call `self.update(...)` with the composed string.

- [ ] **Step 5: Wire selection in `TicketsTuiApp`**

Add `selected_id: str | None = None` attribute, mount one `DetailPanel` in `compose()` (below the 4 columns). Add `def on_widgets_ticket_selected(self, message: TicketSelected) -> None` (Textual's naming convention for handling a `Message` subclass `TicketSelected` defined in `widgets.py`): set `self.selected_id = message.ticket.id`, call `self.query_one(DetailPanel).update_ticket(message.ticket)`.

- [ ] **Step 6: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_app.py -k selecting_card -v`
Expected: PASS

- [ ] **Step 7: Run the full test suite**

Run: `.venv/bin/pytest -v`
Expected: all PASS

- [ ] **Step 8: Commit**

```bash
git add src/tickets_tui/widgets.py src/tickets_tui/app.py tests/test_app.py
git commit -m "feat: select a card to show its detail panel"
```

---

### Task 5: Realtime polling with preserved selection

**Files:**
- Modify: `src/tickets_tui/app.py`
- Modify: `tests/test_app.py`

**Interfaces:**
- Consumes: `render_board`, `selected_id`, `COLUMN_IDS` from Tasks 3–4; `load_board`, `find_tickets_dir` from Task 2.
- Produces: `TicketsTuiApp.poll_and_refresh(self) -> None`, called every 1.0s via `set_interval` from `on_mount`.

- [ ] **Step 1: Write a failing test that a ticket created after mount appears on the next poll**

```python
@pytest.mark.asyncio
async def test_ticket_created_after_mount_appears_on_poll(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # no .tickets/ yet
    app = TicketsTuiApp()
    async with app.run_test() as pilot:
        placeholder = app.query_one("#col-todo Static.placeholder")
        assert "empty" in placeholder.renderable.lower() or "waiting" in placeholder.renderable.lower()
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
        assert "TKT-001" in (panel.renderable if isinstance(panel.renderable, str) else str(panel.renderable))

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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_app.py -k poll -v`
Expected: FAIL (`poll_and_refresh` not defined)

- [ ] **Step 3: Update the "no `.tickets/` yet" placeholder copy in `render_board`/`on_mount` to say "waiting for .tickets/..."** when `find_tickets_dir()` is `None`, vs plain `"(empty)"` when the dir exists but is empty

- [ ] **Step 4: Implement `poll_and_refresh(self)` in `src/tickets_tui/app.py`**

Re-run `load_board(find_tickets_dir())` (both already catch per-file parse failures per Task 2's `load_board`/`parse_ticket_file`, so a mid-write file is simply skipped for this tick). Compare against the previously rendered board (e.g. keep `self._board` from the last render; compare with `!=` since `Ticket` can be a plain `@dataclass` with structural equality) — only call `render_board` if it changed, to avoid flicker. After `render_board`, if `self.selected_id` is set, look up the ticket with that id in the new board; if found, re-focus its `TicketCard` and refresh the `DetailPanel`; if not found (ticket deleted/moved out), leave the panel showing its last contents unchanged.

- [ ] **Step 5: Call `self.set_interval(1.0, self.poll_and_refresh)` from `on_mount`, after the initial `render_board` call**

- [ ] **Step 6: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_app.py -k poll -v`
Expected: PASS

- [ ] **Step 7: Run the full test suite**

Run: `.venv/bin/pytest -v`
Expected: all PASS

- [ ] **Step 8: Commit**

```bash
git add src/tickets_tui/app.py tests/test_app.py
git commit -m "feat: poll .tickets/ every second and preserve selection across refresh"
```

---

### Task 6: Styling polish and manual verification

**Files:**
- Modify: `src/tickets_tui/app.py` (add `CSS` block)
- Modify: `README.md`

**Interfaces:**
- Consumes: everything from Tasks 1–5. Produces nothing new (no other task depends on this one).

- [ ] **Step 1: Add a Textual `CSS` block to `TicketsTuiApp`**

Color each column header per status (`todo`=blue, `doing`=yellow, `blocked`=red, `done`=green per the spec), style `.card` with a border/padding, style `.placeholder` dim/italic, give the `DetailPanel` a visible border and a fixed height/dock at the bottom.

- [ ] **Step 2: Run the full automated test suite once more**

Run: `.venv/bin/pytest -v`
Expected: all PASS (styling changes shouldn't affect assertions on text content)

- [ ] **Step 3: Manual smoke test against a real board**

Run: `cd /home/aant/Projects && /home/aant/Projects/tickets-tui/.venv/bin/python -m tickets_tui.app` (or after `pip install -e .`, just `tickets-tui`) from `/home/aant/Projects`, which has a real `.tickets/` board. Confirm: all 4 columns populate correctly from the existing tickets, colors render, selecting a card shows its detail panel, editing a ticket file's `status` field by hand updates the board within ~1s, `q` quits cleanly.

- [ ] **Step 4: Finish `README.md`** with the install command, usage, and keybindings, matching what was actually built.

- [ ] **Step 5: Commit**

```bash
git add src/tickets_tui/app.py README.md
git commit -m "style: color-code columns and cards, finish README"
```
