import argparse
import sys

from . import __version__, engine, install, selfupdate, downloader

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wytdl",
        description="Téléchargeur léger basé sur yt-dlp (mise à jour automatique du moteur).",
        epilog="Toute option inconnue est transmise telle quelle à yt-dlp.",
    )
    p.add_argument("urls", nargs="*", help="URL(s) à télécharger")
    p.add_argument("-a", "--audio", action="store_true", help="audio seul (mp3)")
    p.add_argument("-q", "--quality", type=int, metavar="HAUTEUR", help="hauteur max, ex. 720")
    p.add_argument("-o", "--output", default=".", help="dossier de sortie (défaut : .)")
    p.add_argument("-p", "--playlist", action="store_true", help="télécharger toute la playlist")
    p.add_argument("--install", action="store_true", help="installer wytdl et l'ajouter au PATH")
    p.add_argument("--uninstall", action="store_true", help="désinstaller wytdl")
    p.add_argument("--update", action="store_true", help="forcer la mise à jour de yt-dlp")
    p.add_argument("--no-update", action="store_true", help="ne pas vérifier les mises à jour")
    p.add_argument("--self-update", action="store_true", help="mettre à jour wytdl lui-même")
    p.add_argument("-V", "--version", action="store_true", help="afficher les versions")
    return p

def main(argv=None) -> int:
    args, extra = build_parser().parse_known_args(argv)
    selfupdate.cleanup_old()

    if args.install:
        return install.install()
    if args.uninstall:
        return install.uninstall()
    if argv is None and len(sys.argv) == 1 and install.offer_install():
        return 0

    if args.version:
        engine.ensure_ytdlp()
        print(f"wytdl {__version__} | yt-dlp {engine.ytdlp_version()}")
        return 0

    if args.self_update:
        try:
            selfupdate.self_update()
            return 0
        except Exception as e:
            print(f"Échec de la mise à jour : {e}", file=sys.stderr)
            return 1

    engine.ensure_ytdlp()
    if args.update:
        return 0 if engine.update_ytdlp() else 1
    if not args.no_update:
        selfupdate.maybe_self_update()
        engine.maybe_update()
    if not args.urls:
        build_parser().print_help()
        return 2

    opts = downloader.Options(
        urls=args.urls, audio=args.audio, quality=args.quality,
        output=args.output, playlist=args.playlist, extra=extra,
    )
    try:
        rc = downloader.run(opts)
        if rc != 0 and not args.no_update:
            print("Échec : tentative de mise à jour du moteur puis nouvel essai...")
            if engine.update_ytdlp():
                rc = downloader.run(opts)
        return rc
    except KeyboardInterrupt:
        print("\nInterrompu.")
        return 130
