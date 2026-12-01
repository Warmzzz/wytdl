import subprocess
from dataclasses import dataclass, field
from pathlib import Path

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