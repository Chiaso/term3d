"""Terminal-, GNOME- und Zellij-Leerlaufüberwachung."""

import errno
import fcntl
import hashlib
import os
import pty
import re
import select
import signal
import subprocess
import sys
import termios
import threading
import time
import tty
from pathlib import Path

from .animation import animate
from .config import CONFIG, config
from .runtime import entry_command, gnome_idle


def send(fd, data):
    while data:
        data = data[os.write(fd, data) :]


def desktop_watch(args, stop, settings):
    # Die D-Bus-Abfrage darf weder Tasteneingaben noch Shell-Ausgaben blockieren.
    folder = (
        Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache") / "term3d"
    )
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    child = None
    fired = False
    warned = False
    with (folder / "gnome.lock").open("a") as lock:
        owner = False
        try:
            while not stop.is_set():
                c = settings()
                if c["idle_mode"] != "gnome" or not c["idle_seconds"]:
                    break
                if not owner:
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        owner = True
                    except BlockingIOError:
                        stop.wait(1)
                        continue
                try:
                    if child and child.poll() is None:
                        # Das GNOME-Fenster beobachtet die Aktivität selbst.
                        fired = True
                        stop.wait(0.35)
                        continue
                    idle = gnome_idle()
                    if stop.is_set():
                        break
                    if idle < c["idle_seconds"]:
                        fired = False
                    elif not fired and (child is None or child.poll() is not None):
                        cmd = [
                            "kitty",
                            "--title",
                            "Term3D",
                            *entry_command(),
                            "--desktop",
                        ]
                        if args.object:
                            cmd.extend(["--object", args.object])
                        child = subprocess.Popen(
                            cmd,
                            start_new_session=True,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            env={**os.environ, "TERM3D_OFF": "1"},
                        )
                        fired = True
                    warned = False
                    stop.wait(
                        0.35 if fired else min(5, max(0.2, c["idle_seconds"] - idle))
                    )
                except (ValueError, OSError, subprocess.SubprocessError) as error:
                    if not warned:
                        print(
                            "\r\nTerm3D: GNOME-Modus benötigt Mutter, gdbus und Kitty.",
                            error,
                            file=sys.stderr,
                            flush=True,
                        )
                        warned = True
                    stop.wait(10)
        finally:
            if child and child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass


