"""Guided Audio no padrão 11A-4: rótulo com gloss, um item por clipe, contadores e animações (DESIGN 3.7 e 4.1)."""

from __future__ import annotations

import json
import re

import pytest

from app.modules import guided_audio as ga
from tools.publish import publish
from tools.validate import joined_forms, validate

from conftest import ROOT
from test_guided_audio import player_data

CSS = (ROOT / "app" / "static" / "css" / "app.css").read_text(encoding="utf-8")
JS = (ROOT / "app" / "static" / "js" / "guided_audio.js").read_text(encoding="utf-8")
PILOT = ROOT / "staging" / "guided_audio" / "w4-c07-l97-98" / "content.json"


@pytest.fixture
def published(env):
    return publish(env.staging(env.package_doc()), env.content_dir, env.paths)


def reduced_motion_block() -> str:
    m = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n\}", CSS, re.S)
    assert m, "bloco prefers-reduced-motion ausente"
    return m.group(1)


# --- rótulo da faixa: ação + significado ------------------------------------


@pytest.mark.parametrize(
    ("track", "label"),
    [
        ({"title": "Ouça e repita: o cabelo"}, ("Ouça e repita", "o cabelo")),
        ({"title": "Diga em inglês: lembrar e gostar"}, ("Diga em inglês", "lembrar e gostar")),
        ({"title": "Passe para a negativa"}, ("Passe para a negativa", "")),
        ({"title": "Troque a palavra: reminds me of"}, ("Troque a palavra", "reminds me of")),
        ({"title": "Ouça e repita: o cabelo", "action": "Ouça e repita"}, ("Ouça e repita", "o cabelo")),
        ({"title": "Frases do dia", "action": "Repita:"}, ("Repita", "Frases do dia")),
    ],
)
def test_track_label_splits_action_and_subject(track, label):
    assert ga.track_label(track) == label


def test_play_events_carry_gloss_only_for_english(client, published):
    ev = client.get("/api/m/guided_audio/fixture-past/items/t_translate").json["events"]
    plays = {e["audio_id"]: e for e in ev if e["type"] == "play"}
    assert plays["base"]["gloss"] == "Ela foi ao banco ontem."
    assert plays["pt_cue"]["gloss"] is None
    data = client.get("/api/m/guided_audio/fixture-past/items/t_translate").json
    assert data["action"] == "Translate" and data["subject"] == ""


def test_immersion_items_have_action_and_gloss(client, published):
    items = client.get("/api/m/guided_audio/fixture-past/immersion").json["items"]
    assert all(it["action"] == "Ouça" for it in items)
    assert any(it["events"][0]["gloss"] == "Ela foi ao banco ontem." for it in items)


def test_page_shows_label_and_where_line(client, published):
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    data = player_data(html)
    first = data["tracks"][0]
    assert {"action", "subject"} <= set(first)
    assert f'<b class="acao" id="ga-action">{first["action"]}' in html
    assert re.search(r'id="ga-where".*Faixa.*id="ga-pos" data-value="1">1<.*id="ga-total" data-value="4">4<', html)


def test_acao_color_token_is_the_documented_red():
    assert "--acao: #D63B3B;" in CSS
    assert re.search(r"\.acao \{ color: var\(--acao\); font-weight: 700; \}", CSS)
    # O vermelho de ação só aparece no rótulo (DESIGN 2.6: "Nada mais usa esse vermelho").
    assert CSS.count("var(--acao)") == 1


def test_label_uses_gloss_in_quotes_or_subject():
    assert "ev && ev.gloss ? `“${ev.gloss}”` : item.subject" in JS
    assert "meaning ? `${item.action}:` : item.action" in JS


def test_lesson_title_and_range_split(client, env):
    doc = env.package_doc(package_id="fixture-title")
    doc["title"] = "Describing People: aparência (Lições 97–98)"
    publish(env.staging(doc), env.content_dir, env.paths)
    html = client.get("/m/guided_audio/fixture-title").get_data(as_text=True)
    assert '<h1 class="study-head-title" id="ga-lesson-title">Describing People: aparência</h1>' in html
    assert "Lições 97–98 · 4 faixas · cerca de" in html


# --- um item por clipe e gloss obrigatório ---------------------------------


