"""Gemeinsame Mathematik und Geometrie für extrudierte Motive."""

import math
from math import cos, sin, tau


def unit(v):
    return tuple(x / math.hypot(*v) for x in v)


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


class MeshBuilder:
    def __init__(self):
        self.points = []
        self.faces = []

    def result(self):
        return self.points, self.faces

    def shape(self, path, ink=0, thickness=6):
        # Geschlossene, beidseitige Reliefs mit nach außen gerichteten Normalen.
        pairs = list(zip(path, path[1:] + path[:1]))
        if sum(x * v - y * u for (x, y), (u, v) in pairs) < 0:
            path = path[::-1]
        k, n = len(self.points), len(path)
        for z in (thickness, -thickness):
            self.points.extend((x - 50, y - 50, z) for x, y in path)
            self.faces.append(
                (
                    range(len(self.points) - n, len(self.points)),
                    (0, 0, 1 if z > 0 else -1),
                    ink,
                )
            )
        for i, (x, y) in enumerate(path):
            j = (i + 1) % n
            a, b = path[j]
            length = math.hypot(a - x, b - y)
            if length:
                self.faces.append(
                    (
                        (k + i, k + j, k + j + n, k + i + n),
                        ((b - y) / length, (x - a) / length, 0),
                        ink,
                    )
                )

    def oval(self, x, y, a, b, ink, z):
        self.shape(
            [(x + a * cos(i * tau / 28), y + b * sin(i * tau / 28)) for i in range(28)],
            ink,
            z,
        )

    def arc(self, x, y, rx, ry, start, end, n=24):
        return [
            (x + rx * cos(a), y + ry * sin(a))
            for a in (start + (end - start) * i / n for i in range(n + 1))
        ]

    def turned(self, path, a, x=50, y=50):
        return [
            (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a)) for u, v in path
        ]

    def capsule(self, x, y, w, h, angle=0, ink=0, z=5):
        d = (h - w) / 2
        path = self.arc(0, -d, w / 2, w / 2, tau / 2, tau, 10) + self.arc(
            0, d, w / 2, w / 2, 0, tau / 2, 10
        )
        self.shape(self.turned(path, angle, x, y), ink, z)

    def smooth(self, path, ink=0, z=5):
        # Geschlossene kubische Kurve durch die Stützpunkte.
        p = path[-1:] + path + path[:2]
        out = []
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
            for j in range(5):
                t = j / 5
                out.append(
                    tuple(
                        v
                        + 0.5
                        * t
                        * (
                            (w - u)
                            + t
                            * ((2 * u - 5 * v + 4 * w - r) + t * (3 * (v - w) + r - u))
                        )
                        for u, v, w, r in zip(a, b, c, d)
                    )
                )
        self.shape(out, ink, z)
