"""Diagnóstico do ambiente local.

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.doctor          # checagens rápidas
    .\\.venv\\Scripts\\python.exe -m tools.doctor --hash   # também confere SHA-256 dos pesos

Somente lê o ambiente; não instala, não baixa e não acessa a rede.
Código de saída 0 quando tudo passou, 1 quando alguma checagem falhou.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import json
import platform
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_CONFIG = ROOT / "config" / "audio.json"

FORBIDDEN_DISTS = (
    "torch",
    "torchaudio",
    "onnxruntime-gpu",
    "onnxruntime-directml",
    "onnxruntime-openvino",
    "misaki",
    "misaki-fork",
    "spacy",
)
FORBIDDEN_PREFIXES = ("nvidia-", "cuda-")

WEB_DISTS = ("Flask", "jsonschema", "fsrs")
AUDIO_DISTS = ("kokoro-onnx", "onnxruntime", "soundfile", "numpy", "espeakng-loader", "phonemizer")
DEV_DISTS = ("pytest",)


class Report:
    def __init__(self) -> None:
        self.failures = 0
        self.warnings = 0

    def ok(self, msg: str) -> None:
        print(f"[ OK ] {msg}")

    def warn(self, msg: str) -> None:
        self.warnings += 1
        print(f"[AVISO] {msg}")

    def fail(self, msg: str) -> None:
        self.failures += 1
        print(f"[FALHA] {msg}")


def load_audio_config() -> dict:
    with AUDIO_CONFIG.open(encoding="utf-8") as fp:
        return json.load(fp)


def resolve_tool(configured: str | None, name: str) -> Path | None:
    """Caminho configurado (relativo à raiz) ou, na falta dele, o PATH."""
    if configured:
        p = (ROOT / configured).resolve()
        if p.is_file():
            return p
    found = shutil.which(name)
    return Path(found) if found else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_python(r: Report) -> None:
    v = sys.version_info
    bits = 64 if sys.maxsize > 2**32 else 32
    label = f"Python {platform.python_version()} {bits}-bit em {sys.executable}"
    if (v.major, v.minor) == (3, 12) and bits == 64:
        r.ok(label)
    else:
        r.fail(f"{label} (exigido 3.12 x64)")
    venv = ROOT / ".venv"
    if Path(sys.prefix).resolve() == venv.resolve():
        r.ok(".venv local ativo")
    else:
        r.fail(f"não está rodando do .venv do projeto (sys.prefix={sys.prefix})")
    r.ok(f"SQLite {sqlite3.sqlite_version} (módulo sqlite3)")


def check_dists(r: Report) -> None:
    for group, names in (("web", WEB_DISTS), ("áudio", AUDIO_DISTS), ("dev", DEV_DISTS)):
        for name in names:
            try:
                r.ok(f"{group}: {name}=={md.version(name)}")
            except md.PackageNotFoundError:
                r.fail(f"{group}: {name} ausente")
    installed = {(d.metadata["Name"] or "").lower() for d in md.distributions()}
    bad = sorted(
        n for n in installed if n in FORBIDDEN_DISTS or n.startswith(FORBIDDEN_PREFIXES)
    )
    if bad:
        r.fail(f"pacotes proibidos instalados: {', '.join(bad)}")
    else:
        r.ok("nenhum pacote proibido (torch, GPU/CUDA, misaki, spaCy)")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "check"], capture_output=True, text=True
    )
    if proc.returncode == 0:
        r.ok("pip check: sem dependências quebradas")
    else:
        r.fail("pip check: " + (proc.stdout + proc.stderr).strip())


def check_onnxruntime(r: Report) -> None:
    try:
        import onnxruntime as ort
    except Exception as exc:  # noqa: BLE001
        r.fail(f"onnxruntime não importa: {exc}")
        return
    providers = ort.get_available_providers()
    if "CPUExecutionProvider" in providers:
        r.ok(f"onnxruntime {ort.__version__}, providers: {providers} (uso: CPU)")
    else:
        r.fail(f"CPUExecutionProvider indisponível: {providers}")
    gpu = [p for p in providers if p in ("CUDAExecutionProvider", "DmlExecutionProvider", "TensorrtExecutionProvider")]
    if gpu:
        r.fail(f"provider de GPU presente: {gpu}")


def check_ffmpeg(r: Report, cfg: dict) -> None:
    for name in ("ffmpeg", "ffprobe"):
        path = resolve_tool(cfg.get("ffmpeg", {}).get(name), name)
        if not path:
            r.fail(f"{name} não encontrado (config/audio.json nem PATH)")
            continue
        out = subprocess.run([str(path), "-hide_banner", "-version"], capture_output=True, text=True)
        first = (out.stdout.splitlines() or ["?"])[0]
        r.ok(f"{first} [{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}]")
        if name == "ffmpeg":
            enc = subprocess.run([str(path), "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
            filt = subprocess.run([str(path), "-hide_banner", "-filters"], capture_output=True, text=True).stdout
            if "libmp3lame" in enc and "loudnorm" in filt:
                r.ok("ffmpeg tem libmp3lame e loudnorm")
            else:
                r.fail("ffmpeg sem libmp3lame ou loudnorm")


def check_models(r: Report, cfg: dict, do_hash: bool) -> None:
    eng = cfg["engine"]
    for key in ("model", "voices"):
        spec = eng[key]
        path = ROOT / spec["file"]
        if not path.is_file():
            r.fail(f"{spec['file']} ausente (baixar de {spec['url']})")
            continue
        size = path.stat().st_size
        if size != spec["size"]:
            r.fail(f"{spec['file']}: tamanho {size} ≠ {spec['size']}")
            continue
        if do_hash:
            digest = sha256_file(path)
            if digest == spec["sha256"]:
                r.ok(f"{spec['file']}: tamanho e SHA-256 conferem")
            else:
                r.fail(f"{spec['file']}: SHA-256 {digest} ≠ {spec['sha256']}")
        else:
            r.ok(f"{spec['file']}: tamanho confere ({size} bytes; use --hash para SHA-256)")

    voices_path = ROOT / eng["voices"]["file"]
    if voices_path.is_file():
        import numpy as np

        available = set(np.load(voices_path).files)
        wanted = [v for lang in cfg["languages"].values() for v in lang["voices"] + lang.get("reserve", [])]
        missing = [v for v in wanted if v not in available]
        if missing:
            r.fail(f"vozes aprovadas ausentes do arquivo: {missing}")
        else:
            r.ok(f"{len(wanted)} vozes aprovadas presentes em voices-v1.0.bin")
    for name, preset in cfg["presets"].items():
        voice = preset.get("voice")
        if voice and voice not in cfg["languages"][preset["lang"]]["voices"]:
            r.fail(f"preset {name} aponta para voz não aprovada {voice}")
        pool = preset.get("pool")
        if pool and len(cfg["languages"].get(pool, {}).get("voices", [])) < 2:
            r.fail(f"preset {name} usa o grupo {pool}, que precisa de pelo menos duas vozes aprovadas")


def check_espeak(r: Report) -> None:
    try:
        from kokoro_onnx.tokenizer import Tokenizer

        tok = Tokenizer()
        en = tok.phonemize("hello", "en-us")
        pt = tok.phonemize("olá", "pt-br")
    except Exception as exc:  # noqa: BLE001
        r.fail(f"G2P espeak-ng embutido falhou: {exc}")
        return
    if en and pt:
        r.ok("G2P espeak-ng embutido responde para en-us e pt-br")
    else:
        r.fail("G2P espeak-ng devolveu fonemas vazios")


def check_layout(r: Report) -> None:
    for rel in ("docs", "schemas", "examples", "sources", "config", "app"):
        if (ROOT / rel).is_dir():
            r.ok(f"pasta {rel}/ presente")
        else:
            r.fail(f"pasta {rel}/ ausente")
    for rel in ("run.py", "start.bat", "config/heteronyms.json"):
        if (ROOT / rel).is_file():
            r.ok(f"{rel} presente")
        else:
            r.fail(f"{rel} ausente")


def check_static(r: Report) -> None:
    """Fontes e ícones de terceiros intactos (app/static/vendor.json) e sprite em dia."""
    manifest_path = ROOT / "app" / "static" / "vendor.json"
    if not manifest_path.is_file():
        r.fail("app/static/vendor.json ausente")
        return
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bad = []
    for f in manifest.get("files", []):
        path = ROOT / "app" / "static" / f["path"]
        if not path.is_file() or sha256_file(path) != f["sha256"]:
            bad.append(f["path"])
    if bad:
        r.fail(f"ativos estáticos ausentes ou alterados: {', '.join(bad)}")
    else:
        r.ok(f"ativos estáticos: {len(manifest['files'])} arquivos conferem com vendor.json")
    from tools import build_icon_sprite

    sprite = ROOT / "app" / "static" / "icons" / "sprite.svg"
    if sprite.is_file() and sprite.read_text(encoding="utf-8") == build_icon_sprite.build():
        r.ok("sprite de ícones em dia")
    else:
        r.fail("app/static/icons/sprite.svg desatualizado: rode tools.build_icon_sprite")


def check_lexicon(r: Report) -> None:
    """derived/lexicon.json existe e corresponde às fontes atuais (senão, aviso)."""
    lex_path = ROOT / "derived" / "lexicon.json"
    if not lex_path.is_file():
        r.warn("derived/lexicon.json ausente: rode .\\.venv\\Scripts\\python.exe -m tools.build_lexicon")
        return
    lex = json.loads(lex_path.read_text(encoding="utf-8"))
    current = {p.relative_to(ROOT / "sources").as_posix() for p in (ROOT / "sources" / "books").rglob("Lessons_*.txt")}
    recorded = {s["file"]: s["sha256"] for s in lex.get("sources", [])}
    stale = [f for f in recorded if f not in current or sha256_file(ROOT / "sources" / f) != recorded[f]]
    new = sorted(current - set(recorded))
    if stale or new:
        r.warn(f"léxico desatualizado ({len(stale)} alterada(s), {len(new)} nova(s)): rode tools.build_lexicon")
    else:
        r.ok(f"léxico: {lex.get('word_count')} palavras de {len(recorded)} lições, em dia com sources/books")


def check_database(r: Report) -> None:
    path = ROOT / "data" / "study.sqlite3"
    if not path.is_file():
        r.ok("data/study.sqlite3 ainda não criado (o app cria na primeira execução)")
        return
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()
    from app.db import LATEST_VERSION

    if version == LATEST_VERSION:
        r.ok(f"data/study.sqlite3 na versão {version}")
    elif version < LATEST_VERSION:
        r.ok(f"data/study.sqlite3 na versão {version}; o app migra para {LATEST_VERSION} (com backup) ao iniciar")
    else:
        r.fail(f"data/study.sqlite3 na versão {version}, mais nova que o código ({LATEST_VERSION})")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Diagnóstico do ambiente do English Study Center")
    ap.add_argument("--hash", action="store_true", help="conferir SHA-256 dos pesos (lê ~350 MB)")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    r = Report()
    print(f"English Study Center — doctor ({platform.platform()})")
    cfg = load_audio_config()
    check_python(r)
    check_dists(r)
    check_onnxruntime(r)
    check_ffmpeg(r, cfg)
    check_models(r, cfg, args.hash)
    check_espeak(r)
    check_layout(r)
    check_static(r)
    check_lexicon(r)
    check_database(r)
    print(f"\nResultado: {r.failures} falha(s), {r.warnings} aviso(s)")
    return 1 if r.failures else 0


if __name__ == "__main__":
    sys.exit(main())
