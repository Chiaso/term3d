"""3D-Motiv: Debian-Swirl."""

from ..geometry import MeshBuilder

NAME = "debian"
LABEL = "Debian-Swirl"
COLORS = [(215, 10, 83)]


def build_mesh():
    builder = MeshBuilder()
    # Debian Open Use Logo © 1999 Software in the Public Interest, Inc.
    # https://www.debian.org/logos/ – vereinfachte, extrudierte Neuzeichnung.
    # Diese Motivgeometrie steht unter CC BY-SA 3.0
    # https://creativecommons.org/licenses/by-sa/3.0/
    path = [(57, 99)]

    def curve(b, c, d, steps=12):
        a = path[-1]
        for i in range(1, steps + 1):
            t = i / steps
            u = 1 - t
            path.append(
                tuple(
                    u**3 * p + 3 * u * u * t * q + 3 * u * t * t * r + t**3 * s
                    for p, q, r, s in zip(a, b, c, d)
                )
            )

    curve((38, 99), (9, 76), (10, 46))
    path.extend([(10, 39), (9, 40), (13, 28), (14, 30)])
    curve((17, 17), (31, 4), (48, 1))
    path.extend([(46, 2.5), (54, 1.8), (52, 1)])
    curve((73, 2), (86, 13), (89, 28))
    path.extend([(86, 24), (88, 35), (89, 34), (87, 42)])
    curve((85, 59), (68, 70), (55, 62))
    curve((38, 53), (37, 31), (54, 27))
    curve((60, 26), (65, 28), (68, 32))
    curve((59, 25), (45, 32), (45, 44))
    curve((45, 54), (55, 63), (64, 61))
    curve((77, 59), (83, 47), (81, 32))
    curve((79, 12), (57, 5), (40, 13))
    path.extend([(42, 11.5), (31, 17), (33, 17)])
    curve((17, 25), (11, 50), (20, 66))
    path.extend([(19, 62), (24, 72), (22, 71)])
    curve((29, 86), (44, 98), (57, 99))
    builder.shape(path[:-1], 0, 3.3)
    builder.shape(
        [(39, 54), (46, 61), (55, 65), (65, 66), (57, 66), (49, 64), (43, 60)], 0, 2
    )
    builder.shape([(58, 52), (63, 52), (61, 53.6)], 0, 1.8)
    builder.shape([(69, 39), (70.4, 39), (70, 42)], 0, 1.8)
    builder.shape([(66, 50), (70, 46), (68, 49)], 0, 1.8)
    return builder.result()
