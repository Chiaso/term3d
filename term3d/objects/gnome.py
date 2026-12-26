"""3D object: GNOME OS."""

from math import tau

from ..geometry import MeshBuilder

NAME = "gnome"
LABEL = "GNOME OS"
COLORS = [(74, 144, 238)]


def build_mesh():
    builder = MeshBuilder()
    builder.smooth(
        [
            (55, 38),
            (46, 33),
            (34, 35),
            (22, 44),
            (15, 58),
            (14, 72),
            (20, 84),
            (34, 94),
            (52, 97),
            (68, 95),
            (77, 89),
            (80, 81),
            (77, 75),
            (70, 74),
            (59, 79),
            (48, 81),
            (41, 78),
            (42, 71),
            (49, 60),
            (56, 48),
        ]
    )
    for x, y, w, h, a in [
        (13, 38, 6, 9, -0.35),
        (26, 21, 7, 10, -0.18),
        (46, 14, 8, 11, 0.33),
        (73, 19, 12, 20, 0.72),
    ]:
        builder.shape(builder.turned(builder.arc(0, 0, w, h, 0, tau)[:-1], a, x, y))
    return builder.result()
