"""Validador: exemplos passam no schema; fixtures inválidas são rejeitadas."""

from __future__ import annotations

import copy
import json
import shutil

import pytest

from tests.conftest import load_example
from tools.validate import main as validate_main
from tools.validate import validate

MODULES = ("guided_audio", "interactive_practice", "flashcards", "grammar_lab")


def check(env, doc, level="structural"):
    """Grava o doc num arquivo (structural) ou num staging (draft/ready) e valida."""
    if level == "structural":
        path = env.root / "structural-check.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return validate(path, "structural", env.paths)
    return validate(env.staging(doc, audio=(level == "ready")), level, env.paths)


@pytest.mark.parametrize("module", MODULES)
def test_examples_are_structurally_valid(module, env):
    from tests.conftest import ROOT

    rep = validate(ROOT / "examples" / f"{module}.json", "structural", env.paths)
    assert rep.errors == []


@pytest.mark.parametrize("module", MODULES)
def test_examples_are_not_publishable(module, env, tmp_path):
    """Exemplos usam fonte fictícia e hash de zeros: --draft precisa recusar."""
    doc = load_example(module)
    pkg = tmp_path / "staging" / module / doc["id"]
    pkg.mkdir(parents=True)
    (pkg / "content.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    rep = validate(pkg, "draft", env.paths)
    assert any("source" in e for e in rep.errors)


def test_cli_examples_structural():
    from tests.conftest import ROOT

    files = [str(ROOT / "examples" / f"{m}.json") for m in MODULES]
    assert validate_main(files + ["--structural"]) == 0


# --- mutações inválidas: (módulo, descrição, função que estraga, trecho esperado no erro)


def _ip_ex(doc, ex_id):
    return next(e for s in doc["sections"] for e in s["exercises"] if e["id"] == ex_id)


def _ga_track(doc, track_id):
    return next(t for b in doc["blocks"] for t in b["tracks"] if t["id"] == track_id)


INVALID = [
    ("guided_audio", "campo obrigatório ausente", lambda d: d.pop("objectives"), "schema"),
    ("guided_audio", "propriedade extra", lambda d: d.update(extra=1), "schema"),
    ("guided_audio", "id com traversal", lambda d: d.update(id="../x"), "schema"),
    ("guided_audio", "id reservado do Windows", lambda d: d.update(id="con"), "reservado"),
    ("guided_audio", "audio_id reservado", lambda d: d["audio"].update(nul=d["audio"].pop("intro")) or _ga_track(d, "t_intro")["events"][0].update(audio_id="nul"), "reservado"),
    ("guided_audio", "voz reprovada", lambda d: d["audio"]["base"].update(voice="am_adam"), "schema"),
    ("guided_audio", "preset de idioma errado", lambda d: d["audio"]["intro"].update(voice="en_teacher"), "pt-BR"),
    ("guided_audio", "referência de áudio inexistente", lambda d: _ga_track(d, "t_intro")["events"][0].update(audio_id="nao_existe"), "não existe"),
    ("guided_audio", "áudio órfão", lambda d: d["audio"].update(sobra={"text": "Extra.", "lang": "en-US", "voice": "en_teacher"}), "órfão"),
    ("guided_audio", "IDs duplicados", lambda d: _ga_track(d, "t_translate").update(id="t_repeat"), "repetido"),
    ("guided_audio", "faixa começa com pausa", lambda d: _ga_track(d, "t_repeat")["events"].insert(0, {"type": "pause", "seconds": 2}), "começar"),
    ("guided_audio", "faixa termina com pausa", lambda d: _ga_track(d, "t_repeat")["events"].append({"type": "pause", "seconds": 2}), "terminar"),
    ("guided_audio", "cue sem pausa", lambda d: _ga_track(d, "t_transform")["events"].pop(2), "pausa"),
    ("guided_audio", "cue sem answer", lambda d: _ga_track(d, "t_transform")["events"].__setitem__(3, {"type": "play", "audio_id": "negative_answer", "role": "model"}), "answer"),
    ("guided_audio", "pausa auto sem modelo depois", lambda d: _ga_track(d, "t_transform")["events"].__setitem__(2, {"type": "pause", "seconds": "auto"}) or _ga_track(d, "t_transform")["events"].insert(3, {"type": "play", "audio_id": "negative", "role": "instruction"}), "auto"),
    ("guided_audio", "duas pausas seguidas", lambda d: _ga_track(d, "t_repeat")["events"].insert(2, {"type": "pause", "seconds": 3}), "duas pausas"),
    ("interactive_practice", "listen_choice sem áudio", lambda d: _ip_ex(d, "e_listen").pop("stimulus"), "schema"),
    ("interactive_practice", "reading_choice sem texto", lambda d: _ip_ex(d, "e_read").update(stimulus={"audio_id": "a_bank"}), "schema"),
    ("interactive_practice", "gabarito inexistente", lambda d: _ip_ex(d, "e_choice").update(correct_option_id="o9"), "correct_option_id"),
    ("interactive_practice", "opções repetidas", lambda d: _ip_ex(d, "e_choice")["options"][0].update(text="I walked to school"), "mesmo texto"),
    ("interactive_practice", "duas lacunas", lambda d: _ip_ex(d, "e_blank_text").update(prompt="We ___ our ___ yesterday."), "lacuna"),
    ("interactive_practice", "lacuna ausente", lambda d: _ip_ex(d, "e_blank_choice").update(prompt="She went to the bank."), "lacuna"),
    ("interactive_practice", "modelo fora dos aceitos", lambda d: _ip_ex(d, "e_transform").update(model_answer="She never went."), "model_answer"),
    ("interactive_practice", "ordenação incompleta", lambda d: _ip_ex(d, "e_order").update(accepted_orders=[["t1", "t2"]]), "token"),
    ("interactive_practice", "associação não bijetora", lambda d: _ip_ex(d, "e_match").update(pairs=[{"left_id": "l1", "right_id": "r2"}, {"left_id": "l2", "right_id": "r2"}]), "bijeção"),
    ("interactive_practice", "target fora dos objetivos", lambda d: _ip_ex(d, "e_open").update(targets=["Outro objetivo"]), "target"),
    ("interactive_practice", "feedback_audio inexistente", lambda d: _ip_ex(d, "e_open").update(feedback_audio_id="zzz"), "não existe"),
    ("flashcards", "áudio EN com texto diferente", lambda d: d["audio"]["c_001_en"].update(text="I must leave now."), "difere"),
    ("flashcards", "áudio PT no lado EN", lambda d: d["cards"][0].update(audio_en="c_002_pt") or d["audio"].pop("c_001_en"), "en-US"),
    ("flashcards", "cartão duplicado", lambda d: d["cards"].append(dict(d["cards"][0], id="c_003")), "duplicado"),
    ("grammar_lab", "target fora dos subtemas", lambda d: d["sections"][0]["exercises"][0].update(targets=["Affirmative"]), "subtema"),
    ("grammar_lab", "reference com rule sem examples", lambda d: d["reference"].pop("examples"), "schema"),
]


@pytest.mark.parametrize("module,label,mutate,expected", INVALID, ids=[i[1] for i in INVALID])
def test_invalid_fixture_rejected(module, label, mutate, expected, env):
    doc = copy.deepcopy(load_example(module))
    mutate(doc)
    rep = check(env, doc)
    assert rep.errors, f"{label}: deveria ter sido rejeitado"
    assert any(expected in e for e in rep.errors), rep.errors


def test_duplicate_json_keys_rejected(env):
    path = env.root / "dup.json"
    text = json.dumps(load_example("flashcards"))
    path.write_text(text.replace('"revision": 1', '"revision": 1, "revision": 2'), encoding="utf-8")
    rep = validate(path, "structural", env.paths)
    assert any("duplicada" in e for e in rep.errors)


def test_heteronym_without_pron_warns(env):
    doc = load_example("guided_audio")
    doc["audio"]["read_past"].pop("pron")
    rep = check(env, doc)
    assert rep.ok
    assert any("read" in w and "heterônimo" in w for w in rep.warnings)


# --- draft: fonte, mídia, vocabulário


def test_fixture_package_passes_draft_without_audio(env):
    rep = validate(env.staging(env.package_doc(), audio=False), "draft", env.paths)
    assert rep.errors == []
    assert rep.oov_words == []


def test_draft_rejects_wrong_hash_and_traversal(env):
    doc = env.package_doc()
    doc["source"]["sha256"] = "1" * 64
    assert any("não confere" in e for e in validate(env.staging(doc, audio=False), "draft", env.paths).errors)
    doc = env.package_doc(package_id="fixture-traversal")
    doc["source"]["file"] = "books/../../segredo.txt"
    assert any("inseguro" in e for e in validate(env.staging(doc, audio=False), "draft", env.paths).errors)
    doc = env.package_doc(package_id="fixture-wrong-folder")
    doc["source"]["file"] = "grammar/x.txt"
    assert any("sources/books" in e for e in validate(env.staging(doc, audio=False), "draft", env.paths).errors)


def test_draft_vocabulary_limit(env):
    doc = env.package_doc()
    doc["audio"]["base"]["text"] = "Yesterday she went to the giraffe bank."
    doc["audio"]["negative_answer"]["text"] = "She didn't go to the bank yesterday."
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert rep.ok and rep.oov_words == ["giraffe"]
    assert any("giraffe" in w for w in rep.warnings)

    doc = env.package_doc(package_id="fixture-oov")
    doc["audio"]["base"]["text"] = "Purple elephants juggle quantum marmalade happily."
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert not rep.ok and any("palavras fora do léxico" in e for e in rep.errors)


def test_draft_requires_lexicon(env):
    env.paths.lexicon.unlink()
    rep = validate(env.staging(env.package_doc(), audio=False), "draft", env.paths)
    assert any("build_lexicon" in e for e in rep.errors)


def test_draft_rejects_orphan_media(env):
    pkg = env.staging(env.package_doc(), audio=False)
    (pkg / "audio").mkdir()
    (pkg / "audio" / "fantasma.mp3").write_bytes(b"x")
    (pkg / "images").mkdir()
    (pkg / "images" / "solta.png").write_bytes(b"x")
    errors = validate(pkg, "draft", env.paths).errors
    assert any("fantasma.mp3" in e and "órfã" in e for e in errors)
    assert any("solta.png" in e and "órfã" in e for e in errors)


def test_draft_checks_folder_matches_module_and_id(env):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    other = pkg.parent / "outro-id"
    shutil.copytree(pkg, other)
    assert any("pasta" in e for e in validate(other, "draft", env.paths).errors)


# --- ready: MP3 e índice


def test_ready_passes_with_valid_audio(env):
    rep = validate(env.staging(env.package_doc()), "ready", env.paths)
    assert rep.errors == []


def test_ready_requires_audio_files(env):
    pkg = env.staging(env.package_doc(), audio=False)
    assert any("audio_build.json ausente" in e for e in validate(pkg, "ready", env.paths).errors)


def test_ready_detects_missing_changed_and_stale_audio(env):
    pkg = env.staging(env.package_doc())
    (pkg / "audio" / "intro.mp3").unlink()
    errors = validate(pkg, "ready", env.paths).errors
    assert any("intro.mp3: arquivo ausente" in e for e in errors)

    pkg = env.staging(env.package_doc(package_id="fixture-tamper"))
    with (pkg / "audio" / "base.mp3").open("ab") as fp:
        fp.write(b"\0\0\0\0")
    assert any("file_sha256" in e for e in validate(pkg, "ready", env.paths).errors)

    doc = env.package_doc(package_id="fixture-stale")
    pkg = env.staging(doc)
    doc["audio"]["intro"]["voice"] = "pm_santa"  # trocar voz depois da síntese
    (pkg / "content.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert any("input_sha256" in e for e in validate(pkg, "ready", env.paths).errors)


def test_ready_rejects_orphan_index_entry(env):
    pkg = env.staging(env.package_doc())
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    index["assets"]["sobra"] = dict(index["assets"]["intro"], file="audio/sobra.mp3")
    (pkg / "audio_build.json").write_text(json.dumps(index), encoding="utf-8")
    assert any("órfão" in e for e in validate(pkg, "ready", env.paths).errors)


def test_ready_rejects_wrong_encoding(env):
    from tests.conftest import ffmpeg_exe
    import subprocess

    from tools import audio_index

    pkg = env.staging(env.package_doc())
    out = pkg / "audio" / "intro.mp3"
    subprocess.run(
        [str(ffmpeg_exe()), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "sine=duration=0.6", "-ac", "2", "-ar", "44100", "-c:a", "libmp3lame", str(out)],
        check=True,
    )
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    index["assets"]["intro"]["file_sha256"] = audio_index.file_sha256(out)
    (pkg / "audio_build.json").write_text(json.dumps(index), encoding="utf-8")
    assert any("encoding" in e for e in validate(pkg, "ready", env.paths).errors)
