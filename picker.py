"""Cursor Studio commands. Nothing from the UI goes through a shell."""
import ast
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as lib

PLUGIN = "io.github.ahmed-zekry.cursor-picker"
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
START = CONFIG / "hypr/autostart.lua"
MENU = CONFIG / "omarchy/extensions/omarchy-menu.jsonc"
STATE = lib.DATA / PLUGIN
SNAPSHOT = STATE / "before.json"
SCHEMA = "org.gnome.desktop.interface"
BEGIN, END = "-- BEGIN cursor-picker", "-- END cursor-picker"
MENU_KEY = "appearance.ahmed-zekry-cursor-picker"
MENU_ROW = json.dumps(MENU_KEY) + ": " + json.dumps({
    "label": "Cursor Studio", "icon": "󰇀", "description": "Mouse pointer themes and sizes",
    "action": f"omarchy-shell shell summon {PLUGIN} '{{}}'"
}, ensure_ascii=False) + ","
LEGACY_MENU_ROW = MENU_ROW.replace('"label": "Cursor Studio"', '"label": "Cursor Picker"', 1)


def command(*args):
    return subprocess.run(args, capture_output=True, check=True, text=True, timeout=10).stdout.strip()


def atomic(path, text):
    if path.is_symlink():
        raise ValueError("Refusing to replace a symlink")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / "new"
        new.write_text(text)
        new.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o600)
        new.replace(path)


def menu(add):
    raw = MENU.read_text() if MENU.exists() else "{}\n"
    line = "\n  " + MENU_ROW
    legacy_line = "\n  " + LEGACY_MENU_ROW
    if add:
        if line in raw:
            return
        if legacy_line in raw:
            result = raw.replace(legacy_line, line, 1)
        else:
            if MENU_KEY in raw:
                raise ValueError("Menu key already in use")
            opening = re.search(r"(?m)^\s*\{", raw)
            if not opening:
                raise ValueError("Expected a JSONC menu object")
            pos = opening.end()
            result = raw[:pos] + line + raw[pos:]
    else:
        result = raw.replace(line, "", 1).replace(legacy_line, "", 1)
    plain = re.sub(r"(?m)^\s*//[^\n]*", "", result)
    json.loads(re.sub(r",\s*([}\]])", r"\1", plain))
    if result != raw:
        atomic(MENU, result)


def current():
    name = ast.literal_eval(command("gsettings", "get", SCHEMA, "cursor-theme"))
    size = int(command("gsettings", "get", SCHEMA, "cursor-size"))
    return name, size


def block(raw):
    if BEGIN not in raw and END not in raw:
        return ""
    match = re.search(r"(?ms)^-- BEGIN cursor-picker\n.*?^-- END cursor-picker(?:\n|$)", raw)
    if not match or raw.count(BEGIN) != 1 or raw.count(END) != 1:
        raise ValueError("Ambiguous cursor settings")
    return match.group()


def make_block(name, size):
    if not lib.NAME.fullmatch(name) or not 1 <= size <= 256:
        raise ValueError("Unsupported theme or size")
    return f'''{BEGIN}
hl.env("XCURSOR_THEME", "{name}")
hl.env("HYPRCURSOR_THEME", "{name}")
hl.env("XCURSOR_SIZE", "{size}")
hl.env("HYPRCURSOR_SIZE", "{size}")
hl.on("hyprland.start", function()
  hl.exec_cmd("hyprctl setcursor {name} {size}")
end)
{END}
'''


def activate(name, size):
    result = command("hyprctl", "setcursor", name or "default", str(size))
    if result.lower() != "ok":
        raise RuntimeError("Hyprland rejected the cursor")
    command("gsettings", "set", SCHEMA, "cursor-theme", repr(name))
    command("gsettings", "set", SCHEMA, "cursor-size", str(size))


def change(name=None, size=None):
    old_name, old_size = current()
    raw = START.read_text()
    old_block = block(raw)
    restore = name is None
    first = not SNAPSHOT.exists()
    if START.is_symlink():
        raise ValueError("Symlinked autostart configuration")
    if restore:
        snapshot = json.loads(SNAPSHOT.read_text())
        name, size, new_block = snapshot["name"], snapshot["size"], snapshot["block"]
        if new_block and new_block != make_block(name, size):
            raise ValueError("Unexpected saved cursor block")
    else:
        if size not in lib.SIZES and size != old_size:
            raise ValueError("Invalid size")
        new_block = make_block(name, size)
        if old_block and old_block != make_block(old_name, old_size):
            raise ValueError("Conflicting existing cursor block")
        lib.install(name)
        if first:
            atomic(SNAPSHOT, json.dumps(dict(name=old_name, size=old_size, block=old_block)))
    result = raw.replace(old_block, new_block, 1) if old_block else raw + (
        "\n" if raw and not raw.endswith("\n") else "") + new_block
    try:
        activate(name, size)
        if START.read_text() != raw:
            raise ValueError("Settings changed concurrently")
        atomic(START, result)
    except Exception:
        activate(old_name, old_size)
        if first:
            SNAPSHOT.unlink(missing_ok=True)
        raise
    if restore:
        SNAPSHOT.unlink()


def run(op, *args):
    if op in ("menu-add", "menu-remove"):
        menu(op == "menu-add")
        return {}
    if op == "restore" and not SNAPSHOT.exists():
        return {}
    if op == "restore":
        change()
        return {}
    if op == "apply":
        change(args[0], int(args[1]))
        return {}
    failed = []
    if op in ("download", "download-all"):
        wanted = list(lib.CATALOG) if op == "download-all" else [args[0]]
        for key in dict.fromkeys(lib.CATALOG[n][1] for n in wanted if not lib.pack_path(n).is_file()):
            try:
                lib.prepare(key, lib.download(key))
            except Exception as exc:
                print(key, type(exc).__name__, file=sys.stderr)
                failed.append(key)
    elif op != "list":
        raise ValueError("Unknown command")
    name, size = current()
    return dict(rows=lib.listing(name), size=size, canRestore=SNAPSHOT.is_file(),
                complete=all(lib.pack_path(n).is_file() for n in lib.CATALOG), failed=failed)


if __name__ == "__main__":
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        with (STATE / "lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            print(json.dumps(run(*sys.argv[1:])))
    except Exception as error:
        print(type(error).__name__, str(error)[:200], file=sys.stderr)
        print(json.dumps({"error": True}))
        sys.exit(1)
