"""Monta app/static/icons/sprite.svg a partir dos SVGs do Font Awesome Free.

Os arquivos individuais (`house.svg`, `headphones.svg`...) são cópias intactas
do repositório oficial FortAwesome/Font-Awesome (ver app/static/vendor.json).
O sprite só reempacota viewBox e path de cada um em <symbol id="nome">, para
as telas usarem <svg><use href=".../sprite.svg#nome"></use></svg> com a cor
herdada de `currentColor`. Lê os arquivos como texto; não executa nada deles.

Uso: .\\.venv\\Scripts\\python.exe -m tools.build_icon_sprite [--check]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "app" / "static" / "icons"
SPRITE = ICONS / "sprite.svg"
NAMES = ("house", "headphones", "puzzle-piece", "layer-group", "flask")

VIEWBOX = re.compile(r'viewBox="([0-9 .]+)"')
PATH_D = re.compile(r'<path[^>]*\sd="([^"]+)"')
NOTICE = re.compile(r"<!--!(.*?)-->", re.S)


def build() -> str:
    symbols = []
    notice = ""
    for name in NAMES:
        text = (ICONS / f"{name}.svg").read_text(encoding="utf-8")
        vb, paths = VIEWBOX.search(text), PATH_D.findall(text)
        if not vb or not paths:
            raise ValueError(f"{name}.svg sem viewBox ou path")
        if not notice and (m := NOTICE.search(text)):
            notice = m.group(1).strip()
        body = "".join(f'<path fill="currentColor" d="{d}"/>' for d in paths)
        symbols.append(f'  <symbol id="{name}" viewBox="{vb.group(1)}">{body}</symbol>')
    head = '<svg xmlns="http://www.w3.org/2000/svg">\n'
    if notice:
        head += f"  <!-- {notice} -->\n"
    head += "  <!-- Gerado por tools/build_icon_sprite.py; não editar à mão. -->\n"
    return head + "\n".join(symbols) + "\n</svg>\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="só conferir se o sprite está em dia")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    want = build()
    if args.check:
        have = SPRITE.read_text(encoding="utf-8") if SPRITE.is_file() else ""
        if have != want:
            print("sprite.svg desatualizado: rode tools.build_icon_sprite")
            return 1
        print("sprite.svg em dia")
        return 0
    with SPRITE.open("w", encoding="utf-8", newline="\n") as fp:
        fp.write(want)
    print(f"{SPRITE.relative_to(ROOT).as_posix()}: {len(NAMES)} ícones")
    return 0


if __name__ == "__main__":
    sys.exit(main())
