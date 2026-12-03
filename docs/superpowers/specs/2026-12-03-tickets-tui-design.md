# Design: tickets-tui

## Intent

A TUI that opens the `.tickets/` board (created by the `tickets` Claude Code
skill) in whatever project directory it's run from, and displays it live —
read-only — so progress is visible without re-running
`tickets.py list` by hand.

## Goals

- Run from inside any project directory that has a `.tickets/` folder and
  automatically read its board (same resolution rule as `tickets.py`:
  relative to cwd).
- Kanban layout: 4 columns, `TODO / DOING / BLOCKED / DONE`, tickets shown
  as cards `TKT-XXX [prio] Title`.
- Live refresh: pick up ticket creation / status changes / edits under
  `.tickets/` without restarting the app.
- Selecting a card opens a detail panel: Description, Acceptance criteria
  (rendered checked/unchecked per `- [x]` / `- [ ]`), deps, Log.

## Non-goals (v1)

- No editing or status changes from the TUI — strictly read-only.
- No multi-board view, no config file, no search/filter. Can be added
  later if needed.

## Anti-goals

- Must never write to any file under `.tickets/`.
- Must not require a dependency beyond `textual` (no filesystem-watcher
  library, no extra runtime).

## Constraints

- Ticket file format is fixed by the `tickets` skill
  (`~/.claude/skills/tickets/scripts/tickets.py`): frontmatter block with
  keys `id, title, status, priority, deps, created, updated`; body
  sections `## Description`, `## Acceptance criteria` (items as
  `- [ ] text` / `- [x] text`), `## Log`. Parsing must follow this
  exactly.
- If `.tickets/` doesn't exist yet when the app starts, show an empty
  board with a waiting message and keep polling — don't exit — so the
  TUI can be opened before the first ticket exists.

## Approaches considered

- **A — Python + Textual**, live refresh via ~1s polling of `.tickets/`
  mtimes (no `watchdog` dependency). Chosen: fastest to build, matches
  the existing `tickets.py` being plain Python, Textual's `DataTable`/
  reactive widgets give a good-looking live UI for free.
- **B — Python stdlib `curses` only.** Zero dependencies but all
  layout/color/scroll/redraw has to be hand-built — much more fragile for
  a polished live board. Rejected.
- **C — Node (ink) or Go (bubbletea).** Good reactive TUI ecosystems, but
  introduce a second language/runtime alongside a skill that is otherwise
  pure stdlib Python. Rejected for this tool's size.

**Decision: Approach A.**

## How-decisions made

- New project at `~/Projects/tickets-tui`, packaged with `pyproject.toml`
  and a console-script entry point `tickets-tui`, installable via
  `pipx install ~/Projects/tickets-tui` or `pip install --user -e .`, so
  it can be invoked as `tickets-tui` from any project directory.
- Realtime mechanism: `set_interval(1.0, ...)` polling of `.tickets/`
  mtimes/content — no `watchdog`.
- Sort within each column: priority (`high` → `med` → `low`), then
  ticket id.
- Color: column headers colored per status (todo=blue, doing=yellow,
  blocked=red, done=green); priority tag colored to match.
- Selection/scroll position must be preserved across auto-refresh ticks
  (no jump-to-top on every poll).

## Left to the builder

- Exact Textual CSS/styling values.
- Error/placeholder copy for empty or not-yet-existing boards.
- Column width/responsiveness behavior on terminal resize (Textual
  default layout behavior is acceptable).
