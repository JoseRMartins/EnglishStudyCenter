"""Etapa 3: player do Guided Audio (servidor), instruções fixas, léxico por capítulo e tools.chapter."""

from __future__ import annotations

import json
import re

import pytest

from app.modules import guided_audio as ga
from app.modules.guided_audio import auto_pause_seconds, gap_seconds, word_starts
from tools import chapter
from tools.build_lexicon import build as build_lexicon
from tools.build_lexicon import write_json_atomic
from tools.publish import publish
from tools.validate import validate

from conftest import FAKE_LESSON, ROOT


@pytest.fixture
def published(env):
    return publish(env.staging(env.package_doc()), env.content_dir, env.paths)


def post(client, url, body):
    return client.post(url, data=json.dumps(body), content_type="application/json")


def player_data(html: str) -> dict:
    m = re.search(r'<script type="application/json" id="ga-data">(.*?)</script>', html, re.S)
    assert m, "bloco de dados do player ausente"
    return json.loads(m.group(1))


# --- pausa automática -----------------------------------------------------


@pytest.mark.parametrize(
    ("duration_ms", "seconds"),
    [(None, 4.0), (0, 4.0), (600, 4.0), (1000, 4.0), (2000, 6.0), (3300, 8.6), (4000, 10.0), (9000, 20.0), (60000, 20.0)],
)
def test_auto_pause_formula(duration_ms, seconds):
    # duração do próximo answer/model × 2 + 2 s, limitada a 4–20 s (GUIDED_AUDIO.md, revisão de 02/12/2026)
    assert auto_pause_seconds(duration_ms) == seconds


def test_player_config_matches_documented_values():
    cfg = json.loads((ROOT / "config" / "guided_audio_player.json").read_text(encoding="utf-8"))
    assert cfg["auto_pause"] == {"factor": 2.0, "extra_s": 2.0, "min_s": 4.0, "max_s": 20.0}
    g = cfg["gaps"]
    assert (g["between_english_s"], g["after_instruction_s"], g["after_item_s"]) == (3.0, 1.5, 3.0)
    assert cfg["immersion"]["between_sentences_s"] == 3.0


# --- intervalos mínimos entre clipes ----------------------------------------------


@pytest.mark.parametrize(
    ("prev", "nxt", "prev_check", "seconds"),
    [
        (("instruction", "pt-BR"), ("cue", "pt-BR"), False, 1.5),   # depois de uma instrução
        (("instruction", "en-US"), ("model", "en-US"), False, 3.0),  # instrução EN + frase EN: vale o maior
        (("model", "en-US"), ("model", "en-US"), False, 3.0),        # duas frases em inglês
        (("answer", "en-US"), ("cue", "pt-BR"), False, 3.0),         # item → próximo item: 3 s em qualquer idioma
        (("model", "en-US"), ("cue", "pt-BR"), True, 3.0),           # modelo de conferência → cue
        (("answer", "en-US"), ("instruction", "pt-BR"), False, 3.0), # último item → instrução final
        (("answer", "en-US"), ("cue", "en-US"), False, 3.0),         # cue em inglês: 3 s entre frases EN
        (("cue", "pt-BR"), ("model", "en-US"), False, 1.0),          # demais casos: nunca colado
    ],
)
def test_gap_rules(prev, nxt, prev_check, seconds):
    assert gap_seconds(prev[0], prev[1], nxt[0], nxt[1], prev_check) == seconds


def test_word_starts_are_proportional_and_ordered():
    words = word_starts("She went to the bank yesterday.")
    assert [w["w"] for w in words] == ["She", "went", "to", "the", "bank", "yesterday."]
    starts = [w["s"] for w in words]
    assert starts[0] == 0 and starts == sorted(starts) and starts[-1] < 1
    # palavra mais longa ocupa mais tempo
    assert starts[5] - starts[4] > starts[3] - starts[2]
    # a pontuação pesa como pausa curta: "go." empurra a palavra seguinte mais que "go"
    a = word_starts("I go home")
    b = word_starts("I go. Home")
    assert b[2]["s"] > a[2]["s"]
    assert word_starts("") == []


# --- página e API ------------------------------------------------------------


