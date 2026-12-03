# tickets-tui

A read-only, realtime kanban TUI for `.tickets/` boards created by the
`tickets` Claude Code skill. Run it from any project directory that has a
`.tickets/` folder and watch the board update live as tickets are created
or move between `todo` / `doing` / `blocked` / `done`.

The board is 4 columns (one per status), each ticket shown as a card
`TKT-XXX [priority] Title`. Selecting a card opens a detail panel at the
bottom with its description, acceptance criteria, dependencies, and log.
The board re-checks `.tickets/` about once a second — no restart needed to
see changes.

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
| Tab / Shift+Tab | Move focus to the next / previous card |
| Enter | Select the focused card and show its details |
| q | Quit |

The detail panel at the bottom scrolls independently (mouse wheel or
arrow keys, once it has focus) when a ticket's content is taller than
the panel.

tickets-tui is **read-only**: it never creates, edits, or deletes anything
under `.tickets/`. To change a ticket's status, use the `tickets` skill's
own `tickets.py` script.
