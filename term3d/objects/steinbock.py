"""3D-Motiv: Steinbock."""

from ..geometry import MeshBuilder

NAME = "steinbock"
LABEL = "Steinbock"
COLORS = [(255, 209, 94)]


def build_mesh():
    builder = MeshBuilder()

    # Geschwungene Ziffernform mit offener Schleife nach der Bildvorlage.
    def stroke(start, *segments):
        path = [start]
        for seg in segments:
            if len(seg) == 2:
                path.append(seg)
                continue
            x, y = path[-1]
            ax, ay, bx, by, cx, cy = seg
            for j in range(1, 13):
                t = j / 12
                u = 1 - t
                path.append(
                    (
                        x * u**3 + 3 * ax * t * u * u + 3 * bx * t * t * u + cx * t**3,
                        y * u**3 + 3 * ay * t * u * u + 3 * by * t * t * u + cy * t**3,
                    )
                )
        builder.shape(
            [(50 + (x - 197) * 0.22, 50 + (y - 225) * 0.22) for x, y in path], 0, 4
        )

    stroke(
        (41, 23),
        (170, 22, 295, 9, 394, 0),
        (301, 91, 170, 225, 184, 263),
        (190, 310),
        (146, 316),
        (101, 351, 49, 406, 7, 450),
        (0, 440),
        (39, 381, 95, 319, 137, 291),
        (146, 207, 191, 137, 269, 57),
        (184, 55, 78, 66, 26, 102),
        (29, 75, 34, 41, 41, 23),
    )
    stroke(
        (184, 263),
        (270, 224, 351, 256, 368, 332),
        (378, 405, 340, 439, 268, 434),
        (190, 428, 167, 361, 146, 316),
        (190, 310),
        (202, 363, 242, 418, 310, 399),
        (358, 387, 338, 327, 316, 302),
        (294, 275, 218, 280, 190, 310),
    )
    return builder.result()
