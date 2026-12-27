"""Commands that read or apply the live desktop cursor."""
import ast
import subprocess

SCHEMA = "org.gnome.desktop.interface"


def command(*args):
    return subprocess.run(args, capture_output=True, check=True, text=True, timeout=10).stdout.strip()


def current():
    name = ast.literal_eval(command("gsettings", "get", SCHEMA, "cursor-theme"))
    size = int(command("gsettings", "get", SCHEMA, "cursor-size"))
    return name, size


def activate(name, size):
    result = command("hyprctl", "setcursor", name or "default", str(size))
    if result.lower() != "ok":
        raise RuntimeError("Hyprland rejected the cursor")
    command("gsettings", "set", SCHEMA, "cursor-theme", repr(name))
    command("gsettings", "set", SCHEMA, "cursor-size", str(size))
