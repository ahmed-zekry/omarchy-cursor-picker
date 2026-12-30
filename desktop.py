"""Commands that read or apply the live desktop cursor."""
import ast
import os
import shutil
import subprocess

import library as lib

SCHEMA = "org.gnome.desktop.interface"


def command(*args):
    return subprocess.run(args, capture_output=True, check=True, text=True, timeout=10).stdout.strip()


def current():
    name = ast.literal_eval(command("gsettings", "get", SCHEMA, "cursor-theme"))
    size = int(command("gsettings", "get", SCHEMA, "cursor-size"))
    return name, size


def pointer_file(name):
    """The Xcursor file of a theme's arrow, wherever the theme is installed."""
    for base in lib.ICONS:
        path = base / name / "cursors" / "left_ptr"
        if path.is_file():
            return path
    return None


def session_environment(name, size):
    """The Lua that gives Hyprland's own environment the cursor. Applications it starts inherit these."""
    return "; ".join(f'hl.env("{prefix}_{key}", "{value}")'
                     for prefix in ("XCURSOR", "HYPRCURSOR") for key, value in (("THEME", name), ("SIZE", size)))


def follow_x11(name, size):
    """Bring the parts of the session that `hyprctl setcursor` leaves stale up to date. Best effort.

    XWayland keeps the default cursor it was given at login and shows it wherever
    an X11 window sets none of its own. Hyprland keeps the cursor variables it
    read at login and hands them to the applications it starts.
    """
    if not isinstance(name, str) or not lib.NAME.fullmatch(name) or not isinstance(size, int) or not 1 <= size <= 256:
        return
    quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False)
    try:
        subprocess.run(["hyprctl", "eval", session_environment(name, size)], **quiet)
    except (OSError, subprocess.SubprocessError):
        pass
    pointer = pointer_file(name)
    if pointer and os.getenv("DISPLAY") and shutil.which("xsetroot"):
        try:
            subprocess.run(["xsetroot", "-xcf", str(pointer), str(size)], **quiet)
        except (OSError, subprocess.SubprocessError):
            pass


def activate(name, size):
    result = command("hyprctl", "setcursor", name or "default", str(size))
    if result.lower() != "ok":
        raise RuntimeError("Hyprland rejected the cursor")
    command("gsettings", "set", SCHEMA, "cursor-theme", repr(name))
    command("gsettings", "set", SCHEMA, "cursor-size", str(size))
    follow_x11(name, size)
