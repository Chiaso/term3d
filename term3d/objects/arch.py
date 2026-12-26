"""3D-Motiv: Arch Linux."""

import math

NAME = "arch"
LABEL = "Arch Linux"
COLORS = [(22, 162, 253)]


# Kontur im Uhrzeigersinn, inklusive des elliptischen Torbogens.
outline = [
    (50, 0),
    (55, 12),
    (62, 27),
    (72, 47),
    (82, 67),
    (86, 74),
    (79, 70),
    (75, 69),
    (84, 75),
    (89, 80),
    (100, 100),
    (91, 95),
    (82, 90.5),
    (73, 87),
]
for i in range(33):
    a = -0.2 + (math.pi + 0.4) * i / 32
    outline.append((50 + 13.6 * math.cos(a), 80 - 20.8 * math.sin(a)))
outline += [
    (27, 87),
    (18, 90.5),
    (9, 95),
    (0, 100),
    (15, 73),
    (29, 46),
    (38, 27),
    (42, 30),
    (48, 33),
    (43, 29),
    (39, 24),
    (45, 12),
]
vertices = [(x - 50, y - 50, z) for z in (8, -8) for x, y in outline]
N = len(outline)
faces = [(range(N), (0, 0, 1)), (range(N, 2 * N), (0, 0, -1))]
for i, (x, y) in enumerate(outline):
    j = (i + 1) % N
    dx, dy = outline[j][0] - x, outline[j][1] - y
    length = math.hypot(dx, dy)
    faces.append(((i, j, j + N, i + N), (dy / length, -dx / length, 0)))


def build_mesh():
    return vertices, [(a, b, 0) for a, b in faces]
