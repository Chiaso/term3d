"""3D object: Trefoil knot."""

from math import cos, sin, tau

from ..geometry import cross, unit

NAME = "knot"
LABEL = "Trefoil knot"
COLORS = [(167, 101, 255)]


def build_mesh():
    """Sweep a circular tube along the closed (2, 3) torus knot."""
    points, faces = [], []

    def curve(t):
        radius = 30 + 13 * cos(3 * t)
        return radius * cos(2 * t), radius * sin(2 * t), 13 * sin(3 * t)

    rings, sides, radius = 96, 16, 7
    for i in range(rings):
        t = tau * i / rings
        center = curve(t)
        tangent = unit(tuple(b - a for a, b in zip(curve(t - 0.001), curve(t + 0.001))))
        u = unit(cross(tangent, (0, 0, 1)))
        v = cross(tangent, u)
        for j in range(sides):
            angle = tau * j / sides
            points.append(
                tuple(
                    x + radius * (y * cos(angle) + z * sin(angle))
                    for x, y, z in zip(center, u, v)
                )
            )

    for i in range(rings):
        a, b = i * sides, ((i + 1) % rings) * sides
        for j in range(sides):
            k = (j + 1) % sides
            ids = [a + j, a + k, b + k, b + j]
            p, q, r = (points[index] for index in ids[:3])
            normal = unit(
                cross(
                    tuple(y - x for x, y in zip(p, q)),
                    tuple(y - x for x, y in zip(p, r)),
                )
            )
            faces.append((ids, normal, 0))

    return points, faces