def test_lesson_page_renders_player_without_answers(client, published):
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    assert 'id="ga-player"' in html and 'class="theme-guided_audio"' in html
    # Tela de estudo 11A-4 (DESIGN.md 4.1): sem painéis de objetivos nem roteiro; mapa e pontinhos vêm do JS.
    assert html.count('class="press blocks-card"') == 1 and html.count('class="press player-bar"') == 1
    assert "Roteiro da aula" not in html and "Objetivos" not in html
    assert 'id="ga-map"' in html and 'id="ga-dots"' in html
    assert 'id="ga-mode-immersion"' in html and "Modo imersão" in html
    assert 'id="ga-transcript-toggle" aria-keyshortcuts="T" checked' in html  # transcrição ligada por padrão
    assert 'src="/static/js/guided_audio.js"' in html
    data = player_data(html)
    assert data["revision"] == 1 and data["start_index"] == 0 and data["resumed"] is False
    assert [t["id"] for t in data["tracks"]] == ["t_intro", "t_repeat", "t_translate", "t_transform"]
    assert data["item_url"] == "/api/m/guided_audio/fixture-past/items/__ID__"
    # Sem textos de fala na página: transcrição só vem com a faixa, e só aparece no evento atual.
    assert "didn't go" not in html and "She went to the bank" not in html
    # Único <script> executável é o arquivo local; o outro é bloco de dados JSON.
    scripts = re.findall(r"<script([^>]*)>", html)
    assert all('type="application/json"' in s or 'src="/static/js/' in s for s in scripts)
    assert "style=" not in html


def test_item_returns_track_with_urls_durations_and_auto_pauses(client, published):
    resp = client.get("/api/m/guided_audio/fixture-past/items/t_translate")
    assert resp.status_code == 200
    data = resp.json
    assert data["id"] == "t_translate" and data["block_id"] == "b_drills" and data["revision"] == 1
    ev = data["events"]
    assert [e["type"] for e in ev] == ["play", "play", "pause", "play", "play", "pause", "play"]
    assert ev[1] == {
        "type": "play", "role": "cue", "state": "listen", "audio_id": "pt_cue",
        "url": "/media/guided_audio/fixture-past/audio/pt_cue.mp3",
        "duration_ms": ev[1]["duration_ms"], "text": "Ela foi ao banco ontem.", "lang": "pt-BR",
        "gloss": None, "words": word_starts("Ela foi ao banco ontem."), "gap_after_s": 0.0,
    }
    assert 500 <= ev[1]["duration_ms"] <= 800  # tom de 0,6 s do fixture
    # pausa auto antes de um answer de ~0,6 s → mínimo de 4 s
    assert ev[2] == {"type": "pause", "seconds": 4.0, "auto": True}
    # intervalos: instrução → cue 1,5 s; resposta → cue 3 s; antes de pausa e no fim, nenhum
    assert [e.get("gap_after_s") for e in ev] == [1.5, 0.0, None, 3.0, 0.0, None, 0.0]
    # estados: resposta = Confira (menta); instrução e cue = Ouça
    assert [e.get("state") for e in ev] == ["listen", "listen", None, "check", "listen", None, "check"]
    repeat = client.get("/api/m/guided_audio/fixture-past/items/t_repeat").json["events"]
    # instrução EN → frase EN: 3 s; o modelo depois da pausa é a conferência
    assert repeat[0]["gap_after_s"] == 3.0
    assert [e.get("state") for e in repeat] == ["listen", "listen", None, "check"]
    fixed = client.get("/api/m/guided_audio/fixture-past/items/t_transform").json["events"]
    assert fixed[2] == {"type": "pause", "seconds": 7.0, "auto": False}
    # a URL de mídia devolvida funciona
    assert client.get(ev[1]["url"]).status_code == 200
    assert resp.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    "url",
    [
        "/api/m/guided_audio/fixture-past/items/nao_existe",
        "/api/m/guided_audio/fixture-past/items/..%2Fcontent.json",
        "/api/m/guided_audio/outro/items/t_intro",
        "/api/m/flashcards/fixture-past/items/t_intro",
        "/api/m/modulo/fixture-past/items/t_intro",
    ],
)
def test_item_rejects_unknown(client, published, url):
    resp = client.get(url)
    assert resp.status_code == 404 and resp.is_json


def test_resume_from_saved_track(client, published):
    assert post(client, "/api/m/guided_audio/fixture-past/progress",
                {"revision": 1, "position": {"track": "t_translate"}}).status_code == 200
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    data = player_data(html)
    assert data["start_index"] == 2 and data["resumed"] is True
    assert "Continuar da faixa 3" in html and "↺ Recomeçar" in html
    # posição desconhecida (faixa removida numa revisão) volta ao início
    post(client, "/api/m/guided_audio/fixture-past/progress", {"revision": 1, "position": {"track": "sumiu"}})
    assert player_data(client.get("/m/guided_audio/fixture-past").get_data(as_text=True))["start_index"] == 0


