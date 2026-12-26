"""Regression tests without external packages."""

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from term3d.config import DEFAULT, config, template
from term3d.install import build_executable, managed_manifest
from term3d.objects import COLORS, LABELS, NAMES, mesh
from term3d.renderer import render

ROOT = Path(__file__).resolve().parents[1]


class ObjectTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(
            NAMES,
            (
                "bass",
                "arch",
                "debian",
                "chatgpt",
                "android",
                "gnome",
                "ubuntu",
                "steinbock",
                "torus",
                "music-heart",
                "knot",
            ),
        )
        for name in NAMES:
            with self.subTest(name=name):
                self.assertIn(name, LABELS)
                points, faces = mesh(name)
                self.assertTrue(points and faces)
                for indices, normal, ink in faces:
                    self.assertTrue(all(0 <= i < len(points) for i in indices))
                    self.assertEqual(len(normal), 3)
                    self.assertLess(ink, len(COLORS[name]))

    def test_trefoil_knot_render(self):
        front = render(0, 54, 27, 2, 1, "knot", None)
        side = render(1.2, 54, 27, 2, 1, "knot", None)
        for frame in (front, side):
            self.assertEqual(len(frame), 27)
            self.assertTrue(any("⣿" in line for line in frame))
        self.assertNotEqual(front, side)

    def test_v20_render_regression(self):
        cases = json.loads((ROOT / "tests/render_v20.json").read_text())
        for case in cases:
            with self.subTest(**case):
                lines = render(
                    case["angle"],
                    54,
                    27,
                    2,
                    case["progress"],
                    case["name"],
                    case["rgb"],
                )
                digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()
                self.assertEqual(digest, case["sha256"])


class ConfigTests(unittest.TestCase):
    def test_template_roundtrip(self):
        self.assertEqual(tomllib.loads(template(DEFAULT)), DEFAULT)

    def test_old_configuration_remains_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.toml"
            p.write_text('objects = ["bass", "torus"]\nwidth = 38\n')
            with patch("term3d.config.CONFIG", p):
                loaded = config()
            self.assertEqual(loaded["objects"], ["bass", "torus"])
            self.assertEqual(loaded["width"], 38)
            self.assertIn('# "music-heart",', template(loaded))
            self.assertIn('# "knot",', template(loaded))

    def test_knot_configuration(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.toml"
            p.write_text('objects = ["knot"]\n')
            with patch("term3d.config.CONFIG", p):
                self.assertEqual(config()["objects"], ["knot"])

    def test_new_object(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.toml"
            p.write_text('objects = ["music-heart"]\n')
            with patch("term3d.config.CONFIG", p):
                self.assertEqual(config()["objects"], ["music-heart"])


class InstallTests(unittest.TestCase):
    def test_reproducible_zipapp(self):
        data = build_executable()
        self.assertEqual(data, build_executable())
        self.assertIsNotNone(managed_manifest(data))
        self.assertIsNone(managed_manifest(b"not a managed app"))

    def test_tampered_zipapp_is_not_managed(self):
        data = build_executable()
        output = io.BytesIO()
        output.write(b"#!/usr/bin/env python3\n")
        with (
            zipfile.ZipFile(io.BytesIO(data)) as original,
            zipfile.ZipFile(output, "w") as new,
        ):
            for name in original.namelist():
                body = original.read(name)
                if name == "term3d/cli.py":
                    body += b"\n# modified"
                new.writestr(name, body)
        self.assertIsNone(managed_manifest(output.getvalue()))

    def test_archive_cli_and_install(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "term3d.pyz"
            p.write_bytes(build_executable())
            self.assertEqual(
                subprocess.check_output(
                    [sys.executable, str(p), "--version"], cwd=d, text=True
                ).strip(),
                "Term3D 21",
            )
            child = subprocess.check_output(
                [
                    sys.executable,
                    "-c",
                    (
                        "import sys; sys.path.insert(0,sys.argv[1]); "
                        "from term3d.runtime import entry_command; print(entry_command()[1])"
                    ),
                    str(p),
                ],
                cwd=d,
                text=True,
            ).strip()
            self.assertEqual(child, str(p))


if __name__ == "__main__":
    unittest.main()
