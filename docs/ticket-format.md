# Ticket file format

Each ticket is a markdown file named `.tickets/TKT-NNN-slug.md` in the project root. Any tool that writes this format works with `tickets-tui`.

```markdown
---
id: TKT-003
title: Implement authentication
status: doing
priority: high
deps: TKT-001,TKT-002
parent:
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

Archived tickets live in `.tickets/archive/`. The board hides them and treats them as done.

## Fields

| Field | Value |
|---|---|
| `status` | `todo`, `doing`, `blocked`, or `done` |
| `priority` | `high`, `med`, or `low` |
| `deps` | Tickets that must be done first, separated by commas |
| `parent` | The parent ticket's id, for a sub-task |
| `session` | Optional. The full id of the agent session that last worked on the ticket |

## Sections

- **Spec & Plan Summary** is optional. Its heading can be in any wording or language, as long as it isn't `Description`, `Acceptance criteria`, `Questions`, or `Log`.
- **Questions** is optional and comes right before `Log`. Each line is `- Q1: question` or `- A1: answer`; a question without an answer of the same number is open.
- **Log** lines are free text, shown as they are. The `tickets` skill adds `— by <name>` to show who did what, with a short session id for Claude and Codex: `— by Claude (c6f7d1fe)`.

## Parent and child statuses

- A child can be `done` before its parent.
- A parent can only be `done` once all of its children are. `tickets.py` refuses to close it before that.
- Otherwise, a child's status must equal its parent's. A new child starts at its parent's current status.

If a file breaks these rules, `tickets-tui` adds one line to the child's log, and adds another only if the statuses change again:

```
INVALID: status 'todo' differs from parent TKT-001 ('doing') — by tickets-tui
```

This is the only thing `tickets-tui` ever writes.

## How the board shows sub-tasks

- A finished child stays under its open parent and counts towards the parent's column. It moves to DONE together with the parent.
- Sub-tasks start out visible, except under a `done` parent.
- A child with a conflicting status gets its own card in its own column, with a `↓ TKT-001` badge naming its parent. So does a child of a child, because nesting is one level deep.
