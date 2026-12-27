# tui-kanban-for-agents

> **The problem:** in long sessions, coding agents can lose track of the
> plan, and you can lose track of their progress. This project keeps the
> plan in ticket files the agent can return to, even in a new session,
> and shows the progress on a live board.

![tickets-tui updating live: an agent finishes sub-tasks and closes their parent, starts the next ticket and splits it into sub-tasks, and the finished sub-tasks are shown and hidden](docs/images/demo.gif)

## Setup

You need Python 3.9+, git, and [pipx](https://pipx.pypa.io/) or [uv](https://docs.astral.sh/uv/).

Open your coding agent in the project where you want to use tickets, and paste this:

> Clone https://github.com/aan-arfian28/tui-kanban-for-agents to
> `~/tui-kanban-for-agents` if it isn't there yet, then read
> `skill/tickets-setup/SKILL.md` in it and follow it for this project.

Your agent installs everything, asks whether to commit after each finished ticket, and adds a short rule so it uses tickets in this project. **Nothing else to install.** Start a new session, and keep the cloned folder, because the install links to it.

For another project, open your agent there and say "run tickets-setup".

Works with Claude Code, Codex, Gemini CLI, and Copilot CLI.

> **On Windows?** It is written to work there, but nobody has tested it yet. [WSL](https://learn.microsoft.com/windows/wsl/) is the safer choice for now. If you try it natively, please [report how it went](https://github.com/aan-arfian28/tui-kanban-for-agents/issues).

<details>
<summary>Install by hand instead</summary>

Only if you didn't use the prompt above. For everything, follow the steps in [`tickets-setup`](skill/tickets-setup/SKILL.md) yourself. For just the viewer, clone this repo and run this in it:

```bash
pipx install -e .    # editable, so you can mod it yourself!!
```

`pip install --user -e .` does the same, but many Linux distros block it with an `externally-managed-environment` error. Leave out `-e` for a copy that doesn't depend on the cloned folder.

</details>

## Usage

1. Give your agent work as usual. It splits the work into tickets and updates them as it goes. If it forgets, tell it to use tickets.
2. In a second terminal, open the board from the same project folder:

```bash
tickets-tui
```

The board updates by itself about once a second.

| Key | Action |
|---|---|
| Tab / Shift+Tab | Next / previous card |
| Enter, or click | Show the ticket's details |
| Space, or click `▸` / `▾` | Show or hide sub-tasks |
| / | Filter by id or title; Enter keeps the filter, Esc clears it |
| Drag with the mouse | Copy the selected text |
| n | Turn alerts off or on |
| q | Quit |

### Sub-tasks

When a ticket turns out bigger than expected, the agent can split it into child tickets. They appear under their parent, finished ones are marked `✓`, and the parent shows a count such as `(1/3 done)`. A parent can't be closed until all of its children are done.

### Alerts

While the board is open, every change pops up in the corner for 5 seconds: blue for done, yellow for a question or a forced close, red for blocked, invalid, or deleted, green for the rest. Click one to close it.

When a ticket that isn't a sub-task becomes done or blocked, you also get a desktop notification (Linux with `notify-send`, macOS, and Windows).

### Questions

Your agent can leave a question in a ticket when you're away. The card gets a `?`, and the question shows in the details. Answer in chat, and the agent records it in the ticket.

### Dependencies

If a ticket in TODO depends on others, its card says `waits for TKT-002` until they are done, then `ready`.

### Acceptance criteria

Each ticket lists what must be true before it counts as done. The agent ticks these off as it verifies them, and can't close the ticket while any are left, unless you agree to force it.

## What's inside

| Part | What it does |
|---|---|
| `tickets-tui` | The live board |
| [`tickets`](skill/tickets/SKILL.md) skill | Has your agent plan, update, and close tickets |
| [`tui-kanban-reminder`](skill/tui-kanban-reminder/SKILL.md) skill | Mentions the board once per session, and adds a short spec or plan summary to tickets |
| [`tickets-setup`](skill/tickets-setup/SKILL.md) skill | Installs all of this and turns it on per project |

Good to know:

- Each log entry says which agent wrote it. For Claude Code and Codex it includes the session, and the details panel shows the full id, so you can reopen it with `claude --resume <id>` or `codex resume <id>`.
- Tickets are plain markdown files in `.tickets/`. In a git repo they stay out of your commits by default.
- The board only reads them, with one exception: if a child and its parent have conflicting statuses, it adds a warning to the child's log so your agent notices.
- When DONE gets long, ask your agent to archive finished tickets. They move to `.tickets/archive/`, nothing is deleted.
- Scripts can read tickets with `tickets.py list`, `next`, or `show` and `--json`.
- Other tools can write tickets too. See the [ticket file format](docs/ticket-format.md).

## Development

The code to review before installing is small: `src/tickets_tui/`, `skill/`, and `pyproject.toml`. The tests and design notes are kept out of this repo so there is less to read.

## License

MIT, see [LICENSE](LICENSE).
