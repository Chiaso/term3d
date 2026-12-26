"""Registrierung der Motive: Reihenfolge entspricht der Standardkonfiguration."""

from functools import lru_cache

from . import (
    android,
    arch,
    bass,
    chatgpt,
    debian,
    gnome,
    music_heart,
    steinbock,
    torus,
    ubuntu,
)

_MODULES = (
    bass,
    arch,
    debian,
    chatgpt,
    android,
    gnome,
    ubuntu,
    steinbock,
    torus,
    music_heart,
)
REGISTRY = {module.NAME: module for module in _MODULES}
LABELS = {name: module.LABEL for name, module in REGISTRY.items()}
COLORS = {name: module.COLORS for name, module in REGISTRY.items()}
NAMES = tuple(REGISTRY)


@lru_cache(None)
def mesh(name):
    return REGISTRY[name].build_mesh()
