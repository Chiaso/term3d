"""3D-Bildschirmschoner im Terminal. h/l und j/k drehen, +/- Tempo, i/o Zoom, Leertaste Pause, c Farbe, n weiter, q Ende."""

import argparse
import os
import shutil
import sys

from . import __version__
from .animation import animate
from .config import CONFIG, config, install_config, template
from .idle import ZellijGroup, watch
from .install import install_fish
from .objects import NAMES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"Term3D {__version__}")
    mode = parser.add_mutually_exclusive_group()
    parser.add_argument("--overlay", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--desktop", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--saver",
        action="store_true",
        help="Bildschirmschoner mit konfigurierbarer Steuerung",
    )
    mode.add_argument(
        "--install-fish",
        action="store_true",
        help="Befehl, Vervollständigung und Fish-Autostart installieren",
    )
    mode.add_argument(
        "--check", action="store_true", help="Wirksame Einstellungen anzeigen"
    )
    mode.add_argument(
        "--update-config",
        action="store_true",
        help="Alle Motive eintragen, bisherige Werte behalten und alte Datei sichern",
    )
    mode.add_argument(
        "--init", action="store_true", help="Konfiguration einmalig anlegen"
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Shell mit Inaktivitätstimer im aktuellen Terminal starten",
    )
    parser.add_argument("--shell", help="Shell für --watch, sonst $SHELL")
    mode.add_argument(
        "--preview", action="store_true", help="Aktive Motive je sechs Sekunden"
    )
    mode.add_argument("--objekt", dest="object", choices=NAMES, help=argparse.SUPPRESS)
    mode.add_argument(
        "--object",
        choices=NAMES,
        help="Ausschließlich dieses Motiv anzeigen, n ist deaktiviert",
    )
    args = parser.parse_args()
    c = config()
    if args.overlay is not None:
        return ZellijGroup().show(args, c)
    if args.install_fish:
        return install_fish()
    if args.init or args.update_config:
        install_config(c, args.update_config)
        return
    if args.check:
        print(
            CONFIG,
            "(Datei geladen)" if CONFIG.exists() else "(Standardwerte, keine Datei)",
        )
        print(template(c), end="")
        return
    if not (
        sys.stdout.isatty() and sys.stdin.isatty() and os.tcgetpgrp(0) == os.getpgrp()
    ):
        parser.error("Bitte im Vordergrund ohne & starten.")
    if args.watch:
        if args.preview or args.saver:
            parser.error("--watch ist ein eigenständiger Modus")
        shell = shutil.which(args.shell or os.getenv("SHELL") or "fish")
        if not shell:
            parser.error("Shell nicht gefunden. Bitte --shell fish angeben.")
        return watch(args, shell)
    return animate(args, c)


def run():
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as error:
        sys.exit(f"term3d – {error}")
