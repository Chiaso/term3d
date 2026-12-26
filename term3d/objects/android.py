"""3D object: Android."""

from math import tau

from ..geometry import MeshBuilder

NAME = "android"
LABEL = "Android"
COLORS = [(62, 222, 140), (20, 36, 46)]


def build_mesh():
    builder = MeshBuilder()
    for sign in (-1, 1):
        builder.capsule(50 + sign * 16, 12, 2.7, 19, sign * 0.55)
        builder.capsule(50 + sign * 35, 52, 12, 36)
        builder.capsule(50 + sign * 13, 82, 12, 30)
    builder.shape(builder.arc(50, 32, 27, 23, tau / 2, tau), 0, 5)
    for x in (38, 62):
        builder.oval(x, 21, 3.55, 3.55, 1, 6)
    builder.shape(
        [(23, 35), (77, 35)]
        + builder.arc(72, 70, 5, 5, 0, tau / 4, 6)
        + builder.arc(28, 70, 5, 5, tau / 4, tau / 2, 6),
        0,
        5,
    )
    return builder.result()
