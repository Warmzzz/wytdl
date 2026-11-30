import subprocess
import sys

try:
    import PyInstaller # noqa: F401
except ImportError:
    sys.exit("Installe d'abord PyInstaller : pip install pyinstaller")

subprocess.check_call(
    [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--console",
        "--name", "wytdl",
        "--clean",
        "main.py"
    ]
)

print("\nExécutable créé dans le dossier dist/")