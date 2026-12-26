"""TOML configuration, validation and colors."""

import colorsys
import json
import os
import re
import subprocess
import tempfile
import tomllib
from pathlib import Path

from .objects import LABELS, NAMES

DEFAULT = {
    "idle_mode": "terminal",
    "idle_seconds": 300,
    "objects": list(NAMES),
    "shuffle": False,
    "switch_seconds": 20,
    "color": "logo",
    "custom_colors": {},
    "rainbow_seconds": 18,
    "interactive": True,
    "control_mode": "hotkey",
    "control_key": "space",
    "control_timeout": 30,
    "show_statusbar": True,
    "exit_on_focus": True,
    "exit_on_click": True,
    "period": 8,
    "width": 54,
    "fps": 25,
    "particles": True,
    "clock": False,
}


def template(c):
    """Preserve the order of enabled objects when updating the configuration."""
    lines = [
        "# Term3D · Python 3.11 or later",
        "# h/l and j/k rotate, +/- speed, i/o zoom, Space pause, c color, n next, q quit",
        "# terminal = current shell or shared Zellij session, gnome = entire desktop with a separate Kitty window",
        f'idle_mode = "{c["idle_mode"]}"',
        "# Idle time in seconds. 0 disables automatic activation.",
        f"idle_seconds = {c['idle_seconds']}",
        "",
        "# Prefix an object name with # to disable it. Keep the commas.",
        "# At least one object must remain enabled. This order applies when shuffle = false.",
        "objects = [",
    ]
    for name in dict.fromkeys([*c["objects"], *NAMES]):
        marker = "  " if name in c["objects"] else "# "
        lines.append(f'    {marker}"{name}",'.ljust(22) + "# " + LABELS[name])
    lines.extend(["]", ""])
    comments = {
        "switch_seconds": "Seconds per object including the transition",
        "color": (
            "\n# logo, arch, mint, amber, violet, ice, white, red, gold, orange, #RRGGBB, cycle or rainbow\n"
            "# logo uses the original colors of each object."
        ),
        "interactive": "\n# Screensaver controls (--watch and --saver)",
        "control_mode": "hotkey = activation key, direct = immediate control, disabled = any key exits",
        "control_key": "space, tab or a printable ASCII character other than q and Q",
        "control_timeout": "Seconds before returning to the animation, 0 = no timeout",
        "period": "\n# Seconds per revolution",
        "width": "Maximum initial width in characters",
        "fps": "Frames per second",
    }
    for key in DEFAULT:
        if key in ("idle_mode", "idle_seconds", "objects"):
            continue
        if key == "custom_colors":
            lines.append(
                '# Custom colors for c and cycle, e.g. custom_colors = { pink = "#FF1493" }'
            )
            entries = [f'{name} = "{value}"' for name, value in c[key].items()]
            lines.append("custom_colors = {" + ", ".join(entries) + "}")
            continue
        if key in comments:
            info = comments[key]
            lines.append(info if info.startswith("\n") else "# " + info)
        lines.append(key + " = " + json.dumps(c[key]))
    return "\n".join(lines) + "\n"


