import queue
import re
import sys
import threading
from pathlib import Path
from tkinter import filedialog, PhotoImage

import customtkinter as ctk

from . import __version__, downloader, engine, flavor, install, selfupdate, paths

QUALITIES = {"Max": None, "1080p": 1080, "720p": 720, "480p": 480, "360p": 360}

def default_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.exists() else Path.home()

_SEP = re.compile(r"[\r\n]")
_PCT = re.compile(r"^(.*?):\s*(\d+)%$")


class QueueWriter:
    def __init__(self, events):
        self.events = events
        self.buf = ""

    def write(self, text):
        *done, self.buf = _SEP.split(self.buf + text)
        for segment in done:
            segment = segment.strip()
            match = _PCT.match(segment)
            if match:
                self.events.put(("install", (match.group(1), int(match.group(2)))))
            elif segment:
                self.events.put(("line", segment))
        return len(text)

    def flush(self):
        pass

    def isatty(self):
        return False

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"wytdl {__version__}")
        self.after(250, self._set_icon)
        self.geometry("680x560")
        self.minsize(560, 480)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(5, weight=1)

        self.url_entry = ctk.CTkEntry(self, placeholder_text="Colle l'URL de la vidéo ou de la playlist", height=38)
        self.url_entry.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")

        options = ctk.CTkFrame(self)
        options.grid(row=1, column=0, padx=16, pady=8, sticky="ew")
        self.mode = ctk.CTkSegmentedButton(options, values=["Vidéo", "Audio (mp3)"], command=self._on_mode_change)
        self.mode.set("Vidéo")
        self.mode.pack(side="left", padx=10, pady=10)
        self.quality = ctk.CTkOptionMenu(options, values=list(QUALITIES), width=100)
        self.quality.set("Max")
        self.quality.pack(side="left", padx=10, pady=10)
        self.playlist = ctk.CTkCheckBox(options, text="Playlist entière")
        self.playlist.pack(side="left", padx=10, pady=10)

        folder = ctk.CTkFrame(self, fg_color="transparent")
        folder.grid(row=2, column=0, padx=16, pady=8, sticky="ew")
        folder.columnconfigure(0, weight=1)
        self.folder_entry = ctk.CTkEntry(folder)
        self.folder_entry.grid(row=0, column=0, sticky="ew")
        self.folder_entry.insert(0, str(default_folder()))
        ctk.CTkButton(folder, text="Parcourir", width=100, command=self._browse).grid(row=0, column=1, padx=(8, 0))

        self.download_btn = ctk.CTkButton(self, text="Télécharger", height=40, command=self._on_download)
        self.download_btn.grid(row=3, column=0, padx=16, pady=8, sticky="ew")

        progress = ctk.CTkFrame(self, fg_color="transparent")
        progress.grid(row=4, column=0, padx=16, pady=8, sticky="ew")
        self.bar = ctk.CTkProgressBar(progress)
        self.bar.set(0)
        self.bar.pack(fill="x")
        self.status = ctk.CTkLabel(progress, text="Prêt", anchor="w")
        self.status.pack(fill="x", pady=(4, 0))

        self.log_box = ctk.CTkTextbox(self, state="disabled")
        self.log_box.grid(row=5, column=0, padx=16, pady=(8, 8), sticky="nsew")

        tools = ctk.CTkFrame(self, fg_color="transparent")
        tools.grid(row=6, column=0, padx=16, pady=(0, 16), sticky="ew")
        self.update_btn = ctk.CTkButton(tools, text="Mettre à jour yt-dlp", width=170, command=self._on_update_engine)
        self.update_btn.pack(side="left")

        self.selfupdate_btn = ctk.CTkButton(tools, text="Mettre à jour wytdl", width=170, command=self._on_self_update)
        self.selfupdate_btn.pack(side="left", padx=8)
        self.install_btn = ctk.CTkButton(tools, text="Installer wytdl", width=150, command=self._on_install)
        self.install_btn.pack(side="left")

        self.events = queue.Queue()
        self.download = None
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll)

        self.install_done = not selfupdate.is_frozen() or install.is_installed()
        self._lock_tools(False)

        self.busy = False
        self.after(300, self._startup)

    def _set_icon(self) -> None:
        try:
            if sys.platform == "win32":
                self.iconbitmap(str(paths.resource("assets/icon.ico")))
            else:
                self._icon = PhotoImage(file=str(paths.resource("assets/icon.png")))
                self.iconphoto(True, self._icon)
        except Exception:
            pass

    def _on_mode_change(self, value: str) -> None:
        self.quality.configure(state="normal" if value == "Vidéo" else "disabled")

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.folder_entry.get() or None)
        if chosen:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, chosen)

    def _collect_options(self):
        urls = self.url_entry.get().split()
        if not urls:
            self.log("Colle d'abord une URL.")
            return None
        return downloader.Options(
            urls=urls,
            audio=self.mode.get() != "Vidéo",
            quality=QUALITIES[self.quality.get()],
            output=self.folder_entry.get().strip() or ".",
            playlist=bool(self.playlist.get()),
        )

    def _on_download(self) -> None:
        if self.download is not None:
            self.status.configure(text="Annulation...")
            self.download.cancel()
            return
        opts = self._collect_options()
        if opts is None:
            return
        self.download = downloader.Download(opts)
        self.bar.set(0)
        self.status.configure(text="Démarrage...")
        self.download_btn.configure(text="Annuler")
        self._lock_tools(True)
        threading.Thread(target=self._worker, args=(self.download,), daemon=True).start()

    def _worker(self, download) -> None:
        def on_line(line: str) -> None:
            if line.startswith(downloader.PROGRESS_PREFIX):
                progress = downloader.parse_progress(line)
                if progress:
                    self.events.put(("progress", progress))
            elif line:
                self.events.put(("line", line))

        try:
            rc = download.start(on_line)
            if rc != 0 and not download.cancelled:
                self.events.put(("line", "Échec : mise à jour du moteur puis nouvel essai..."))
                if engine.update_ytdlp():
                    rc = download.start(on_line)
            self.events.put(("done", rc))
        except Exception as e:
            self.events.put(("error", str(e)))

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "line":
                    self.log(payload)
                elif kind == "progress":
                    pct, speed, eta = payload
                    self.bar.set(pct / 100)
                    self.status.configure(text=f"{pct:.0f} %  ·  {speed}  ·  reste {eta}")
                elif kind == "done":
                    if self.download.cancelled:
                        self._finish("Annulé")
                    elif payload == 0:
                        self.bar.set(1)
                        self._finish("Terminé")
                    else:
                        self._finish(f"Échec (code {payload})")
                elif kind == "error":
                    self.log(f"Erreur : {payload}")
                    self._finish("Erreur")
                elif kind == "install":
                    label, pct = payload
                    self.bar.set(pct / 100)
                    self.status.configure(text=f"{label} : {pct} %")
                elif kind == "task_done":
                    self._set_busy(False)
                    self.bar.set(0)
                    self.status.configure(text="Prêt")
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _finish(self, message: str) -> None:
        self.download = None
        self.download_btn.configure(text="Télécharger")
        self.status.configure(text=message)
        self._lock_tools(False)

    def _on_close(self) -> None:
        if self.download is not None:
            self.download.cancel()
        self.destroy()

    def _lock_tools(self, locked: bool) -> None:
        state = "disabled" if locked else "normal"
        self.update_btn.configure(state=state)
        self.selfupdate_btn.configure(state=state)
        self.install_btn.configure(state="disabled" if locked or self.install_done else "normal")

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.download_btn.configure(state="disabled" if busy else "normal")
        self._lock_tools(busy)

    def _run_task(self, label: str, func) -> None:
        self._set_busy(True)
        self.bar.set(0)
        self.status.configure(text=label)

        def worker():
            try:
                func()
            except Exception as e:
                self.events.put(("line", f"Erreur : {e}"))
            self.events.put(("task_done", label))

        threading.Thread(target=worker, daemon=True).start()

    def _on_self_update(self) -> None:
        self._run_task("Recherche de mises à jour de wytdl...", selfupdate.self_update)

    def _on_install(self) -> None:
        def task():
            if install.install() == 0:
                self.install_done = True

        self._run_task("Installation...", task)

    def _startup(self) -> None:
        def task():
            engine.ensure_ytdlp()
            engine.ffmpeg_args()
            selfupdate.maybe_self_update()
            engine.maybe_update()

        self._run_task("Préparation du moteur...", task)

    def _on_update_engine(self) -> None:
        self._run_task("Mise à jour de yt-dlp...", engine.update_ytdlp)

    def log(self, text: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

def launch() -> None:
    flavor.name = "wytdl-gui"
    selfupdate.cleanup_old()
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    app = App()
    sys.stdout = sys.stderr = QueueWriter(app.events)
    app.mainloop()