def test_completed_flag_is_shown(client, published):
    post(client, "/api/m/guided_audio/fixture-past/progress",
         {"revision": 1, "position": {"track": "t_transform"}, "completed": True})
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    assert player_data(html)["completed"] is True
    assert "Você já terminou esta aula" in html


def test_player_js_is_local_and_has_single_audio_element():
    js = (ROOT / "app" / "static" / "js" / "guided_audio.js").read_text(encoding="utf-8")
    # O namespace SVG é um identificador, não um endereço: nenhuma requisição sai dele.
    js = js.replace("'http://www.w3.org/2000/svg'", "SVG_NS")
    assert "http" not in js and "speechSynthesis" not in js and "getUserMedia" not in js
    assert js.count("new Audio(") == 1
    for state in ("idle", "playing", "waiting", "gap", "paused", "done", "error"):
        assert f"'{state}'" in js
    # sem estilo inline em HTML gerado (CSP style-src 'self'); só propriedades via CSSOM
    assert "setAttribute('style'" not in js and "innerHTML" not in js


# --- instruções fixas (config/guided_audio_instructions.json) -----------------


def fixed_instructions() -> dict:
    return json.loads((ROOT / "config" / "guided_audio_instructions.json").read_text(encoding="utf-8"))["instructions"]


def with_instruction(env, package_id: str, aid: str, entry: dict) -> dict:
    doc = env.package_doc(package_id=package_id)
    doc["audio"][aid] = entry
    doc["blocks"][0]["tracks"][0]["events"].append({"type": "play", "audio_id": aid, "role": "instruction"})
    return doc


def test_fixed_instruction_ok(env):
    fx = fixed_instructions()
    doc = with_instruction(env, "fixture-ins-ok", "ins_say_in_english", dict(fx["ins_say_in_english"]))
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert rep.ok, rep.errors


def test_fixed_instruction_must_match_config(env):
    fx = fixed_instructions()
    changed = dict(fx["ins_say_in_english"], text="Diga em inglês, por favor.")
    rep = validate(env.staging(with_instruction(env, "fixture-ins-diff", "ins_say_in_english", changed), audio=False),
                   "draft", env.paths)
    assert any("difere da instrução fixa" in e for e in rep.errors)
    unknown = {"text": "Oi.", "lang": "pt-BR", "voice": "pt_teacher"}
    rep = validate(env.staging(with_instruction(env, "fixture-ins-unk", "ins_inventada", unknown), audio=False),
                   "draft", env.paths)
    assert any("prefixo ins_ é reservado" in e for e in rep.errors)


def test_same_text_as_fixed_instruction_warns(env):
    # o exemplo do contrato usa "repeat" com o texto de ins_listen_repeat
    rep = validate(env.staging(env.package_doc(package_id="fixture-ins-warn"), audio=False), "draft", env.paths)
    assert rep.ok
    assert any("ins_listen_repeat" in w for w in rep.warnings)


def test_all_fixed_instructions_use_teacher_presets():
    for aid, e in fixed_instructions().items():
        assert aid.startswith("ins_")
        assert e["voice"] == ("pt_teacher" if e["lang"] == "pt-BR" else "en_teacher")
        assert not re.search(r"\d", e["text"]), "números por extenso nas falas"


# --- léxico limitado ao capítulo -----------------------------------------------


def test_vocabulary_limited_to_target_chapter(env):
    later = env.root / "sources" / "books" / "W9" / "Depois" / "Lessons_07-08.txt"
    later.parent.mkdir(parents=True)
    later.write_text(FAKE_LESSON.replace("Lessons 01–02", "Lessons 07–08")
                     .replace("friend | amigo", "giraffe | girafa"), encoding="utf-8")
    write_json_atomic(env.paths.lexicon, build_lexicon(env.root / "sources" / "books"))
    lex = json.loads(env.paths.lexicon.read_text(encoding="utf-8"))
    assert lex["first_lesson"]["giraffe"] == 7 and lex["first_lesson"]["bank"] == 1

    doc = env.package_doc(package_id="fixture-cutoff")
    doc["audio"]["base"]["text"] = "She went to the giraffe bank yesterday."
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert rep.oov_words == ["giraffe"]  # palavra de capítulo futuro

    doc = env.package_doc(package_id="fixture-cutoff-later")
    doc["audio"]["base"]["text"] = "She went to the giraffe bank yesterday."
    doc["source"]["file"] = "books/W9/Depois/Lessons_07-08.txt"
    doc["source"]["sha256"] = __import__("hashlib").sha256(later.read_bytes()).hexdigest()
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert "giraffe" not in rep.oov_words


