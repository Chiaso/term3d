"""3D-Motiv: Bassschlüssel."""

from ..geometry import MeshBuilder

NAME = "bass"
LABEL = "Bassschlüssel"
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
