"""Gera `derived/lexicon.json`: vocabulário inglês das lições em `sources/books`.

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.build_lexicon
    .\\.venv\\Scripts\\python.exe -m tools.build_lexicon --books sources/books --out derived/lexicon.json

Lê somente `Lessons_*.txt` (uma lição por arquivo), nunca altera as fontes.
Resumos de gramática (`Grammar_w4.txt`) e `.docx` ficam de fora: não são lições.
A saída é determinística (sem data), para não mudar quando as fontes não mudam.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from tools import textlang

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BOOKS = ROOT / "sources" / "books"
DEFAULT_OUT = ROOT / "derived" / "lexicon.json"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lesson_files(books: Path) -> list[Path]:
    files = [p for p in books.rglob("Lessons_*.txt") if p.is_file()]
    # Ordem pela numeração da lição; desempate pelo caminho.
    return sorted(files, key=lambda p: (textlang.lesson_numbers(p.name) or (10**6, 0), p.as_posix()))


def build(books: Path) -> dict:
    files = lesson_files(books)
    if not files:
        raise SystemExit(f"nenhum Lessons_*.txt em {books}")
    raw = [p.read_bytes() for p in files]
    texts = [b.decode("utf-8-sig") for b in raw]
    per_lesson, stats = textlang.english_words_from_lessons(texts)

    sources_root = books.parent
    all_words: set[str] = set()
    first_lesson: dict[str, int] = {}
    sources = []
    for path, data, found in zip(files, raw, per_lesson):
        nums = textlang.lesson_numbers(path.name)
        if nums:
            for w in found:
                first_lesson[w] = min(first_lesson.get(w, nums[0]), nums[0])
        sources.append(
            {
                "file": path.relative_to(sources_root).as_posix(),
                "sha256": sha256_bytes(data),
                "lessons": list(nums) if nums else None,
                "words": len(found),
            }
        )
        all_words |= found
    return {
        "schema_version": 1,
        "generator": "tools/build_lexicon.py",
        "description": "Vocabulário inglês das lições em sources/books (lições já estudadas).",
        "word_count": len(all_words),
        "stats": stats,
        "sources": sources,
        "words": sorted(all_words),
        # Palavra → primeira lição (numeração global: W2 = 1–60, W4 = 61–120) em que
        # aparece. O validador usa para limitar o vocabulário até o fim do capítulo alvo.
        "first_lesson": dict(sorted(first_lesson.items())),
    }


def write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--books", type=Path, default=DEFAULT_BOOKS)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    lex = build(args.books.resolve())
    write_json_atomic(args.out, lex)
    s = lex["stats"]
    print(f"{len(lex['sources'])} lições lidas; {lex['word_count']} palavras distintas → {args.out}")
    print(
        f"trechos: {s['segments']} (EN {s['en']}, PT descartados {s['pt']}, "
        f"indefinidos mantidos {s['undecided_kept']}, descartados {s['undecided_dropped']}); "
        f"pares EN|PT: {s['pairs']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
