"""Independent rollback process for a temporary desktop cursor trial."""
import fcntl
import json
import math
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desktop

TOKEN = re.compile(r"[a-f0-9]{24}")
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,95}")
DURATION = 10


def boot_id():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def valid_cursor(pair):
    return (isinstance(pair, list) and len(pair) == 2 and isinstance(pair[0], str)
            and NAME.fullmatch(pair[0]) and type(pair[1]) is int and 1 <= pair[1] <= 256)


def read_trial(path):
    if path.is_symlink():
        raise ValueError("Symlinked trial state")
    if not path.exists():
        return None
    with path.open("rb") as handle:
        state = json.loads(handle.read(16_000))
    if (not isinstance(state, dict) or not isinstance(state.get("token"), str)
            or not TOKEN.fullmatch(state["token"]) or not valid_cursor(state.get("previous"))
            or not valid_cursor(state.get("selected")) or not isinstance(state.get("boot"), str)
            or type(state.get("expires")) not in (int, float) or not math.isfinite(state["expires"])
            or type(state.get("deadlineMs")) not in (int, float) or not math.isfinite(state["deadlineMs"])):
        raise ValueError("Invalid trial state")
    return state


def expired(state):
    return state["boot"] != boot_id() or state["expires"] <= time.monotonic()


def ready_path(path, token):
    return path.with_name("trial-ready-" + token)


def revert(path, token, *, current=desktop.current, activate=desktop.activate, force=False):
    """Called with the plugin lock held. Clear the record only after recovery."""
    state = read_trial(path)
    if state is None or state["token"] != token:
        return False
    live = current()
    # A newer external cursor selection is respected. A pending activation
    # may have updated Hyprland before GSettings, so restore both if necessary.
    if force or state["expires"] == 0 or tuple(live) in (tuple(state["selected"]), tuple(state["previous"])):
        activate(*state["previous"])
    path.unlink()
    ready_path(path, token).unlink(missing_ok=True)
    return True


def watch(path, token):
    state = read_trial(path)
    if not state or state["token"] != token:
        return
    # Confirmation to the caller that the independent process has loaded.
    ready_path(path, token).touch(mode=0o600, exist_ok=False)
    with (path.parent / "lock").open("a") as lock:
        # The caller holds this lock during activation. After a crash the
        # pending record (expires=0) is reverted as soon as the lock releases.
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = read_trial(path)
        if not state or state["token"] != token:
            return
        delay = 0 if state["boot"] != boot_id() else max(0, state["expires"] - time.monotonic())
        fcntl.flock(lock, fcntl.LOCK_UN)
        if delay:
            time.sleep(delay)
        fcntl.flock(lock, fcntl.LOCK_EX)
        for attempt in range(3):
            try:
                revert(path, token, force=attempt > 0)
                return
            except Exception as exc:
                print("Trial rollback:", type(exc).__name__, file=sys.stderr)
                if attempt == 2:
                    raise
                time.sleep(0.5)


if __name__ == "__main__":
    if len(sys.argv) != 3 or not TOKEN.fullmatch(sys.argv[2]):
        sys.exit(2)
    watch(Path(sys.argv[1]), sys.argv[2])