class ZellijGroup:
    """Gemeinsame Aktivität pro Zellij-Sitzung, ohne Speicherung von Eingaben."""

    def __init__(self):
        session = os.environ.get("ZELLIJ_SESSION_NAME", "")
        self.session = session
        self.pane = os.environ.get("ZELLIJ_PANE_ID", "").removeprefix("terminal_")
        root = Path(os.environ.get("XDG_RUNTIME_DIR") or Path.home() / ".cache")
        self.folder = (
            root / "term3d" / ("z-" + hashlib.sha256(session.encode()).hexdigest()[:32])
        )
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.clock = self.folder / "activity"
        self.clock.open("a").close()
        self.cli = ["zellij", "--session", session]
        self.last_note = 0.0

    def note(self, force=False):
        now = time.monotonic()
        if force or now - self.last_note >= 0.05:
            os.utime(self.clock, None)
            self.last_note = now

    def stamp(self):
        return self.clock.stat().st_mtime_ns

    def lock(self, key):
        f = (self.folder / key).open("a")
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            f.close()
            return None
        return f

    def focused(self):
        # Nur bei eindeutiger Zuordnung zum aktiven Client starten.
        report = subprocess.check_output(
            self.cli + ["action", "list-clients"],
            stdin=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=2,
            text=True,
        )
        clients = [
            line.split()[1]
            for line in report.splitlines()
            if len(line.split()) >= 2 and line.split()[0].isdigit()
        ]
        return clients[0] if len(clients) == 1 else None

    def supervise(self, args, stop, settings):
        if not self.pane.isdigit() or not self.session:
            print("Term3D: Zellij-Sitzung oder Pane-ID fehlt.", file=sys.stderr)
            return
        registered = self.lock("terminal_" + self.pane)
        if not registered:
            return
        with registered:
            self.note(True)
            while not stop.is_set():
                leader = self.lock("leader")
                if leader:
                    with leader:
                        self.monitor(args, stop, settings)
                    return
                stop.wait(1)

    def monitor(self, args, stop, settings):
        warned = False
        while not stop.is_set():
            c = settings()
            delay = c["idle_seconds"]
            if not delay or c["idle_mode"] != "terminal":
                stop.wait(0.5)
                continue
            stamp = self.stamp()
            remaining = delay - (time.time_ns() - stamp) / 1e9
            if remaining > 0:
                stop.wait(min(1.0, remaining))
                continue
            probe = self.lock("overlay")
            if not probe:
                stop.wait(0.5)
                continue
            probe.close()
            try:
                current = self.focused()
                if not current or not re.fullmatch(r"terminal_[0-9]+", current):
                    stop.wait(2)
                    continue
                # Ein unüberwachtes aktives Pane darf nicht überdeckt werden.
                check = self.lock(current)
                if check:
                    check.close()
                    self.note(True)
                    continue
                if stop.is_set() or self.stamp() != stamp:
                    continue
                command = self.cli + [
                    "run",
                    "--floating",
                    "--borderless",
                    "true",
                    "--x",
                    "0",
                    "--y",
                    "0",
                    "--width",
                    "100%",
                    "--height",
                    "100%",
                    "--close-on-exit",
                    "--name",
                    "Term3D",
                    "--",
                    *entry_command(),
                    "--desktop",
                    "--overlay",
                    str(stamp),
                ]
                if args.object:
                    command.extend(["--object", args.object])
                subprocess.run(
                    command,
                    check=True,
                    timeout=4,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                warned = False
                stop.wait(2)
            except (subprocess.SubprocessError, OSError) as exc:
                if not warned:
                    detail = getattr(exc, "stderr", None) or str(exc)
                    if isinstance(detail, bytes):
                        detail = detail.decode(errors="replace")
                    print(
                        "\r\nTerm3D: Zellij:",
                        detail.strip()[:300],
                        file=sys.stderr,
                        flush=True,
                    )
                    warned = True
                stop.wait(10)

    def show(self, args, c):
        guard = self.lock("overlay")
        if not guard:
            return
        with guard:
            if (
                self.stamp() != args.overlay
                or c["idle_mode"] != "terminal"
                or not c["idle_seconds"]
            ):
                return
            try:
                animate(args, c, group=self)
            finally:
                self.note(True)


def watch(args, shell):
    """Eine interaktive Shell im eigenen Pseudoterminal, mit wählbarem Leerlaufmodus."""
    if os.getenv("TERM3D_SESSION") == os.ttyname(0):
        raise ValueError("Term3D läuft in diesem Terminal bereits.")
    cfg = config()
    group = (
        ZellijGroup()
        if any(
            os.getenv(k) for k in ("ZELLIJ", "ZELLIJ_SESSION_NAME", "ZELLIJ_PANE_ID")
        )
        else None
    )
    original = termios.tcgetattr(0)
    initial = fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8))
    # Das Kind erbt die normalen Zeileneinstellungen, erst danach wird der
    # äußere Anschluss in den Rohmodus versetzt.
    pid, master = pty.fork()
    if pid == 0:
        try:
            termios.tcsetattr(0, termios.TCSANOW, original)
            fcntl.ioctl(0, termios.TIOCSWINSZ, initial)
            os.environ["TERM3D_SESSION"] = os.ttyname(0)
            os.execvp(shell, [shell, "-i"])
        except OSError as error:
            print(error, file=sys.stderr, flush=True)
            os._exit(127)

    def resize(*_):
        try:
            size = fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8))
            fcntl.ioctl(master, termios.TIOCSWINSZ, size)
        except OSError:
            pass

    def stop(*_):
        raise SystemExit(0)

    previous = {
        sig: signal.signal(sig, stop)
        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
    }
    previous[signal.SIGWINCH] = signal.signal(signal.SIGWINCH, resize)
    last = time.monotonic()
    tail = b""
    modes = {25}
    pending = bytearray()
    changed = CONFIG.stat().st_mtime_ns if CONFIG.exists() else None
    check_at = 0.0
    worker = None
    stop_worker = threading.Event()
    status = None
    session_stop = threading.Event()
    observer = None
    try:
        if group:
            observer = threading.Thread(
                target=group.supervise,
                args=(args, session_stop, lambda: cfg),
                daemon=True,
            )
            observer.start()
        tty.setraw(0, termios.TCSANOW)
        os.set_blocking(master, False)
        while True:
            # Nie eine zweite Vollbildansicht über Vim, less oder Zellij legen.
            if time.monotonic() >= check_at:
                check_at = time.monotonic() + 1
                try:
                    stamp = CONFIG.stat().st_mtime_ns if CONFIG.exists() else None
                    if stamp != changed:
                        changed = stamp
                        cfg = config()
                        if group:
                            group.note(True)
                        last = time.monotonic()
                except (OSError, ValueError) as error:
                    send(2, ("\r\nTerm3D: " + str(error) + "\r\n").encode())
                if cfg["idle_mode"] == "gnome" and cfg["idle_seconds"]:
                    if worker is None or not worker.is_alive():
                        stop_worker = threading.Event()
                        # Intentionally read the latest configuration.
                        worker = threading.Thread(
                            target=desktop_watch,
                            args=(args, stop_worker, lambda: cfg),  # noqa: B023
                            daemon=True,
                        )
                        worker.start()
                else:
                    stop_worker.set()
            delay = cfg["idle_seconds"] if cfg["idle_mode"] == "terminal" else 0
            left = delay - (time.monotonic() - last)
            can_start = (
                group is None
                and bool(delay)
                and not pending
                and not modes.intersection({47, 1047, 1049})
            )
            timeout = min(1.0, max(0.0, left)) if can_start else 1.0
            ready, writable, _ = select.select(
                [0, master] if len(pending) < 65536 else [master],
                [master] if pending else [],
                [],
                timeout,
            )
            if master in ready:
                try:
                    output = os.read(master, 65536)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not output:
                    break
                data = tail + output
                for m in re.finditer(rb"\x1b\[\?([0-9;]{1,48})([hl])", data):
                    if m.end() <= len(tail):
                        continue
                    for part in m[1].split(b";"):
                        if not part:
                            continue
                        value = int(part)
                        if value in (47, 1047, 1049, 1000, 1002, 1003, 1004, 1006, 25):
                            (modes.add if m[2] == b"h" else modes.discard)(value)
                tail = data[-56:]
                send(1, output)
            if 0 in ready:
                chunk = os.read(0, 65536)
                if not chunk:
                    break
                pending.extend(chunk)
            if writable:
                try:
                    del pending[: os.write(master, pending)]
                except BlockingIOError:
                    pass
            if ready or writable:
                if group and (ready or not pending):
                    group.note(force=0 in ready)
                last = time.monotonic()
                continue
            if can_start and time.monotonic() - last >= delay:
                animate(args, dict(cfg), master, modes)
                last = time.monotonic()
    finally:
        session_stop.set()
        stop_worker.set()
        termios.tcsetattr(0, termios.TCSANOW, original)
        if worker:
            worker.join(timeout=3.5)
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        os.close(master)
        # Beim Schließen der PTY erhält die Shell SIGHUP.
        for _ in range(25):
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                break
            time.sleep(0.01)
    if done:
        return os.waitstatus_to_exitcode(status)
