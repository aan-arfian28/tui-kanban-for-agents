---
name: tui-kanban-reminder
description: Use when a ticket in a project's .tickets/ board (managed by the "tickets" skill) was just created, listed, started, blocked, or marked done in this session, or when the ticket work at hand has an associated plan or spec file (docs/superpowers/plans/*.md, docs/superpowers/specs/*.md, or any *plan*.md / *spec*.md near the tickets). Covers mentioning the tickets-tui live board viewer once per session and summarizing a relevant plan/spec before reporting on tickets.
---

# TUI Kanban Reminder

Companion to the `tickets` skill (the one that manages `.tickets/` — creating,
listing, starting, blocking, and closing file-based tickets). This skill
does not manage tickets itself. It adds two small behaviors around that
work, each triggered by an observable condition below.

## 1. First ticket operation this session → mention tickets-tui once

The first time in a session you create, list, start, block, or close a
ticket in `.tickets/`, add one line telling the user they can watch the
board update live in a terminal with `tickets-tui` (install from
https://github.com/aan-arfian28/tui-kanban-for-agents, run from the
project root — same `.tickets/` resolution rule as the `tickets` skill).

After that first mention in the conversation, stop mentioning it. Every
later ticket operation in the same session gets no reminder — the user
has already heard it once.

## 2. Ticket work has a plan/spec file → summarize it first

Before reporting on tickets (listing the board, picking the next one,
starting work on one), check whether the project has a plan or spec
document tied to that work: `docs/superpowers/plans/*.md`,
`docs/superpowers/specs/*.md`, or any other `*plan*.md` / `*spec*.md`
near the tickets. If one exists and is relevant to the ticket(s) at
hand, give a short summary (2-4 sentences: what it's building, the
chosen approach, anything the ticket work should stay consistent with)
before or alongside the ticket report, so the user has context without
opening the file.

If no such file exists for the current work, say nothing about it —
don't mention that one is missing.

## Quick reference

| Situation | Behavior |
|---|---|
| First `.tickets/` operation this session | Mention `tickets-tui` once |
| Any later `.tickets/` operation, same session | No reminder |
| A plan/spec file exists for the ticket work | Summarize it briefly first |
| No plan/spec file for the ticket work | Say nothing about it |
