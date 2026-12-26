"""Build and install a standalone Python ZIP app with Fish helpers."""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from .config import saved_in_git
from .objects import LABELS, NAMES
from .runtime import PACKAGE_ROOT, PROJECT_ROOT

MANIFEST = "term3d-install.json"
SHEBANG = b"#!/usr/bin/env python3\n"


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def build_executable():
    if PROJECT_ROOT.is_file():
        return PROJECT_ROOT.read_bytes()
    buffer = io.BytesIO()
    buffer.write(SHEBANG)
    files = {"__main__.py": b"from term3d.cli import run\nrun()\n"}
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        files[path.relative_to(PROJECT_ROOT).as_posix()] = path.read_bytes()
    manifest = {
        "format": "term3d-zipapp-1",
        "files": {name: _digest(data) for name, data in files.items()},
        "completion": _digest(fish_completion().encode()),
        "hook": _digest(FISH_START.encode()),
    }
    files[MANIFEST] = json.dumps(manifest, sort_keys=True).encode()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return buffer.getvalue()


def managed_manifest(data):
    """Recognize unmodified ZIP apps from earlier modular installations."""
    if not data or not data.startswith(SHEBANG):
        return None
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = json.loads(archive.read(MANIFEST))
            files = manifest["files"]
            if manifest["format"] != "term3d-zipapp-1" or not isinstance(files, dict):
                return None
            expected = set(files) | {MANIFEST}
            if set(archive.namelist()) != expected or len(archive.namelist()) != len(
                expected
            ):
                return None
            if "__main__.py" not in files or "term3d/cli.py" not in files:
                return None
            if any(
                _digest(archive.read(name)) != digest for name, digest in files.items()
            ):
                return None
            if not all(
                isinstance(manifest[key], str) for key in ("completion", "hook")
            ):
                return None
            return manifest
    except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile, RuntimeError):
        return None


def fish_completion():
    """Static completions from the same object registry as argparse."""
    lines = [
        "# Term3D – automatically generated Fish completions",
        "function __term3d_objects",
    ]
    for name, label in sorted(LABELS.items()):
        lines.append(f"    printf '%s\\t%s\\n' '{name}' '{label}'")
    lines.extend(
        [
            "end",
            "complete -c term3d -f",
            "complete -c term3d -l version -d 'Show version'",
            "complete -c term3d -s h -l help -d 'Show help'",
            "complete -c term3d -l object -x -a '(__term3d_objects)' -d 'Show a single object'",
            "complete -c term3d -l shell -x -a 'fish bash zsh' -d 'Shell for the idle monitor'",
        ]
    )
    for flag, text in {
        "saver": "Start the screensaver immediately",
        "preview": "Show each enabled object for six seconds",
        "watch": "Monitor idle time",
        "check": "Show effective configuration",
        "init": "Create configuration if missing",
        "update-config": "Back up and update configuration",
        "install-fish": "Install the command, autostart and completions",
    }.items():
        lines.append(f"complete -c term3d -l {flag} -d '{text}'")
    return "\n".join(lines) + "\n"


FISH_START = """# Term3D – for new interactive terminals only
if status is-interactive
    fish_add_path --global "$HOME/.local/bin"
    if isatty stdin; and isatty stdout; and not set -q TERM3D_OFF
        if not set -q TERM3D_SESSION; or test "$TERM3D_SESSION" != (command tty)
            if test -x "$HOME/.local/bin/term3d"; and "$HOME/.local/bin/term3d" --check >/dev/null
                exec "$HOME/.local/bin/term3d" --watch --shell fish
            end
        end
    end
end
"""


def previous_startup(data):
    # Accept only known startup files, including the manual
    # exec fix. Indentation and blank lines are ignored.
    def normalized(text):
        return [line.strip() for line in text.splitlines() if line.strip()]

    actual = normalized(data.decode("utf-8", errors="replace"))
    for v in range(3, 10):
        script = f"$HOME/.local/share/term3d/term3d_v{v}.py"
        # Keep the original German header for exact legacy-file recognition.
        original = f"""# Term3D – nur für neue interaktive Terminals
if status is-interactive; and isatty stdin; and isatty stdout; and not set -q TERM3D_OFF
    if not set -q TERM3D_SESSION; or test "$TERM3D_SESSION" != (command tty)
        if test -r "{script}"
            command python3 "{script}" --watch --shell fish
            and exit 0
        end
    end
end"""
        fixed = original.replace("command python3", "exec python3").replace(
            "and exit 0", ""
        )
        if actual in (normalized(original), normalized(fixed)):
            return True
    return False


