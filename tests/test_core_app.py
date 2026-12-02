"""Núcleo web: home, catálogo, rotas, segurança, SQLite e isolamento do TTS."""

from __future__ import annotations

import json
import socket
import sqlite3
import subprocess
import sys
import threading
import urllib.request

import pytest

from app import create_app, db
from tests.conftest import ROOT
from tools.publish import publish

MODULES = ("guided_audio", "interactive_practice", "flashcards", "grammar_lab")
TTS_MODULES = ("kokoro_onnx", "onnxruntime", "soundfile", "phonemizer", "espeakng_loader")


# --- home e catálogo vazio ------------------------------------------------


def test_home_lists_four_empty_modules(client):
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    for title in ("Guided Audio", "Interactive Practice", "Flashcards", "Grammar Lab"):
        assert title in html
    assert html.count("Nenhum pacote publicado") == 4
    for m in MODULES:
        assert f'href="/m/{m}"' in html


@pytest.mark.parametrize("module", MODULES)
def test_empty_module_catalog(client, module):
    resp = client.get(f"/m/{module}")
    assert resp.status_code == 200
    assert "Nenhum pacote publicado" in resp.get_data(as_text=True)


@pytest.mark.parametrize(
    "url",
    ["/m/nope", "/m/guided_audio/nao-existe", "/m/guided_audio/CON", "/m/guided_audio/..%2F..%2Fsources",
     "/media/guided_audio/x/audio/a.mp3", "/static/../config/audio.json"],
)
def test_not_found(client, url):
    assert client.get(url).status_code == 404


def test_html_has_no_external_resources(client):
    html = client.get("/").get_data(as_text=True)
    assert "http://" not in html and "https://" not in html and "//cdn" not in html
    css = (ROOT / "app" / "static" / "css" / "app.css").read_text(encoding="utf-8")
    assert "http" not in css and "@import" not in css


# --- pacote publicado ----------------------------------------------------


@pytest.fixture
def published(env):
    return publish(env.staging(env.package_doc()), env.content_dir, env.paths)


def test_published_package_appears_and_others_stay_empty(client, published):
    html = client.get("/").get_data(as_text=True)
    assert "1 pacote" in html and html.count("Nenhum pacote publicado") == 3
    assert "fixture-past" in client.get("/m/guided_audio").get_data(as_text=True)
    page = client.get("/m/guided_audio/fixture-past")
    assert page.status_code == 200
    text = page.get_data(as_text=True)
    assert "Oral drills" in text
    # Não vaza respostas nem o caminho da fonte.
    assert "didn't go" not in text and "Lessons_01-02" not in text


def test_media_audio_supports_range_and_rejects_unlisted(client, published):
    url = "/media/guided_audio/fixture-past/audio/base.mp3"
    full = client.get(url)
    assert full.status_code == 200 and full.mimetype == "audio/mpeg"
    part = client.get(url, headers={"Range": "bytes=0-99"})
    assert part.status_code == 206 and len(part.data) == 100
    assert part.headers["Content-Range"].startswith("bytes 0-99/")
    assert client.get("/media/guided_audio/fixture-past/audio/nao_listado.mp3").status_code == 404
    assert client.get("/media/guided_audio/fixture-past/audio/..%2Fcontent.json").status_code == 404
    assert client.get("/media/guided_audio/fixture-past/images/x.png").status_code == 404


def test_broken_package_is_flagged_without_breaking_home(client, env, published):
    (published.build_dir / "content.json").write_text("{ quebrado", encoding="utf-8")
    assert client.get("/").status_code == 200
    assert "1 com problema" in client.get("/").get_data(as_text=True)
    cat = client.get("/m/guided_audio").get_data(as_text=True)
    assert "Pacotes com problema" in cat and "ilegível" in cat
    assert client.get("/m/guided_audio/fixture-past").status_code == 404


def test_pointer_switch_is_seen_without_restart(client, env, published):
    assert "Demo — Simple Past" in client.get("/m/guided_audio/fixture-past").get_data(as_text=True)
    doc = env.package_doc(revision=2)
    doc["title"] = "Título novo"
    publish(env.staging(doc), env.content_dir, env.paths)
    assert "Título novo" in client.get("/m/guided_audio/fixture-past").get_data(as_text=True)


# --- API de progresso ----------------------------------------------------


def post(client, url, body, **headers):
    return client.post(url, data=json.dumps(body), content_type="application/json", headers=headers)


def test_progress_saves_and_checks_revision(client, env, published):
    url = "/api/m/guided_audio/fixture-past/progress"
    ok = post(client, url, {"revision": 1, "position": {"block": "b_drills", "track": "t_repeat"}})
    assert ok.status_code == 200 and ok.json == {"ok": True, "revision": 1}
    assert post(client, url, {"revision": 1, "position": {}, "completed": True}).status_code == 200
    conn = sqlite3.connect(env.db_path)
    row = conn.execute("SELECT revision, position_json, completed FROM progress").fetchone()
    conn.close()
    assert row == (1, "{}", 1)

    stale = post(client, url, {"revision": 7, "position": {}})
    assert stale.status_code == 409 and stale.json["current_revision"] == 1
    assert post(client, url, {"revision": "1"}).status_code == 400
    assert post(client, url, {"revision": 1, "position": []}).status_code == 400
    assert post(client, url, {"revision": 1, "position": {"x": "y" * 5000}}).status_code == 400
    assert post(client, url, ["lista"]).status_code == 400
    assert post(client, "/api/m/guided_audio/nao-existe/progress", {"revision": 1}).status_code == 404


