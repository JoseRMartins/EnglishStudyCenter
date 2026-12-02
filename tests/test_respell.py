"""Pronúncia figurada (tools/respell.py): IPA en-us do espeak-ng → leitura para brasileiro."""

from __future__ import annotations

import re

import pytest

from tools.respell import respell, respell_word


@pytest.mark.parametrize(
    ("ipa", "expected"),
    [
        # saídas reais do espeak-ng no capítulo W4 cap. 7
        ("wˌʌt dˈʌz hiː lˈʊk lˈaɪk?", "uât dâz rrí luk laik?"),
        ("ɹᵻmˈɛmbɚ, ɹᵻmˈɛmbɚd.", "ri-MÉM-bâr, ri-MÉM-bârd."),
        ("kˈɜːli hˈɛɹ.", "KÂR-li rrér."),
        ("ɐ mˈʌstæʃ.", "a MÂS-téch."),
        ("ʃiːz ɐ bjˈuːɾifəl bɹuːnˈɛt.", "chíz a BIÚ-ri-fal brú-NÉT."),
        ("ɡɹˈiːn ˈaɪz", "grín aiz"),
        ("hˌaʊ lˈɔŋ ɪz ðə mˈuːvi?", "rrau lóng iz dha MÚ-vi?"),
        ("maɪ fˈɑːðɚ.", "mai FÁ-dhâr."),
        ("ʃiː ɹᵻmˈaɪndz miː ʌv hɜː", "chí ri-MAINDZ mí âv rrâr"),
        ("aɪ nˈiːd tə ɡˈɛt ɐ hˈɛɹkʌt.", "ai níd ta guét a RRÉR-kât."),
        ("ˈoʊ, aɪ ɹᵻmˈɛmbɚ hˌɪm!", "ou, ai ri-MÉM-bâr rrim!"),
    ],
)
def test_chapter_samples(ipa, expected):
    assert respell(ipa) == expected


@pytest.mark.parametrize(
    ("ipa", "expected"),
    [
        ("θˈɪŋk", "think"),          # θ → th; ŋ antes de k é n
        ("fˈɪŋɡɚ", "FIN-gâr"),
        ("dʒˈʌmp", "djâmp"),         # dʒ → dj
        ("tʃˈɜːtʃ", "tchârtch"),     # tʃ → tch; ɜː já leva o r
        ("plˈɛʒɚ", "PLÉ-jâr"),       # ʒ → j
        ("ɡˈɪv", "guiv"),            # g antes de i vira gu
        ("sˈɪŋɚ", "SING-âr"),        # ŋ nunca abre sílaba
        ("ˈæktɚ", "ÉK-târ"),         # kt se divide
        ("bˈʌʔn̩", "BÂ-tan"),         # consoante silábica ganha vogal
        ("hm", "rrm"),               # sem vogal: só grafa
    ],
)
def test_rules(ipa, expected):
    assert respell_word(ipa) == expected


def test_monosyllables_have_no_caps_and_output_is_plain_latin():
    out = respell("ʃiː hɐz ɡɹˈiːn ˈaɪz ænd lˈɔŋ bˈæŋz.")
    assert out == out.lower()
    assert re.fullmatch(r"[a-záéíóúâêô\- .,?!]+", out)


def test_unknown_symbol_is_an_error_not_garbage():
    with pytest.raises(ValueError, match="sem grafia"):
        respell("ʘa")
