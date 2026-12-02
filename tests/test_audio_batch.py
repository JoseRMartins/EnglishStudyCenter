"""Etapa 2: lote de áudio (pular válidos, regenerar só o necessário, retomada, review)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys

import numpy as np
import pytest

from tests.conftest import ROOT
from tools import audio_batch as ab
from tools import audio_index
from tools.publish import PublishError, publish
from tools.validate import validate

LOT = ROOT / "tests" / "fixtures" / "etapa2_lote_teste.json"
MODELS_PRESENT = all(
    (ROOT / audio_index.load_config()["engine"][k]["file"]).is_file() for k in ("model", "voices")
)


class FakeSynth:
    """Tom de 60 ms por caractere: rápido, determinístico, sem carregar o Kokoro."""

    calls: list[str] = []
    instances = 0
    fail_after: int | None = None  # simula interrupção (Ctrl+C) depois de N sínteses
    silent_text: str | None = None

    def __init__(self, cfg):
        type(self).instances += 1
        self.load_s = 0.0

    def synthesize(self, text, voice, g2p, pron):
        cls = type(self)
        if cls.fail_after is not None and len(cls.calls) >= cls.fail_after:
            raise KeyboardInterrupt
        cls.calls.append(text)
        sr = 24000
        t = np.arange(int(sr * 0.06 * len(text))) / sr
        amp = 0.0 if text == cls.silent_text else 0.3
        return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32), sr, f"<{text}>", len(pron)


@pytest.fixture(autouse=True)
def reset_fake():
    FakeSynth.calls, FakeSynth.instances, FakeSynth.fail_after, FakeSynth.silent_text = [], 0, None, None


@pytest.fixture
def cache(tmp_path):
    return tmp_path / "cache"


def run(pkgs, cache, **kw):
    return ab.run_batch([*pkgs], synth_factory=FakeSynth, cache_dir=cache, log=lambda m: None, **kw)


def write_doc(pkg, doc):
    (pkg / "content.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def lot_package(tmp_path, name="teste-etapa2"):
    doc = json.loads(LOT.read_text(encoding="utf-8"))
    doc["id"] = name
    pkg = tmp_path / "staging" / "guided_audio" / name
    pkg.mkdir(parents=True)
    write_doc(pkg, doc)
    return pkg, doc


# --- lote completo e repetição ------------------------------------------


def test_batch_generates_valid_package_and_review(env, cache):
    pkg = env.staging(env.package_doc(), audio=False)
    res = run([pkg], cache)
    n = len(env.package_doc()["audio"])
    assert res.count("synth") == n and not res.failed
    assert validate(pkg, "ready", env.paths).errors == []
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    assert index["schema_version"] == 1 and set(index["assets"]) == set(env.package_doc()["audio"])
    assert not (pkg / ab.WORK_DIR).exists() and not (pkg / ab.LOCK_FILE).exists()
    assert not list(pkg.rglob("*.wav"))
    html = (pkg / "review.html").read_text(encoding="utf-8")
    for section in ("Uma amostra de cada voz", "Pronúncia forçada", "Heterônimos", "Instruções em português"):
        assert section in html
    assert 'src="audio/read_past.mp3"' in html and "ɹˈɛd" in html
    report = json.loads((pkg / "review.json").read_text(encoding="utf-8"))
    assert {c["status"] for c in report["clips"]} == {"synth"}


def test_repeat_skips_valid_items_without_loading_model(env, cache):
    pkg = env.staging(env.package_doc(), audio=False)
    run([pkg], cache)
    FakeSynth.calls, FakeSynth.instances = [], 0
    before = {p.name: p.stat().st_mtime_ns for p in (pkg / "audio").iterdir()}
    res = run([pkg], cache)
    assert res.count("existing") == len(res.clips) and FakeSynth.instances == 0
    assert {p.name: p.stat().st_mtime_ns for p in (pkg / "audio").iterdir()} == before


@pytest.mark.parametrize(
    "change,audio_id",
    [
        (lambda a: a["base"].update(text="She went to the bank."), "base"),
        (lambda a: a["intro"].update(voice="pm_santa"), "intro"),
        (lambda a: a["read_past"].update(pron={"read": "ɹˈɛːd"}), "read_past"),
        (lambda a: a["repeat"].update(voice="am_onyx"), "repeat"),
    ],
    ids=["texto", "voz PT", "pron", "voz EN"],
)
def test_change_regenerates_only_that_clip(env, cache, change, audio_id):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    run([pkg], cache)
    others = {p.name: p.read_bytes() for p in (pkg / "audio").iterdir() if p.stem != audio_id}
    change(doc["audio"])
    write_doc(pkg, doc)
    FakeSynth.calls = []
    res = run([pkg], cache)
    assert FakeSynth.calls == [doc["audio"][audio_id]["text"]]
    assert [c.audio_id for c in res.clips if c.status == "synth"] == [audio_id]
    assert {p.name: p.read_bytes() for p in (pkg / "audio").iterdir() if p.stem != audio_id} == others
    assert validate(pkg, "ready", env.paths).errors == []


def test_text_change_without_rerun_blocks_ready(env, cache):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    run([pkg], cache)
    doc["audio"]["base"]["text"] = "She went to the bank."
    write_doc(pkg, doc)
    assert any("input_sha256" in e for e in validate(pkg, "ready", env.paths).errors)


def test_missing_file_blocks_publication_and_is_regenerated(env, cache):
    pkg = env.staging(env.package_doc(), audio=False)
    run([pkg], cache)
    (pkg / "audio" / "base.mp3").unlink()
    assert any("base.mp3: arquivo ausente" in e for e in validate(pkg, "ready", env.paths).errors)
    with pytest.raises(PublishError):
        publish(pkg, env.content_dir, env.paths)
    assert not (env.content_dir / "guided_audio" / "fixture-past" / "current.json").exists()
    shutil.rmtree(cache)  # força síntese em vez de cópia do cache
    FakeSynth.calls = []
    res = run([pkg], cache)
    assert [c.audio_id for c in res.clips if c.status == "synth"] == ["base"]
    publish(pkg, env.content_dir, env.paths)


# --- retomada ------------------------------------------------------------


def test_resume_after_interruption(env, cache):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    FakeSynth.fail_after = 3
    with pytest.raises(KeyboardInterrupt):
        run([pkg], cache)
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    assert len(index["assets"]) == 3  # só o que terminou entrou no índice
    assert not (pkg / ab.WORK_DIR).exists() and not (pkg / ab.LOCK_FILE).exists()
    assert not validate(pkg, "ready", env.paths).ok  # incompleto não publica

    done = list(FakeSynth.calls)
    FakeSynth.fail_after, FakeSynth.calls = None, []
    res = run([pkg], cache)
    assert res.count("existing") == 3
    assert len(FakeSynth.calls) == len(doc["audio"]) - 3
    assert not set(FakeSynth.calls) & set(done)
    assert validate(pkg, "ready", env.paths).errors == []


def test_resume_after_hard_kill_leftovers(env, cache):
    """Processo morto: sobra pasta de trabalho, trava e um MP3 truncado."""
    pkg = env.staging(env.package_doc(), audio=False)
    run([pkg], cache)
    (pkg / ab.WORK_DIR).mkdir()
    (pkg / ab.WORK_DIR / "base.wav").write_bytes(b"lixo")
    (pkg / ab.LOCK_FILE).write_bytes(b"")  # arquivo de trava sem processo dono
    mp3 = pkg / "audio" / "intro.mp3"
    mp3.write_bytes(mp3.read_bytes()[:200])
    shutil.rmtree(cache)
    FakeSynth.calls = []
    res = run([pkg], cache)
    assert [c.audio_id for c in res.clips if c.status == "synth"] == ["intro"]
    assert not (pkg / ab.WORK_DIR).exists()
    assert validate(pkg, "ready", env.paths).errors == []


def test_concurrent_batch_is_refused(env, cache):
    pkg = env.staging(env.package_doc(), audio=False)
    with ab.PackageLock(pkg):
        with pytest.raises(ab.BatchError, match="outro audio_batch"):
            run([pkg], cache)


# --- reaproveitamento, órfãos e falhas -------------------------------------


def test_duplicates_in_batch_are_synthesized_once(tmp_path, cache):
    pkg, doc = lot_package(tmp_path)
    res = run([pkg], cache)
    texts = [e["text"] for e in doc["audio"].values()]
    # read_past e read_answer são idênticos (texto, voz, pron): uma síntese só.
    assert len(FakeSynth.calls) == len(doc["audio"]) - 1
    assert sorted(FakeSynth.calls) == sorted(set(texts))
    dup = next(c for c in res.clips if c.audio_id == "read_answer")
    assert dup.status == "duplicate"
    assert (pkg / "audio" / "read_answer.mp3").read_bytes() == (pkg / "audio" / "read_past.mp3").read_bytes()
    assert validate(pkg, "structural").ok


def test_cache_reused_across_packages(tmp_path, cache):
    a, _ = lot_package(tmp_path, "lote-a")
    b, _ = lot_package(tmp_path, "lote-b")
    run([a], cache)
    FakeSynth.calls, FakeSynth.instances = [], 0
    res = run([b], cache)
    assert FakeSynth.instances == 0 and {c.status for c in res.clips} == {"cache"}


def test_one_review_for_several_packages(tmp_path, cache):
    a, _ = lot_package(tmp_path, "lote-a")
    b, _ = lot_package(tmp_path, "lote-b")
    review = tmp_path / "staging" / "_review" / "capitulo.html"
    res = run([a, b], cache, review_path=review)
    assert res.review_html == review.resolve() and review.is_file()
    html = review.read_text(encoding="utf-8")
    assert 'src="../guided_audio/lote-a/audio/' in html and "lote-b/read_answer" in html
    assert res.count("duplicate") >= len(res.clips) // 2  # lote-b inteiro reaproveita lote-a


def test_removed_audio_is_pruned(env, cache):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    run([pkg], cache)
    # Tira a faixa de introdução e o áudio dela.
    doc["blocks"] = doc["blocks"][1:]
    doc["audio"].pop("intro")
    write_doc(pkg, doc)
    run([pkg], cache)
    assert not (pkg / "audio" / "intro.mp3").exists()
    index = json.loads((pkg / "audio_build.json").read_text(encoding="utf-8"))
    assert "intro" not in index["assets"]


def test_silent_clip_fails_and_blocks_ready(env, cache):
    doc = env.package_doc()
    pkg = env.staging(doc, audio=False)
    FakeSynth.silent_text = doc["audio"]["base"]["text"]
    res = run([pkg], cache)
    assert [c.audio_id for c in res.failed] == ["base"] and "silencioso" in res.failed[0].error
    assert any("base" in e for e in validate(pkg, "ready", env.paths).errors)
    assert "Falhas" in (pkg / "review.html").read_text(encoding="utf-8")


def test_invalid_package_is_refused_before_synthesis(env, cache):
    doc = env.package_doc()
    doc["audio"]["intro"]["voice"] = "en_teacher"  # preset EN em texto pt-BR
    pkg = env.staging(doc, audio=False)
    with pytest.raises(ab.BatchError, match="validação estrutural"):
        run([pkg], cache)
    assert FakeSynth.instances == 0


def test_dry_run_estimates_and_writes_nothing(env, cache):
    pkg = env.staging(env.package_doc(), audio=False)
    msgs = []
    res = ab.run_batch([pkg], synth_factory=FakeSynth, cache_dir=cache, dry_run=True, log=msgs.append)
    assert res.dry_run and FakeSynth.instances == 0
    assert "a sintetizar" in msgs[0] and "estimativa" in msgs[0]
    assert not (pkg / "audio").exists() and not (pkg / "audio_build.json").exists()


def test_en_any_is_stable_and_uses_only_approved_voices():
    cfg = audio_index.load_config()
    pool = cfg["languages"]["en-US"]["voices"]
    texts = [f"Sentence number {i}." for i in range(200)]
    voices = [audio_index.resolve_voice({"text": t, "voice": "en_any"}, cfg) for t in texts]
    assert set(voices) == set(pool)  # usa as oito
    assert voices == [audio_index.resolve_voice({"text": t, "voice": "en_any"}, cfg) for t in texts]
    assert audio_index.resolve_voice({"text": "x", "voice": "en_teacher"}, cfg) == "am_michael"
    assert audio_index.resolve_voice({"text": "x", "voice": "pt_teacher"}, cfg) == "pm_alex"


def test_web_app_does_not_import_batch():
    for path in (ROOT / "app").rglob("*.py"):
        assert "audio_batch" not in path.read_text(encoding="utf-8")


# --- Kokoro de verdade ------------------------------------------------------


@pytest.mark.skipif(not MODELS_PRESENT, reason="pesos do Kokoro ausentes")
def test_real_kokoro_read_past_with_pron(env, cache):
    """Critério do ROADMAP: "I read the news yesterday" com pron sai /ɹˈɛd/ (síntese real, offline)."""
    doc = env.package_doc()
    doc["audio"] = {k: doc["audio"][k] for k in ("read_past", "read_cue")}
    doc["blocks"] = [
        {
            "id": "b_read",
            "title": "Read",
            "tracks": [
                {
                    "id": "t_read",
                    "title": "Read",
                    "events": [
                        {"type": "play", "audio_id": "read_cue", "role": "cue"},
                        {"type": "pause", "seconds": "auto"},
                        {"type": "play", "audio_id": "read_past", "role": "answer"},
                    ],
                }
            ],
        }
    ]
    pkg = env.staging(doc, audio=False)
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from tools.audio_batch import main; sys.exit(main(sys.argv[2:]))"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code, str(ROOT), str(pkg), "--cache", str(cache)],
        capture_output=True, text=True, encoding="utf-8", timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads((pkg / "review.json").read_text(encoding="utf-8"))
    clip = next(c for c in report["clips"] if c["id"] == "read_past")
    assert clip["pron_replacements"] == 1
    assert "ɹˈɛd" in clip["phonemes"] and "ɹˈiːd" not in clip["phonemes"]
    assert " réd " in f" {clip['figured']} "  # pronúncia figurada segue o pron
    pt = next(c for c in report["clips"] if c["id"] == "read_cue")
    assert pt["voice"] == "pm_alex" and pt["status"] == "synth"
    assert pt["figured"] is None  # fala em português não ganha pronúncia figurada
    page = (pkg / "review.html").read_text(encoding="utf-8")
    assert "pronúncia: <b>" in page and "fonemas:" not in page
    assert validate(pkg, "ready", env.paths).errors == []
