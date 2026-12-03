# tickets-tui

A read-only, realtime kanban TUI for `.tickets/` boards created by the
`tickets` Claude Code skill. Run it from any project directory that has a
`.tickets/` folder and watch the board update live as tickets are created
or move between `todo` / `doing` / `blocked` / `done`.

## Install

From this directory:

```bash
pipx install .
```

or, for an editable/dev install:

```bash
pip install --user -e .
```

## Usage

```bash
cd /path/to/some-project   # a directory with a .tickets/ folder
tickets-tui
```

If `.tickets/` doesn't exist yet in the current directory, the board opens
empty and waits — it starts showing tickets as soon as the folder and its
first ticket appear.

## Keybindings

| Key | Action |
|---|---|
| Arrow keys | Move between cards within a column |
| Tab / Shift+Tab | Move focus between columns |
| Enter | Select a card and show its details |
| q | Quit |

tickets-tui is **read-only**: it never creates, edits, or deletes anything
under `.tickets/`. To change a ticket's status, use the `tickets` skill's
own `tickets.py` script.
