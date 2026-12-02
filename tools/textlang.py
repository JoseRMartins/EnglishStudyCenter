"""Texto: tokenização em palavras e separação EN/PT das lições extraídas.

Usado por `tools.build_lexicon` (vocabulário das lições) e `tools.validate`
(aviso de palavras fora do vocabulário). Puro Python, sem dependências.

As lições em `sources/books` misturam linhas em inglês, traduções em português,
pares `palavra | tradução` e notas de extração em português. O classificador é
heurístico e conservador: pontua evidências de cada idioma (palavras funcionais,
diacríticos do português e vocabulário aprendido dos pares `EN | PT`).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "`": "'", "´": "'"})

# Sequências de letras (Unicode) com apóstrofo ou hífen internos: don't, e-mail, café.
WORD_RE = re.compile(r"[^\W\d_]+(?:['-][^\W\d_]+)*")

PT_CHARS = set("ãõçáéíóúâêôàü")

# Palavras funcionais exclusivas de cada idioma. Ambíguas (a, as, no, do, me,
# for, come…) ficam de fora das duas listas.
EN_FUNCTION = frozenset(
    """
    the i you he she it we they is are am was were be been being to of and in on at
    with this that these those my your his her its our their what where when who
    whom whose how why which does did don't doesn't didn't isn't aren't wasn't
    weren't can can't cannot will won't would wouldn't should could have has had
    haven't hasn't not there here it's i'm you're he's she's we're they're let's
    i've i'll i'd please yes some any an like likes want wants need needs go goes
    get from about very because but or if him them us every never always usually
    often sometimes today yesterday tomorrow now then much many more most well
    good great thanks thank hi hello okay ok also too just really after before
    into out up down over by than all one two three
    """.split()
)

PT_FUNCTION = frozenset(
    """
    eu você voce vocês ele ela eles elas nós não nao sim de da das dos em na nas
    num numa um uma uns umas o os e que com para pra por pelo pela pelos pelas
    é está estou estão estamos são somos sou tem têm tenho temos meu minha meus
    minhas seu sua seus suas nosso nossa isso isto esse essa este esta aqui ali
    muito muita muitos muitas mais mas também quando onde como porque qual quais
    quem ao aos à às foi vai vou ser estar ter fazer gosto gosta quero quer hoje
    ontem amanhã agora sempre nunca bem bom boa obrigado obrigada oi olá tudo nada
    dele dela lá já ainda até sobre depois antes se só coisa dia cada outro outra
    seja fui fomos tenha posso pode podemos preciso precisa vamos
    """.split()
)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def words(text: str) -> list[str]:
    """Palavras em minúsculas (NFC + casefold), apóstrofos unificados, sem números."""
    t = nfc(text).translate(APOSTROPHES).casefold()
    return WORD_RE.findall(nfc(t))


def has_pt_chars(word: str) -> bool:
    return any(c in PT_CHARS for c in word)


# Grafias comuns aos dois idiomas: nunca contam como evidência.
AMBIGUOUS = frozenset("a as no do me for come more pole sale real total final normal hotel".split())


class Classifier:
    """Decide se um trecho é inglês ('en'), português ('pt') ou indefinido ('?')."""

    def __init__(self, en_vocab: Iterable[str] = (), pt_vocab: Iterable[str] = ()) -> None:
        en, pt = set(en_vocab) - AMBIGUOUS, set(pt_vocab) - AMBIGUOUS
        self.en_vocab = frozenset(en - pt)
        self.pt_vocab = frozenset(pt - en)

    def scores(self, text: str) -> tuple[int, int]:
        en = pt = 0
        for w in words(text):
            if w in EN_FUNCTION or w in self.en_vocab:
                en += 1
            elif w in PT_FUNCTION or w in self.pt_vocab:
                pt += 1
            elif has_pt_chars(w):
                pt += 2
        return en, pt

    def classify(self, text: str) -> str:
        en, pt = self.scores(text)
        if en > pt:
            return "en"
        if pt > en:
            return "pt"
        return "?"


# ---------------------------------------------------------------------------
# Lições (sources/books/**/Lessons_*.txt)

SEPARATOR_RE = re.compile(r"^={5,}\s*$")
SUBHEADER_RE = re.compile(r"^\s*(={3}.*={3}|-{3}.*-{3})\s*$")
BRACKETS_RE = re.compile(r"\[[^\]]*\]")
PAREN_RE = re.compile(r"\(([^()]*)\)")
# Citações ('opinião', “pequeno”) viram trechos próprios: costumam ser palavras PT citadas.
QUOTE_RE = re.compile(r"(?<![^\W\d_])'([^']+)'(?![^\W\d_])|“([^”]+)”|\"([^\"]+)\"")
ENUM_RE = re.compile(r"^(?:[a-zA-Z]|\d{1,2})[.)]\s+")
LABEL_RE = re.compile(r":\s+")
SPLIT_RE = re.compile(r"\s+(?:—|–|→|->|=>)\s+")
LESSON_FILE_RE = re.compile(r"^Lessons_(\d+)-(\d+)")

# Seções de nível superior que não são texto do livro (anotações do usuário).
SKIP_TOP_SECTIONS = ("NOTAS",)


def lesson_numbers(filename: str) -> tuple[int, int] | None:
    m = LESSON_FILE_RE.match(filename)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _top_sections(lines: list[str]) -> Iterable[tuple[str, list[str]]]:
    """Divide em (título, linhas). O cabeçalho antes da 1ª seção vem com título ''."""
    title, body, i = "", [], 0
    while i < len(lines):
        if (
            SEPARATOR_RE.match(lines[i])
            and i + 2 < len(lines)
            and SEPARATOR_RE.match(lines[i + 2])
            and lines[i + 1].strip()
        ):
            yield title, body
            title, body = lines[i + 1].strip(), []
            i += 3
            continue
        body.append(lines[i])
        i += 1
    yield title, body


def lesson_segments(text: str) -> tuple[list[tuple[str, bool]], list[tuple[str, str]]]:
    """Separa trechos de uma lição.

    Retorna (trechos, pares). Cada trecho é (texto, estrito): trechos estritos
    (citações entre aspas) só entram se classificados como inglês, porque
    costumam ser a palavra PT perguntada ("How do you say 'faculdade'?").
    `pares` são (EN, PT) das linhas `palavra | tradução`. Ignora o cabeçalho de
    extração, subtítulos, marcações entre colchetes e as notas manuscritas.
    """
    segments: list[tuple[str, bool]] = []
    pairs: list[tuple[str, str]] = []
    for title, body in _top_sections(nfc(text).splitlines()):
        if not title or title.upper().startswith(SKIP_TOP_SECTIONS):
            continue
        for raw in body:
            line = ENUM_RE.sub("", BRACKETS_RE.sub(" ", raw).strip())
            # Linhas-rótulo de nota ("Bancos de palavra (página — bloco 1):") não são texto do livro.
            if not line or line.endswith(":") or SUBHEADER_RE.match(line) or SEPARATOR_RE.match(line):
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) == 2 and all(parts):
                pairs.append((parts[0], parts[1]))
                continue
            for part in parts:
                inner = [(c, False) for c in PAREN_RE.findall(part)]
                outer = PAREN_RE.sub(" ", part)
                inner += [("".join(g), True) for g in QUOTE_RE.findall(outer)]
                outer = QUOTE_RE.sub(" ", outer)
                for chunk, strict in [(outer, False), *inner]:
                    for seg in SPLIT_RE.split(chunk):
                        # "rótulo: texto" vira dois trechos, classificados separadamente.
                        for piece in LABEL_RE.split(seg):
                            piece = piece.strip()
                            if piece and not piece.endswith(":"):
                                segments.append((piece, strict))
    return segments, pairs


def english_words_from_lessons(texts: Iterable[str]) -> tuple[list[set[str]], dict]:
    """Palavras inglesas de cada lição (mesma ordem de `texts`) + estatísticas.

    Primeira passada: aprende vocabulário EN/PT pelos pares `EN | PT` de todas as
    lições. Segunda: classifica cada trecho; entram trechos 'en' e o lado EN dos
    pares. Trechos indefinidos sem diacríticos do português também entram (são
    quase sempre nomes próprios ou expressões curtas em inglês).
    """
    parsed = [lesson_segments(t) for t in texts]
    en_vocab: set[str] = set()
    pt_vocab: set[str] = set()
    for _segments, pairs in parsed:
        for en, pt in pairs:
            en_vocab.update(words(en))
            pt_vocab.update(words(pt))
    clf = Classifier(en_vocab, pt_vocab)

    stats = {"segments": 0, "en": 0, "pt": 0, "undecided_kept": 0, "undecided_dropped": 0, "pairs": 0}
    result: list[set[str]] = []
    for segments, pairs in parsed:
        found: set[str] = set()
        stats["pairs"] += len(pairs)
        for en, _pt in pairs:
            found.update(words(en))
        for seg, strict in segments:
            stats["segments"] += 1
            kind = clf.classify(seg)
            ws = words(seg)
            if kind == "en":
                stats["en"] += 1
                found.update(ws)
            elif kind == "pt":
                stats["pt"] += 1
            elif ws and not strict and not any(has_pt_chars(w) for w in ws):
                stats["undecided_kept"] += 1
                found.update(ws)
            else:
                stats["undecided_dropped"] += 1
        # Letras soltas ("e", "p" de P.E.) não são vocabulário; "a" e "i" são.
        result.append({w for w in found if len(w) > 1 or w in ("a", "i")})
    return result, stats


def classifier_for_lexicon(lexicon_words: Iterable[str]) -> Classifier:
    """Classificador usado pelo validador: vocabulário EN = léxico das lições."""
    return Classifier(en_vocab=lexicon_words)


def candidate_forms(word: str) -> set[str]:
    """Formas-base plausíveis para aceitar flexões simples de palavras do léxico."""
    forms = {word}
    if word.endswith("'s") or word.endswith("s'"):
        forms.add(word[:-2])
    if word.endswith("ies") and len(word) > 4:
        forms.add(word[:-3] + "y")
    if word.endswith("es") and len(word) > 3:
        forms.add(word[:-2])
    if word.endswith("s") and len(word) > 2:
        forms.add(word[:-1])
    if word.endswith("ied") and len(word) > 4:
        forms.add(word[:-3] + "y")
    if word.endswith("ed") and len(word) > 3:
        forms.update({word[:-2], word[:-1]})
        if len(word) > 4 and word[-3] == word[-4]:
            forms.add(word[:-3])
    if word.endswith("ing") and len(word) > 4:
        forms.update({word[:-3], word[:-3] + "e"})
        if len(word) > 5 and word[-4] == word[-5]:
            forms.add(word[:-4])
    if word.endswith("er") and len(word) > 3:
        forms.update({word[:-2], word[:-1]})
    if word.endswith("est") and len(word) > 4:
        forms.update({word[:-3], word[:-2]})
    if word.endswith("ly") and len(word) > 3:
        forms.add(word[:-2])
    return forms
