# Term3D

A 3D screensaver for Linux terminals, written in pure Python.

Term3D renders rotating three-dimensional objects using Unicode Braille
characters and 24-bit ANSI colors. Each character represents a grid of 2 × 4
dots. A software renderer handles perspective-free projection, hidden surfaces,
and lighting without a graphics library.

| Bass clef | Trefoil knot |
| :---: | :---: |
| ![Rotating gold bass clef](docs/bass.gif) | ![Rotating violet trefoil knot](docs/knot.gif) |

*Animated previews generated from the actual Braille masks and colors of the
Term3D renderer. Dot appearance may vary with your terminal font.*

## Full demonstration

The video was recorded before the trefoil knot was added.

https://github.com/user-attachments/assets/b2009e55-b9c5-44b2-b26c-167eafecb14d

## Features

- Eleven built-in 3D objects, including Linux logos and mathematical shapes.
- Original object colors, custom RGB colors, and animated color schemes.
- Configurable rotation speed, size, frame rate, and particle transitions.
- Interactive rotation, zoom, pause, and object selection.
- Idle activation in the terminal or on the GNOME desktop.
- Zellij session integration and Fish shell completions.
- No third-party Python packages required at runtime.

## Requirements

- Linux with Python 3.11 or later.
- A terminal supporting Unicode Braille and ANSI true color.
- Kitty and Fish for the built-in automatic activation workflow.
- GNOME mode requires Mutter and `gdbus`; Zellij integration requires the
  Zellij CLI.

## Quick start

From the project directory:

```fish
python3 run.py --version
python3 run.py --object bass
```

Press `q` to quit. To preview every enabled object for six seconds:

```fish
python3 run.py --preview
```

## Installation

The built-in installer sets up Term3D for Fish:

```fish
python3 run.py --install-fish
term3d --init
term3d --check
```

The installer creates a standalone Python ZIP app at
`~/.local/bin/term3d`, along with Fish completions and autostart integration.
Once installed, the executable no longer needs the source directory.
Make sure `~/.local/bin` is on your PATH.

Restart the affected terminal windows or shells to activate the integration
or replace existing idle monitors.

Known original installations of v17 and v20 are recognized. Unrecognized or
manually modified files are protected against accidental overwrites. The
installed ZIP app incorporates a checksum manifest for subsequent upgrades.
Existing files are backed up unless Git already contains an identical copy.

## Usage

```fish
term3d --preview
term3d --object torus
term3d --saver
term3d --help
```

All animation commands must run in the foreground.

### Keyboard controls

| Key | Action |
| --- | --- |
| `h` / `l` | Rotate horizontally |
| `j` / `k` | Rotate vertically |
| `i` / `o` | Zoom in / out |
| `+` / `-` | Increase / decrease rotation speed |
| Space | Pause / resume |
| `c` | Change color |
| `n` / `p` | Next / previous object |
| `r` | Reset view |
| `?` | Toggle help |
| Esc | Leave interactive mode or quit |
| `q` | Quit |

In automatic screensaver mode, the default control key is Space. Press it
first to activate interactive controls.

## Configuration

The configuration file is `~/.config/term3d/config.toml`. Create it using
`term3d --init` if it does not exist. Installation leaves existing
configuration files unchanged.

Example settings (excerpt):

```toml
idle_mode = "terminal"
idle_seconds = 300
objects = ["bass", "arch", "debian", "torus"]
shuffle = false
switch_seconds = 20
color = "logo"
period = 8
width = 54
fps = 25
particles = true
clock = false
```

Set `idle_mode = "gnome"` to monitor desktop-wide inactivity instead.
Set `idle_seconds = 0` to disable automatic activation.
The color setting `logo` uses each object's original colors; named colors,
hex RGB values, `cycle`, and `rainbow` are also available.

```fish
term3d --check
term3d --update-config
```

The first command displays the effective configuration. The second adds missing
entries while retaining existing settings and enabled/disabled objects.

## Built-in objects

