# wytdl

Petit téléchargeur vidéo/audio avec une **interface graphique** et une **ligne de commande**, basé sur [yt-dlp](https://github.com/yt-dlp/yt-dlp). Le moteur (yt-dlp, ffmpeg) et l'application elle-même se mettent à jour automatiquement.

> ⚠️ N'utilise cet outil que pour des contenus dont tu as les droits (tes propres vidéos, licences libres, accord de l'auteur). Le téléchargement depuis certains sites peut contrevenir à leurs conditions d'utilisation ou au droit d'auteur.

## Fonctionnalités

- Interface graphique (CustomTkinter) **et** ligne de commande
- Vidéo (mp4, qualité au choix) ou audio seul (mp3), playlists
- Installation et mises à jour automatiques de yt-dlp et de ffmpeg (Windows)
- Auto-update de l'application via les Releases GitHub
- Auto-installation dans le PATH, sans droits administrateur
- Windows, Linux et macOS (macOS : ligne de commande seulement)

## Installation

Télécharge le fichier correspondant à ton système dans la [dernière Release](https://github.com/TON_PSEUDO/wytdl/releases/latest) :

| Système | Interface | Ligne de commande |
|---|---|---|
| Windows | `wytdl-gui-windows.exe` | `wytdl-windows.exe` |
| Linux | `wytdl-gui-linux` | `wytdl-linux` |
| macOS | — | `wytdl-macos` |

**Windows**
- Double-clique sur `wytdl-gui-windows.exe`, puis sur « Installer wytdl ». Pour la ligne de commande, double-clique sur `wytdl-windows.exe` : il propose de s'installer et de s'ajouter au PATH.
- Si SmartScreen affiche « Windows a protégé votre PC » : *Informations complémentaires* → *Exécuter quand même* (les exécutables ne sont pas signés).
- Ouvre ensuite un **nouveau** terminal et tape `wytdl --version`.

**Linux**
```bash
chmod +x wytdl-linux
./wytdl-linux --install
```
Installe aussi ffmpeg avec ton gestionnaire de paquets (`sudo apt install ffmpeg`, `sudo dnf install ffmpeg`...). L'exécutable est copié dans `~/.local/bin` : si ce dossier n'est pas dans ton PATH, ajoute `export PATH="$HOME/.local/bin:$PATH"` à ton `~/.bashrc` ou `~/.zshrc`.

**macOS**
```bash
chmod +x wytdl-macos
xattr -d com.apple.quarantine wytdl-macos
./wytdl-macos --install
brew install ffmpeg
```

## Utilisation

### Interface graphique
Colle l'URL, choisis Vidéo ou Audio, la qualité et le dossier de sortie, puis clique sur **Télécharger**. Le bouton devient **Annuler** pendant un téléchargement.

### Ligne de commande
```bash
wytdl "https://..."                 # meilleure qualité, mp4
wytdl "https://..." -q 720          # 720p maximum
wytdl "https://..." -a              # audio seul (mp3)
wytdl "https://..." -o ~/Videos     # dossier de sortie
wytdl "https://..." -p              # toute la playlist
wytdl URL1 URL2 URL3                # plusieurs URL
```

| Option | Rôle |
|---|---|
| `-a`, `--audio` | Audio seul (mp3) |
| `-q`, `--quality HAUTEUR` | Hauteur maximale, ex. `720` |
| `-o`, `--output DOSSIER` | Dossier de sortie (défaut : dossier courant) |
| `-p`, `--playlist` | Télécharger toute la playlist |
| `--update` | Forcer la mise à jour de yt-dlp |
| `--self-update` | Mettre à jour wytdl lui-même |
| `--no-update` | Ne pas vérifier les mises à jour |
| `--install` / `--uninstall` | Installer ou désinstaller wytdl (PATH) |
| `-V`, `--version` | Afficher les versions |

Toute option inconnue est transmise telle quelle à yt-dlp, par exemple `wytdl "https://..." --write-subs`.

## Mises à jour

- **Une fois par jour**, wytdl vérifie s'il existe une nouvelle version de yt-dlp et de lui-même. La nouvelle version de wytdl est active au lancement suivant.
- Si un téléchargement échoue, yt-dlp est mis à jour puis le téléchargement est retenté une fois (les sites changent souvent).
- Forcer une mise à jour : `wytdl --update` (yt-dlp) ou `wytdl --self-update` (wytdl).

## Où sont les fichiers ?

| Quoi | Windows | Linux / macOS |
|---|---|---|
| Programme installé | `%LOCALAPPDATA%\Programs\wytdl` | `~/.local/bin` |
| yt-dlp, ffmpeg, état | `%LOCALAPPDATA%\wytdl` | `~/.local/share/wytdl` (Linux), `~/Library/Application Support/wytdl` (macOS) |

## Désinstallation

```bash
wytdl --uninstall
```
Supprime les programmes et retire le dossier du PATH. Les données (yt-dlp, ffmpeg) restent dans le dossier indiqué ci-dessus : supprime-le pour tout effacer.

## Compiler soi-même

Python 3.10 ou plus récent.

```bash
python -m venv .venv
# Windows : .venv\Scripts\Activate.ps1   |   Linux/macOS : source .venv/bin/activate
pip install -r requirements-dev.txt
python build.py          # CLI + interface (ou : python build.py cli / gui)
```
Les exécutables sont créés dans `dist/`. Les versions publiées sont construites par GitHub Actions à chaque tag `v*`.

## Problèmes courants

- **Le téléchargement échoue** : lance `wytdl --update`, c'est la cause la plus fréquente.
- **`ffmpeg` introuvable (Linux/macOS)** : installe-le avec ton gestionnaire de paquets.
- **L'interface ne s'ouvre pas (Linux)** : vérifie que les bibliothèques graphiques de base (X11 ou Wayland) sont présentes.
- **L'antivirus bloque l'exécutable** : les exécutables PyInstaller déclenchent parfois de faux positifs.
