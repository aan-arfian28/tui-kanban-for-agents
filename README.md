# tui-kanban-for-agents

![tickets-tui showing a four-column ticket board, with two sub-tasks nested under their parent and the selected ticket's details below](docs/images/screenshot.png)

Two small pieces that go together for watching AI-agent ticket boards:

- **`tickets-tui`** — a realtime kanban TUI for `.tickets/` boards (the
  file-based ticket format used by Claude Code's `tickets` skill,
  among others). Mostly read-only — the one exception is appending an
  `INVALID:` alert line to a ticket's own `## Log` when it's out of
  sync with its parent (see [Parent/child tickets](#parentchild-tickets) below).
- **`tui-kanban-reminder`** — a companion Claude Code skill that reminds
  the user, once per session, that they can watch the board live with
  `tickets-tui`, and that writes a short spec/plan summary into a
  ticket's file when one applies, so `tickets-tui` has something to
  show for it.

Neither piece manages tickets itself — both assume something else (such
as the `tickets` skill) is already creating and updating `.tickets/`.

### Using this with a coding agent (Claude Code, Codex, etc.)

Clone this repo, then just ask your coding agent to set up both
pieces, in chat, with a prompt like:

> In this repo, install `tickets-tui` into my local Python environment
> (e.g. `pipx install -e .`, following the Install section of its
> README), then copy or symlink `skill/tui-kanban-reminder/` into your
> own skills directory (Claude Code: `~/.claude/skills/`; Codex,
> Gemini CLI, Copilot CLI: the shared `~/.agents/skills/`). Confirm
> both are installed when done.

Or do it by hand: `tickets-tui` installs into the local Python
environment (see [Install](#install) below) — it's a plain console
script, not a skill, so it works the same regardless of which coding
agent (or none at all) you're using. `tui-kanban-reminder` is copied or
symlinked into the agent's skills directory, which differs by runtime
as above (see [its own section](#tui-kanban-reminder-skill) for the
exact command).

`tui-kanban-reminder` is a companion to the separate `tickets` skill
(the one that actually creates and updates `.tickets/`) — it is **not**
bundled in this repo and must already be installed for the reminder
skill to have anything to act on. Without it, `tickets-tui` still works
on its own against any `.tickets/` board in the right file format.

## tickets-tui

Run it from any project directory that has a `.tickets/` folder and
watch the board update live as tickets are created or move between
`todo` / `doing` / `blocked` / `done`.

The board is 4 columns (one per status), each ticket shown as a card
`TKT-XXX [priority] Title`. Selecting a card opens a detail panel at the
bottom with its description, acceptance criteria, dependencies, and log.
The board re-checks `.tickets/` about once a second — no restart needed
to see changes.

### Install

From this repo:

```bash
pipx install .
```

or, for an editable/dev install:

```bash
pip install --user -e .
```

### Usage

```bash
cd /path/to/some-project   # a directory with a .tickets/ folder
tickets-tui
```

If `.tickets/` doesn't exist yet in the current directory, the board
opens empty and waits — it starts showing tickets as soon as the folder
and its first ticket appear.

### Keybindings

| Key | Action |
|---|---|
| Tab / Shift+Tab | Move focus to the next / previous card |
| Enter | Select the focused card and show its details |
| q | Quit |

The detail panel at the bottom scrolls independently (mouse wheel or
arrow keys, once it has focus) when a ticket's content is taller than
the panel.

### Ticket file format it reads

Each ticket is a markdown file `.tickets/TKT-NNN-slug.md`:

```markdown
---
id: TKT-003
title: Implement authentication
status: doing
priority: high
deps: TKT-001,TKT-002
created: 2026-11-15 16:40
updated: 2026-11-15 16:40
---

## Description
Password hashing, session or JWT, email uniqueness.

## Acceptance criteria
- [x] User can register, log in, log out
- [ ] Passwords stored hashed

## Spec & Plan Summary

**Spec source:** `docs/superpowers/specs/2026-11-15-auth-design.md`

- Session cookies, not JWT, to match the rest of the app.

**Plan:** part of `docs/superpowers/plans/2026-11-15-auth.md`, task 2.

## Log
- 2026-11-15 16:40 started — by Claude
```

`status` must be one of `todo`, `doing`, `blocked`, `done`; `priority`
one of `high`, `med`, `low`. The section between `Acceptance criteria`
and `Log` is optional and its heading can be anything (any wording, any
language — `tickets-tui` finds it by position, not by its exact text,
as long as it isn't itself titled `Description`, `Acceptance criteria`,
or `Log`). When present, `tickets-tui` shows it verbatim, heading and
all, in the detail panel; when absent, nothing is shown for it. Any
tool that writes files in this format under `.tickets/` in the project
root works with `tickets-tui`.

Log lines are free text, shown verbatim — a `— by <actor>` suffix (as
written by the `tickets` skill's `-b` flag, for example) just reads as
part of the line; `tickets-tui` doesn't parse or require it.

### Parent/child tickets

A ticket can declare `parent: TKT-001` in its frontmatter (the
`tickets` skill's `new` command sets this with `-P TKT-001`, and starts
the new ticket at the parent's current status). The rule: a child's
status must always equal its parent's. When that holds, `tickets-tui`
shows the hierarchy clearly:

- The child card sits directly under its parent card, joined to it by a
  tree line (`├──` / `└──`), in whichever status column they both
  currently sit in.
- The parent card shows a `(x/y done)` rollup of its direct children.
- Every child card shows a `↓ TKT-001`-style badge back to its parent,
  whether or not it ends up indented (a parent and child that have
  drifted into different status columns — see next — still each show
  up, just not nested together).

If a child's status ever stops matching its parent's (someone updated
one side and not the other), `tickets-tui` is no longer purely
read-only: on its next refresh it appends an `INVALID: status '...'
differs from parent TKT-001 ('...') — by tickets-tui` line to the
mismatched child's own `## Log`, so whoever (or whatever agent) reads
that ticket next sees the mistake. This is idempotent — it won't
duplicate the alert on every poll, only when the mismatch is new or has
changed — and it's the only thing `tickets-tui` ever writes; it still
never touches frontmatter, deletes anything, or edits any other file.

## tui-kanban-reminder (skill)

A Claude Code skill at [`skill/tui-kanban-reminder/`](skill/tui-kanban-reminder/).
Install it by copying or symlinking that folder into your skills
directory. For Claude Code:

```bash
ln -s "$(pwd)/skill/tui-kanban-reminder" ~/.claude/skills/tui-kanban-reminder
```

For Codex, Gemini CLI, or Copilot CLI, use the shared skills directory
instead:

```bash
ln -s "$(pwd)/skill/tui-kanban-reminder" ~/.agents/skills/tui-kanban-reminder
```

(Or just ask your coding agent to do this for you — see the chat
prompt in [the section above](#using-this-with-a-coding-agent-claude-code-codex-etc).)

It adds two behaviors around ticket work in a session:

1. The first time a ticket is created, listed, started, blocked, or
   closed in a session, it has Claude mention `tickets-tui` once — not
   on every later ticket operation in the same session.
2. When a ticket has no spec/plan summary section yet and its work has
   an associated plan or spec file (`docs/superpowers/plans/*.md`,
   `docs/superpowers/specs/*.md`, or any `*plan*.md` / `*spec*.md`
   nearby), it has Claude write a short summary of that file directly
   into the ticket, in whichever language the conversation is in.

See [`skill/tui-kanban-reminder/SKILL.md`](skill/tui-kanban-reminder/SKILL.md)
for the exact instructions.

## Development

The test suite (`tests/`) is git-ignored and not part of this
published repo, to keep the code a user needs to review before
installing to just what actually runs: `src/tickets_tui/` and
`pyproject.toml`. It was used throughout development (TDD, one test
per behavior) and still runs locally if you're working from a copy of
this repo that has it:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -v
```

The design doc and implementation plan this project was built from
exist locally in `docs/superpowers/` but aren't part of this published
repo (git-ignored, same reasoning as `tests/` above).

## License

MIT — see [LICENSE](LICENSE).
