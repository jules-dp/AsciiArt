#!/usr/bin/env python3
"""png2ascii — convertit une image PNG en art ASCII affichable dans un terminal.

Dépendance : Pillow  (pip install Pillow)

Exemples :
    python3 png2ascii.py photo.png
    python3 png2ascii.py logo.png -w 100 --charset blocks
    python3 png2ascii.py image.png --color -o out.txt
    python3 png2ascii.py image.png --invert --bg white --charset ascii
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("Pillow est requis : pip install Pillow")

# Jeux de caractères prédéfinis, ordonnés du plus sombre au plus clair.
CHARSETS = {
    "ascii": " .:-=+*#%@",
    "simple": " .:-=#@",
    "dense": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "blocks": " ░▒▓█",
}

# Ration largeur/hauteur d'une cellule de terminal (~2:1 pour une police mono).
DEFAULT_ASPECT = 0.5


def parse_color(value: str) -> tuple[int, int, int]:
    """Convertit 'black', 'white' ou '#RRGGBB' en triplet RGB."""
    name = value.lower()
    if name == "black":
        return (0, 0, 0)
    if name == "white":
        return (255, 255, 255)
    v = value.lstrip("#")
    if len(v) == 6:
        try:
            return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(
        f"couleur invalide : {value!r} (attendu : black, white ou #RRGGBB)"
    )


def load_image(path: Path, bg: tuple[int, int, int]) -> Image.Image:
    """Ouvre l'image et aplatit la transparence sur une couleur de fond."""
    img = Image.open(path)
    img.load()
    img = img.convert("RGBA")
    alpha_min, _ = img.getchannel("A").getextrema()
    if alpha_min < 255:  # des pixels transparents existent : on composite
        background = Image.new("RGBA", img.size, bg + (255,))
        img = Image.alpha_composite(background, img)
    return img.convert("RGB")


def fit(img: Image.Image, width: int, aspect: float) -> Image.Image:
    """Redimensionne pour que la largeur fasse `width` caractères et que les
    proportions soient respectées (une cellule vaut `aspect` cellule de large)."""
    w_px, h_px = img.size
    height = max(1, round(width * (h_px / w_px) * aspect))
    return img.resize((width, height), Image.Resampling.LANCZOS)


def render(gray: Image.Image, rgb: Image.Image, ramp: str, color: bool) -> str:
    """Construit l'art ASCII ligne par ligne."""
    w, h = gray.size
    levels = len(ramp) - 1
    gray_px = list(gray.getdata())
    rgb_px = list(rgb.getdata()) if color else None

    lines: list[str] = []
    for y in range(h):
        offset = y * w
        chars: list[str] = []
        for x in range(w):
            lum = gray_px[offset + x]
            ch = ramp[(lum * levels + 127) // 255]  # arrondi au plus proche
            if rgb_px is not None:
                r, g, b = rgb_px[offset + x]
                chars.append(f"\x1b[38;2;{r};{g};{b}m{ch}")
            else:
                chars.append(ch)
        if rgb_px is not None:
            chars.append("\x1b[0m")
        lines.append("".join(chars))
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Convertit une image PNG en art ASCII pour le terminal.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("image", type=Path, help="image PNG d'entrée")
    p.add_argument(
        "-w", "--width", type=int, default=None,
        help="largeur en caractères (défaut : largeur du terminal)",
    )
    p.add_argument(
        "-c", "--charset", default="ascii",
        help=f"nom d'un préréglage ({', '.join(CHARSETS)}) ou liste de caractères "
             "du plus sombre au plus clair (défaut : ascii)",
    )
    p.add_argument("--invert", action="store_true",
                   help="inverser la rampe (terminal à fond clair)")
    p.add_argument("--color", action="store_true",
                   help="sortie en couleur 24 bits (ANSI)")
    p.add_argument("--aspect", type=float, default=DEFAULT_ASPECT,
                   help=f"ratio largeur/hauteur d'un caractère (défaut : {DEFAULT_ASPECT})")
    p.add_argument("--bg", type=parse_color, default=(0, 0, 0),
                   help="fond utilisé pour aplatir la transparence (black, white ou #RRGGBB)")
    p.add_argument("--autocontrast", action="store_true",
                   help="normaliser le contraste avant conversion")
    p.add_argument("-o", "--output", type=Path, default=None,
                   help="écrire dans un fichier au lieu de la sortie standard")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.image.is_file():
        print(f"Erreur : fichier introuvable : {args.image}", file=sys.stderr)
        return 1

    charset = CHARSETS.get(args.charset, args.charset)
    if len(charset) < 2:
        print("Erreur : le jeu de caractères doit contenir au moins 2 caractères.",
              file=sys.stderr)
        return 1
    ramp = charset[::-1] if args.invert else charset

    width = args.width or shutil.get_terminal_size((80, 24)).columns
    if width < 1:
        print("Erreur : --width doit être >= 1.", file=sys.stderr)
        return 1

    try:
        img = load_image(args.image, args.bg)
    except (OSError, ValueError) as exc:
        print(f"Erreur : impossible d'ouvrir {args.image} : {exc}", file=sys.stderr)
        return 1

    rgb = fit(img, width, args.aspect)
    gray = rgb.convert("L")
    if args.autocontrast:
        gray = ImageOps.autocontrast(gray)

    art = render(gray, rgb, ramp, args.color)
    art += "\n"

    if args.output:
        args.output.write_text(art, encoding="utf-8")
    else:
        try:
            sys.stdout.write(art)
            sys.stdout.flush()
        except BrokenPipeError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
