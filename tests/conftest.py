"""Fixtures da etapa 1: raiz temporária com fonte FICTÍCIA, léxico, content e banco."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import audio_index  # noqa: E402
from tools.build_lexicon import build as build_lexicon  # noqa: E402
from tools.build_lexicon import write_json_atomic  # noqa: E402
from tools.validate import Paths  # noqa: E402

# Lição fictícia no mesmo formato das extrações reais (não é material do livro).
FAKE_LESSON = """WIZARD — Lessons 01–02 (FICTÍCIA, só para testes)
Tema: passado simples
Status: texto inventado para testes automatizados

==================================================
LESSON 1
==================================================

=== VERBS ===
to go | ir
to visit | visitar

=== NEW WORDS ===
bank | banco
friend | amigo
yesterday | ontem

=== USEFUL PHRASES ===
Listen and repeat.
Ouça e repita.
Change the sentence into the negative form.
Mude a frase para a forma negativa.

=== GRAMMAR ===
She went to the bank yesterday.
Ela foi ao banco ontem.
We visited our friends.
Nós visitamos nossos amigos.
She didn't go to the bank.
Ela não foi ao banco.
I read the news yesterday.
Eu li as notícias ontem.

==================================================
NOTAS DA PÁGINA (manuscrito)
==================================================
Nome na folha: Fulano Secreto
"""

FAKE_SOURCE_REL = "books/W9/Teste/Lessons_01-02.txt"


def load_example(module: str) -> dict:
    return json.loads((ROOT / "examples" / f"{module}.json").read_text(encoding="utf-8"))


@dataclass
class Env:
    root: Path
    paths: Paths
    content_dir: Path
    db_path: Path
    source_sha256: str

    def app_config(self) -> dict:
        return {
            "TESTING": True,
            "CONTENT_DIR": self.content_dir,
            "DB_PATH": self.db_path,
            "BACKUP_DIR": self.root / "data" / "backups",
        }

    def package_doc(self, module: str = "guided_audio", package_id: str = "fixture-past", revision: int = 1) -> dict:
        """Exemplo do contrato apontando para a fonte fictícia com hash real."""
        doc = copy.deepcopy(load_example(module))
        doc["id"] = package_id
        doc["revision"] = revision
        if module in ("guided_audio", "interactive_practice"):
            doc["source"]["file"] = FAKE_SOURCE_REL
            doc["source"]["sha256"] = self.source_sha256
        return doc

    def staging(self, doc: dict, audio: bool = True) -> Path:
        pkg = self.root / "staging" / doc["module"] / doc["id"]
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "content.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        if audio:
            make_audio(pkg, doc)
        return pkg


def ffmpeg_exe() -> Path:
    cfg = audio_index.load_config()
    return (ROOT / cfg["ffmpeg"]["ffmpeg"]).resolve()


def make_audio(pkg: Path, doc: dict) -> None:
    """MP3 de teste (tom curto) no encoding do projeto + audio_build.json válido."""
    cfg = audio_index.load_config()
    adir = pkg / "audio"
    adir.mkdir(exist_ok=True)
    assets = {}
    voices = audio_index.resolve_voices(doc, cfg)
    for i, (aid, entry) in enumerate(doc["audio"].items()):
        out = adir / f"{aid}.mp3"
        subprocess.run(
            [
                str(ffmpeg_exe()), "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", f"sine=frequency={300 + 40 * i}:duration=0.6",
                "-ac", "1", "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "64k", str(out),
            ],
            check=True,
        )
        probe = audio_index.probe_mp3(out, cfg)
        assets[aid] = {
            "input_sha256": audio_index.input_sha256(entry, cfg, voices[aid]),
            "file_sha256": audio_index.file_sha256(out),
            "duration_ms": probe["duration_ms"],
            "file": f"audio/{aid}.mp3",
        }
    (pkg / "audio_build.json").write_text(
        json.dumps({"schema_version": 1, "assets": assets}, indent=1), encoding="utf-8"
    )


@pytest.fixture
def env(tmp_path: Path) -> Env:
    root = tmp_path / "esc"
    src = root / "sources" / FAKE_SOURCE_REL
    src.parent.mkdir(parents=True)
    src.write_text(FAKE_LESSON, encoding="utf-8")
    (root / "sources" / "anki").mkdir()
    (root / "sources" / "grammar").mkdir()
    lexicon = root / "derived" / "lexicon.json"
    write_json_atomic(lexicon, build_lexicon(root / "sources" / "books"))
    paths = Paths(
        root=root,
        sources=root / "sources",
        lexicon=lexicon,
        audio_config=ROOT / "config" / "audio.json",
        heteronyms=ROOT / "config" / "heteronyms.json",
    )
    content = root / "content"
    content.mkdir()
    return Env(
        root=root,
        paths=paths,
        content_dir=content,
        db_path=root / "data" / "study.sqlite3",
        source_sha256=audio_index.file_sha256(src),
    )


@pytest.fixture
def app(env: Env):
    from app import create_app

    return create_app(env.app_config())


@pytest.fixture
def client(app):
    return app.test_client()
