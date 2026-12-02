"""Correção objetiva compartilhada.

Etapa 1: só a normalização de respostas digitadas (usada também pelo validador
para conferir que `model_answer` está em `accepted_answers`). A correção por tipo
de exercício chega na etapa 4.
"""

from __future__ import annotations

import re
import unicodedata

APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})
TRAILING_PUNCT = re.compile(r"[.?!]+$")


def normalize_answer(text: str) -> str:
    """NFC, apóstrofo curvo = reto, casefold, trim, espaços colapsados, sem `.?!` final.

    Não remove diacríticos, palavras, ordem nem diferenças de contração.
    """
    t = unicodedata.normalize("NFC", text).translate(APOSTROPHES).casefold()
    t = " ".join(unicodedata.normalize("NFC", t).split())
    return TRAILING_PUNCT.sub("", t).rstrip()