| ID | Object |
| --- | --- |
| `bass` | Bass clef |
| `arch` | Arch Linux |
| `debian` | Debian swirl |
| `chatgpt` | ChatGPT |
| `android` | Android |
| `gnome` | GNOME |
| `ubuntu` | Ubuntu |
| `steinbock` | Capricorn |
| `torus` | Torus |
| `music-heart` | Music heart |
| `knot` | Trefoil knot |

## How to create a new object

Every object is an independent Python module in
[`term3d/objects/`](term3d/objects/). There is no separate plugin API.

An object defines a stable command-line ID (`NAME`), a display name
(`LABEL`), a list of RGB material colors (`COLORS`), and a
`build_mesh()` function. The function returns vertices and faces.

### Example: bass clef

Here is the complete source of [`bass.py`](term3d/objects/bass.py):

```python
"""3D object: Bass clef."""

from ..geometry import MeshBuilder

NAME = "bass"
LABEL = "Bass clef"
COLORS = [(255, 185, 69)]


def build_mesh():
    builder = MeshBuilder()

    def bez(a, b, c, d):
        return [
            tuple(
                (1 - t) ** 3 * p
                + 3 * t * (1 - t) ** 2 * q
                + 3 * t * t * (1 - t) * r
                + t**3 * s
                for p, q, r, s in zip(a, b, c, d)
            )
            for t in (i / 20 for i in range(20))
        ]

    builder.shape(
        bez((15, 95), (42, 79), (54, 57), (54, 33))
        + bez((54, 33), (54, 4), (24, 2), (19, 29))
        + bez((19, 29), (17, 34), (14, 37), (13, 32))
        + bez((13, 32), (13, -3), (72, -7), (71, 34))
        + bez((71, 34), (70, 65), (43, 84), (16, 98)),
        0,
        6,
    )
    builder.oval(25, 33, 12, 12, 0, 6)
    for y in (22, 48):
        builder.oval(84, y, 6, 6, 0, 6)
    return builder.result()
```

The cubic Bézier curves describe the outline in two dimensions.
`MeshBuilder.shape()` extrudes the outline into a solid with front, back,
and side faces. `MeshBuilder.oval()` adds the circular parts.

To add your own object:

1. Create a new Python file in `term3d/objects/` with the same four definitions.
2. Import it in `term3d/objects/__init__.py` and append it to `_MODULES`.
   The registry supplies the CLI choices, object names and colors.
3. Preview it with `python3 run.py --object YOUR_ID`.
4. Add or update tests as appropriate.
5. Reinstall with `python3 run.py --install-fish`, then use
   `term3d --update-config` and enable the object in the configuration if needed.

Keep existing IDs stable so that older configuration files remain compatible.

## Project structure

```text
run.py
term3d/
  __init__.py
  __main__.py
  cli.py           Arguments and program entry point
  config.py        TOML, colors and validation
  geometry.py      Shared geometry and mesh utilities
  renderer.py      Projection, Z-buffer, lighting and Braille
  animation.py     Rotation, display and keyboard controls
  idle.py          Terminal, GNOME and Zellij idle monitoring
  runtime.py       Platform utilities and entry path
  install.py       ZIP app and Fish installation
  objects/
    __init__.py    Object registry and order
    bass.py
    arch.py
    debian.py
    chatgpt.py
    android.py
    gnome.py
    ubuntu.py
    steinbock.py
    torus.py
    music_heart.py
    knot.py
tests/
  test_term3d.py
  render_v20.json
```

## Tests

```fish
python3 -m unittest discover -s tests -v
```

The regression tests compare 60 rendered ANSI frames against checksums from
version 20. Differences in numerical libraries may cause rounding differences
affecting individual pixels.

For development, Ruff provides linting and formatting checks:

```fish
ruff check .
ruff format --check .
```

## License

The original Term3D source code is licensed under the
[MIT License](LICENSE).

Copyright (c) 2026 Chiaso.

Third-party logos and trademarks are not covered by the MIT License
and remain subject to their respective owners' terms.

Term3D is an independent project and is not affiliated with or
endorsed by the respective trademark owners.

See [Third-party notices](THIRD_PARTY_NOTICES.md) for attribution
and applicable third-party license information.
