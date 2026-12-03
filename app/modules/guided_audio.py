"""Guided Audio: roteiro da aula, faixas e modo imersão para o player.

O player (app/static/js/guided_audio.js) recebe uma faixa por vez, com os
eventos na ordem do pacote, já com tudo que é regra de tempo resolvido aqui
(docs/modules/GUIDED_AUDIO.md, seção Player; valores em
config/guided_audio_player.json):

- pausa `"auto"` = duração do próximo clipe `answer`/`model` × 2 + 2 s,
  limitada a 4–20 s;
- intervalo mínimo depois de cada clipe que é seguido de outro clipe
  (`gap_after_s`): 3 s entre um item e o próximo (depois de todo modelo ou
  resposta, em qualquer idioma, e entre duas falas em inglês), 1,5 s depois
  de uma instrução; vale o maior dos mínimos que se aplicam, e 1 s nos
  demais casos;
- estado visual de cada clipe (`state`): `check` (✅ Confira) para `answer` e
  para o modelo que vem logo depois de uma pausa; `listen` (🎧 Ouça) no resto;
- palavras com o início estimado (`words`), proporcional aos caracteres, para
  a transcrição sincronizada;
- significado em PT do clipe (`gloss`) e, por faixa, a ação e o assunto do
  rótulo do player (seção "Rótulo da faixa").

O multiplicador do aluno (1×/2×/3×) e a velocidade do áudio ficam no
navegador e não se misturam. Nada aqui importa o motor de voz.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from app.catalog import Package

PLAYER_CONFIG = Path(__file__).resolve().parents[2] / "config" / "guided_audio_player.json"
MAX_INDEX_BYTES = 5 * 1024 * 1024
SENTENCE_ROLES = ("model", "answer")
PUNCT_END = re.compile(r"[.,;:!?…]+[\"')\]]*$")


@lru_cache(maxsize=1)
def player_config() -> dict:
    return json.loads(PLAYER_CONFIG.read_text(encoding="utf-8"))


def audio_durations(build_dir: Path) -> dict[str, int]:
    """duration_ms por audio_id, lido do audio_build.json do build publicado."""
    path = build_dir / "audio_build.json"
    try:
        if path.stat().st_size > MAX_INDEX_BYTES:
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for aid, asset in (data.get("assets") or {}).items():
        dur = asset.get("duration_ms") if isinstance(asset, dict) else None
        if isinstance(dur, int) and not isinstance(dur, bool) and dur > 0:
            out[aid] = dur
    return out


def auto_pause_seconds(next_duration_ms: int | None) -> float:
    ap = player_config()["auto_pause"]
    if not next_duration_ms:
        return float(ap["min_s"])
    raw = next_duration_ms / 1000 * ap["factor"] + ap["extra_s"]
    return round(min(ap["max_s"], max(ap["min_s"], raw)), 1)


def gap_seconds(prev_role: str, prev_lang: str, next_role: str, next_lang: str, prev_is_check: bool) -> float:
    """Intervalo mínimo entre dois clipes seguidos (sem pausa de resposta entre eles)."""
    g = player_config()["gaps"]
    options = [g["default_s"]]
    if prev_role == "instruction":
        options.append(g["after_instruction_s"])
    if prev_lang == "en-US" and next_lang == "en-US":
        options.append(g["between_english_s"])
    if prev_role in SENTENCE_ROLES or prev_is_check:
        # Fim de um item (frase, verbo, palavra): 3 s antes do próximo, seja cue, modelo ou instrução.
        options.append(g["after_item_s"])
    return float(max(options))


def word_starts(text: str) -> list[dict]:
    """Palavras com o início estimado (0–1) dentro do trecho falado.

    O Kokoro não dá tempo por palavra; a estimativa é proporcional ao número de
    caracteres, com peso extra para a pontuação (pausa curta da fala).
    """
    weight_punct = player_config()["transcript"]["punctuation_weight"]
    tokens = text.split()
    weights = [len(t) + 1 + (weight_punct if PUNCT_END.search(t) else 0) for t in tokens]
    total = sum(weights) or 1
    out, acc = [], 0
    for tok, w in zip(tokens, weights):
        out.append({"w": tok, "s": round(acc / total, 4)})
        acc += w
    return out


def track_label(track: dict) -> tuple[str, str]:
    """Ação (verbo da tarefa, em vermelho no player) e assunto da faixa.

    Usa o campo `action` da faixa, se existir; senão, o texto antes de ":" no
    título ("Ouça e repita: o cabelo" → "Ouça e repita", "o cabelo"). Título
    sem ":" vira só ação ("Passe para a negativa").
    """
    title = track["title"].strip()
    action = (track.get("action") or "").strip().rstrip(":").strip()
    head, sep, tail = title.partition(":")
    if action:
        subject = tail.strip() if sep and head.strip() == action else ("" if title == action else title)
        return action, subject
    if sep and head.strip() and tail.strip():
        return head.strip(), tail.strip()
    return title.rstrip(":").strip(), ""


def outline(content: dict) -> list[dict]:
    """Lista plana de faixas, na ordem da aula, com o bloco de cada uma."""
    tracks = []
    for bi, block in enumerate(content["blocks"]):
        for track in block["tracks"]:
            action, subject = track_label(track)
            tracks.append(
                {
                    "id": track["id"],
                    "title": track["title"],
                    "action": action,
                    "subject": subject,
                    "block_id": block["id"],
                    "block_title": block["title"],
                    "block_index": bi,
                }
            )
    return tracks


def find_track(content: dict, track_id: str) -> tuple[dict, dict] | None:
    for block in content["blocks"]:
        for track in block["tracks"]:
            if track["id"] == track_id:
                return block, track
    return None


def _play(ev: dict, entry: dict, media_url, durations: dict[str, int], state: str) -> dict:
    return {
        "type": "play",
        "role": ev["role"],
        "state": state,
        "audio_id": ev["audio_id"],
        "url": media_url(ev["audio_id"]),
        "duration_ms": durations.get(ev["audio_id"]),
        "text": entry["text"],
        "lang": entry["lang"],
        "gloss": entry.get("gloss") if entry["lang"] == "en-US" else None,
        "words": word_starts(entry["text"]),
        "gap_after_s": 0.0,
    }


def track_events(content: dict, track: dict, durations: dict[str, int], media_url) -> list[dict]:
    audio = content["audio"]
    raw = track["events"]
    events: list[dict] = []
    for i, ev in enumerate(raw):
        prev = raw[i - 1] if i > 0 else None
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        if ev["type"] == "play":
            entry = audio[ev["audio_id"]]
            is_check = ev["role"] == "answer" or (prev is not None and prev["type"] == "pause")
            item = _play(ev, entry, media_url, durations, "check" if is_check else "listen")
            if nxt is not None and nxt["type"] == "play":
                item["gap_after_s"] = gap_seconds(
                    ev["role"], entry["lang"], nxt["role"], audio[nxt["audio_id"]]["lang"], is_check
                )
            events.append(item)
        else:
            if ev["seconds"] == "auto":
                seconds = auto_pause_seconds(durations.get(nxt["audio_id"]) if nxt else None)
            else:
                seconds = float(ev["seconds"])
            events.append({"type": "pause", "seconds": seconds, "auto": ev["seconds"] == "auto"})
    return events


def track_payload(pkg: Package, track_id: str, media_url) -> dict | None:
    """Faixa pronta para o player, ou None se o ID não existe no pacote."""
    found = find_track(pkg.content, track_id)
    if found is None:
        return None
    block, track = found
    durations = audio_durations(pkg.build_dir)
    action, subject = track_label(track)
    return {
        "id": track["id"],
        "title": track["title"],
        "action": action,
        "subject": subject,
        "block_id": block["id"],
        "block_title": block["title"],
        "revision": pkg.revision,
        "events": track_events(pkg.content, track, durations, media_url),
    }


def immersion_sentences(content: dict) -> list[tuple[dict, str]]:
    """Frases em inglês da aula (modelos, respostas, diálogo), cada uma uma vez, na ordem em que tocam."""
    audio = content["audio"]
    seen: set[str] = set()
    out = []
    for block in content["blocks"]:
        for track in block["tracks"]:
            for ev in track["events"]:
                if ev["type"] != "play" or ev["role"] not in SENTENCE_ROLES or ev["audio_id"] in seen:
                    continue
                if audio[ev["audio_id"]]["lang"] != "en-US":
                    continue
                seen.add(ev["audio_id"])
                out.append((block, ev["audio_id"]))
    return out


def immersion_payload(pkg: Package, media_url) -> dict:
    """Modo imersão: só inglês, sem instruções PT nem pausas de resposta, 3 s entre frases."""
    durations = audio_durations(pkg.build_dir)
    audio = pkg.content["audio"]
    gap = float(player_config()["immersion"]["between_sentences_s"])
    items = []
    for n, (block, aid) in enumerate(immersion_sentences(pkg.content)):
        ev = _play({"audio_id": aid, "role": "model"}, audio[aid], media_url, durations, "listen")
        items.append(
            {
                "id": f"s{n + 1}",
                "title": f"Frase {n + 1}",
                "action": "Ouça",
                "subject": "",
                "block_id": block["id"],
                "block_title": block["title"],
                "events": [ev],
            }
        )
    return {"revision": pkg.revision, "gap_s": gap, "items": items}


def lesson_minutes(pkg: Package) -> int:
    """Estimativa da duração da aula (áudio, pausas e intervalos a 1×), em minutos."""
    durations = audio_durations(pkg.build_dir)
    total_ms = 0
    n_tracks = 0
    for block in pkg.content["blocks"]:
        for track in block["tracks"]:
            n_tracks += 1
            for ev in track_events(pkg.content, track, durations, lambda _aid: ""):
                if ev["type"] == "play":
                    total_ms += (ev["duration_ms"] or 0) + int(ev["gap_after_s"] * 1000)
                else:
                    total_ms += int(ev["seconds"] * 1000)
    total_ms += int(max(0, n_tracks - 1) * player_config()["gaps"]["between_tracks_s"] * 1000)
    return max(1, round(total_ms / 60000))


def client_config() -> dict:
    """Valores de tempo que o navegador precisa (os demais já vêm resolvidos nos eventos)."""
    cfg = player_config()
    return {
        "between_tracks_s": cfg["gaps"]["between_tracks_s"],
        "lead_in_ms": cfg["transcript"]["lead_in_ms"],
        "tail_ms": cfg["transcript"]["tail_ms"],
    }