def install_fish():
    target = Path.home() / ".local/bin/term3d"
    fish_dir = (
        Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "fish"
    )
    hook = fish_dir / "conf.d/term3d.fish"
    completion = fish_dir / "completions/term3d.fish"
    items = [
        (target, build_executable(), 0o755),
        (completion, fish_completion().encode(), 0o644),
        (hook, FISH_START.encode(), 0o644),
    ]
    # Automatically upgrade only unmodified original files from v10 to v20.
    previous = {
        # Original German startup hook used by earlier releases.
        hook: "4777a5131fb44681c9a89ef799f043a75e093a0eb792548327567266a0dab8b7",
        target: "de35949762d1212f09a5ae55a8419b19537ad5970148121fed20426fd09d8efe",
        completion: "23d4355d908838dcf1b7d9d31a12f50df8545eab28c455f234e43872b1cf7b18",
    }
    v11 = {
        target: "44ba4bf581b21718b3b2a0b307e940b2b2ad3a170d947e5270b09b81264ced2c",
        completion: "807d1a8e5c0547e2bb3a5695622a6ca105634f5467756cb305cf4d7117605c75",
    }
    v12 = {target: "3a09e62721afdd4f466e197cb8ada236f2acaaac32d20a27ea260ba2b1e90461"}
    v13 = {target: "37ea32684ffa3d4e263b93d12834ef350fd59f8a36652738e7672cecd8022783"}
    v14 = {
        target: "f59e9544e64dcb9c5007ce290189837c703a49802f53779e9a7a1a9581bad989",
        completion: "a34e58fc236a65505815e3c42971a587be0bf2b4cbf6b07f0cb2deb6b665ed72",
    }
    v15 = {
        target: "d7b519cf2d4a36e3f67d6e8e6383cc5017bd28eaeac11db55dd6da2d3901af42",
        completion: "ac26183dcab179d2d8ec51dc980ce94a9ccd0d986df4de85db62b777eee8f315",
    }
    v16 = {
        target: "456b4b59695516dfff57c78ef00b216be87dfd3bedefbba1d1fc49c369cdaa7a",
        completion: "c3b25740845dd6d1ec1c0d119d3c120ff113085e5e02ab43fdb0725108c4d08f",
    }
    v17 = {
        target: "3892f69fdab9bd361bb8b7b088fc6fdfcfd6aaac241ffe288d595894ef78d807",
        completion: "303e33caa3c33d219f2630fe3e34bd63e4b3ff5cb7d1a040aca5dfa614e2019a",
    }
    v20 = {
        target: "af367e54b31b4f4f1d42a6ec779c6cfbffb594711a8bdb18107f7f83fc35fce4",
        completion: "c2e1bf33451597bde8a352e860981246cc53b2f8203563ebc8a86121f6c2d494",
    }
    managed = {}
    if target.is_file() and not target.is_symlink():
        previous_bytes = target.read_bytes()
        manifest = managed_manifest(previous_bytes)
        if manifest:
            managed = {
                target: _digest(previous_bytes),
                completion: manifest["completion"],
                hook: manifest["hook"],
            }
    changes = []
    for path, content, mode in items:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"{path} is occupied. Installation aborted.")
        old = path.read_bytes() if path.exists() else None
        if (
            old is not None
            and old != content
            and not (path == hook and previous_startup(old))
            and hashlib.sha256(old).hexdigest()
            not in (
                previous.get(path),
                v11.get(path),
                v12.get(path),
                v13.get(path),
                v14.get(path),
                v15.get(path),
                v16.get(path),
                v17.get(path),
                v20.get(path),
                managed.get(path),
            )
        ):
            raise ValueError(f"{path} contains other data. No files overwritten.")
        if old != content or (path == target and not os.access(path, os.X_OK)):
            changes.append((path, content, mode, old))
    fish = shutil.which("fish")
    if fish:
        for path, content, _ in items[1:]:
            subprocess.run(
                [fish, "--no-config", "--no-execute"], input=content, check=True
            )
    for path, content, mode, old in changes:
        path.parent.mkdir(parents=True, exist_ok=True)
        if old is not None and old != content and not saved_in_git(path, old):
            with tempfile.NamedTemporaryFile(
                dir=path.parent, prefix="term3d.old.", suffix=".bak", delete=False
            ) as b:
                b.write(old)
            print("Backup:", b.name)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(content)
            os.fchmod(tmp.fileno(), mode)
        staging = Path(tmp.name)
        try:
            if old is None:
                os.link(staging, path)
            elif not path.is_symlink() and path.read_bytes() == old:
                os.replace(staging, path)
            else:
                raise ValueError(f"{path} changed during installation.")
        finally:
            staging.unlink(missing_ok=True)
    for path, _, _ in items:
        print(path)
    print("Active when Fish next starts. Test: term3d --check")
    if fish:
        result = subprocess.run(
            [
                fish,
                "--no-config",
                "-c",
                """source "$argv[1]"; complete -C 'term3d --object '""",
                str(completion),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        offered = {line.split("\t")[0] for line in result.stdout.splitlines()}
        if set(NAMES) <= offered:
            print(f"Fish completion test passed: all {len(NAMES)} objects available.")
        else:
            print(
                "Check Fish completions with Tab.",
                result.stderr,
                file=sys.stderr,
            )
