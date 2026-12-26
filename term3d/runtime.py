"""Plattformfunktionen und stabiler Startpfad für Quellcode und ZIP-App."""

import re
import subprocess
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent


def entry_command():
    # In der installierten ZIP-App ist PROJECT_ROOT die Archivdatei.
    # Der Quellcode verwendet run.py mit absolutem Pfad.
    path = PROJECT_ROOT if PROJECT_ROOT.is_file() else PROJECT_ROOT / "run.py"
    return [sys.executable, str(path)]


def gnome_idle():
    """Mutter liefert die Leerlaufzeit in Millisekunden."""
    output = subprocess.check_output(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.gnome.Mutter.IdleMonitor",
            "--object-path",
            "/org/gnome/Mutter/IdleMonitor/Core",
            "--method",
            "org.gnome.Mutter.IdleMonitor.GetIdletime",
        ],
        text=True,
        stderr=subprocess.PIPE,
        timeout=2,
    )
    result = re.fullmatch(r"\s*\(\s*(?:uint64\s+)?(\d+)\s*,\s*\)\s*", output)
    if not result:
        raise ValueError("Unerwartete Antwort von Mutter")
    return int(result.group(1)) / 1000
