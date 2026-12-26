"""3D terminal screensaver. h/l and j/k rotate, +/- speed, i/o zoom, Space pause, c color, n next, q quit."""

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
        help="Start the screensaver with configurable controls",
    )
    mode.add_argument(
        "--install-fish",
        action="store_true",
        help="Install the command, Fish completions and autostart",
    )
    mode.add_argument(
        "--check", action="store_true", help="Show the effective configuration"
    )
    mode.add_argument(
        "--update-config",
        action="store_true",
        help="Add all objects, preserve existing values and back up the old file",
    )
    mode.add_argument(
        "--init", action="store_true", help="Create the configuration if missing"
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Start a shell with an idle timer in the current terminal",
    )
    parser.add_argument("--shell", help="Shell for --watch, defaults to $SHELL")
    mode.add_argument(
        "--preview",
        action="store_true",
        help="Show each enabled object for six seconds",
    )
    mode.add_argument("--objekt", dest="object", choices=NAMES, help=argparse.SUPPRESS)
    mode.add_argument(
        "--object",
        choices=NAMES,
        help="Show only this object (n is disabled)",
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
            "(file loaded)" if CONFIG.exists() else "(defaults, no file)",
        )
        print(template(c), end="")
        return
    if not (
        sys.stdout.isatty() and sys.stdin.isatty() and os.tcgetpgrp(0) == os.getpgrp()
    ):
        parser.error("Run in the foreground without &.")
    if args.watch:
        if args.preview or args.saver:
            parser.error("--watch is a standalone mode")
        shell = shutil.which(args.shell or os.getenv("SHELL") or "fish")
        if not shell:
            parser.error("Shell not found. Specify --shell fish.")
        return watch(args, shell)
    return animate(args, c)


def run():
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as error:
        sys.exit(f"term3d – {error}")
