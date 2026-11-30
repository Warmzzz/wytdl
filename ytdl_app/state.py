import json
import time
from . import paths

def load() -> dict:
    try:
        return json.loads(paths.state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

def save(data: dict) -> None:
    try:
        paths.state_file().write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass

def mark_checked(key: str = "last_update_check") -> None:
    s = load()
    s[key] = time.time()
    save(s)


def seconds_since_check(key: str = "last_update_check") -> float:
    return time.time() - load().get(key, 0)