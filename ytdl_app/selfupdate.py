import os
import re
import stat
import sys
from pathlib import Path
from . import __version__, net, state, flavor

GITHUB_REPO = "warmzzz/wytdl"
API_LATEST = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
CHECK_EVERY = 24 * 3600
SUFFIX = {"win32": "windows.exe", "darwin": "macos", "linux": "linux"}


def asset_name():
    suffix = SUFFIX.get(_platform_key())
    return f"{flavor.name}-{suffix}" if suffix else None

def _platform_key() -> str:
    return "linux" if sys.platform.startswith("linux") else sys.platform

def is_frozen() -> bool:
    return getattr(sys, "frozen", False)

def parse_version(v: str) -> tuple:
    parts = []
    for p in v.lstrip("vV").split("."):
        m = re.match(r"\d+", p)
        parts.append(int(m.group()) if m else 0)
    return tuple(parts)

def cleanup_old() -> None:
    if not is_frozen():
        return
    exe = Path(sys.executable)
    try:
        exe.with_name(exe.name + ".old").unlink(missing_ok=True)
    except OSError:
        pass

def latest_release():
    data = net.fetch_json(API_LATEST)
    wanted = asset_name()
    for asset in data.get("assets", []):
        if asset["name"] == wanted:
            return data["tag_name"], asset["browser_download_url"]
    return data["tag_name"], None

def self_update(quiet: bool = False) -> bool:
    if not is_frozen():
        if not quiet:
            print("L'auto-update ne fonctionne que sur l'exécutable compilé.")
        return False

    tag, url = latest_release()
    if parse_version(tag) <= parse_version(__version__):
        if not quiet:
            print(f"wytdl est à jour ({__version__}).")
        return False
    if not url:
        print(f"La release {tag} n'a pas de fichier pour cette plateforme.", file=sys.stderr)
        return False

    exe = Path(sys.executable)
    new = exe.with_name(exe.name + ".new")
    old = exe.with_name(exe.name + ".old")

    net.download_file(url, new, f"Téléchargement de wytdl {tag}")
    new.chmod(new.stat().st_mode | stat.S_IEXEC)

    old.unlink(missing_ok=True)
    os.replace(exe, old)
    try:
        os.replace(new, exe)
    except OSError:
        os.replace(old, exe)
        raise
    print(f"wytdl mis à jour : {__version__} -> {tag.lstrip('vV')} (actif au prochain lancement)")
    return True


def maybe_self_update() -> None:
    key = f"last_self_update_check_{flavor.name}"
    if not is_frozen() or state.seconds_since_check(key) < CHECK_EVERY:
        return
    state.mark_checked(key)
    try:
        self_update(quiet=True)
    except Exception as e:
        print(f"Vérification de la mise à jour impossible : {e}", file=sys.stderr)
