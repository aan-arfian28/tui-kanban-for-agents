---
name: tickets-setup
description: Use when the user asks to set up, install, update, repair, or check tickets, tickets-tui, or the tickets skills, or wants their coding agent to always use tickets in a project or commit after each finished ticket.
---

# Tickets Setup

Sets up a project to use the tui-kanban-for-agents repo. The
`tickets-tui` viewer and the skills are installed once per machine; the
rule that makes the agent use tickets by default is added per project.
Every step checks first and changes only what is missing, so it is safe
to run in another project, or again to update or repair a setup.

`<repo>` below is the clone this file is in: two folders above this
skill's folder, after resolving symlinks. If this skill was copied out of
the repo, ask the user where their clone is. The clone has to stay where
it is, because the setup links to it.

If the user asked to update, run `git -C <repo> pull --ff-only` first.

## 1. Ask the user

Unless they already said: should you commit automatically after each
finished ticket? Never assume yes. It does not include pushing.

The project to set up is the current one. Only if you are running in
`<repo>` itself, also ask which project they mean.

## 2. Install the viewer

Check that `python3 --version` is 3.9 or newer (on Windows, try `py` and
`python` too, and use whichever works from here on). If there is no `python3`,
stop and tell the user: the `tickets` skill needs it too. If it is older,
suggest `uv tool install -e <repo>`, which can download a newer Python
for the viewer without changing the system's.

Skip if `command -v tickets-tui` finds it. Otherwise:

```bash
pipx install -e <repo>    # or: uv tool install -e <repo>
```

If neither tool is installed, ask before installing one. If the command
still isn't found afterwards, its folder is missing from `PATH`: tell the
user to run `pipx ensurepath` (or `uv tool update-shell`) and open a new
terminal.

## 3. Link the skills

Link `tickets`, `tui-kanban-reminder`, and `tickets-setup` into your
skills directory: `~/.claude/skills` for Claude Code, `~/.agents/skills`
for Codex, Gemini CLI, and Copilot CLI.

```bash
mkdir -p <skills-dir>
ln -s <repo>/skill/<name> <skills-dir>/<name>
```

On Windows, use a junction, which needs no special rights:

```powershell
New-Item -ItemType Directory -Force <skills-dir>
New-Item -ItemType Junction -Path <skills-dir>\<name> -Target <repo>\skill\<name>
```

If `<skills-dir>/<name>` already exists and isn't a link to this repo,
show the user what it is and ask before replacing it.

## 4. Add the rule

An installed skill is only available; this rule makes using it the
default. Add it to the instructions file in the project's root:

| Agent | File |
|---|---|
| Claude Code | `CLAUDE.md` |
| Codex, Copilot CLI | `AGENTS.md` |
| Gemini CLI | `GEMINI.md` |

Don't add it to the agent's global instructions file. If the rule is
already there, it covers this project too: skip this step and say so.

```markdown
# Tickets
- Before work that changes files or takes more than one step, use the `tickets` skill: check `list`, create a ticket if none fits, then `start` it.
- Update the ticket as you work, and mark it `done` only after verifying the result.
- Skip tickets for questions and trivial edits.
```

Only if the user said yes to commits, add this line to the same list:

```markdown
- In a git repo, once a ticket is verified: commit only the files changed for that ticket, then mark it `done` with the commit hash in the summary. Don't push unless asked.
```

Read the file first and append to it; create it if it doesn't exist. If
it already has a tickets rule, in any wording or language, edit that one
instead of adding a second. If git tracks the file, tell the user that
committing it applies the rule to everyone on the project.

## 5. Check and report

Run `command -v tickets-tui`, list the three links, and show the user the
rule as it now stands. Say what you changed and what was already in
place. Then tell them to start a new session, because skills and
instructions are loaded when a session starts, and to run `tickets-tui`
in the project folder to watch the board.
