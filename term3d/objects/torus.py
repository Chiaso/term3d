"""3D object: Torus."""

from math import cos, sin, tau

from ..geometry import cross, unit

NAME = "torus"
LABEL = "Torus"
COLORS = [(167, 101, 255)]


def build_mesh():
    points, polys = [], []

    def face(ids):
        a, b, c = (points[i] for i in ids[:3])
        normal = unit(
            cross(
                tuple(y - x for x, y in zip(a, b)), tuple(y - x for x, y in zip(a, c))
            )
        )
        polys.append((ids, normal, 0))

    def curve(t):
        return 36 * cos(t), 36 * sin(t), 0

    n, m, r = 44, 16, 15
    for i in range(n):
        t = tau * i / n
        p = curve(t)
        tangent = unit(tuple(b - a for a, b in zip(curve(t - 0.001), curve(t + 0.001))))
        u = unit(cross(tangent, (0, 0, 1)))
        v = cross(tangent, u)
        for j in range(m):
            a = tau * j / m
            points.append(
                tuple(x + r * (y * cos(a) + z * sin(a)) for x, y, z in zip(p, u, v))
            )
    for i in range(n):
        for j in range(m):
            a, b = i * m, (i + 1) % n * m
            k = (j + 1) % m
            face([a + j, a + k, b + k, b + j])
    return points, polys
