---
name: tui-kanban-reminder
description: Use when a ticket in a project's .tickets/ board (managed by the "tickets" skill) was just created, listed, started, blocked, or marked done in this session, or when a ticket has no spec/plan summary section yet (any extra "## ..." section between Acceptance criteria and Log) and the ticket's work has an associated plan or spec file (docs/superpowers/plans/*.md, docs/superpowers/specs/*.md, or any *plan*.md / *spec*.md near the tickets). Covers mentioning the tickets-tui live board viewer once per session and writing a spec/plan summary section into the ticket file so tickets-tui can display it.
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

## 2. Ticket lacks a spec/plan summary, and one applies → write it into the ticket

When creating, starting, or otherwise working on a ticket whose file
has no section between `## Acceptance criteria` and `## Log` yet (any
heading other than those two, `## Description`, and `## Questions` counts
as this section, however it's worded), check whether that ticket's work has an
associated plan or spec document: `docs/superpowers/plans/*.md`,
`docs/superpowers/specs/*.md`, or any other `*plan*.md` / `*spec*.md`
near the tickets. If one exists and is relevant, add the section to
the ticket's file, right after `## Acceptance criteria`.
`tickets-tui` reads this section and shows it in the ticket's detail
panel, so it needs to live in the file, not just in chat.

The `tickets` skill's own commands (`new`, `note`, etc.) have no option
for inserting this section — add it with a direct text edit to the
ticket file right after creating or starting it. This is the one case
where editing a ticket file by hand instead of through `tickets.py` is
expected; don't use it for anything else (status changes, logs, etc. —
those still go through `tickets.py`).

The heading, and everything inside the section — the spec-source
label, the bullets, and the plan line — are all written in whatever
language the user is using in this conversation. Don't default to
Indonesian, or to any other fixed language, for any of it; match the
prompter. Unlike this, `## Description`, `## Acceptance criteria`, and
`## Log` stay fixed in English — those are the `tickets` skill's own
headings, not this skill's, and changing them is out of scope here.
`tickets-tui` finds this section by its position, not by its heading
text, so the heading is free to vary; just never reuse `Description`,
`Acceptance criteria`, `Questions`, or `Log` as its heading, since those
four are reserved.

Section format, Indonesian prompter:

```markdown
## Ringkasan spec & plan

**Sumber spec:** `<path to the spec file>`, bagian "<the relevant section's heading>"

- <point from the spec relevant to this ticket>
- <another relevant point — only as many as are needed>

**Plan:** <exactly one of:>
part of `<path to the plan file>`, <which task/step>
Tidak termasuk dalam `<path to the plan file>`; belum ada rencana kerja sendiri.
Belum ada dokumen plan untuk pekerjaan ini.
```

Same structure, English prompter:

```markdown
## Spec & Plan Summary

**Spec source:** `<path to the spec file>`, section "<the relevant section's heading>"

- <point from the spec relevant to this ticket>
- <another relevant point — only as many as are needed>

**Plan:** <exactly one of:>
part of `<path to the plan file>`, <which task/step>
Not covered by `<path to the plan file>`; no work plan of its own yet.
No plan document exists for this work yet.
```

For a prompter in a different language, write both the heading and
those same lines (spec-source label, bullets, plan line) in that
language instead — these two are examples of the pattern, not the only
two languages it applies to.

Omit the spec-source line entirely if no spec file applies to this
ticket (only a plan does) — never write it with an empty or made-up
path. Pick the plan line that matches what actually exists: a plan
file that covers this ticket, a plan file that exists but doesn't
cover it, or no plan file in the project at all — never invent a path
to fit a template that doesn't apply.

Keep it short enough to read at a glance in the TUI's detail panel —
a one-line spec source, a few bullets, one line on the plan.

If the ticket already has a section there (any heading, any language,
as long as it isn't `Description`, `Acceptance criteria`, `Questions`,
or `Log`),
or no relevant plan/spec file exists for its work, do nothing — don't
add a second one, don't add an empty section, and don't mention that
one is missing.

## Quick reference

| Situation | Behavior |
|---|---|
| First `.tickets/` operation this session | Mention `tickets-tui` once |
| Any later `.tickets/` operation, same session | No reminder |
| Ticket has no summary section yet, a plan/spec file applies | Write one (heading + content, in the prompter's language) into the ticket file |
| Ticket already has a summary section there | Leave it alone |
| No plan/spec file applies to the ticket's work | Do nothing, don't mention its absence |
