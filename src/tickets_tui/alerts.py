"""Alerts for board changes: in the app for everything, on the desktop for the big ones."""

from __future__ import annotations

import html
import os
import re
import subprocess
import sys
import threading
from dataclasses import dataclass, replace

from textual.containers import Vertical
from textual.content import Content
from textual.events import Click, MouseDown
from textual.widgets import Static

from tickets_tui.parser import Ticket

SECONDS = 5
MAX_AT_ONCE = 5
IMPORTANCE = {"bad": 0, "warn": 1, "done": 2, "info": 3}
STATUS_WORDS = {
    "todo": ("info", "moved back to todo"),
    "doing": ("info", "started"),
    "blocked": ("bad", "blocked"),
    "done": ("done", "done"),
}
LOG_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} (?:(?:DONE|BLOCKED|INVALID):\s*)?")


# Windows PowerShell can show toasts without extra packages. The text comes from the
# environment, never from the script, so it can't run as code.
WINDOWS_TOAST = r"""
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent('ToastText02')
$text = $xml.GetElementsByTagName('text')
$null = $text.Item(0).AppendChild($xml.CreateTextNode($env:TICKETS_TUI_TITLE))
$null = $text.Item(1).AppendChild($xml.CreateTextNode($env:TICKETS_TUI_BODY))
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show($toast)
"""


@dataclass
class Change:
    level: str  # "info", "done", "warn" or "bad"
    title: str
    body: str = ""
    desktop: bool = False


def _describe(old: Ticket, new: Ticket) -> Change:
    new_log = new.log[len(old.log):]
    note = LOG_PREFIX_RE.sub("", new_log[-1]) if new_log else ""
    level, what = "info", "updated"

    invalid = [line for line in new_log if " INVALID: " in line]
    asked = [q for q in new.questions if q.startswith("Q") and q not in old.questions]
    if invalid:
        level, what, note = "bad", "is invalid", LOG_PREFIX_RE.sub("", invalid[-1])
    elif new.status != old.status:
        level, what = STATUS_WORDS[new.status]
        if new.status == "done" and "(forced, unchecked:" in note:
            level = "warn"
        if note.split(" — by ")[0] == "started":
            note = ""
    elif asked:
        level, what, note = "warn", "has a question", asked[-1].split(": ", 1)[-1]
    elif new.questions != old.questions:
        what = "has an answer"
    elif not note and new.acceptance_criteria != old.acceptance_criteria:
        met = sum(checked for _, checked in new.acceptance_criteria)
        note = f"{met}/{len(new.acceptance_criteria)} criteria met"

    return Change(
        level,
        f"{new.id} {what}",
        "\n".join(filter(None, [new.title, note])),
        desktop=not new.parent and new.status != old.status and new.status in ("done", "blocked"),
    )


def find_changes(old: dict[str, Ticket], new: dict[str, Ticket], archived: set[str]) -> list[Change]:
    changes = []
    for tid in sorted(old.keys() | new.keys()):
        if tid not in old:
            ticket = new[tid]
            if ticket.status in ("done", "blocked"):  # created and finished between two looks
                changes.append(_describe(replace(ticket, status="todo", log=[]), ticket))
            else:
                changes.append(Change("info", f"{tid} created", ticket.title))
        elif tid not in new:
            level, what = ("info", "archived") if tid in archived else ("bad", "removed")
            changes.append(Change(level, f"{tid} {what}", old[tid].title))
        elif old[tid] != new[tid]:
            changes.append(_describe(old[tid], new[tid]))
    return changes


def summarise(changes: list[Change]) -> list[Change]:
    """Keep the most important changes when many happen at once."""
    if len(changes) <= MAX_AT_ONCE:
        return changes
    keep = sorted(changes, key=lambda c: IMPORTANCE[c.level])[:MAX_AT_ONCE]
    rest = Change("info", f"{len(changes) - MAX_AT_ONCE} more changes")
    return [rest] + [c for c in changes if any(c is k for k in keep)]


def desktop_command(title: str, body: str) -> list[str] | None:
    if sys.platform.startswith("linux"):
        return ["notify-send", "--app-name=tickets-tui", "--", title, html.escape(body, quote=False)]
    if sys.platform == "darwin":
        script = ["on run argv", "display notification (item 2 of argv) with title (item 1 of argv)", "end run"]
        return ["osascript", *(part for line in script for part in ("-e", line)), title, body]
    if sys.platform == "win32":
        return ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", WINDOWS_TOAST]
    return None


def send_desktop(title: str, body: str) -> None:
    command = desktop_command(title, body)
    if command is None:
        return

    def send() -> None:
        try:
            subprocess.run(
                command,
                timeout=15,
                env={**os.environ, "TICKETS_TUI_TITLE": title, "TICKETS_TUI_BODY": body},
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, ValueError, subprocess.SubprocessError):
            pass  # no notification service: the alert in the app is enough

    threading.Thread(target=send, daemon=True).start()


class Alert(Static):
    COMPONENT_CLASSES = {"alert--title"}

    def __init__(self, change: Change) -> None:
        self.change = change
        self._pressed_at = None
        super().__init__(classes=change.level)

    def render(self) -> Content:
        title = Content.assemble((self.change.title, self.get_visual_style("alert--title")))
        return Content("\n").join([title, Content(self.change.body)]) if self.change.body else title

    def on_mount(self) -> None:
        self.set_timer(SECONDS, self.remove)

    def on_mouse_down(self, event: MouseDown) -> None:
        self._pressed_at = event.screen_offset

    def on_click(self, event: Click) -> None:
        if event.screen_offset == self._pressed_at:  # a drag selects text instead
            self.remove()


class AlertStack(Vertical):
    def push(self, change: Change) -> None:
        self.mount(Alert(change), before=0 if self.children else None)