def saved_in_git(path, data):
    # Skip the backup only if the last Git commit contains identical bytes.
    try:
        result = subprocess.run(
            ["git", "-C", str(path.parent), "cat-file", "blob", "HEAD:./" + path.name],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return result.returncode == 0 and result.stdout == data
    except (OSError, subprocess.TimeoutExpired):
        return False


def install_config(c, update):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    data = template(c)
    if tomllib.loads(data) != c:
        raise ValueError("Failed to generate the configuration")
    if not CONFIG.exists():
        with CONFIG.open("x", encoding="utf-8") as f:
            f.write(data)
        print("Created:", CONFIG)
    elif not update or CONFIG.read_text(encoding="utf-8") == data:
        print("Unchanged:", CONFIG)
    else:
        if CONFIG.is_symlink():
            raise ValueError(
                "The configuration is a symbolic link. Edit the target manually."
            )
        old = CONFIG.read_bytes()
        if not saved_in_git(CONFIG, old):
            with tempfile.NamedTemporaryFile(
                dir=CONFIG.parent, prefix="config.toml.", suffix=".bak", delete=False
            ) as backup:
                backup.write(old)
            print("Backup:", backup.name)
        with tempfile.NamedTemporaryFile(
            dir=CONFIG.parent, mode="w", encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(data)
        os.replace(tmp.name, CONFIG)
        print("Updated:", CONFIG)


PALETTE = {
    "arch": (22, 162, 253),
    "mint": (40, 232, 159),
    "amber": (255, 163, 43),
    "violet": (167, 101, 255),
    "ice": (140, 224, 255),
    "white": (255, 255, 255),
    "red": (255, 0, 0),
    "gold": (255, 215, 0),
    "orange": (255, 128, 0),
}


def palette(c):
    return {
        **PALETTE,
        **{
            k: tuple(bytes.fromhex(v[1:]))
            for k, v in c.get("custom_colors", {}).items()
        },
    }


CONFIG = Path.home() / ".config/term3d/config.toml"


def config():
    c = {**DEFAULT, "objects": DEFAULT["objects"].copy()}
    if CONFIG.exists():
        custom = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
        for key, value in custom.items():
            if key not in c:
                raise ValueError(f"Unknown setting {key}")
            if isinstance(c[key], bool) and type(value) is not bool:
                raise ValueError(key + " must be true or false")
        c.update(custom)
    for k, lo, hi in [
        ("width", 8, 160),
        ("period", 1, 600),
        ("fps", 1, 60),
        ("switch_seconds", 4, 86400),
        ("idle_seconds", 0, 86400),
        ("rainbow_seconds", 1, 600),
    ]:
        if type(c[k]) is not int or not lo <= c[k] <= hi:
            raise ValueError(f"{k} must be an integer between {lo} and {hi}")
    if c["idle_mode"] not in ("terminal", "gnome"):
        raise ValueError('idle_mode must be "terminal" or "gnome"')
    if c["control_mode"] not in ("hotkey", "direct", "disabled"):
        raise ValueError("control_mode must be hotkey, direct or disabled")
    key = c["control_key"]
    if not isinstance(key, str) or not (
        key in ("space", "tab")
        or (len(key) == 1 and "!" <= key <= "~" and key not in "qQ")
    ):
        raise ValueError(
            "control_key must be space, tab or an ASCII character other than q/Q"
        )
    if type(c["control_timeout"]) is not int or not 0 <= c["control_timeout"] <= 86400:
        raise ValueError("control_timeout must be between 0 and 86400")
    objs = c["objects"]
    if not isinstance(objs, list) or not objs or any(x not in NAMES for x in objs):
        raise ValueError(
            "objects must contain at least one entry from " + ", ".join(NAMES)
        )
    c["objects"] = list(dict.fromkeys(objs))
    custom = c["custom_colors"]
    if not isinstance(custom, dict):
        # Invalid configuration values are reported as ValueError.
        raise ValueError("custom_colors must be a TOML table")  # noqa: TRY004
    for k, v in custom.items():
        if not re.fullmatch("[a-z][a-z0-9_-]{0,30}", k) or k in (
            *PALETTE,
            "logo",
            "cycle",
            "rainbow",
        ):
            raise ValueError(f"Invalid or reserved color name: {k}")
        if not isinstance(v, str) or not re.fullmatch("#[0-9a-fA-F]{6}", v):
            raise ValueError(f"Color {k} must use the #RRGGBB format")
    color = c["color"]
    if not isinstance(color, str) or (
        color not in (*palette(c), "logo", "cycle", "rainbow")
        and not re.fullmatch("#[0-9a-fA-F]{6}", color)
    ):
        raise ValueError("Invalid color")
    return c


def tint(c, index, elapsed):
    mode = c["color"]
    if mode == "logo":
        return None
    if mode == "cycle":
        values = list(palette(c).values())
        return values[index % len(values)]
    if mode == "rainbow":
        return tuple(
            round(x * 255)
            for x in colorsys.hsv_to_rgb(
                (0.57 + elapsed / c["rainbow_seconds"]) % 1, 0.79, 0.96
            )
        )
    if mode.startswith("#"):
        return bytes.fromhex(mode[1:])
    return palette(c)[mode]