# --- tools.chapter --------------------------------------------------------------


def test_find_chapter_maps_lessons_and_ids():
    ch = chapter.find_chapter("W4", 7)
    assert (ch.first, ch.last, ch.id) == (97, 102, "w4-c07")
    assert [chapter_pkg for chapter_pkg in map(ch.package_id, ch.lessons)] == [
        "w4-c07-l97-98", "w4-c07-l99-100", "w4-c07-l101-102"]
    assert ch.folder.name == "W4 Cap7 - Describing People"
    w2 = chapter.find_chapter("w2", 5)
    assert [w2.package_id(lf) for lf in w2.lessons] == ["w2-c05-l25-26", "w2-c05-l27-28", "w2-c05-l29-30"]
    assert w2.lessons[0].rel.startswith("books/W2/Getting Around/")


@pytest.mark.parametrize(("book", "number"), [("W3", 1), ("W4", 0), ("W4", 11)])
def test_find_chapter_rejects_bad_input(book, number):
    with pytest.raises(SystemExit):
        chapter.find_chapter(book, number)


def test_chapter_publish_requires_approval(capsys):
    assert chapter.main(["publish", "W4", "7"]) == 2
    assert "--approved" in capsys.readouterr().out


# --- retomada e modo imersão -------------------------------------------------------


def test_resume_restores_done_tracks_study_time_and_immersion(client, published):
    url = "/api/m/guided_audio/fixture-past/progress"
    body = {"revision": 1, "position": {
        "track": "t_translate", "done": ["t_intro", "t_repeat", "sumiu", "t_intro"], "study_ms": 61000,
        "imm": {"index": 2, "study_ms": 9000},
    }}
    assert post(client, url, body).status_code == 200
    data = player_data(client.get("/m/guided_audio/fixture-past").get_data(as_text=True))
    assert data["start_index"] == 2 and data["resumed"] is True
    assert data["done"] == ["t_intro", "t_repeat"]  # IDs desconhecidos e repetidos descartados
    assert data["study_ms"] == 61000
    assert data["immersion"] == {"count": 3, "index": 2, "study_ms": 9000}
    # valores inválidos voltam ao padrão sem quebrar a página
    post(client, url, {"revision": 1, "position": {"track": "t_intro", "done": "x", "study_ms": -5,
                                                   "imm": {"index": 99, "study_ms": True}}})
    data = player_data(client.get("/m/guided_audio/fixture-past").get_data(as_text=True))
    assert (data["done"], data["study_ms"], data["immersion"]["index"], data["immersion"]["study_ms"]) == ([], 0, 0, 0)


def test_immersion_lists_english_sentences_once_in_order(client, published):
    resp = client.get("/api/m/guided_audio/fixture-past/immersion")
    assert resp.status_code == 200 and resp.headers["Cache-Control"] == "no-store"
    data = resp.json
    assert data["revision"] == 1 and data["gap_s"] == 3.0
    items = data["items"]
    # só frases EN de modelo/resposta: sem instruções, sem cues PT, sem pausas; "base" uma vez só
    assert [i["events"][0]["audio_id"] for i in items] == ["base", "read_past", "negative_answer"]
    assert [i["id"] for i in items] == ["s1", "s2", "s3"]
    for it in items:
        assert len(it["events"]) == 1
        ev = it["events"][0]
        assert ev["type"] == "play" and ev["lang"] == "en-US" and ev["gap_after_s"] == 0.0
        assert ev["words"] and client.get(ev["url"]).status_code == 200
    blocks = {b["id"] for b in json.loads((ROOT / "examples" / "guided_audio.json").read_text(encoding="utf-8"))["blocks"]}
    assert all(i["block_id"] in blocks and i["block_title"] for i in items)


def test_immersion_unknown_package_is_404(client, published):
    resp = client.get("/api/m/guided_audio/nao-existe/immersion")
    assert resp.status_code == 404 and resp.is_json


def test_immersion_reuses_lesson_audio(env):
    # Reutiliza os MP3 da aula: toda frase da imersão já está no mapa audio e é tocada na aula.
    content = env.package_doc()
    ids = [aid for _b, aid in ga.immersion_sentences(content)]
    played = {ev["audio_id"] for b in content["blocks"] for t in b["tracks"] for ev in t["events"] if ev["type"] == "play"}
    assert ids == ["base", "read_past", "negative_answer"] and set(ids) <= played
