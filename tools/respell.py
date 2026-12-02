"""Pronúncia figurada: fonemas en-us do espeak-ng → escrita que um brasileiro lê em voz alta.

Padrão documentado em docs/AUDIO.md ("Pronúncia figurada"). Resumo:
- sílabas separadas por hífen, sílaba tônica em MAIÚSCULAS (palavras de 2+ sílabas);
- vogais longas com acento agudo (í, ú), abertas com agudo (é, á, ó), "â" para o som de "but";
- consoantes com grafia fixa: rr = h inglês, th/dh = θ/ð, ch/j/tch/dj, ng, k e gu (nunca c/qu).

Só aproximação de leitura; o áudio é a referência. Não altera o que é sintetizado.
"""

from __future__ import annotations

import re
import unicodedata

PRIMARY, SECONDARY = "ˈ", "ˌ"
SYLLABIC = "̩"  # n̩, l̩ → ə + consoante

# Unidades de várias letras primeiro (tokenização gulosa).
VOWELS = {
    "aɪ": "ai", "eɪ": "ei", "oʊ": "ou", "aʊ": "au", "ɔɪ": "ói",
    "iː": "í", "uː": "ú", "ɑː": "á", "ɔː": "ó", "oː": "ó", "ɜː": "âr", "eː": "ê",
    "i": "i", "ɪ": "i", "ᵻ": "i", "ɛ": "é", "æ": "é", "ʌ": "â", "ə": "a", "ɐ": "a",
    "ɑ": "á", "ɒ": "ó", "ɔ": "ó", "ʊ": "u", "u": "u", "ɜ": "âr", "ɚ": "âr",
    "a": "a", "e": "ê", "o": "ô",
}
CONSONANTS = {
    "tʃ": "tch", "dʒ": "dj",
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "ɡ": "g", "g": "g",
    "f": "f", "v": "v", "s": "s", "z": "z", "m": "m", "n": "n", "l": "l",
    "h": "rr", "x": "rr", "ɹ": "r", "r": "r", "ɾ": "r", "ʔ": "t",
    "θ": "th", "ð": "dh", "ʃ": "ch", "ʒ": "j", "ŋ": "ng", "j": "i", "w": "u", "ʍ": "u",
}
UNITS = sorted(list(VOWELS) + list(CONSONANTS), key=len, reverse=True)
R_COLORED = {"ɜː", "ɜ", "ɚ"}  # já escritos com "r": absorvem o ɹ seguinte

# Ataques permitidos no meio da palavra (encontros que o português também tem, mais os
# do inglês com w/j). Encontros com s ficam fora: "mus-tache" é mais natural ao leitor
# brasileiro que "mu-stache".
ONSETS = {
    ("p", "ɹ"), ("b", "ɹ"), ("t", "ɹ"), ("d", "ɹ"), ("k", "ɹ"), ("ɡ", "ɹ"), ("f", "ɹ"), ("θ", "ɹ"), ("ʃ", "ɹ"),
    ("p", "l"), ("b", "l"), ("k", "l"), ("ɡ", "l"), ("f", "l"),
    ("t", "w"), ("d", "w"), ("k", "w"), ("ɡ", "w"),
    ("p", "j"), ("b", "j"), ("k", "j"), ("f", "j"), ("m", "j"), ("v", "j"), ("h", "j"), ("n", "j"),
}
NO_ONSET = {"ŋ"}

PUNCT = ".,?!;:\"'()…—–-"
_LANG_SWITCH = re.compile(r"\([a-z-]+\)")


class Token:
    __slots__ = ("unit", "vowel", "stress")

    def __init__(self, unit: str, vowel: bool, stress: bool = False) -> None:
        self.unit, self.vowel, self.stress = unit, vowel, stress


def tokenize(ipa: str) -> list[Token]:
    ipa = unicodedata.normalize("NFD", _LANG_SWITCH.sub("", ipa))
    out: list[Token] = []
    stress = False
    i = 0
    while i < len(ipa):
        ch = ipa[i]
        if ch == PRIMARY:
            stress, i = True, i + 1
            continue
        if ch == SECONDARY or ch == "ː" or ch == "_":
            i += 1
            continue
        if ch == SYLLABIC:
            if out and not out[-1].vowel:
                out.insert(len(out) - 1, Token("ə", True))
            i += 1
            continue
        if unicodedata.combining(ch):
            i += 1
            continue
        for unit in UNITS:
            if ipa.startswith(unit, i):
                vowel = unit in VOWELS
                if not (unit == "ɹ" and out and out[-1].unit in R_COLORED):
                    out.append(Token(unit, vowel, stress and vowel))
                    if vowel:
                        stress = False
                i += len(unit)
                break
        else:
            raise ValueError(f"fonema sem grafia definida: {ch!r} (U+{ord(ch):04X}) em {ipa!r}")
    return out


def _onset_size(cluster: list[str]) -> int:
    """Quantas consoantes do encontro entre duas vogais vão para a sílaba seguinte."""
    if not cluster:
        return 0
    if len(cluster) >= 2 and tuple(cluster[-2:]) in ONSETS and cluster[-2] not in NO_ONSET:
        return 2
    return 0 if cluster[-1] in NO_ONSET else 1


def _spell(units: list[Token]) -> str:
    s = "".join(VOWELS[t.unit] if t.vowel else CONSONANTS[t.unit] for t in units)
    # g antes de e/i soaria "j" em português.
    return re.sub(r"g(?=[eiéêí])", "gu", s)


def respell_word(ipa: str) -> str:
    tokens = tokenize(ipa)
    for t, nxt in zip(tokens, tokens[1:]):
        if t.unit == "ŋ" and nxt.unit in ("k", "ɡ", "g"):
            t.unit = "n"  # "think", "finger": n de "banco"
    nuclei = [i for i, t in enumerate(tokens) if t.vowel]
    if not nuclei:
        return _spell(tokens)
    cuts = [0]
    for a, b in zip(nuclei, nuclei[1:]):
        cluster = [t.unit for t in tokens[a + 1 : b]]
        cuts.append(b - _onset_size(cluster))
    cuts.append(len(tokens))
    sylls = [tokens[x:y] for x, y in zip(cuts, cuts[1:])]
    parts = []
    for syl in sylls:
        text = _spell(syl)
        if len(sylls) > 1 and any(t.stress for t in syl):
            text = text.upper()
        parts.append(text)
    return "-".join(parts)


def respell(ipa: str) -> str:
    """Converte a saída do espeak-ng (frase inteira) para a pronúncia figurada."""
    words = []
    for chunk in ipa.split():
        lead = len(chunk) - len(chunk.lstrip(PUNCT))
        core = chunk[lead:].rstrip(PUNCT)
        trail = chunk[lead + len(core) :]
        words.append(chunk[:lead] + (respell_word(core) if core else "") + trail)
    return " ".join(words)
