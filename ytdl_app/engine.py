import os
import shutil
import stat
import subprocess
import sys
import zipfile

from . import net, paths, state

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

CHECK_EVERY = 24 * 3600 # 1 verif / jour

_YTDLP_BASE = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
_YTDLP_ASSET = {"win32": "yt-dlp.exe", "darwin": "yt-dlp_macos", "linux": "yt-dlp_linux"}
_FFMPEG_WIN = (
    "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
    "ffmpeg-master-latest-win64-gpl.zip"
)

def _platform_key() -> str:
    return "linux" if sys.platform.startswith("linux") else sys.platform

def ytdlp_path():
    return paths.bin_dir() / paths.exe_name("yt-dlp")

def _install_ytdlp() -> None:
    asset = _YTDLP_ASSET.get(_platform_key())
    if not asset:
        sys.exit(f"Plateforme non supportée : {sys.platform}")
    dest = ytdlp_path()
    net.download_file(_YTDLP_BASE + asset, dest, "Téléchargement de yt-dlp")
    dest.chmod(dest.stat().st_mode | stat.S_IEXEC)

def ensure_ytdlp():
    if not ytdlp_path().exists():
        print("Premier lancement : installation de yt-dlp...")
        _install_ytdlp()
        state.mark_checked()
    return ytdlp_path()

def update_ytdlp() -> bool:
    print("Mise à jour de yt-dlp...")
    proc = subprocess.run(
        [str(ensure_ytdlp()), "-U"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    if proc.stdout.strip():
        print(proc.stdout.strip())
    ok = proc.returncode == 0
    if not ok:
        try:
            _install_ytdlp()
            ok = True
        except OSError as e:
            print(f"Échec de la mise à jour : {e}", file=sys.stderr)
    if ok:
        state.mark_checked()
    return ok

def maybe_update() -> None:
    if state.seconds_since_check() > CHECK_EVERY:
        try:
            update_ytdlp()
        except Exception as e:
            print(f"Vérification des mises à jour impossible : {e}", file=sys.stderr)

def ytdlp_version() -> str:
    try:
        out = subprocess.run([str(ytdlp_path()), "--version"], capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
        return out.stdout.strip() or "?"
    except OSError:
        return "non installé"

def ffmpeg_args() -> list:
    local = paths.bin_dir() / paths.exe_name("ffmpeg")
    if local.exists():
        return ["--ffmpeg-location", str(paths.bin_dir())]
    if shutil.which("ffmpeg"):
        return []
    if sys.platform == "win32":
        print("ffmpeg introuvable : installation automatique...")
        zip_path = paths.bin_dir() / "ffmpeg.zip"
        net.download_file(_FFMPEG_WIN, zip_path, "Téléchargement de ffmpeg")
        with zipfile.ZipFile(zip_path) as z:
            for name in z.namelist():
                base = os.path.basename(name)
                if base in ("ffmpeg.exe", "ffprobe.exe") and "/bin/" in name:
                    with z.open(name) as src, open(paths.bin_dir() / base, "wb") as out:
                        shutil.copyfileobj(src, out)
        zip_path.unlink(missing_ok=True)
        return ["--ffmpeg-location", str(paths.bin_dir())]
    print("ffmpeg est requis : installe-le avec ton gestionnaire de paquets.", file=sys.stderr)
    return []
