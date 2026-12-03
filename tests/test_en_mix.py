"""Preset `en_mix` (docs/AUDIO.md): vozes EN em blocos irregulares, determinísticas por pacote."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from itertools import groupby

import pytest

from tests.conftest import ROOT
from tools import audio_index
from tools.validate import validate

CFG = audio_index.load_config()
POOL = CFG["languages"]["en-US"]["voices"]


def runs(voices: list[str]) -> list[tuple[str, int]]:
    return [(v, len(list(g))) for v, g in groupby(voices)]


def mix_doc(n: int = 40, package_id: str = "w4-c07-l97-98") -> dict:
    """Pacote mínimo de Guided Audio: n frases-modelo en_mix intercaladas com cues PT."""
    audio, events = {}, []
    for i in range(n):
        audio[f"cue{i:03d}"] = {"text": f"Pista {i}.", "lang": "pt-BR", "voice": "pt_teacher"}
        audio[f"s{i:03d}"] = {"text": f"Sentence number {i}.", "lang": "en-US", "voice": "en_mix"}
        events += [
            {"type": "play", "audio_id": f"cue{i:03d}", "role": "cue"},
            {"type": "pause", "seconds": "auto"},
            {"type": "play", "audio_id": f"s{i:03d}", "role": "answer"},
        ]
    return {"id": package_id, "audio": audio, "blocks": [{"id": "b", "title": "B", "tracks": [{"id": "t", "title": "T", "events": events}]}]}


def mix_sequence(doc: dict) -> list[str]:
    voices = audio_index.resolve_voices(doc, CFG)
    return [voices[aid] for aid in audio_index.playback_order(doc) if doc["audio"][aid]["voice"] == "en_mix"]


# --- determinismo ---------------------------------------------------------------


def test_same_package_same_voices():
    assert audio_index.resolve_voices(mix_doc(), CFG) == audio_index.resolve_voices(mix_doc(), CFG)


def test_golden_sequence_is_pinned():
    # Fixa o algoritmo: se mudar, todo o cache en_mix de pacotes publicados muda de voz.
    ids = [f"s{i:02d}" for i in range(20)]
    got = list(audio_index.en_mix_voices(ids, "w4-c07-l97-98", POOL).values())
    assert got == [
        "am_onyx", "am_onyx", "am_onyx", "am_onyx",
        "am_eric", "am_eric", "am_eric", "am_eric", "am_eric", "am_eric",
        "am_michael", "am_michael",
        "am_fenrir", "am_fenrir", "am_fenrir",
        "am_onyx", "am_onyx",
        "am_fenrir", "am_fenrir", "am_fenrir",
    ]


def test_deterministic_across_processes():
    # Outro processo, com outro PYTHONHASHSEED: o resultado não pode depender de hash() nem de random.
    code = (
        "import json,sys;from tools import audio_index as a;"
        "c=a.load_config();print(json.dumps(a.en_mix_voices([f's{i}' for i in range(60)],'pkg-x',"
        "c['languages']['en-US']['voices'])))"
    )
    outs = []
    for seed in ("1", "987"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
        outs.append(json.loads(proc.stdout))
    here = audio_index.en_mix_voices([f"s{i}" for i in range(60)], "pkg-x", POOL)
    assert outs[0] == outs[1] == here


def test_seed_is_the_package_id():
    a = mix_sequence(mix_doc(package_id="pacote-a"))
    b = mix_sequence(mix_doc(package_id="pacote-b"))
    assert a != b
    assert mix_sequence(mix_doc(package_id="pacote-a")) == a


def test_order_is_playback_order_not_map_order():
    doc = mix_doc()
    shuffled = copy.deepcopy(doc)
    shuffled["audio"] = dict(reversed(list(doc["audio"].items())))
    assert audio_index.resolve_voices(shuffled, CFG) == audio_index.resolve_voices(doc, CFG)


def test_non_mix_items_do_not_shift_the_sequence():
    doc = mix_doc()
    other = copy.deepcopy(doc)
    other["audio"]["cue003"]["text"] = "Outra pista."
    other["audio"]["cue005"]["voice"] = "pm_santa"
    assert mix_sequence(other) == mix_sequence(doc)


def test_repeated_reference_keeps_one_voice():
    # modelo → pausa → modelo: a mesma fala toca duas vezes com a mesma voz e conta uma vez no bloco
    doc = mix_doc(6)
    ev = doc["blocks"][0]["tracks"][0]["events"]
    ev.insert(3, {"type": "play", "audio_id": "s000", "role": "model"})
    assert audio_index.playback_order(doc).count("s000") == 1
    assert mix_sequence(doc) == mix_sequence(mix_doc(6))


# --- forma dos blocos ---------------------------------------------------------------


@pytest.mark.parametrize("package_id", ["w4-c07-l97-98", "w2-c05-l25-26", "x", "fixture-past"])
def test_runs_are_1_to_7_and_never_repeat_previous_voice(package_id):
    seq = list(audio_index.en_mix_voices([f"s{i}" for i in range(400)], package_id, POOL).values())
    r = runs(seq)
    assert all(1 <= n <= 7 for _v, n in r[:-1]) and 1 <= r[-1][1] <= 7
    assert all(a[0] != b[0] for a, b in zip(r, r[1:]))
    assert set(seq) == set(POOL)  # as 8 vozes aparecem
    lengths = {n for _v, n in r}
    assert len(lengths) >= 5  # tamanhos variados, sem padrão fixo


def test_only_approved_voices_and_presets_untouched():
    doc = mix_doc(10)
    doc["audio"]["ins"] = {"text": "Listen and repeat.", "lang": "en-US", "voice": "en_teacher"}
    doc["blocks"][0]["tracks"][0]["events"].insert(0, {"type": "play", "audio_id": "ins", "role": "instruction"})
    voices = audio_index.resolve_voices(doc, CFG)
    assert voices["ins"] == "am_michael"
    assert all(voices[f"cue{i:03d}"] == "pm_alex" for i in range(10))
    assert {voices[f"s{i:03d}"] for i in range(10)} <= set(POOL)
    assert "am_adam" not in voices.values()


def test_single_entry_resolution_refuses_en_mix():
    with pytest.raises(ValueError, match="resolve_voices"):
        audio_index.resolve_voice({"text": "Hi.", "voice": "en_mix"}, CFG)


def test_input_hash_uses_resolved_voice():
    entry = {"text": "Hi.", "lang": "en-US", "voice": "en_mix"}
    h1 = audio_index.input_sha256(entry, CFG, "am_puck")
    h2 = audio_index.input_sha256(entry, CFG, "am_echo")
    assert h1 != h2
    # en_mix e voz direta com o mesmo resultado → mesmo hash (o cache reaproveita o MP3)
    assert h1 == audio_index.input_sha256({"text": "Hi.", "lang": "en-US", "voice": "am_puck"}, CFG)


# --- schema, validador e lote ---------------------------------------------------------


def test_schema_and_config_accept_en_mix():
    schema = json.loads((ROOT / "schemas" / "common.schema.json").read_text(encoding="utf-8"))
    assert "en_mix" in json.dumps(schema)
    assert audio_index.voice_language("en_mix", CFG) == "en-US"


def test_validator_rejects_en_mix_in_portuguese(env):
    doc = env.package_doc(package_id="fixture-mix-pt")
    pt = next(a for a, e in doc["audio"].items() if e["lang"] == "pt-BR")
    doc["audio"][pt]["voice"] = "en_mix"
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert any("en_mix é en-US" in e for e in rep.errors)


def test_validator_warns_on_role_voice_mismatch(env):
    doc = env.package_doc(package_id="fixture-mix-roles")
    model = next(a for a, e in doc["audio"].items() if e["voice"] == "en_mix")
    doc["audio"][model]["voice"] = "en_teacher"
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert any(f"audio/{model}: frase EN" in w and "en_mix" in w for w in rep.warnings)

    doc = env.package_doc(package_id="fixture-mix-cue")
    doc["audio"]["cue_en"] = {"text": "She.", "lang": "en-US", "voice": "en_mix"}
    track = doc["blocks"][-1]["tracks"][-1]["events"]
    track += [
        {"type": "play", "audio_id": "cue_en", "role": "cue"},
        {"type": "pause", "seconds": 3},
        {"type": "play", "audio_id": model, "role": "answer"},
    ]
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert any("audio/cue_en: en_mix usado só como cue" in w for w in rep.warnings)


def test_ready_detects_voice_change_from_new_mix(env):
    # Mudar o ID do pacote muda a semente: um MP3 sintetizado com a voz antiga não pode passar.
    doc = env.package_doc(package_id="fixture-mix-ready")
    pkg = env.staging(doc)
    assert validate(pkg, "ready", env.paths).ok
    voices = audio_index.resolve_voices(doc, CFG)
    mixed = [a for a, e in doc["audio"].items() if e["voice"] == "en_mix"]
    assert mixed and all(voices[a] in POOL for a in mixed)
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    aid = mixed[0]
    wrong = next(v for v in POOL if v != voices[aid])
    index["assets"][aid]["input_sha256"] = audio_index.input_sha256(doc["audio"][aid], CFG, wrong)
    (pkg / "audio_build.json").write_text(json.dumps(index), encoding="utf-8")
    rep = validate(pkg, "ready", env.paths)
    assert any(f"audio/{aid}.mp3: texto/voz/pron/modelo mudaram" in e for e in rep.errors)


def test_batch_synthesizes_mix_voices_and_review_lists_new_clips(env, tmp_path):
    from tests.test_audio_batch import FakeSynth
    from tools import audio_batch as ab

    seen: dict[str, str] = {}

    class VoiceSynth(FakeSynth):
        def synthesize(self, text, voice, g2p, pron):
            seen[text] = voice
            return super().synthesize(text, voice, g2p, pron)

    doc = env.package_doc(package_id="fixture-mix-batch")
    pkg = env.staging(doc, audio=False)
    res = ab.run_batch([pkg], synth_factory=VoiceSynth, cache_dir=tmp_path / "cache", log=lambda m: None)
    voices = audio_index.resolve_voices(doc, CFG)
    for aid, e in doc["audio"].items():
        if e["voice"] == "en_mix":
            assert seen[e["text"]] == voices[aid]
    assert validate(pkg, "ready", env.paths).ok
    html = res.review_html.read_text(encoding="utf-8")
    assert "Clipes novos nesta execução" in html
    # Significado em PT (gloss) aparece na revisão, junto da frase.
    assert "significado: “Ela foi ao banco ontem.”" in html
