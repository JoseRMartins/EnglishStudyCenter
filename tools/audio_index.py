"""Identidade dos clipes de áudio: voz resolvida e hash canônico de entrada.

Compartilhado por `tools.validate` (--ready) e pelo lote de áudio (etapa 2).
Não importa kokoro/onnxruntime: é só aritmética sobre `config/audio.json`.

Hash de entrada (docs/AUDIO.md, "Lote" item 2): SHA-256 do JSON canônico com
texto, pron, idioma, voz resolvida, velocidade, hashes dos pesos e das vozes,
versão do pacote kokoro-onnx e perfil de encoding. Mudar qualquer um invalida
o clipe; mudar só o ID não.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_CONFIG = ROOT / "config" / "audio.json"


def load_config(path: Path = AUDIO_CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def approved_voices(cfg: dict) -> dict[str, str]:
    """voz → idioma, incluindo reservas (pm_santa)."""
    out = {}
    for lang, spec in cfg["languages"].items():
        for v in spec["voices"] + spec.get("reserve", []):
            out[v] = lang
    return out


def voice_language(voice: str, cfg: dict) -> str | None:
    """Idioma exigido por um preset ou voz aprovada; None se desconhecido."""
    preset = cfg["presets"].get(voice)
    if preset:
        return preset["lang"]
    return approved_voices(cfg).get(voice)


def resolve_voice(entry: dict, cfg: dict) -> str:
    """Preset → voz real. `en_any`: sha256(texto UTF-8) mod tamanho do pool, na ordem do config."""
    voice = entry["voice"]
    preset = cfg["presets"].get(voice)
    if preset is None:
        return voice
    if "voice" in preset:
        return preset["voice"]
    pool = cfg["languages"][preset["pool"]]["voices"]
    idx = int(hashlib.sha256(entry["text"].encode("utf-8")).hexdigest(), 16) % len(pool)
    return pool[idx]


def input_sha256(entry: dict, cfg: dict) -> str:
    eng = cfg["engine"]
    canonical = {
        "text": entry["text"],
        "pron": entry.get("pron") or {},
        "lang": entry["lang"],
        "voice": resolve_voice(entry, cfg),
        "speed": cfg["speed"],
        "model_sha256": eng["model"]["sha256"],
        "voices_sha256": eng["voices"]["sha256"],
        "engine": f"{eng['package']}=={eng['package_version']}",
        "encoding": cfg["encoding"],
    }
    blob = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ffprobe_path(cfg: dict) -> Path | None:
    rel = cfg.get("ffmpeg", {}).get("ffprobe")
    if rel:
        p = (ROOT / rel).resolve()
        if p.is_file():
            return p
    import shutil

    found = shutil.which("ffprobe")
    return Path(found) if found else None


def probe_mp3(path: Path, cfg: dict) -> dict:
    """Decodifica cabeçalho via ffprobe: codec, canais, sample rate, duração (ms)."""
    import subprocess

    exe = ffprobe_path(cfg)
    if exe is None:
        raise RuntimeError("ffprobe não encontrado (config/audio.json ou PATH)")
    proc = subprocess.run(
        [
            str(exe), "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,channels,sample_rate:format=duration,format_name",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "ffprobe falhou")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError("sem trilha de áudio")
    st = streams[0]
    dur = float((data.get("format") or {}).get("duration") or 0)
    return {
        "codec": st.get("codec_name"),
        "channels": int(st.get("channels") or 0),
        "sample_rate": int(st.get("sample_rate") or 0),
        "duration_ms": round(dur * 1000),
        "format": (data.get("format") or {}).get("format_name"),
    }


STRESS = str.maketrans("", "", "ˈˌ")


def apply_pron(tokenizer, text: str, g2p_lang: str, pron: dict[str, str]) -> tuple[str, int]:
    """Fonemiza o texto e troca a leitura padrão de cada palavra de `pron`.

    Compara sem marcas de acento tônico, porque o espeak-ng pode rebaixar o
    acento dentro da frase. Retorna (fonemas, número de substituições).
    """
    phonemes = tokenizer.phonemize(text, g2p_lang)
    total = 0
    for word, forced in pron.items():
        default = tokenizer.phonemize(word, g2p_lang).translate(STRESS)
        parts = re.split(r"(\s+)", phonemes)
        for i, part in enumerate(parts):
            m = re.fullmatch(r"([^\w]*)(.+?)([.,;:!?…]*)", part)
            if m and m.group(2).translate(STRESS) == default:
                parts[i] = m.group(1) + forced + m.group(3)
                total += 1
        phonemes = "".join(parts)
    return phonemes, total
