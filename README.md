# Term3D 21

Terminal-Bildschirmschoner auf Basis von Unicode-Braille und ANSI-True-Color.
Version 21 ist eine modulare Neuorganisation von Version 20: dieselben zehn
Motive, dieselbe Darstellung und dieselben Bedienelemente.

## Voraussetzungen

Linux, Python 3.11 oder neuer; keine zusätzlichen Python-Pakete.
Kitty und Fish werden für den bisherigen Autostart-Workflow verwendet.
Der GNOME-Modus benötigt Mutter und gdbus, der Zellij-Modus die Zellij-CLI.

## Aus dem Projektordner testen und installieren

```fish
python3 run.py --version
python3 run.py --object music-heart
```

Der zweite Befehl startet die Animation; q beendet sie.

```fish
python3 run.py --install-fish
term3d --version
```

Der Installer erzeugt eine eigenständige Python-ZIP-App unter
`~/.local/bin/term3d`. Sie benötigt den Quellordner nach der Installation nicht.
Der Befehl und die Fish-Vervollständigung bleiben unverändert. Bekannte
Originalinstallationen von v17 und v20 werden erkannt. Abweichende fremde oder
manuell veränderte Dateien werden nicht unbemerkt überschrieben.
Die installierte ZIP-App enthält eine Prüfsummenliste für spätere
Aktualisierungen aus dem Quellprojekt. Bestehende Dateien werden wie bisher
gesichert, sofern nicht bereits bytegleich in Git gesichert.

Die Konfiguration `~/.config/term3d/config.toml` wird dabei nicht geändert.
Bei Bedarf ergänzt `term3d --update-config` fehlende Einträge, wobei bisher
aktive und inaktive Motive erhalten bleiben. Das neue Motiv ggf. in Vim
aktivieren. Bereits laufende alte Term3D-Wächter werden nicht automatisch
ersetzt; die betreffenden Terminalfenster bzw. Shells nach dem Upgrade
neu öffnen.

## Struktur

```text
run.py
term3d/
  __init__.py
  __main__.py
  cli.py           Argumente und Programmstart
  config.py        TOML, Farben und Validierung
  geometry.py      Gemeinsame Geometrie- und Mesh-Helfer
  renderer.py      Projektion, Z-Buffer, Beleuchtung und Braille
  animation.py     Rotation, Anzeige und Tastensteuerung
  idle.py          Terminal-, GNOME- und Zellij-Leerlaufüberwachung
  runtime.py       Plattformfunktionen und Startpfad
  install.py       ZIP-App und Fish-Installation
  objects/
    __init__.py    Motiv-Registry und Reihenfolge
    bass.py
    arch.py
    debian.py
    chatgpt.py
    android.py
    gnome.py
    ubuntu.py
    steinbock.py
    torus.py
    music_heart.py
tests/
  test_term3d.py
  render_v20.json
```

## Ein Motiv hinzufügen

1. Eine neue Python-Datei in `term3d/objects/` anlegen. Ein einfaches
   extrudiertes Motiv kann `MeshBuilder` aus `..geometry` verwenden.
2. `NAME`, `LABEL`, `COLORS` und `build_mesh()` definieren. Die Funktion
   liefert (Punkte, Flächen); siehe z. B. `bass.py`.
3. Das Modul in `objects/__init__.py` importieren und an `_MODULES` anhängen.
   Die Registry liefert daraus automatisch Namen, Farben und CLI-Auswahl.
4. Das Motiv direkt mit `python3 run.py --object NAME` testen.
5. Tests ergänzen und mit `python3 run.py --install-fish` erneut installieren.
   Optional die Konfiguration mit `term3d --update-config` ergänzen.

## Tests

```fish
python3 -m unittest discover -s tests -v
```

Die Regressionstests vergleichen 60 gerenderte ANSI-Frames gegen Prüfsummen
aus Version 20. Bei abweichenden numerischen Laufzeitbibliotheken können
Rundungsunterschiede einzelne Pixel betreffen.

## Git

Der Ordner ist für ein eigenes Repository vorbereitet, enthält aber noch
keine Git-Historie. Innerhalb des entpackten Projektordners:

```fish
git init
git add .
git commit -m "Initial modular Term3D v21"
```

Es werden keine bestehenden Git-Repositories oder NAS-Remotes eingerichtet.
