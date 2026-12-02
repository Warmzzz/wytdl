import subprocess
import sys

try:
    import PyInstaller  # noqa: F401
except ImportError:
    sys.exit("Installe d'abord PyInstaller : pip install pyinstaller")

TARGETS = {
    "cli": ["--console", "--name", "wytdl", "main.py"],
    "gui": [
        "--windowed",
        "--name", "wytdl-gui",
        "--collect-all", "customtkinter",
        "gui_main.py",
    ],
}

def build(target: str) -> None:
    subprocess.check_call(
        [sys.executable, "-m", "PyInstaller", "--onefile", "--clean", "--noconfirm", *TARGETS[target]]
    )

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(TARGETS)
    for target in wanted:
        if target not in TARGETS:
            sys.exit(f"Cible inconnue : {target} (choix : {', '.join(TARGETS)})")
        build(target)
    print("\nExécutables créés dans le dossier dist/")