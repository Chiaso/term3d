"""Interaktive Animationsschleife und Tastatursteuerung."""

import fcntl
import math
import os
import random
import re
import select
import signal
import struct
import subprocess
import termios
import threading
import time
import tty
from math import tau

from .config import palette, tint
from .objects import LABELS
from .renderer import ESC, material_colors, render
from .runtime import gnome_idle


def monitor_desktop(stop, activity):
    """Ermittle die Zeit der letzten Benutzereingabe außerhalb der Render-Schleife."""
    while not stop.is_set():
        try:
            idle = gnome_idle()
            activity[0] = time.monotonic() - idle
        except (OSError, ValueError, subprocess.SubprocessError):
            # Die lokale Bedienung funktioniert auch bei einem D-Bus-Ausfall.
            pass
        stop.wait(0.25)


def animate(args, c, master=None, modes=None, group=None):
    if args.preview:
        c.update(shuffle=False, switch_seconds=6)
    playlist = c["objects"].copy()
    objects = [args.object] if args.object else playlist
    if c["shuffle"]:
        random.shuffle(objects)
    if master is None:

        def stop(*_):
            raise SystemExit(0)

        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, stop)
    automatic = master is not None or args.desktop
    wake = automatic or args.saver
    modes = modes or set()
    extra = [n for n in (1004, 1006, 1000) if n not in modes] if wake else []
    focus_lost = not args.desktop
    mode = c["control_mode"] if c["interactive"] else "disabled"
    hotkey = {"space": " ", "tab": chr(9)}.get(c["control_key"], c["control_key"])
    editing = help_open = False
    last_key = 0.0
    desktop = args.desktop and group is None
    local_input = time.monotonic()
    activity = [0.0]
    pending_wake = None
    stop_monitor = threading.Event()
    if desktop:
        threading.Thread(
            target=monitor_desktop, args=(stop_monitor, activity), daemon=True
        ).start()
    original_color = c["color"]
    enable = "".join(f"{ESC}?{n}h" for n in extra)
    disable = "".join(f"{ESC}?{n}l" for n in reversed(extra))
    if wake:
        disable += "".join(
            f"{ESC}?{n}h" for n in (1000, 1002, 1003, 1004, 1006) if n in modes
        )
    old = termios.tcgetattr(0)
    previous = time.monotonic()
    elapsed = age = angle = pitch = 0.0
    speed = 1.0
    paused = False
    width = c["width"]
    colors = list(dict.fromkeys(["logo", *palette(c), "rainbow", "cycle", c["color"]]))

    period = c["period"]
    index = 0
    size = None
    duration = c["switch_seconds"]
    intro = 1.25 if c["particles"] else 0
    try:
        tty.setraw(0, termios.TCSANOW)
        print(ESC + "?1049h" + ESC + "?25l" + ESC + "0m" + enable, end="", flush=True)
        while True:
            now = time.monotonic()
            if group and group.stamp() != args.overlay:
                return
            # Zeit für die Zustellung der lokalen Taste an Kitty lassen.
            # Eine neue globale Eingabe beendet auch eine pausierte Animation.
            if desktop and activity[0] > local_input + 0.08:
                if pending_wake is None:
                    pending_wake = now
                elif now - pending_wake >= 0.18:
                    return
            else:
                pending_wake = None
            delta = now - previous
            previous = now
            if (
                editing
                and c["control_timeout"]
                and now - last_key >= c["control_timeout"]
            ):
                editing = help_open = paused = False
                age = intro
                delta = 0.0
            changing = not editing and (len(objects) > 1 or args.preview)
            if not paused:
                elapsed += delta
                before = age
                age += delta
                if changing and age >= duration:
                    index += 1
                    if args.preview and index >= len(objects):
                        break
                    if c["shuffle"] and index % len(objects) == 0:
                        last = objects[-1]
                        random.shuffle(objects)
                        if objects[0] == last:
                            objects.reverse()
                    age %= duration
                    before = angle = 0.0
                end = duration - intro if changing else math.inf
                active = max(0.0, min(age, end) - max(before, intro))
                period = duration - 2 * intro if args.preview else c["period"]
                angle = (angle + tau * active * speed / period) % tau
            remaining = duration - age if changing else math.inf
            progress = min(1.0, age / intro, remaining / intro) if intro else 1.0
            name = objects[index % len(objects)]
            rgb = tint(
                c, index if len(objects) > 1 else int(elapsed / duration), elapsed
            )
            rows, cols, px, py = struct.unpack(
                "HHHH", fcntl.ioctl(1, termios.TIOCGWINSZ, bytes(8))
            )
            ratio = py * cols / (px * rows) if px and rows else 2.0
            if not 1 <= ratio <= 3:
                ratio = 2.0
            bar = (editing and c["show_statusbar"]) or help_open
            footer = min(rows - 2, (4 if help_open else 2)) if bar and rows >= 4 else 0
            area = rows - footer
            new = (cols, rows, ratio, width, footer)
            out = [ESC + "?2026h"]
            if size != new:
                out.append(ESC + "2J")
                size = new
            w = min(width, cols - 2, int((area - 2) * ratio))
            if w >= 8:
                h = round(w / ratio)
                for i, line in enumerate(
                    render(angle, w, h, ratio, progress, name, rgb, pitch)
                ):
                    out.append(
                        f"{ESC}{1 + (area - h) // 2 + i};{1 + (cols - w) // 2}H" + line
                    )
            if footer and cols > 2:
                state = "PAUSE" if paused else "INTERAKTIV"
                zoom = round(
                    100 * w / max(1, min(c["width"], cols - 2, int((area - 2) * ratio)))
                )
                caption = (
                    f" {state} | {LABELS[name]} {index % len(objects) + 1}/{len(objects)}"
                    f" | {zoom}% | {period / speed:.1f} s/U | {c['color']} | Ziel {c['fps']} FPS"
                )
                hints = [" ? Hilfe   Esc zurück   q Ende   n/p Motiv   Leertaste Pause"]
                if help_open:
                    hints = [
                        " h/l horizontal   j/k vertikal   i/o Zoom   +/- Tempo",
                        " n/p Motiv   c Farbe   r Ansicht zurücksetzen   Leertaste Pause",
                        " ? Hilfe schließen   Esc zurück   q Ende",
                    ]
                for pos, line in enumerate(([caption] + hints)[:footer]):
                    style = (
                        "38;2;40;40;40;48;2;250;189;47"
                        if not pos
                        else "38;2;235;219;178;48;2;60;56;54"
                    )
                    out.append(
                        f"{ESC}{area + 1 + pos};1H{ESC}{style}m"
                        + line[: cols - 1].ljust(cols - 1)
                        + ESC
                        + "0m"
                    )
            elif c["clock"] and rows > 3 and cols >= 10:
                out.append(
                    f"{ESC}{rows};{(cols - 8) // 2 + 1}H{ESC}0m"
                    + time.strftime("%H:%M:%S")
                )
            print("".join(out) + ESC + "?2026l", end="", flush=True)
            wait = 0.2 if paused else max(0, now + 1 / c["fps"] - time.monotonic())
            ready = select.select(
                [0, master] if master is not None else [0], [], [], wait
            )[0]
            if master in ready:
                return
            if 0 in ready:
                keys = os.read(0, 4096)
                if not keys:
                    return
                # Eingabesequenzen für Fokus und Maus nicht als normale Tasten werten.
                if (
                    keys.endswith(b"\x1b") or re.search(rb"\x1b\[(?:<[0-9;]*)?$", keys)
                ) and select.select([0], [], [], 0.025)[0]:
                    keys += os.read(0, 4096)
                events = re.findall(
                    rb"\x1b\[(?:[IO]|<[0-9;]+[mM]|M...)|.", keys, re.DOTALL
                )
                for event in events:
                    if wake and event == b"\x1b[O":
                        focus_lost = True
                        continue
                    if wake and event == b"\x1b[I":
                        if c["exit_on_focus"] and focus_lost and not editing:
                            return
                        focus_lost = False
                        continue
                    if wake and event.startswith((b"\x1b[<", b"\x1b[M")):
                        local_input = time.monotonic()
                        if c["exit_on_click"] and not editing:
                            return
                        continue
                    local_input = time.monotonic()
                    key = chr(event[0])
                    if key in ("q", "Q", chr(3)):
                        return
                    if key == chr(27):
                        if editing or help_open:
                            editing = help_open = paused = False
                            age = intro
                            previous = time.monotonic()
                            continue
                        return
                    if wake and not editing:
                        if mode == "disabled":
                            return
                        if mode == "hotkey" and key != hotkey:
                            return
                        editing = True
                        age = intro
                        last_key = time.monotonic()
                        if mode == "hotkey":
                            continue
                    last_key = time.monotonic()
                    if key == "?":
                        help_open = not help_open
                    elif key == "r":
                        speed = 1.0
                        width = c["width"]
                        pitch = angle = 0.0
                        age = intro
                        c["color"] = original_color
                    elif key in "hl":
                        angle += math.radians(10 if key == "l" else -10)
                    elif key in "jk":
                        pitch += math.radians(10 if key == "k" else -10)
                    elif key in "+-":
                        speed = min(
                            8.0, max(0.125, speed * (1.25 if key == "+" else 0.8))
                        )
                    elif key in "io":
                        limit = max(8, min(160, cols - 2, int((area - 2) * ratio)))
                        width = min(
                            limit, max(8, min(width, limit) + (4 if key == "i" else -4))
                        )
                    elif key == " ":
                        paused = not paused
                        previous = time.monotonic()
                        if paused and age < intro:
                            age = intro
                        elif paused and progress < 1:
                            age = duration - intro
                    elif key == "c":
                        pos = colors.index(c["color"])
                        slot = index if len(objects) > 1 else int(elapsed / duration)
                        current = material_colors(name, tint(c, slot, elapsed))
                        for offset in range(1, len(colors) + 1):
                            c["color"] = colors[(pos + offset) % len(colors)]
                            if material_colors(name, tint(c, slot, elapsed)) != current:
                                break
                    elif key in "np":
                        if len(objects) > 1:
                            index = (index + (1 if key == "n" else -1)) % len(objects)
                            age = intro
                            angle = 0.0
                            previous = time.monotonic()
                    elif wake and mode == "direct":
                        return
    finally:
        stop_monitor.set()
        termios.tcsetattr(0, termios.TCSANOW, old)
        cursor = "?25l" if master is not None and 25 not in modes else "?25h"
        print(
            disable + ESC + "?2026l" + ESC + "0m" + ESC + "?1049l" + ESC + cursor,
            end="",
            flush=True,
        )
