"""Copy through the system's clipboard tool, for terminals that ignore copy requests from apps."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys


def commands() -> list[list[str]]:
    found = []
    if sys.platform == "darwin":
        found.append(["pbcopy"])
    elif sys.platform.startswith("linux"):
        if os.environ.get("DISPLAY"):
            found += [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
        if os.environ.get("WAYLAND_DISPLAY"):
            # On GNOME, wl-copy may take the focus for a moment, which makes the terminal blink.
            gnome = "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
            found.insert(len(found) if gnome else 0, ["wl-copy"])
    return [command for command in found if shutil.which(command[0])]


def copy_with_tool(text: str) -> bool:
    env = {**os.environ, "LC_CTYPE": "UTF-8"} if sys.platform == "darwin" else None
    for command in commands():
        try:
            subprocess.run(
                command,
                input=text.encode("utf-8", "replace"),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                timeout=3,
                check=True,
            )
            return True
        except (OSError, subprocess.SubprocessError):
            continue
    return False
