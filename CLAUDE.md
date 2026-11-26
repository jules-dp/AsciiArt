# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
Ce répertoire est un projet personnel d'ASCII art : une image `.png` est convertie en art ASCII affichable dans un terminal.

## Commandes courantes

```bash
# Installation des dépendances Python nécessaires
pip install Pillow

# Conversion d'une image PNG en ASCII art (terminal)
python3 png2ascii.py image.png

# Options utiles
python3 png2ascii.py image.png -w 100            # largeur en caractères
python3 png2ascii.py image.png --charset dense  # rampe de caractères
python3 png2ascii.py image.png --color          # sortie ANSI couleur
python3 png2ascii.py image.png --invert        # inversion (fond clair)
python3 png2ascii.py image.png -o out.txt      # écrit dans un fichier
```

Il n'y a pas de build, de lint, de test ou de versionnage de ce dépôt de projet :
le travail se fait directement en Python.

## Architecture

- `png2ascii.py` : script unique qui convertit une image PNG en art ASCII.
  - Ouvre l'image via Pillow, aplatit la transparence sur une couleur de fond.
  - Redimensionne en conservant les proportions (`--aspect`).
  - Convertit en niveaux de gris (option `--autocontrast`).
  - Mappe la luminance à une rampe de caractères (préréglages `ascii`, `simple`, `dense`, `blocks`, ou personnalisée).
  - Sortie texte, optionnellement en couleur ANSI (`--color`) ou inversée (`--invert`).

## Contraintes

- Ne pas modifier les images d'entrée ; le script est en lecture seule.
- Ne pas commiter de fichiers générés (art ASCII) sans demande explicite.
