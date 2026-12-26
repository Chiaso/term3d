"""Projection, Z-buffer, lighting and Unicode Braille output."""

import math
import random
from math import sin

from .objects import COLORS, mesh

ESC = "\033["
BITS = ((1, 8), (2, 16), (4, 32), (64, 128))


def fill(poly, light, width, height, depth, pixels):
    """Fill polygons by scanline and keep the frontmost surface at each point."""
    edges = list(zip(poly, poly[1:] + poly[:1]))
    for y in range(
        max(0, math.ceil(min(p[1] for p in poly))),
        min(height, math.ceil(max(p[1] for p in poly))),
    ):
        hits = []
        for (u, v, z), (a, b, c) in edges:
            if v <= y < b or b <= y < v:
                t = (y - v) / (b - v)
                hits.append((u + t * (a - u), z + t * (c - z)))
        hits.sort()
        for (x0, z0), (x1, z1) in zip(hits[::2], hits[1::2]):
            if x1 <= x0:
                continue
            slope = (z1 - z0) / (x1 - x0)
            for x in range(max(0, math.ceil(x0)), min(width, math.ceil(x1))):
                k = y * width + x
                z = z0 + slope * (x - x0)
                if z > depth[k]:
                    depth[k] = z
                    pixels[k] = light


def material_colors(name, rgb):
    original = COLORS[name]
    if rgb is None:
        return original
    if name in ("android", "ubuntu"):
        factors = {"android": (1, 0.15), "ubuntu": (1.35, 1, 0.71)}[name]
        return [tuple(min(255, round(ch * k)) for ch in rgb) for k in factors]
    return [tuple(rgb)]


def render(angle, cols, rows, ratio, progress, name, rgb, pitch=0):
    vertices, faces = mesh(name)
    inks_rgb = material_colors(name, rgb)
    w, h = cols * 2, rows * 4
    depth = [-1000.0] * (w * h)
    pixels = [0.0] * (w * h)
    ca, sa = math.cos(angle), math.sin(angle)
    tilt = 0.16 + 0.09 * math.sin(angle)
    if name == "torus":
        tilt = 0.42 + 0.36 * sin(angle)
    elif name != "arch":
        tilt = 0.08 + 0.15 * sin(angle)
    tilt += pitch
    ct, st = math.cos(tilt), math.sin(tilt)
    scale = min(w, h * ratio / 2) / 116

    def rotate(x, y, z):
        d = z * ca - x * sa
        return x * ca + z * sa, y * ct - d * st, y * st + d * ct

    points = []
    for p in vertices:
        x, y, z = rotate(*p)
        points.append(((w - 1) / 2 + x * scale, (h - 1) / 2 + y * scale * 2 / ratio, z))
    for indices, normal, ink in faces:
        x, y, z = rotate(*normal)
        if z <= 1e-7:
            continue
        diffuse = max(0, -0.48 * x - 0.60 * y + 0.64 * z)
        specular = max(0, -0.265 * x - 0.331 * y + 0.905 * z) ** 32
        light = 0.34 + 0.71 * diffuse + 0.64 * specular
        if not normal[2]:
            light *= 0.73
        fill([points[i] for i in indices], (light, ink), w, h, depth, pixels)

    if progress < 1:
        # Use the same starting point for each particle in every frame.
        rng = random.Random(179)
        cloud = [0.0] * len(pixels)
        for k, brightness in enumerate(pixels):
            if not brightness:
                continue
            y, x = divmod(k, w)
            phase = min(1.0, max(0.0, (progress - 0.24 * rng.random()) / 0.76))
            t = (1 - phase) ** 3 * (1 + 3 * phase)
            u = round(x + (rng.random() * (w - 1) - x) * t)
            v = round(y + (rng.random() * (h - 1) - y) * t)
            if progress:
                cloud[v * w + u] = (
                    brightness[0] * (1 - 0.72 * t) * min(1.0, progress * 5),
                    brightness[1],
                )
        pixels = cloud

    lines = []
    for row in range(rows):
        line = []
        last = None
        for col in range(cols):
            mask = 0
            total = 0.0
            inks = []
            for dy, bits in enumerate(BITS):
                k = (4 * row + dy) * w + 2 * col
                for dx, bit in enumerate(bits):
                    value = pixels[k + dx]
                    if value:
                        mask |= bit
                        total += value[0]
                        inks.append(value[1])
            if not mask:
                line.append(" ")
                continue
            v = total / mask.bit_count() * (1.15 - 0.32 * row / rows)
            glint = max(0, v - 0.94)
            ink = max(set(inks), key=inks.count)
            base = inks_rgb[ink]
            if ink == 2:
                glint *= 0.12
            color = tuple(
                min(255, int(ch * v + max(0, 255 - ch) * glint)) for ch in base
            )
            if color != last:
                line.append(f"{ESC}38;2;{color[0]};{color[1]};{color[2]}m")
                last = color
            line.append(chr(0x2800 + mask))
        lines.append("".join(line))
    return lines
