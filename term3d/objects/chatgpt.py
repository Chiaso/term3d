"""3D-Motiv: ChatGPT."""

from math import tau

from ..geometry import MeshBuilder

NAME = "chatgpt"
LABEL = "ChatGPT"
COLORS = [(241, 249, 255)]


def build_mesh():
    builder = MeshBuilder()
    # Sechs um jeweils 60 Grad versetzte, geschlossene Bandprofile.
    for i in range(6):
        a = i * tau / 6
        band = builder.arc(-10, -47, 47, 47, -0.60, -tau / 2, 24)
        band += [(-57, 1.5), (-1, 34), (6, 24), (-45, -5.5)]
        band += builder.arc(-10, -47, 35, 35, -tau / 2, -0.60, 24)
        builder.shape(builder.turned([(x * 0.52, y * 0.52) for x, y in band], a), 0, 4)
    return builder.result()
