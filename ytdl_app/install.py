import os
import shutil
import stat
import sys
from pathlib import Path

from . import engine, paths, selfupdate, flavor

BINARIES = ("wytdl", "wytdl-gui")

def install_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "Programs" / "wytdl"
    return Path.home() / ".local" / "bin"

def target_exe() -> Path:
    return install_dir() / paths.exe_name(flavor.name)

def is_installed() -> bool:
    if not selfupdate.is_frozen():
        return False
    try:
        return Path(sys.executable).resolve() == target_exe().resolve()
    except OSError:
        return False

# --- PATH utilisateur sous Windows (registre) ---
def _norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.expandvars(p)))

def _broadcast_env_change() -> None:
    try:
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, None)
    except Exception:
        pass

def _read_user_path(key) -> list:
    import winreg
    try:
        value, _ = winreg.QueryValueEx(key, "Path")
    except FileNotFoundError:
        return []
    return [e for e in value.split(";") if e]

def _write_user_path(key, entries: list) -> None:
    import winreg
    winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, ";".join(entries))
    _broadcast_env_change()

def _delete_after_exit(dest: Path) -> None:
    import subprocess
    cmd = f'cmd /c "ping -n 4 127.0.0.1 >nul & del /f /q "{dest}" & rmdir "{dest.parent}""'
    subprocess.Popen(cmd, creationflags=0x00000008 | 0x00000200, close_fds=True)

def start_menu_shortcut() -> Path:
    appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "wytdl.lnk"


def create_start_menu_shortcut(target: Path) -> bool:
    import subprocess

    lnk = start_menu_shortcut()
    script = (
        "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:WYTDL_LNK);"
        "$s.TargetPath = $env:WYTDL_TARGET;"
        "$s.IconLocation = $env:WYTDL_TARGET + ',0';"
        "$s.Description = 'wytdl';"
        "$s.Save()"
    )
    try:
        lnk.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            env={**os.environ, "WYTDL_LNK": str(lnk), "WYTDL_TARGET": str(target)},
            check=True,
            capture_output=True,
            creationflags=engine.CREATE_NO_WINDOW,
        )
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def remove_start_menu_shortcut() -> None:
    try:
        start_menu_shortcut().unlink(missing_ok=True)
    except OSError:
        pass

def _move_exe(src: Path, dest: Path) -> bool:
    try:
        os.replace(src, dest)
        return True
    except OSError:
        pass
    shutil.copy2(src, dest)
    try:
        src.unlink()
        return True
    except OSError:
        return False

def add_to_user_path(d: Path) -> bool:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                        winreg.KEY_READ | winreg.KEY_WRITE) as key:
        entries = _read_user_path(key)
        if any(_norm(e) == _norm(str(d)) for e in entries):
            return False
        _write_user_path(key, entries + [str(d)])
    return True

def remove_from_user_path(d: Path) -> bool:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                        winreg.KEY_READ | winreg.KEY_WRITE) as key:
        entries = _read_user_path(key)
        kept = [e for e in entries if _norm(e) != _norm(str(d))]
        if len(kept) == len(entries):
            return False
        _write_user_path(key, kept)
    return True

# --- Commandes ---
def install() -> int:
    if not selfupdate.is_frozen():
        print("L'installation ne fonctionne qu'avec l'exécutable compilé.", file=sys.stderr)
        return 1
    dest = target_exe()
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not is_installed():
            shutil.copy2(sys.executable, dest)
            dest.chmod(dest.stat().st_mode | stat.S_IEXEC)
    except OSError as e:
        print(f"Installation impossible : {e}", file=sys.stderr)
        print("Si wytdl est déjà lancé ailleurs, ferme-le puis réessaie.", file=sys.stderr)
        return 1
    print(f"wytdl installé dans {dest}")

    hint = "wytdl --version" if flavor.name == "wytdl" else flavor.name

    if sys.platform == "win32":
        if add_to_user_path(dest.parent):
            print("Dossier ajouté au PATH.")

        if flavor.name == "wytdl-gui":
            if create_start_menu_shortcut(dest):
                print("Raccourci ajouté au menu Démarrer.")
            else:
                print("Raccourci non créé (PowerShell indisponible ?).")

        print(f"Ouvre un NOUVEAU terminal puis tape : {hint}")
    else:
        if str(dest.parent) not in os.environ.get("PATH", "").split(os.pathsep):
            print("Ajoute cette ligne à ton ~/.bashrc ou ~/.zshrc :")
            print('  export PATH="$HOME/.local/bin:$PATH"')
        print(f"Puis ouvre un nouveau terminal et tape : {hint}")
    return 0

def uninstall() -> int:
    d = install_dir()
    if sys.platform == "win32" and remove_from_user_path(d):
        print("Dossier retiré du PATH.")
    me = Path(sys.executable).resolve()

    if sys.platform == "win32":
        remove_start_menu_shortcut()

    running = None
    for name in BINARIES:
        exe = d / paths.exe_name(name)
        if not exe.exists():
            continue
        try:
            exe.unlink()
            print(f"{exe.name} supprimé.")
        except OSError:
            if sys.platform == "win32" and exe.resolve() == me:
                running = exe
            else:
                print(f"Impossible de supprimer {exe} (en cours d'utilisation ?).")
    if running:
        _delete_after_exit(running)
        print(f"{running.name} sera supprimé dès que cette fenêtre se ferme.")
    elif sys.platform == "win32":
        try:
            d.rmdir()
        except OSError:
            pass
    print(f"Les données (yt-dlp, ffmpeg) restent dans {paths.data_dir()} : supprime ce dossier pour tout effacer.")
    return 0

def offer_install() -> bool:
    if not selfupdate.is_frozen() or is_installed():
        return False
    print("wytdl n'est pas installé sur cet ordinateur.")
    try:
        answer = input("Installer maintenant (ajout au PATH) ? [O/n] ").strip().lower()
        if answer in ("", "o", "oui", "y", "yes"):
            install()
        input("Appuie sur Entrée pour fermer.")
    except EOFError:
        pass
    return True