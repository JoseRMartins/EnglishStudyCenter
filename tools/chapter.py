"""Geração por capítulo (CLAUDE.md, "Geração por capítulo"): mapa e etapas do lote.

O Claude escreve o conteúdo; esta ferramenta só organiza o capítulo:

    .\\.venv\\Scripts\\python.exe -m tools.chapter plan W4 7
    .\\.venv\\Scripts\\python.exe -m tools.chapter validate W4 7 --draft
    .\\.venv\\Scripts\\python.exe -m tools.chapter audio W4 7 --dry-run
    .\\.venv\\Scripts\\python.exe -m tools.chapter audio W4 7
    .\\.venv\\Scripts\\python.exe -m tools.chapter validate W4 7 --ready
    .\\.venv\\Scripts\\python.exe -m tools.chapter publish W4 7 --approved

- `plan`: arquivos de lição do capítulo, ID de cada pacote (`w4-c07-l97-98`),
  SHA-256 da fonte, limite de vocabulário e situação (staging/publicado).
- `audio`: um único `audio_batch` para todos os pacotes do capítulo em staging,
  com um único `staging/_chapters/<capítulo>/review.html`.
- `validate`: valida os pacotes do capítulo em staging.
- `publish`: publica os que passam em `--ready`. Exige `--approved`, que o Claude
  só passa depois da aprovação do usuário no review.html quando houver voz,
  `pron` ou instrução PT nova (senão, logo após o `--ready`).

Capítulo N: W2 = lições 6(N-1)+1 a 6N; W4 = 60 + as mesmas. Pacote já publicado
não é refeito sem pedido do usuário; esta ferramenta nunca apaga nada.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

from app.catalog import load_package
from tools import textlang

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "sources" / "books"
STAGING = ROOT / "staging"
CONTENT = ROOT / "content"
BOOK_OFFSET = {"W2": 0, "W4": 60}
LESSON_MODULES = ("guided_audio", "interactive_practice")  # 1 pacote por arquivo de lições


@dataclass
class LessonFile:
    path: Path
    first: int
    last: int

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT / "sources").as_posix()

    def sha256(self) -> str:
        return hashlib.sha256(self.path.read_bytes()).hexdigest()


@dataclass
class Chapter:
    book: str
    number: int
    folder: Path
    lessons: list[LessonFile]

    @property
    def id(self) -> str:
        return f"{self.book.lower()}-c{self.number:02d}"

    @property
    def first(self) -> int:
        return BOOK_OFFSET[self.book] + 6 * (self.number - 1) + 1

    @property
    def last(self) -> int:
        return BOOK_OFFSET[self.book] + 6 * self.number

    def package_id(self, lf: LessonFile) -> str:
        return f"{self.id}-l{lf.first:02d}-{lf.last:02d}"


def find_chapter(book: str, number: int, books: Path = BOOKS) -> Chapter:
    book = book.upper()
    if book not in BOOK_OFFSET:
        raise SystemExit(f"livro {book!r} desconhecido (use W2 ou W4)")
    if not 1 <= number <= 10:
        raise SystemExit("capítulo deve estar entre 1 e 10")
    first = BOOK_OFFSET[book] + 6 * (number - 1) + 1
    last = first + 5
    found = []
    for p in sorted((books / book).rglob("Lessons_*.txt")):
        nums = textlang.lesson_numbers(p.name)
        if nums and first <= nums[0] and nums[1] <= last:
            found.append(LessonFile(p, nums[0], nums[1]))
    if not found:
        raise SystemExit(f"nenhum Lessons_*.txt das lições {first}–{last} em {books / book}")
    folders = {lf.path.parent for lf in found}
    if len(folders) != 1:
        raise SystemExit(f"lições do capítulo espalhadas em várias pastas: {sorted(map(str, folders))}")
    found.sort(key=lambda lf: lf.first)
    return Chapter(book, number, folders.pop(), found)


def staged_packages(ch: Chapter, staging: Path = STAGING) -> list[Path]:
    out = []
    for module in LESSON_MODULES:
        for lf in ch.lessons:
            d = staging / module / ch.package_id(lf)
            if (d / "content.json").is_file():
                out.append(d)
    return out


def cmd_plan(ch: Chapter) -> int:
    print(f"Capítulo {ch.number} do {ch.book} ({ch.id}): lições {ch.first}–{ch.last}")
    print(f"Pasta: sources/{ch.folder.relative_to(ROOT / 'sources').as_posix()}/")
    print(f"Vocabulário permitido: lições até {ch.last} (derived/lexicon.json, campo first_lesson)")
    for lf in ch.lessons:
        print(f"\n  {lf.path.name}  sha256 {lf.sha256()}")
        print(f"    source.file = {lf.rel}")
        for module in LESSON_MODULES:
            pid = ch.package_id(lf)
            st = "staging" if (STAGING / module / pid / "content.json").is_file() else "—"
            pkg = load_package(CONTENT, module, pid) if CONTENT.is_dir() else None
            pub = f"publicado rev {pkg.revision}" if pkg and pkg.ok else ("publicado com problema" if pkg else "não publicado")
            print(f"    {module:22} {pid:20} {st:8} {pub}")
    print(f"\n  flashcards             {ch.id} (baralho do capítulo, etapa 5)")
    print(f"\nReview do capítulo: staging/_chapters/{ch.id}/review.html")
    return 0


def cmd_validate(ch: Chapter, level: str) -> int:
    from tools.validate import print_report, validate

    pkgs = staged_packages(ch)
    if not pkgs:
        print("nenhum pacote do capítulo em staging")
        return 1
    bad = 0
    for d in pkgs:
        rep = validate(d, level)
        print_report(rep)
        bad += not rep.ok
    print(f"\n{len(pkgs) - bad}/{len(pkgs)} pacote(s) passaram em --{level}")
    return 1 if bad else 0


def cmd_audio(ch: Chapter, dry_run: bool, only_new: bool = False) -> int:
    from tools import audio_batch

    pkgs = staged_packages(ch)
    if not pkgs:
        print("nenhum pacote do capítulo em staging")
        return 1
    # --only-new: review separado, só com o que mudou; o review completo aprovado antes fica intacto.
    review = STAGING / "_chapters" / ch.id / ("review-novos.html" if only_new else "review.html")
    argv = [str(p) for p in pkgs] + ["--review", str(review)]
    if dry_run:
        argv.append("--dry-run")
    if only_new:
        argv.append("--only-new")
    return audio_batch.main(argv)


def cmd_publish(ch: Chapter, approved: bool) -> int:
    if not approved:
        print("Publicar exige --approved: só depois do review.html aprovado pelo usuário "
              "(ou sem voz, pron ou instrução PT nova, depois do --ready).")
        return 2
    from tools.publish import PublishError, publish
    from tools.validate import print_report

    pkgs = staged_packages(ch)
    if not pkgs:
        print("nenhum pacote do capítulo em staging")
        return 1
    bad = 0
    for d in pkgs:
        try:
            res = publish(d)
        except PublishError as exc:
            bad += 1
            print(f"[FALHA] {d.relative_to(ROOT).as_posix()}: {exc}")
            if exc.report is not None:
                print_report(exc.report)
        else:
            print(f"[OK] {d.relative_to(ROOT).as_posix()} → build {res.build}")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Geração por capítulo (W2/W4)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "validate", "audio", "publish"):
        p = sub.add_parser(name)
        p.add_argument("book", help="W2 ou W4")
        p.add_argument("chapter", type=int, help="1 a 10")
        if name == "validate":
            g = p.add_mutually_exclusive_group()
            g.add_argument("--draft", dest="level", action="store_const", const="draft")
            g.add_argument("--ready", dest="level", action="store_const", const="ready")
        if name == "audio":
            p.add_argument("--dry-run", action="store_true")
            p.add_argument("--only-new", action="store_true", help="review-novos.html só com os clipes que mudaram")
        if name == "publish":
            p.add_argument("--approved", action="store_true")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ch = find_chapter(args.book, args.chapter)
    if args.cmd == "plan":
        return cmd_plan(ch)
    if args.cmd == "validate":
        return cmd_validate(ch, args.level or "draft")
    if args.cmd == "audio":
        return cmd_audio(ch, args.dry_run, args.only_new)
    return cmd_publish(ch, args.approved)


if __name__ == "__main__":
    sys.exit(main())
