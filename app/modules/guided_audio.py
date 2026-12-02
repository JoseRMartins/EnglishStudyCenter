"""Guided Audio: roteiro da aula e faixas para o player (etapa 3).

O player (app/static/js/guided_audio.js) recebe uma faixa por vez, com os
eventos na ordem do pacote. Pausas `"auto"` já chegam em segundos, calculadas
pela duração do próximo clipe `answer`/`model` (docs/modules/GUIDED_AUDIO.md):
duração × 1,5 + 1,5 s, limitada a 3–15 s. O multiplicador do aluno (1×/2×/3×)
e a velocidade do áudio ficam no navegador e não se misturam.
Nada aqui importa o motor de voz.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.catalog import Package

AUTO_FACTOR = 1.5
AUTO_EXTRA_S = 1.5
AUTO_MIN_S = 3.0
AUTO_MAX_S = 15.0
MAX_INDEX_BYTES = 5 * 1024 * 1024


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
    if not next_duration_ms:
        return AUTO_MIN_S
    raw = next_duration_ms / 1000 * AUTO_FACTOR + AUTO_EXTRA_S
    return round(min(AUTO_MAX_S, max(AUTO_MIN_S, raw)), 1)


def outline(content: dict) -> list[dict]:
    """Lista plana de faixas, na ordem da aula, com o bloco de cada uma."""
    tracks = []
    for block in content["blocks"]:
        for track in block["tracks"]:
            tracks.append(
                {
                    "id": track["id"],
                    "title": track["title"],
                    "block_id": block["id"],
                    "block_title": block["title"],
                }
            )
    return tracks


def find_track(content: dict, track_id: str) -> tuple[dict, dict] | None:
    for block in content["blocks"]:
        for track in block["tracks"]:
            if track["id"] == track_id:
                return block, track
    return None


def track_payload(pkg: Package, track_id: str, media_url) -> dict | None:
    """Faixa pronta para o player, ou None se o ID não existe no pacote."""
    found = find_track(pkg.content, track_id)
    if found is None:
        return None
    block, track = found
    durations = audio_durations(pkg.build_dir)
    audio = pkg.content["audio"]
    events = []
    raw = track["events"]
    for i, ev in enumerate(raw):
        if ev["type"] == "play":
            entry = audio[ev["audio_id"]]
            events.append(
                {
                    "type": "play",
                    "role": ev["role"],
                    "audio_id": ev["audio_id"],
                    "url": media_url(ev["audio_id"]),
                    "duration_ms": durations.get(ev["audio_id"]),
                    "text": entry["text"],
                    "lang": entry["lang"],
                }
            )
        else:
            nxt = raw[i + 1] if i + 1 < len(raw) else None
            if ev["seconds"] == "auto":
                seconds = auto_pause_seconds(durations.get(nxt["audio_id"]) if nxt else None)
            else:
                seconds = float(ev["seconds"])
            events.append({"type": "pause", "seconds": seconds, "auto": ev["seconds"] == "auto"})
    return {
        "id": track["id"],
        "title": track["title"],
        "block_id": block["id"],
        "block_title": block["title"],
        "revision": pkg.revision,
        "events": events,
    }


def lesson_minutes(pkg: Package) -> int:
    """Estimativa da duração da aula (áudio + pausas a 1×), em minutos."""
    durations = audio_durations(pkg.build_dir)
    total_ms = 0
    for block in pkg.content["blocks"]:
        for track in block["tracks"]:
            raw = track["events"]
            for i, ev in enumerate(raw):
                if ev["type"] == "play":
                    total_ms += durations.get(ev["audio_id"], 0)
                elif ev["seconds"] == "auto":
                    nxt = raw[i + 1] if i + 1 < len(raw) else None
                    total_ms += int(auto_pause_seconds(durations.get(nxt["audio_id"]) if nxt else None) * 1000)
                else:
                    total_ms += int(ev["seconds"] * 1000)
    return max(1, round(total_ms / 60000))
