"""Lote de áudio: Kokoro ONNX (CPU, offline) → MP3 + audio_build.json + review.html.

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.audio_batch staging/<module>/<id> [mais pacotes...]
    .\\.venv\\Scripts\\python.exe -m tools.audio_batch staging/... --dry-run      # só conta e estima
    .\\.venv\\Scripts\\python.exe -m tools.audio_batch pkgA pkgB --review staging/_review/w2-c05.html

Processo separado do app web; carrega o modelo só se houver clipe a sintetizar
e encerra ao terminar. A rede fica bloqueada dentro do processo.

Fluxo (docs/AUDIO.md, "Lote"):
  1. Valida cada pacote (schema + semântica) e monta a fila a partir de `audio`.
  2. Hash de entrada canônico por clipe (`tools.audio_index.input_sha256`).
     Mesmo ID + mesmo hash + arquivo íntegro → pula. Hash igual a outro clipe
     do lote ou ao cache de clipes (`staging/_audio_cache/`) → copia, sem sintetizar.
  3. Sintetiza uma vez por hash único: WAV temporário (soundfile), FFmpeg com
     loudnorm → MP3 mono 24 kHz 64 kbps, troca atômica, apaga o WAV.
  4. Grava `audio_build.json` depois de CADA clipe (temporário + replace):
     interrompido, o lote retoma do ponto onde parou; clipes faltantes impedem
     `validate --ready` e, portanto, a publicação.
  5. Checagens: ffprobe decodifica e mede; silêncio = falha; ms/caractere fora
     de 35–110 = suspeito.
  6. Gera review.html: uma amostra de cada voz, todos os itens com pron, com
     heterônimo, as instruções PT e os suspeitos; e review.json com os detalhes.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from tools import audio_index, textlang
from tools.respell import respell
from tools.validate import validate

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CACHE = ROOT / "staging" / "_audio_cache"
DEFAULT_REVIEW_DIR = ROOT / "staging" / "_review"
HETERONYMS = ROOT / "config" / "heteronyms.json"
WORK_DIR = ".audio_work"
LOCK_FILE = ".audio_batch.lock"

# Estimativa: etapa 0 mediu ~60 ms de áudio por caractere e RTF ~1,55 (docs/STATUS.md).
EST_SECONDS_PER_CHAR = 0.095
EST_MODEL_LOAD_S = 3.0
MS_PER_CHAR_RANGE = (35, 110)
SILENCE_PEAK = 0.01
MAX_DURATION_DRIFT_MS = 200


class BatchError(RuntimeError):
    pass


@dataclass
class Clip:
    pkg: Path
    module: str
    pkg_id: str
    audio_id: str
    entry: dict
    voice: str
    g2p: str
    input_sha: str
    roles: set[str] = field(default_factory=set)
    status: str = "pending"  # existing | duplicate | cache | synth | failed
    file_sha: str | None = None
    duration_ms: int | None = None
    phonemes: str | None = None
    pron_replacements: int = 0
    synth_s: float | None = None
    audio_s: float | None = None
    peak: float | None = None
    suspect: list[str] = field(default_factory=list)
    error: str | None = None
    created: str | None = None  # quando o MP3 foi sintetizado (UTC ISO), via cache

    @property
    def path(self) -> Path:
        return self.pkg / "audio" / f"{self.audio_id}.mp3"

    @property
    def text(self) -> str:
        return self.entry["text"]

    @property
    def ms_per_char(self) -> float | None:
        if self.duration_ms is None:
            return None
        return round(self.duration_ms / max(1, len(self.text)), 1)


@dataclass
class BatchResult:
    clips: list[Clip]
    review_html: Path | None = None
    review_json: Path | None = None
    model_load_s: float | None = None
    synth_total_s: float = 0.0
    wall_s: float = 0.0
    peak_ram_mb: float | None = None
    dry_run: bool = False

    def count(self, status: str) -> int:
        return sum(c.status == status for c in self.clips)

    @property
    def failed(self) -> list[Clip]:
        return [c for c in self.clips if c.status == "failed"]

    @property
    def to_synthesize(self) -> list[Clip]:
        seen, out = set(), []
        for c in self.clips:
            if c.status == "pending" and c.input_sha not in seen:
                seen.add(c.input_sha)
                out.append(c)
        return out


# ---------------------------------------------------------------------------
# Síntese


class KokoroSynth:
    """Uma sessão ONNX CPU por processo, threads limitadas (config/audio.json)."""

    def __init__(self, cfg: dict) -> None:
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        eng, rt = cfg["engine"], cfg["runtime"]
        t0 = time.perf_counter()
        so = ort.SessionOptions()
        so.intra_op_num_threads = rt["intra_op_threads"]
        so.inter_op_num_threads = rt["inter_op_threads"]
        sess = ort.InferenceSession(str(ROOT / eng["model"]["file"]), sess_options=so, providers=rt["providers"])
        self.kokoro = Kokoro.from_session(sess, str(ROOT / eng["voices"]["file"]))
        self.speed = cfg["speed"]
        self.load_s = time.perf_counter() - t0

    def synthesize(self, text: str, voice: str, g2p: str, pron: dict) -> tuple[list, int, str, int]:
        """(amostras float32, sample rate, fonemas usados, trocas de pron)."""
        tok = self.kokoro.tokenizer
        if pron:
            phonemes, n = audio_index.apply_pron(tok, text, g2p, pron)
            if n == 0:
                raise BatchError(f"pron {sorted(pron)} não encontrou a palavra nos fonemas")
            samples, sr = self.kokoro.create(phonemes, voice=voice, speed=self.speed, lang=g2p, is_phonemes=True)
        else:
            phonemes, n = tok.phonemize(text, g2p), 0
            samples, sr = self.kokoro.create(text, voice=voice, speed=self.speed, lang=g2p)
        return samples, sr, phonemes, n


def block_network() -> None:
    def _refuse(*_a, **_k):
        raise OSError("rede bloqueada pelo audio_batch (síntese é offline)")

    socket.socket.connect = _refuse  # type: ignore[method-assign]
    socket.socket.connect_ex = _refuse  # type: ignore[method-assign]
    socket.create_connection = _refuse  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Arquivos


def write_json_atomic(path: Path, data: dict) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=1)
        fp.write("\n")
        fp.flush()
        os.fsync(fp.fileno())
    os.replace(tmp, path)


def replace_with_retry(src: Path, dst: Path, tries: int = 10) -> None:
    """os.replace; no Windows falha se o MP3 de destino estiver aberto (ex.: tocando no review)."""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise BatchError(f"{dst.name} está aberto em outro programa (feche o review.html e repita)")
            time.sleep(0.3)


class PackageLock:
    """Trava por pacote; o SO solta se o processo morrer (msvcrt no Windows)."""

    def __init__(self, pkg: Path) -> None:
        self.path = pkg / LOCK_FILE
        self.fp = None

    def __enter__(self):
        self.fp = self.path.open("a+b")
        try:
            if os.name == "nt":
                import msvcrt

                self.fp.seek(0)
                msvcrt.locking(self.fp.fileno(), msvcrt.LK_NBLCK, 1)
            else:  # pragma: no cover - projeto roda no Windows
                import fcntl

                fcntl.flock(self.fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.fp.close()
            raise BatchError(f"outro audio_batch está processando {self.path.parent}")
        return self

    def __exit__(self, *exc):
        try:
            if os.name == "nt":
                import msvcrt

                self.fp.seek(0)
                msvcrt.locking(self.fp.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            self.fp.close()
            self.path.unlink(missing_ok=True)


def load_index(pkg: Path) -> dict:
    path = pkg / "audio_build.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        assets = data.get("assets") if isinstance(data, dict) else None
        return dict(assets) if isinstance(assets, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}  # índice corrompido: tudo será conferido de novo


def save_index(pkg: Path, assets: dict, cfg: dict) -> None:
    write_json_atomic(
        pkg / "audio_build.json",
        {
            "schema_version": 1,
            "generator": "tools/audio_batch.py",
            "encoding_profile": cfg["encoding"]["profile"],
            "assets": dict(sorted(assets.items())),
        },
    )


def asset_entry(clip: Clip) -> dict:
    return {
        "input_sha256": clip.input_sha,
        "file_sha256": clip.file_sha,
        "duration_ms": clip.duration_ms,
        "file": f"audio/{clip.audio_id}.mp3",
    }


def ffmpeg_exe(cfg: dict) -> Path:
    rel = cfg.get("ffmpeg", {}).get("ffmpeg")
    if rel and (ROOT / rel).is_file():
        return ROOT / rel
    found = shutil.which("ffmpeg")
    if not found:
        raise BatchError("ffmpeg não encontrado (config/audio.json ou PATH)")
    return Path(found)


def encode_mp3(cfg: dict, wav: Path, out: Path) -> None:
    enc = cfg["encoding"]
    cmd = [
        str(ffmpeg_exe(cfg)), "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
        "-af", f"loudnorm={enc['loudnorm']}",
        "-ac", str(enc["channels"]), "-ar", str(enc["sample_rate"]),
        "-c:a", enc["codec"], "-b:a", enc["bitrate"], "-f", "mp3", str(out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise BatchError(f"ffmpeg falhou: {proc.stderr.strip()[:300]}")


# ---------------------------------------------------------------------------
# Fila


def audio_roles(doc: dict) -> dict[str, set[str]]:
    """Papel de cada áudio (Guided Audio: instruction/model/cue/answer; outros por uso)."""
    roles: dict[str, set[str]] = {}

    def add(aid: str, role: str) -> None:
        roles.setdefault(aid, set()).add(role)

    for block in doc.get("blocks", []):
        for track in block["tracks"]:
            for ev in track["events"]:
                if ev["type"] == "play":
                    add(ev["audio_id"], ev["role"])
    for section in doc.get("sections", []):
        for ex in section["exercises"]:
            if "audio_id" in (ex.get("stimulus") or {}):
                add(ex["stimulus"]["audio_id"], "stimulus")
            if "feedback_audio_id" in ex:
                add(ex["feedback_audio_id"], "feedback")
    for card in doc.get("cards", []):
        add(card["audio_en"], "card_en")
        add(card["audio_pt"], "card_pt")
    return roles


def prune_orphans(pkg: Path, doc: dict, assets: dict) -> list[str]:
    """Remove do índice e de audio/ os IDs que saíram do mapa `audio` (mídia derivada do staging)."""
    removed = []
    for aid in list(assets):
        if aid not in doc["audio"]:
            assets.pop(aid)
            removed.append(aid)
    audio_dir = pkg / "audio"
    if audio_dir.is_dir():
        for f in audio_dir.glob("*.mp3"):
            if f.stem not in doc["audio"]:
                f.unlink()
                if f.stem not in removed:
                    removed.append(f.stem)
    return removed


def plan(pkg_dirs: list[Path], cfg: dict, cache_dir: Path, log: Callable[[str], None]) -> tuple[list[Clip], dict[Path, dict], dict[Path, dict]]:
    clips: list[Clip] = []
    docs: dict[Path, dict] = {}
    indexes: dict[Path, dict] = {}
    for pkg in pkg_dirs:
        rep = validate(pkg, "structural")
        if not rep.ok:
            raise BatchError(f"{pkg}: não passa na validação estrutural:\n  " + "\n  ".join(rep.errors))
        doc = rep.content
        docs[pkg] = doc
        assets = load_index(pkg)
        removed = prune_orphans(pkg, doc, assets)
        if removed:
            log(f"{doc['id']}: removidos {len(removed)} clipe(s) que saíram do mapa audio: {', '.join(sorted(removed))}")
        indexes[pkg] = assets
        roles = audio_roles(doc)
        voices = audio_index.resolve_voices(doc, cfg)
        for aid, entry in doc["audio"].items():
            clip = Clip(
                pkg=pkg,
                module=doc["module"],
                pkg_id=doc["id"],
                audio_id=aid,
                entry=entry,
                voice=voices[aid],
                g2p=cfg["languages"][entry["lang"]]["g2p"],
                input_sha=audio_index.input_sha256(entry, cfg, voices[aid]),
                roles=roles.get(aid, set()),
            )
            old = assets.get(aid)
            if (
                isinstance(old, dict)
                and old.get("input_sha256") == clip.input_sha
                and clip.path.is_file()
                and old.get("file_sha256") == audio_index.file_sha256(clip.path)
                and isinstance(old.get("duration_ms"), int)
                and old["duration_ms"] > 0
            ):
                clip.status, clip.file_sha, clip.duration_ms = "existing", old["file_sha256"], old["duration_ms"]
            else:
                assets.pop(aid, None)  # entrada inválida/obsoleta não pode ficar no índice
            clips.append(clip)

    # Fonemas dos clipes já prontos, para o review (guardados no cache quando sintetizados).
    for c in clips:
        if c.status == "existing":
            try:
                meta = json.loads((cache_dir / f"{c.input_sha}.json").read_text(encoding="utf-8"))
                c.phonemes, c.created = meta.get("phonemes"), meta.get("created")
            except (OSError, ValueError):
                pass

    # Reaproveitamento sem síntese: outro clipe já pronto no lote, ou o cache.
    ready = {c.input_sha: c for c in clips if c.status == "existing"}
    for c in clips:
        if c.status != "pending":
            continue
        if c.input_sha in ready:
            c.status = "duplicate"
        elif (cache_dir / f"{c.input_sha}.mp3").is_file() and (cache_dir / f"{c.input_sha}.json").is_file():
            c.status = "cache"
    return clips, docs, indexes


def _place(clip: Clip, src: Path, work: Path) -> None:
    """Copia `src` para audio/<id>.mp3 de forma atômica."""
    clip.path.parent.mkdir(exist_ok=True)
    tmp = work / f"{clip.audio_id}.place.mp3"
    shutil.copyfile(src, tmp)
    replace_with_retry(tmp, clip.path)


def _check_and_measure(clip: Clip, cfg: dict) -> None:
    probe = audio_index.probe_mp3(clip.path, cfg)
    enc = cfg["encoding"]
    if probe["codec"] != "mp3" or probe["channels"] != enc["channels"] or probe["sample_rate"] != enc["sample_rate"]:
        raise BatchError(f"MP3 fora do encoding: {probe}")
    if probe["duration_ms"] <= 0:
        raise BatchError("MP3 sem duração")
    clip.duration_ms = probe["duration_ms"]
    clip.file_sha = audio_index.file_sha256(clip.path)
    lo, hi = MS_PER_CHAR_RANGE
    if not lo <= clip.ms_per_char <= hi:
        clip.suspect.append(f"{clip.ms_per_char} ms/caractere fora de {lo}–{hi}")


def synthesize_clip(clip: Clip, synth, cfg: dict, work: Path) -> None:
    import numpy as np
    import soundfile as sf

    t0 = time.perf_counter()
    samples, sr, phonemes, n = synth.synthesize(clip.text, clip.voice, clip.g2p, clip.entry.get("pron") or {})
    clip.synth_s = round(time.perf_counter() - t0, 2)
    clip.phonemes, clip.pron_replacements = phonemes, n
    clip.created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0:
        raise BatchError("síntese devolveu áudio vazio")
    clip.audio_s = round(samples.size / sr, 2)
    clip.peak = round(float(np.max(np.abs(samples))), 4)
    if clip.peak < SILENCE_PEAK:
        raise BatchError(f"clipe silencioso (pico {clip.peak})")
    wav = work / f"{clip.audio_id}.wav"
    mp3 = work / f"{clip.audio_id}.mp3"
    sf.write(wav, samples, sr)
    try:
        encode_mp3(cfg, wav, mp3)
    finally:
        wav.unlink(missing_ok=True)
    clip.path.parent.mkdir(exist_ok=True)
    replace_with_retry(mp3, clip.path)
    _check_and_measure(clip, cfg)
    if abs(clip.duration_ms - clip.audio_s * 1000) > MAX_DURATION_DRIFT_MS:
        clip.suspect.append(f"MP3 {clip.duration_ms} ms vs síntese {round(clip.audio_s * 1000)} ms (possível corte)")


def save_to_cache(clip: Clip, cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp = cache_dir / f".{clip.input_sha}.{os.getpid()}.tmp"
    shutil.copyfile(clip.path, tmp)
    os.replace(tmp, cache_dir / f"{clip.input_sha}.mp3")
    write_json_atomic(
        cache_dir / f"{clip.input_sha}.json",
        {
            "file_sha256": clip.file_sha,
            "duration_ms": clip.duration_ms,
            "text": clip.text,
            "lang": clip.entry["lang"],
            "voice": clip.voice,
            "pron": clip.entry.get("pron") or {},
            "phonemes": clip.phonemes,
            "created": clip.created,
        },
    )


def copy_from_cache(clip: Clip, cache_dir: Path, cfg: dict, work: Path) -> bool:
    meta_path = cache_dir / f"{clip.input_sha}.json"
    src = cache_dir / f"{clip.input_sha}.mp3"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if audio_index.file_sha256(src) != meta["file_sha256"]:
            return False
    except (OSError, ValueError, KeyError):
        return False
    _place(clip, src, work)
    _check_and_measure(clip, cfg)
    clip.phonemes, clip.created = meta.get("phonemes"), meta.get("created")
    return True


# ---------------------------------------------------------------------------
# Execução


def run_batch(
    pkg_dirs: list[Path],
    *,
    cfg: dict | None = None,
    synth_factory: Callable[[dict], object] = KokoroSynth,
    cache_dir: Path = DEFAULT_CACHE,
    review_path: Path | None = None,
    dry_run: bool = False,
    only_new: bool = False,
    log: Callable[[str], None] = print,
) -> BatchResult:
    started = time.perf_counter()
    cfg = cfg or audio_index.load_config()
    pkg_dirs = [Path(p).resolve() for p in pkg_dirs]
    if len(set(pkg_dirs)) != len(pkg_dirs):
        raise BatchError("pacote repetido na linha de comando")

    locks = []
    try:
        if not dry_run:
            for pkg in pkg_dirs:
                locks.append(PackageLock(pkg).__enter__())
                shutil.rmtree(pkg / WORK_DIR, ignore_errors=True)  # restos de execução interrompida
        clips, docs, indexes = plan(pkg_dirs, cfg, cache_dir, log)
        result = BatchResult(clips=clips, dry_run=dry_run)
        queue = result.to_synthesize
        chars = sum(len(c.text) for c in queue)
        est = (EST_MODEL_LOAD_S if queue else 0) + chars * EST_SECONDS_PER_CHAR
        log(
            f"{len(clips)} clipe(s): {result.count('existing')} já prontos, {result.count('duplicate')} duplicados no lote, "
            f"{result.count('cache')} do cache, {len(queue)} a sintetizar ({chars} caracteres, estimativa ~{est:.0f} s)"
        )
        if dry_run:
            return result
        for pkg in pkg_dirs:
            save_index(pkg, indexes[pkg], cfg)  # remove entradas obsoletas antes de começar

        def commit(clip: Clip) -> None:
            indexes[clip.pkg][clip.audio_id] = asset_entry(clip)
            save_index(clip.pkg, indexes[clip.pkg], cfg)

        works = {pkg: pkg / WORK_DIR for pkg in pkg_dirs}
        for w in works.values():
            w.mkdir(exist_ok=True)
        try:
            # 1) cache
            for c in clips:
                if c.status == "cache":
                    try:
                        if copy_from_cache(c, cache_dir, cfg, works[c.pkg]):
                            commit(c)
                        else:
                            c.status = "pending"
                    except BatchError as exc:
                        c.status = "pending"
                        log(f"cache inválido para {c.pkg_id}/{c.audio_id}: {exc}")
            # 2) síntese, um hash único por vez
            synth = None
            for c in result.to_synthesize:
                if synth is None:
                    log("carregando o modelo Kokoro (CPU)...")
                    synth = synth_factory(cfg)
                    result.model_load_s = round(getattr(synth, "load_s", 0.0), 2)
                try:
                    synthesize_clip(c, synth, cfg, works[c.pkg])
                except BatchError as exc:
                    c.status, c.error = "failed", str(exc)
                    log(f"[FALHA] {c.pkg_id}/{c.audio_id}: {exc}")
                    continue
                c.status = "synth"
                result.synth_total_s += c.synth_s or 0
                commit(c)
                save_to_cache(c, cache_dir)
                flag = f" [SUSPEITO: {'; '.join(c.suspect)}]" if c.suspect else ""
                log(
                    f"  {c.pkg_id}/{c.audio_id} ({c.voice}): {c.synth_s:.1f} s → {c.audio_s:.1f} s de áudio, "
                    f"{c.ms_per_char} ms/car.{flag}"
                )
            # 3) duplicados (mesmo hash de um clipe pronto neste lote)
            by_hash = {c.input_sha: c for c in clips if c.status in ("existing", "synth", "cache") and c.file_sha}
            for c in clips:
                if c.status in ("duplicate", "pending"):
                    src = by_hash.get(c.input_sha)
                    if src is None:
                        if c.status == "pending":  # o original falhou
                            c.status, c.error = "failed", "clipe original deste texto falhou"
                        continue
                    _place(c, src.path, works[c.pkg])
                    _check_and_measure(c, cfg)
                    c.phonemes = c.phonemes or src.phonemes
                    c.created = c.created or src.created
                    c.status = "duplicate"
                    commit(c)
        finally:
            for w in works.values():
                shutil.rmtree(w, ignore_errors=True)

        result.peak_ram_mb = peak_ram_mb()
        result.wall_s = round(time.perf_counter() - started, 1)
        result.review_html, result.review_json = write_review(result, docs, review_path, cfg, only_new=only_new)
        return result
    finally:
        for lock in reversed(locks):
            lock.__exit__(None, None, None)


def peak_ram_mb() -> float | None:
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (n, ctypes.c_size_t)
            for n in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
            )
        ]

    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return round(pmc.PeakWorkingSetSize / (1024 * 1024), 1)


# ---------------------------------------------------------------------------
# review.html


NEW_STATUSES = ("synth", "cache", "duplicate")


def review_selection(clips: list[Clip], heteronyms: set[str], only_new: bool = False) -> list[tuple[str, list[Clip]]]:
    """Seções do review. `only_new`: só os clipes que mudaram nesta execução (voz, texto ou pron novos)."""
    ok = [c for c in clips if c.status != "failed"]
    new = [c for c in ok if c.status in NEW_STATUSES]
    if only_new:
        ok = new
    voices: dict[str, Clip] = {}
    for c in sorted(ok, key=lambda c: (c.status != "synth", c.pkg_id, c.audio_id)):
        voices.setdefault(c.voice, c)
    het = [
        c for c in ok
        if c.entry["lang"] == "en-US" and set(textlang.words(c.text)) & heteronyms
    ]
    return [
        ("Clipes novos nesta execução (voz, texto ou pron diferentes do que já existia)", new),
        ("Uma amostra de cada voz usada", sorted(voices.values(), key=lambda c: c.voice)),
        ("Pronúncia forçada (pron)", [c for c in ok if c.entry.get("pron")]),
        ("Heterônimos (conferir a leitura)", het),
        ("Instruções em português", [c for c in ok if c.entry["lang"] == "pt-BR" and "instruction" in c.roles]),
        ("Clipes suspeitos", [c for c in ok if c.suspect]),
    ]


STATUS_LABEL = {
    "synth": "novo (sintetizado agora)",
    "existing": "já existia",
    "duplicate": "cópia de clipe idêntico",
    "cache": "do cache (já gerado antes)",
    "failed": "FALHOU",
}


def figured(phonemes: str | None) -> str | None:
    """Pronúncia figurada da saída en-us do espeak; None se houver fonema sem grafia definida."""
    if not phonemes:
        return None
    try:
        return respell(phonemes)
    except ValueError:
        return None


def _clip_html(c: Clip, base: Path) -> str:
    e = html.escape
    rel = Path(os.path.relpath(c.path, base)).as_posix()
    pron = c.entry.get("pron") or {}
    details = [
        f"<b>{e(c.pkg_id)}/{e(c.audio_id)}</b>",
        f"voz <code>{e(c.voice)}</code> ({e(c.entry['voice'])}, {e(c.entry['lang'])})",
        e(STATUS_LABEL.get(c.status, c.status)),
    ]
    if c.duration_ms:
        details.append(f"{c.duration_ms / 1000:.1f} s · {c.ms_per_char} ms/car.")
    if c.created:
        local = datetime.fromisoformat(c.created).astimezone()
        details.append(f"gerado em {local.strftime('%d/%m/%Y %H:%M')}")
    extra = ""
    gloss = c.entry.get("gloss")
    gloss = f"<p class=gloss lang=pt-BR>significado: “{e(gloss)}”</p>" if gloss else ""
    if pron:
        forced = ", ".join(f"{e(k)} → /{e(v)}/" for k, v in pron.items())
        extra += f"<p class=pron>pron: {forced} ({c.pron_replacements} troca(s))</p>"
    if c.phonemes and c.entry["lang"].startswith("en"):
        # Pronúncia figurada para leitor brasileiro (docs/AUDIO.md); IPA do espeak só recolhido, para conferir pron.
        fig = figured(c.phonemes)
        if fig:
            extra += f"<p class=ph lang=pt-BR>pronúncia: <b>{e(fig)}</b></p>"
        extra += f"<details class=ipa><summary>IPA do espeak</summary><code>{e(c.phonemes)}</code></details>"
    if c.suspect:
        extra += f"<p class=sus>suspeito: {e('; '.join(c.suspect))}</p>"
    return (
        f"<li><p class=text lang={e(c.entry['lang'])}>{e(c.text)}</p>{gloss}"
        f"<p class=meta>{' · '.join(details)}</p>{extra}"
        f"<audio controls preload=none src=\"{e(rel)}\"></audio></li>"
    )


def write_review(
    result: BatchResult, docs: dict[Path, dict], review_path: Path | None, cfg: dict, only_new: bool = False
) -> tuple[Path, Path]:
    pkgs = list(docs)
    if review_path is None:
        if len(pkgs) == 1:
            review_path = pkgs[0] / "review.html"
        else:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            review_path = DEFAULT_REVIEW_DIR / f"lote-{stamp}.html"
    review_path = Path(review_path).resolve()
    review_path.parent.mkdir(parents=True, exist_ok=True)
    base = review_path.parent
    heteronyms = set(json.loads(HETERONYMS.read_text(encoding="utf-8"))["words"])
    sections = review_selection(result.clips, heteronyms, only_new)
    e = html.escape
    titles = ", ".join(e(d["id"]) for d in docs.values())
    parts = [
        "<!doctype html><html lang=pt-BR><head><meta charset=utf-8>",
        "<meta name=viewport content='width=device-width, initial-scale=1'>",
        f"<title>Revisão de áudio — {titles}</title><style>{REVIEW_CSS}</style></head><body>",
        f"<h1>Revisão de áudio</h1><p class=lead>Pacotes: {titles}. Gerado em "
        f"{datetime.now().strftime('%d/%m/%Y %H:%M')}. Ouça os clipes abaixo e diga ao Claude quais IDs "
        "têm problema (pronúncia, corte, volume, voz). Cada clipe mostra a origem nesta execução e quando foi gerado; "
        "o mesmo texto com a mesma voz e pron reaproveita o arquivo já ouvido.</p>",
        f"<p class=stats>{len(result.clips)} clipes · {result.count('synth')} novos · {result.count('existing')} já prontos · "
        f"{result.count('duplicate')} duplicados · {result.count('cache')} do cache · {len(result.failed)} falhas</p>",
    ]
    if only_new:
        parts.append(
            "<p class=lead><b>Só os clipes que mudaram nesta execução.</b> Os já aprovados e inalterados "
            "ficaram de fora; as seções abaixo consideram apenas os novos.</p>"
        )
    if result.failed:
        parts.append("<section class=fail><h2>Falhas</h2><ul>")
        parts += [f"<li><b>{e(c.pkg_id)}/{e(c.audio_id)}</b>: {e(c.error or '')}</li>" for c in result.failed]
        parts.append("</ul></section>")
    for title, items in sections:
        parts.append(f"<section><h2>{e(title)} <span class=n>({len(items)})</span></h2>")
        parts.append("<ul>" + "".join(_clip_html(c, base) for c in items) + "</ul>" if items else "<p class=none>Nenhum.</p>")
        parts.append("</section>")
    listed = [c for c in result.clips if c.status != "failed" and (not only_new or c.status in NEW_STATUSES)]
    parts.append(f"<details><summary>Todos os clipes{' novos' if only_new else ''} ({len(listed)})</summary><ul>")
    parts += [_clip_html(c, base) for c in listed]
    parts.append("</ul></details></body></html>")
    review_path.write_text("\n".join(parts), encoding="utf-8")

    review_json = review_path.with_suffix(".json")
    write_json_atomic(
        review_json,
        {
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "packages": [d["id"] for d in docs.values()],
            "model_load_s": result.model_load_s,
            "synth_total_s": round(result.synth_total_s, 1),
            "wall_s": result.wall_s,
            "peak_ram_mb": result.peak_ram_mb,
            "only_new": only_new,
            "review_sections": {t: [f"{c.pkg_id}/{c.audio_id}" for c in items] for t, items in sections},
            "clips": [
                {
                    "package": c.pkg_id, "id": c.audio_id, "text": c.text, "lang": c.entry["lang"],
                    "voice_ref": c.entry["voice"], "voice": c.voice, "pron": c.entry.get("pron") or {},
                    "status": c.status, "error": c.error, "phonemes": c.phonemes,
                    "figured": figured(c.phonemes) if c.entry["lang"].startswith("en") else None,
                    "pron_replacements": c.pron_replacements, "synth_s": c.synth_s, "audio_s": c.audio_s,
                    "rtf": round(c.synth_s / c.audio_s, 3) if c.synth_s and c.audio_s else None,
                    "duration_ms": c.duration_ms, "ms_per_char": c.ms_per_char, "peak": c.peak,
                    "suspect": c.suspect, "input_sha256": c.input_sha, "created": c.created,
                }
                for c in result.clips
            ],
        },
    )
    return review_path, review_json


REVIEW_CSS = """
body{font-family:"Segoe UI",system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1d1f24;background:#f6f4ef;line-height:1.45}
h1{margin:0 0 .3rem}h2{margin:2rem 0 .6rem;font-size:1.2rem}.n,.meta,.stats,.lead{color:#5b606b}
ul{list-style:none;padding:0}li{background:#fff;border:1px solid #dcd8cf;border-radius:10px;padding:.8rem 1rem;margin:.6rem 0}
.text{font-size:1.1rem;margin:0 0 .3rem}.meta{font-size:.85rem;margin:0 0 .4rem}.ph,.pron{font-size:.85rem;margin:.2rem 0}.gloss{font-size:.95rem;margin:0 0 .3rem;color:#625B78}
.sus{color:#8a3b00;font-weight:600;margin:.2rem 0}.fail{background:#fde8e4;border-radius:10px;padding:.5rem 1rem}
audio{width:100%;margin-top:.3rem}code{background:#ece8df;padding:0 .3rem;border-radius:4px}.none{color:#5b606b}
summary{cursor:pointer;font-weight:600;margin-top:2rem}.ipa{font-size:.8rem;color:#5b606b}.ipa summary{font-weight:400;margin:0}
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gera os MP3 de um ou mais pacotes de staging (Kokoro, offline)")
    ap.add_argument("packages", nargs="+", type=Path, help="staging/<module>/<id>")
    ap.add_argument("--review", type=Path, help="caminho do review.html (padrão: no pacote, ou staging/_review/ para vários)")
    ap.add_argument("--dry-run", action="store_true", help="só conta clipes e estima o tempo")
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--only-new", action="store_true", help="review só com os clipes que mudaram nesta execução")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    block_network()

    def log(msg: str) -> None:
        print(msg, flush=True)

    try:
        res = run_batch(args.packages, cache_dir=args.cache, review_path=args.review, dry_run=args.dry_run,
                        only_new=args.only_new, log=log)
    except BatchError as exc:
        print(f"[FALHA] {exc}")
        return 1
    except KeyboardInterrupt:
        print("\nInterrompido. Os clipes concluídos ficaram no índice; rode o mesmo comando para retomar.")
        return 130
    if res.dry_run:
        return 0
    rtf = None
    synth = [c for c in res.clips if c.status == "synth"]
    if synth:
        audio = sum(c.audio_s or 0 for c in synth)
        rtf = res.synth_total_s / audio if audio else None
    print(
        f"Concluído em {res.wall_s} s: {res.count('synth')} sintetizados"
        + (f" (síntese {res.synth_total_s:.1f} s, RTF {rtf:.2f}, modelo {res.model_load_s} s)" if rtf else "")
        + f", {res.count('existing')} já prontos, {res.count('duplicate')} duplicados, {res.count('cache')} do cache, "
        f"{len(res.failed)} falhas; pico de RAM {res.peak_ram_mb} MB"
    )
    print(f"Revisão: {res.review_html}")
    if res.failed:
        print("Há falhas: o pacote não passa em validate --ready até serem corrigidas.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
