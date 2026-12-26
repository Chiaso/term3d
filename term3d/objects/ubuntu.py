"""3D-Motiv: Ubuntu (klassisch)."""

from math import cos, sin, tau

from ..geometry import MeshBuilder

NAME = "ubuntu"
LABEL = "Ubuntu (klassisch)"
COLORS = [(255, 185, 33), (244, 87, 27), (216, 45, 75)]


def build_mesh():
    builder = MeshBuilder()
    # Klassisches dreifarbiges Ubuntu-Emblem.
    for i in range(3):
        a = tau / 2 + i * tau / 3
        # Kreisbogen mit Aussparung für den Kopf der nächsten Figur.
        path = builder.arc(0, 0, 39, 39, -0.98, -0.31, 10)
        path += builder.arc(43, 0, 13, 13, -1.98, -tau + 1.98, 14)
        path += builder.arc(0, 0, 39, 39, 0.31, 0.98, 10)
        path += builder.arc(0, 0, 24, 24, 0.94, -0.94)
        builder.shape(builder.turned(path, a), i, 5)
        builder.oval(50 + 43 * cos(a), 50 + 43 * sin(a), 9, 9, (i + 1) % 3, 5)
    return builder.result()
