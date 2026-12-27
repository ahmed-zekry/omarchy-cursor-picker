"""Local Omarchy theme-to-cursor mappings. No downloads run from a hook."""
import re

SLUG = re.compile(r"[a-z0-9][a-z0-9_-]{0,95}")
MODES = ("light", "dark")


def valid_target(key):
    if not isinstance(key, str):
        return False
    if key.startswith("theme:"):
        return SLUG.fullmatch(key[6:]) is not None
    return key in ("mode:light", "mode:dark")


def choose(mappings, slug, mode, *, saved_target=None):
    """A specific Omarchy theme always takes precedence over its mode."""
    target = "theme:" + slug if "theme:" + slug in mappings else "mode:" + mode
    if saved_target is not None and saved_target != target:
        return None
    return mappings.get(target)