# --- segurança -----------------------------------------------------------


def test_security_headers_and_no_cors(client):
    resp = client.get("/", headers={"Origin": "http://evil.example"})
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert not any(h.lower().startswith("access-control-") for h in resp.headers.keys())


def test_rejects_foreign_host(client):
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert client.get("/", headers={"Host": "127.0.0.1:8000"}).status_code == 200


def test_mutations_require_json_and_same_origin(client, published):
    url = "/api/m/guided_audio/fixture-past/progress"
    assert client.post(url, data="revision=1", content_type="application/x-www-form-urlencoded").status_code == 415
    assert post(client, url, {"revision": 1}, Origin="http://evil.example").status_code == 403
    assert post(client, url, {"revision": 1}, **{"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert post(client, url, {"revision": 1}, Origin="http://localhost").status_code == 200
    big = {"revision": 1, "position": {"x": "y" * 70000}}
    assert post(client, url, big).status_code == 413


def test_debug_is_off(app):
    assert app.debug is False


# --- SQLite --------------------------------------------------------------


def test_migrations_create_schema(env, app):
    conn = sqlite3.connect(env.db_path)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == db.LATEST_VERSION
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"progress", "attempts", "flashcard_state", "flashcard_reviews", "settings"} <= tables
    finally:
        conn.close()
    with app.app_context():
        assert db.get_db().execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_restart_keeps_data_and_rejects_newer_db(env, app):
    conn = sqlite3.connect(env.db_path)
    conn.execute("INSERT INTO settings VALUES ('k', '1')")
    conn.commit()
    conn.close()
    create_app(env.app_config())  # reinício: não reseta
    conn = sqlite3.connect(env.db_path)
    assert conn.execute("SELECT value_json FROM settings WHERE key='k'").fetchone() == ("1",)
    conn.execute("PRAGMA user_version=99")
    conn.commit()
    conn.close()
    with pytest.raises(db.DatabaseTooNew):
        create_app(env.app_config())


def test_attempt_result_constraint(env, app):
    conn = sqlite3.connect(env.db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO attempts (module, package_id, revision, item_id, answer_json, result, created_at)"
                " VALUES ('flashcards','p',1,'i','{}','mastered','2026-12-02T00:00:00Z')"
            )
    finally:
        conn.close()


def test_migration_backs_up_existing_db(tmp_path, monkeypatch):
    path, backups = tmp_path / "s.sqlite3", tmp_path / "bk"
    db.migrate(path, backups)
    extra = (2, "CREATE TABLE extra (x INTEGER);")
    monkeypatch.setattr(db, "MIGRATIONS", db.MIGRATIONS + [extra])
    monkeypatch.setattr(db, "LATEST_VERSION", 2)
    assert db.migrate(path, backups) == 2
    assert len(list(backups.glob("study-*-pre-v2.sqlite3"))) == 1


# --- TTS fora do web, offline -------------------------------------------


def test_web_does_not_load_tts(env, tmp_path):
    code = f"""
import sys, json
sys.path.insert(0, {str(ROOT)!r})
from app import create_app
app = create_app({{"CONTENT_DIR": {str(env.content_dir)!r}, "DB_PATH": {str(tmp_path / 'x.sqlite3')!r}, "BACKUP_DIR": {str(tmp_path)!r}}})
c = app.test_client()
for url in ("/", "/m/guided_audio", "/m/flashcards", "/health"):
    assert c.get(url).status_code == 200, url
print(json.dumps(sorted(m for m in sys.modules if m.split('.')[0] in {TTS_MODULES!r})))
"""
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout.strip().splitlines()[-1]) == []


def test_app_sources_do_not_import_tts():
    for path in (ROOT / "app").rglob("*.py"):
        src = path.read_text(encoding="utf-8")
        for mod in TTS_MODULES:
            assert f"import {mod}" not in src and f"from {mod}" not in src, f"{path}: {mod}"


def test_real_server_works_with_network_blocked(env, monkeypatch):
    """Servidor de verdade em 127.0.0.1 com qualquer conexão não-loopback bloqueada."""
    from werkzeug.serving import make_server

    real_connect = socket.socket.connect

    def loopback_only(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise OSError(f"rede bloqueada no teste: {address}")
        return real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", loopback_only)
    app = create_app(env.app_config())
    server = make_server("127.0.0.1", 0, app, threaded=True)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        for path in ("/", "/m/grammar_lab", "/static/css/app.css"):
            with urllib.request.urlopen(base + path, timeout=5) as resp:
                assert resp.status == 200
    finally:
        server.shutdown()
        server.server_close()


def test_run_py_refuses_port_used_by_other_program():
    import run

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        port = s.getsockname()[1]
        assert run.main(["--port", str(port)]) == 1


def test_start_bat_only_starts_the_app():
    bat = (ROOT / "start.bat").read_bytes()
    assert b"\r\n" in bat  # cmd.exe espera CRLF
    text = bat.decode("ascii").lower()
    assert "run.py --open" in text
    for forbidden in ("pip ", "install", "audio_batch", "curl", "powershell"):
        assert forbidden not in text