@pytest.mark.parametrize(
    ("text", "forms"),
    [
        ("eat, ate.", ["eat", "ate"]),
        ("remember, remembered.", ["remember", "remembered"]),
        ("like, liked", ["like", "liked"]),
        ("hair, eyes, nose.", ["hair", "eyes", "nose"]),
        ("don't, didn't.", ["don't", "didn't"]),
        ("Yes, he does.", None),
        ("No, he doesn't. He has a mustache.", None),
        ("She is not tall, she is short.", None),
        ("Oh, I remember him!", None),
        ("remembered.", None),
        ("light brown hair.", None),
    ],
)
def test_joined_forms_detection(text, forms):
    assert joined_forms(text) == forms


def test_validator_rejects_joined_forms_in_model_and_answer(env):
    doc = env.package_doc(package_id="fixture-forms")
    doc["audio"]["base"]["text"] = "go, went."
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert any("audio/base: formas separadas por vírgula" in e and "go, went" in e for e in rep.errors)


def test_validator_ignores_commas_in_cues_and_instructions(env):
    doc = env.package_doc(package_id="fixture-forms-cue")
    doc["audio"]["repeat"]["text"] = "Listen, repeat."
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert not any("formas separadas" in e for e in rep.errors)


def test_validator_requires_gloss_on_english_model_and_answer(env):
    doc = env.package_doc(package_id="fixture-gloss")
    del doc["audio"]["negative_answer"]["gloss"]
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert any("audio/negative_answer:" in e and "sem gloss" in e for e in rep.errors)


def test_validator_warns_on_gloss_in_portuguese(env):
    doc = env.package_doc(package_id="fixture-gloss-pt")
    doc["audio"]["pt_cue"]["gloss"] = "x"
    rep = validate(env.staging(doc, audio=False), "draft", env.paths)
    assert rep.ok and any("audio/pt_cue: gloss em áudio pt-BR" in w for w in rep.warnings)


def test_example_is_valid_with_gloss(env):
    rep = validate(env.staging(env.package_doc(package_id="fixture-gloss-ok"), audio=False), "draft", env.paths)
    assert rep.ok, rep.errors


def test_schema_accepts_gloss():
    schema = json.loads((ROOT / "schemas" / "common.schema.json").read_text(encoding="utf-8"))
    entry = schema["$defs"]["audio_map"]["additionalProperties"] if "$defs" in schema else None
    if entry is None:
        entry = next(v for k, v in schema.items() if isinstance(v, dict) and "audio_map" in v)["audio_map"]["additionalProperties"]
    assert entry["properties"]["gloss"] == {"type": "string", "minLength": 1, "maxLength": 300}
    assert "gloss" not in entry["required"]


def test_gloss_does_not_change_audio_hash():
    from tools import audio_index

    cfg = audio_index.load_config()
    base = {"text": "She went.", "lang": "en-US", "voice": "en_teacher"}
    assert audio_index.input_sha256(base, cfg) == audio_index.input_sha256({**base, "gloss": "Ela foi."}, cfg)


@pytest.mark.skipif(not PILOT.is_file(), reason="piloto em staging (gitignored) ausente nesta máquina")
def test_pilot_has_one_form_per_clip_and_gloss_everywhere():
    doc = json.loads(PILOT.read_text(encoding="utf-8"))
    roles: dict[str, set[str]] = {}
    for block in doc["blocks"]:
        for track in block["tracks"]:
            for ev in track["events"]:
                if ev["type"] == "play":
                    roles.setdefault(ev["audio_id"], set()).add(ev["role"])
    sentences = [a for a, r in roles.items() if r & {"model", "answer"} and doc["audio"][a]["lang"] == "en-US"]
    assert sentences
    for aid in sentences:
        assert doc["audio"][aid].get("gloss"), aid
        assert joined_forms(doc["audio"][aid]["text"]) is None, aid
    for verb in ("remember", "remembered", "like", "liked"):
        assert doc["audio"][f"v_{verb}"]["text"] == f"{verb}."
    order = [ev.get("audio_id") for ev in doc["blocks"][1]["tracks"][0]["events"]]
    # Cada forma: modelo, pausa, modelo; entre formas, o intervalo de 3 s do player (sem pausa).
    i = order.index("v_remembered")
    assert order[i - 1] == "v_remember" and order[i + 1] is None and order[i + 2] == "v_remembered"


