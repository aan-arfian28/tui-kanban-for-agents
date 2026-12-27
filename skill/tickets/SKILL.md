---
name: tickets
description: Manage a file-based to-do ticket board (.tickets/) in the current project so AI agents can plan, claim, work, and close tasks. Use when the user asks to create/list/pick/update tickets or todos, break work into tasks, "what's next", or when starting multi-step work that should be tracked across sessions.
---

# Tickets (to-do for AI agents)

Tickets are markdown files in `.tickets/` at the project root (created on first use). They persist across sessions, so any agent can pick up where another stopped. Use the bundled script instead of editing files by hand for status changes.

Script: `python3 <skill-dir>/scripts/tickets.py <command>` (run from the project root; it finds `.tickets/` there). On Windows, if `python3` isn't found, use `py` or `python` instead.

## Commands

| Command | Purpose |
|---|---|
| `new "Title" [-p high\|med\|low] [-d "description"] [-a "criterion" ...] [--deps TKT-001,TKT-002] [-P TKT-001]` | Create ticket (`-P` makes it a child; it starts at the parent's current status) |
| `list [--status todo\|doing\|blocked\|done\|all\|archived]` | Board overview (default: not done) |
| `next` | Highest-priority `todo` ticket whose deps are all done |
| `show TKT-001` | Print full ticket |
| `start TKT-001 [-b "actor"]` | todo → doing |
| `block TKT-001 "reason" [-b "actor"]` | → blocked, appends reason |
| `check TKT-001 1 2 [--undo]` | Tick (or untick) acceptance criteria by number |
| `done TKT-001 ["summary"] [-b "actor"] [--force]` | → done, appends summary; refused while criteria are unchecked |
| `note TKT-001 "text" [-b "actor"]` | Append a progress note |
| `archive [TKT-001 ...]` | Move done tickets (all, or the ones named) to `.tickets/archive/`; children move with their parent |
| `ask TKT-001 "question" [-b "actor"]` | Record a question for the user; the ticket gets a `?` on the board |
| `answer TKT-001 1 "text" [-b "actor"]` | Record the answer to question 1 |

Add `--json` to `list`, `next`, or `show` for output meant for scripts.

## Workflow for an agent

1. `list` to see the board; `next` to choose work. If the user gave a goal with no tickets, break it into small tickets first (each finishable in one sitting, with checkable acceptance criteria).
2. `start <id>` before touching code. Only one ticket `doing` at a time unless the user says otherwise.
3. Work; `note` meaningful decisions or findings.
4. Verify every acceptance criterion (run tests/commands) and `check` it off as you do, then `done`. Put what was changed and how it was verified in the summary.
5. If stuck on something only the user can resolve, `block` with a specific reason and move to `next`.

## Questions for the user

Use `ask` when the user has to decide something and isn't there to answer
right away, so the question isn't lost in the chat. If you can't continue
without the answer, `block` the ticket too. When the user answers in
chat, record it with `answer`, with `-b` naming the user. Before you
continue a ticket, `show` it and look for new answers.

## Sub-tasks (`-P`/`--parent`)

If a ticket turns out bigger than expected mid-work, split it into
child tickets instead of silently growing its scope: `new "Sub-task"
-P TKT-001`.

- Mark each child `done` as soon as it is finished and verified, even
  while its parent is still open.
- Mark the parent `done` only after every child is `done`. The script
  refuses otherwise and lists the open children: finish those first,
  and don't edit the file by hand to get around it.
- Otherwise a child's status must equal its parent's: when you `start`
  or `block` the parent, do the same to every child that isn't `done`,
  and the other way round.

If they ever do drift out of sync, `tickets-tui` notices on its next
refresh and appends an `INVALID:` line to the out-of-sync child's own
`## Log` — read that ticket's log if one of your edits produced a
mismatch you didn't expect.

## Rules

- Always pass `-b "<your name>"` (e.g. `-b "Claude"`, `-b "Codex"`) on
  `start`/`block`/`done`/`note` so the log shows who did what — a
  viewer like `tickets-tui` displays it verbatim. Leave it off only
  when a human is running the command themselves from their own
  shell, not through an agent. For Claude and Codex the script adds the
  session id by itself, so don't write one. When you record something the
  user said or decided, pass `-b "User"`.
- Only `check` a criterion you actually verified. Use `done --force` only when the user agrees to drop the unchecked ones; it is recorded in the log.
- Don't delete tickets; close or note them. `archive` finished ones only when the user asks to clear the board.
- Keep titles imperative and short ("Add login rate limit"). Put detail in description.
- Don't invent scope: new discovered work becomes a new ticket, not an expansion of the current one.
- In a git repo, `new` automatically adds `.tickets/` to `.git/info/exclude` (local-only; `.gitignore` is never touched). Don't edit `.gitignore` for it. If the user wants tickets committed, tell them to remove that line from `.git/info/exclude`.
