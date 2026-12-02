"""Testes da etapa 0: ambiente, smoke web em loopback, SQLite, G2P e pron."""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import doctor  # noqa: E402


def test_python_312_x64_from_venv():
    assert sys.version_info[:2] == (3, 12)
    assert sys.maxsize > 2**32
    assert Path(sys.prefix).resolve() == (ROOT / ".venv").resolve()


def test_doctor_passes(capsys):
    assert doctor.main(["--hash"]) == 0
    assert "0 falha(s)" in capsys.readouterr().out


def test_no_forbidden_distributions():
    import importlib.metadata as md

    names = {(d.metadata["Name"] or "").lower() for d in md.distributions()}
    assert not names & set(doctor.FORBIDDEN_DISTS)
    assert not [n for n in names if n.startswith(doctor.FORBIDDEN_PREFIXES)]


def test_web_smoke_loopback():
    """Servidor Flask real em 127.0.0.1, porta efêmera, sem debug/reloader."""
    from flask import Flask
    from werkzeug.serving import make_server

    app = Flask("smoke")
    app.config.update(DEBUG=False)

    @app.get("/")
    def index():
        return "English Study Center — smoke"

    server = make_server("127.0.0.1", 0, app)
    port = server.server_port
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
            assert resp.status == 200
            assert "smoke" in resp.read().decode("utf-8")
    finally:
        server.shutdown()


def test_sqlite_foreign_keys_and_user_version(tmp_path):
    db = sqlite3.connect(tmp_path / "t.sqlite3")
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA user_version=1")
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
    finally:
        db.close()


def test_audio_config_only_approved_voices():
    cfg = json.loads((ROOT / "config" / "audio.json").read_text(encoding="utf-8"))
    approved_en = {"am_michael", "am_fenrir", "am_puck", "am_echo", "am_liam", "am_eric", "am_onyx", "am_santa"}
    assert set(cfg["languages"]["en-US"]["voices"]) == approved_en
    assert cfg["languages"]["pt-BR"]["voices"] == ["pm_alex"]
    assert "am_adam" not in json.dumps(cfg["languages"])
    assert cfg["presets"]["en_teacher"]["voice"] == "am_michael"
    assert cfg["presets"]["pt_teacher"]["voice"] == "pm_alex"


@pytest.fixture(scope="module")
def tokenizer():
    from kokoro_onnx.tokenizer import Tokenizer

    return Tokenizer()


def test_espeak_reads_past_read_as_present(tokenizer):
    """Reproduz o achado de docs/AUDIO.md: sem pron, 'read' sai /ɹˈiːd/."""
    assert "ɹˈiːd" in tokenizer.phonemize("I read the news yesterday.", "en-us")


def test_pron_forces_past_read_and_keeps_bread(tokenizer):
    from tools.smoke_audio import apply_pron

    phon, n = apply_pron(tokenizer, "We bought bread. I read the news yesterday.", "en-us", {"read": "ɹˈɛd"})
    assert n == 1
    assert "ɹˈiːd" not in phon
    assert "ɹˈɛd" in phon
    assert "bɹˈɛd" in phon  # bread inalterado


def test_pt_br_g2p(tokenizer):
    assert tokenizer.phonemize("Muito bem.", "pt-br")