# --- contadores, mapa de blocos e animações (DESIGN 3.7) --------------------


def test_counters_and_map_start_from_zero_on_page_load(client, published):
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    assert 'class="count-pill count-done">✓ <b class="num" id="ga-count-done" data-value="0">0</b>' in html
    assert 'class="count-pill count-left">⏱ faltam <b class="num" id="ga-count-left" data-value="0">0</b>' in html
    assert 'id="ga-count-total" data-value="4">4</b> <span id="ga-count-unit">faixas</span>' in html
    assert re.search(r"\.map-fill \{[^}]*width: 0;[^}]*transition: width 500ms ease-out;", CSS)
    # A primeira pintura do progresso é adiada para que números e linha partam de zero.
    assert "setTimeout(renderProgress, 60);" in JS


def test_counter_colors_follow_design():
    assert ".count-done { background: var(--menta-pastel); color: var(--menta-dark); }" in CSS
    assert ".count-left { background: var(--manteiga-pastel); color: var(--manteiga-dark); }" in CSS
    assert ".map-item.is-done .node-dot { background: var(--menta); border-color: var(--menta);" in CSS
    assert ".track-dot.is-done { background: var(--menta); }" in CSS
    assert re.search(r"\.map-item\.is-current \.node-dot \{[^}]*border: 4px solid var\(--c-strong\)[^}]*animation: halo", CSS)


def test_animation_keyframes_match_design():
    assert "@keyframes num-bump { 0% { transform: scale(1); } 40% { transform: scale(1.15); } 100% { transform: scale(1); } }" in CSS
    assert "@keyframes node-pop { 0% { transform: scale(.8); } 55% { transform: scale(1.15); } 100% { transform: scale(1); } }" in CSS
    assert "@keyframes check-draw { from { stroke-dashoffset: 24; } to { stroke-dashoffset: 0; } }" in CSS
    assert "const COUNT_MS = 500;" in JS  # 400–600 ms


def test_reduced_motion_turns_off_every_progress_animation():
    block = reduced_motion_block()
    for sel in (".num.bump", ".map-item.is-current .node-dot", ".map-item.pop .node-dot",
                ".map-item.pop .node-check path", ".track-dot.is-current", ".track-dot.pop",
                ".block-done.pop-in", ".victory-trophy", ".confetto"):
        assert sel in block, sel
    assert re.search(r"\.map-fill,[^{]*\{ transition: none; \}", block)
    # No JS, números vão direto ao valor e não há explosão de estrelas nem confete.
    assert "if (!Number.isFinite(from) || from === to || reduceMotion.matches) {" in JS
    assert JS.count("reduceMotion.matches") >= 3


def test_count_up_survives_repeated_render_with_same_target():
    # Duas pinturas seguidas com o mesmo alvo não podem cortar a contagem no meio.
    assert "if (from === to && numAnims.has(node)) return;" in JS


def test_no_inline_styles_and_local_assets_only(client, published):
    html = client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    assert "style=" not in html
    assert not re.search(r'(src|href)="https?://', html)


def test_schema_accepts_optional_track_action_and_label_uses_it(client, env):
    doc = env.package_doc(package_id="fixture-action")
    doc["blocks"][0]["tracks"][0]["action"] = "Ouça"
    pkg = env.staging(doc)
    assert validate(pkg, "draft", env.paths).ok
    publish(pkg, env.content_dir, env.paths)
    html = client.get("/m/guided_audio/fixture-action").get_data(as_text=True)
    first = player_data(html)["tracks"][0]
    assert first["action"] == "Ouça" and first["subject"] == doc["blocks"][0]["tracks"][0]["title"]


def test_every_item_is_followed_by_three_seconds():
    # Frase x + 3 s + frase y, em qualquer idioma do clipe seguinte (decisão do usuário, 02/12/2026).
    for nxt in (("cue", "pt-BR"), ("cue", "en-US"), ("model", "en-US"), ("instruction", "pt-BR")):
        assert ga.gap_seconds("answer", "en-US", nxt[0], nxt[1], False) == 3.0
        assert ga.gap_seconds("model", "en-US", nxt[0], nxt[1], False) == 3.0
