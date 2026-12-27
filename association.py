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


def choose(mappings, slug, mode):
    """A specific Omarchy theme always takes precedence over its mode."""
    return mappings.get("theme:" + slug) or mappings.get("mode:" + mode)
