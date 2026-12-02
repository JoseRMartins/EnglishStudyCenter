"""build_lexicon e separação EN/PT das lições."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import FAKE_LESSON, ROOT
from tools import textlang
from tools.build_lexicon import build, main


def test_words_tokenizer():
    assert textlang.words("Don’t e-mail ME at 9:00, café!") == ["don't", "e-mail", "me", "at", "café"]


def test_fake_lesson_keeps_english_and_drops_portuguese_and_notes():
    (found,), _stats = textlang.english_words_from_lessons([FAKE_LESSON])
    for w in ("go", "visit", "bank", "friend", "yesterday", "she", "went", "visited", "didn't", "read", "negative"):
        assert w in found, w
    for w in ("banco", "ontem", "nós", "visitamos", "notícias", "ouça", "frase"):
        assert w not in found, w
    # Cabeçalho de extração e notas manuscritas não entram (nem o nome na folha).
    for w in ("fulano", "secreto", "tema", "status", "fictícia", "passado"):
        assert w not in found, w


def test_pairs_quotes_labels_and_brackets():
    text = (
        "==========\nLESSON 9\n==========\n"
        "armchair | poltrona\n"
        "How do you say 'faculdade' in English?\n"
        "Bancos de palavra (página — bloco 1):\n"
        "Well, I need to put [lacuna] away.\n"
        "e. Suzanne really likes that movie.\n"
    )
    (found,), _ = textlang.english_words_from_lessons([text])
    assert {"armchair", "say", "english", "put", "away", "suzanne", "movie"} <= found
    assert not {"poltrona", "faculdade", "bancos", "bloco", "página", "lacuna", "e"} & found


def test_build_is_deterministic(tmp_path: Path):
    books = tmp_path / "books" / "X"
    books.mkdir(parents=True)
    (books / "Lessons_01-02.txt").write_text(FAKE_LESSON, encoding="utf-8")
    a, b = build(tmp_path / "books"), build(tmp_path / "books")
    assert a == b
    assert a["sources"][0]["file"] == "books/X/Lessons_01-02.txt"
    assert a["sources"][0]["lessons"] == [1, 2]
    assert a["words"] == sorted(a["words"])


@pytest.mark.skipif(not (ROOT / "sources" / "books").is_dir(), reason="fontes reais ausentes")
def test_real_sources(tmp_path: Path):
    out = tmp_path / "lexicon.json"
    assert main(["--books", str(ROOT / "sources" / "books"), "--out", str(out)]) == 0
    lex = json.loads(out.read_text(encoding="utf-8"))
    words = set(lex["words"])
    assert len(lex["sources"]) == len(list((ROOT / "sources" / "books").rglob("Lessons_*.txt")))
    assert lex["word_count"] == len(words) > 1000
    assert {"armchair", "carpet", "closet", "breakfast", "tidy", "there"} <= words
    assert not {"poltrona", "cadeira", "você", "não", "obrigado", "rodolfo"} & words
