import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import os
import sys

from . import engine

@dataclass
class Options:
    urls: list
    audio: bool = False
    quality: int | None = None
    output: str = "."
    playlist: bool = False
    extra: list = field(default_factory=list)

def build_command(opts: Options) -> list:
    cmd = [str(engine.ensure_ytdlp())]
    cmd += engine.ffmpeg_args()
    cmd += ["-o", str(Path(opts.output) / "%(title).150B [%(id)s].%(ext)s")]
    cmd += ["--yes-playlist" if opts.playlist else "--no-playlist"]
    if opts.audio:
        cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
    else:
        h = f"[height<={opts.quality}]" if opts.quality else ""
        cmd += ["-f", f"bv*{h}+ba/b{h}", "--merge-output-format", "mp4"]
    return cmd + opts.extra + opts.urls

def run(opts: Options) -> int:
    return subprocess.call(build_command(opts))

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
PROGRESS_PREFIX = "wytdl-progress|"
PROGRESS_TEMPLATE = (
    "download:" + PROGRESS_PREFIX
    + "%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s"
)

def parse_progress(line: str):
    try:
        _, pct, speed, eta = line.split("|")
        return float(pct.strip().rstrip("%")), speed.strip(), eta.strip()
    except ValueError:
        return None

class Download:
    """Un téléchargement dont on capture la sortie (usage interface)."""

    def __init__(self, opts: Options):
        self.opts = opts
        self.proc = None
        self.cancelled = False

    def start(self, on_line) -> int:
        cmd = build_command(self.opts)
        if self.cancelled:
            return 1
        cmd[1:1] = ["--newline", "--no-color", "--progress-template", PROGRESS_TEMPLATE]
        self.proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            creationflags=CREATE_NO_WINDOW,
        )
        for line in self.proc.stdout:
            on_line(line.rstrip())
        return self.proc.wait()

    def cancel(self) -> None:
        self.cancelled = True
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                creationflags=CREATE_NO_WINDOW,
            )
        else:
            proc.terminate()
