from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk

from . import __version__, downloader

QUALITIES = {"Max": None, "1080p": 1080, "720p": 720, "480p": 480, "360p": 360}

def default_folder() -> Path:
    downloads = Path.home() / "Downloads"
    return downloads if downloads.exists() else Path.home()

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"wytdl {__version__}")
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
        self.log_box.grid(row=5, column=0, padx=16, pady=(8, 16), sticky="nsew")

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
        opts = self._collect_options()
        if opts is None:
            return
        self.log(f"Prêt à lancer : {opts}")

    def log(self, text: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

def launch() -> None:
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    App().mainloop()