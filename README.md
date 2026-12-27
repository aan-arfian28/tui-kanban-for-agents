# tui-kanban-for-agents

## The problem

A coding agent often starts a task with a good plan, either one it
suggested or one you gave it. Then the session gets long:

- **The agent loses the plan.** Halfway through, or after several
  follow-up prompts, it skips steps, does them out of order, or forgets
  that the plan existed.
- **You lose track of progress.** What is done, what is in progress, and
  what is left is scattered across a long chat, so you have to scroll
  back or ask the agent.

This project moves the plan out of the chat and into ticket files in your
project. The agent has a list to return to after every detour, even in a
new session, and you can watch the progress on a live board:

![tickets-tui showing a four-column ticket board, with sub-tasks nested under their parent, one marked done and one selected and expanded, and the selected ticket's details below](docs/images/screenshot.png)

Three small pieces that go together for running and watching AI-agent
ticket boards:

- **`tickets`** — a skill that has your coding agent plan and track its
  work as markdown tickets in `.tickets/`.
- **`tickets-tui`** — a realtime kanban TUI for `.tickets/` boards (the
  file-based ticket format the `tickets` skill writes). Mostly
  read-only — the one exception is appending an `INVALID:` alert line
  to a ticket's own `## Log` when it's out of sync with its parent (see
  [Parent/child tickets](#parentchild-tickets) below).
- **`tui-kanban-reminder`** — a companion skill that reminds
  the user, once per session, that they can watch the board live with
  `tickets-tui`, and that writes a short spec/plan summary into a
  ticket's file when one applies, so `tickets-tui` has something to
  show for it.

`tickets` creates and updates the tickets; the other two build on what it
writes.

### Using this with a coding agent (Claude Code, Codex, etc.)

Clone this repo somewhere permanent, then just ask your coding agent to
set up all three pieces, in chat, with a prompt like:

> In this repo, install `tickets-tui` into my local Python environment
> (e.g. `pipx install -e .`, following the Install section of its
> README), then copy or symlink both `skill/tickets/` and
> `skill/tui-kanban-reminder/` into your own skills directory (Claude
> Code: `~/.claude/skills/`; Codex, Gemini CLI, Copilot CLI: the shared
> `~/.agents/skills/`). Finally, append the rule from the README's "Use
> tickets in every session" section to your global instructions file,
> keeping what is already there and skipping it if the rule is already
> present. Show me what you changed and confirm everything is installed.

Or do it by hand: `tickets-tui` installs into the local Python
environment (see [Install](#install) below) — it's a plain console
script, not a skill, so it works the same regardless of which coding
agent (or none at all) you're using. The two skills are copied or
symlinked into the agent's skills directory, which differs by runtime
as above (see [Installing the skills](#installing-the-skills) for the
exact commands), and a short rule in the agent's global instructions
makes it [use tickets in every session](#use-tickets-in-every-session).
Start a new agent session afterwards so it picks everything up.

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
| Enter, or click | Select the card and show its details; a child card also expands |
| Space, or click `▸` / `▾` | Show or hide a parent's children |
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
the new ticket at the parent's current status). The rules:

- A child can be `done` before its parent.
- A parent can only be `done` once all of its children are; `tickets.py`
  refuses to close it before that.
- Otherwise, a child's status must equal its parent's.

`tickets-tui` shows the hierarchy like this:

- Children sit directly under their parent card, joined to it by a tree
  line (`├──` / `└──`). Each shows only its priority and title until you
  select it, which expands it into a full card.
- A finished child stays under its open parent, dimmed and marked `✓`,
  and counts towards the parent's column rather than DONE. It moves to
  DONE together with the parent.
- The parent card shows a `(x/y done)` count of its direct children.
  Click it, or press Space with the card focused, to hide (`▸`) or show
  (`▾`) them, in any column.
- Children start out visible, and stay hidden once you hide them. Under
  a `done` parent it is the other way round: they start out hidden, and
  hide again when you select any other ticket.
- A child that breaks the rules above gets a card of its own in its own
  status column, with a `↓ TKT-001` badge naming its parent. So does a
  child of a child, since nesting is one level deep.

If a child's status breaks those rules (someone updated one side and not
the other), `tickets-tui` is no longer purely read-only: on its next
refresh it appends an `INVALID: status '...' differs from parent TKT-001
('...') — by tickets-tui` line to the mismatched child's own `## Log`,
so whoever (or whatever agent) reads that ticket next sees the mistake.
This is idempotent — it won't
duplicate the alert on every poll, only when the mismatch is new or has
changed — and it's the only thing `tickets-tui` ever writes; it still
never touches frontmatter, deletes anything, or edits any other file.

## Installing the skills

Copy or symlink both folders into your skills directory. For Claude
Code:

```bash
mkdir -p ~/.claude/skills
ln -s "$(pwd)/skill/tickets" ~/.claude/skills/tickets
ln -s "$(pwd)/skill/tui-kanban-reminder" ~/.claude/skills/tui-kanban-reminder
```

For Codex, Gemini CLI, or Copilot CLI, use the shared skills directory
instead:

```bash
mkdir -p ~/.agents/skills
ln -s "$(pwd)/skill/tickets" ~/.agents/skills/tickets
ln -s "$(pwd)/skill/tui-kanban-reminder" ~/.agents/skills/tui-kanban-reminder
```

(Or just ask your coding agent to do this for you — see the chat
prompt in [the section above](#using-this-with-a-coding-agent-claude-code-codex-etc).)

## Use tickets in every session

Installing a skill only makes it available: the agent still decides when
to use it, and may skip it if you don't mention tickets. To make it the
default, add this rule to your agent's global instructions file, which
is loaded in every session and every project:

```markdown
# Tickets
- Before work that changes files or takes more than one step, use the `tickets` skill: check `list`, create a ticket if none fits, then `start` it.
- Update the ticket as you work, and mark it `done` only after verifying the result.
- Skip tickets for questions and trivial edits.
```

| Agent | Global instructions file |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| Gemini CLI | `~/.gemini/GEMINI.md` |
| Copilot CLI | `~/.copilot/copilot-instructions.md` |

Create the file if it doesn't exist, and add to it rather than replacing
it if it does. To use tickets in one project only, put the rule in that
project's own instructions file instead (`CLAUDE.md`, `AGENTS.md`, or
`GEMINI.md` in its root).

This is an instruction, not a hard guarantee: an agent can still miss it
now and then. If it does, just tell it to use tickets.

## tickets (skill)

Has the agent break work into tickets, claim one, log progress, and
close it once its acceptance criteria are verified. It does this through
[`skill/tickets/scripts/tickets.py`](skill/tickets/scripts/tickets.py), a
single Python script with no dependencies outside the standard library.
You can also run it yourself from a project root:

```bash
python3 ~/.claude/skills/tickets/scripts/tickets.py new "Add login form" -p high -a "Form validates input"
python3 ~/.claude/skills/tickets/scripts/tickets.py start TKT-001
```

In a git repo, creating a ticket adds `.tickets/` to
`.git/info/exclude`, so tickets stay out of your commits by default.

See [`skill/tickets/SKILL.md`](skill/tickets/SKILL.md) for all commands
and the workflow the agent follows.

## tui-kanban-reminder (skill)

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
installing to just what actually runs: `src/tickets_tui/`, `skill/`, and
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
