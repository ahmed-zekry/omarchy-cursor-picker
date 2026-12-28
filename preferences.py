"""Persistent browser preferences, independent of the applied desktop cursor."""
import json
from pathlib import Path
import tempfile

from library import NAME
from association import valid_target

MAX_FAVORITES = 256
MAX_RECENT = 20
MAX_SIZES = 256


def valid_id(value):
    return isinstance(value, str) and NAME.fullmatch(value) is not None


def clean_ids(value, limit):
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(item for item in value[:limit] if valid_id(item)))


def defaults():
    return {"layout": "grid", "favorites": [], "recent": [], "sizes": {},
            "autoSwitch": False, "associations": {}}


def load(path):
    try:
        with path.open("rb") as handle:
            data = json.loads(handle.read(128_000))
    except (FileNotFoundError, ValueError, OSError):
        return defaults()
    return clean(data)


def clean(data):
    """Keep only well-formed preferences from saved or imported data."""
    state = defaults()
    if not isinstance(data, dict):
        return state
    if data.get("layout") in ("grid", "list"):
        state["layout"] = data["layout"]
    state["favorites"] = clean_ids(data.get("favorites"), MAX_FAVORITES)
    state["recent"] = clean_ids(data.get("recent"), MAX_RECENT)
    sizes = data.get("sizes")
    if isinstance(sizes, dict):
        state["sizes"] = {key: value for key, value in list(sizes.items())[-MAX_SIZES:]
                          if valid_id(key) and type(value) is int and 1 <= value <= 256}
    state["autoSwitch"] = data.get("autoSwitch") is True
    mappings = data.get("associations")
    if isinstance(mappings, dict):
        state["associations"] = {
            key: {"theme": value["theme"], "size": value["size"]}
            for key, value in list(mappings.items())[:256]
            if valid_target(key) and isinstance(value, dict) and valid_id(value.get("theme"))
            and type(value.get("size")) is int and 1 <= value["size"] <= 256
        }
    return state


def save(path, state):
    if path.is_symlink():
        raise ValueError("Symlinked preferences")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / "preferences.json"
        new.write_text(json.dumps(state, indent=2) + "\n")
        new.chmod(0o600)
        new.replace(path)


def toggle_favorite(state, key):
    if key in state["favorites"]:
        state["favorites"].remove(key)
    elif len(state["favorites"]) < MAX_FAVORITES:
        state["favorites"].append(key)
    else:
        raise ValueError("Favorites limit reached")


def remember(state, key, size):
    state["recent"] = ([key] + [item for item in state["recent"] if item != key])[:MAX_RECENT]
    state["sizes"].pop(key, None)
    state["sizes"][key] = size
    if len(state["sizes"]) > MAX_SIZES:
        del state["sizes"][next(iter(state["sizes"]))]
