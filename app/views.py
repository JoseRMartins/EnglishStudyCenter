"""Rotas do núcleo (etapa 1).

Implementadas: home, catálogo por módulo, visão geral do pacote, mídia publicada
(áudio com Range e imagens referenciadas), progresso e /health.
Rotas de item/check/reveal/rate chegam com os motores dos módulos (etapas 3–6).
"""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, abort, current_app, jsonify, render_template, request, send_file
from werkzeug.exceptions import HTTPException

from app import catalog
from app.db import get_db, utc_now
from app.modules import MODULES
from app.safety import IMAGE_NAME_RE, is_safe_id, safe_join
from app.security import MEDIA_CSP

bp = Blueprint("core", __name__)

MAX_POSITION_BYTES = 4096


def content_root() -> Path:
    return Path(current_app.config["CONTENT_DIR"])


def _module_or_404(module: str):
    info = MODULES.get(module)
    if info is None:
        abort(404, description="Módulo inexistente")
    return info


def _package_or_404(module: str, package_id: str) -> catalog.Package:
    _module_or_404(module)
    pkg = catalog.load_package(content_root(), module, package_id)
    if pkg is None or not pkg.ok:
        abort(404, description="Pacote não encontrado ou inválido")
    return pkg


@bp.get("/")
def home():
    counts = catalog.summary(content_root())
    return render_template("home.html", modules=MODULES.values(), counts=counts)


@bp.get("/health")
def health():
    return jsonify(app="english-study-center", status="ok")


@bp.get("/m/<module>")
def module_catalog(module: str):
    info = _module_or_404(module)
    packages = catalog.list_packages(content_root(), module)
    return render_template("catalog.html", module=info, packages=packages)


@bp.get("/m/<module>/<package_id>")
def package_page(module: str, package_id: str):
    info = _module_or_404(module)
    pkg = _package_or_404(module, package_id)
    return render_template("package.html", module=info, pkg=pkg, c=pkg.content)


# --- mídia publicada -------------------------------------------------------


def _media_response(path: Path, mimetype: str):
    resp = send_file(path, mimetype=mimetype, conditional=True, max_age=0)
    resp.headers["Content-Security-Policy"] = MEDIA_CSP
    return resp


@bp.get("/media/<module>/<package_id>/audio/<audio_id>.mp3")
def media_audio(module: str, package_id: str, audio_id: str):
    pkg = _package_or_404(module, package_id)
    if not is_safe_id(audio_id) or audio_id not in pkg.content["audio"]:
        abort(404)
    path = safe_join(pkg.build_dir, "audio", f"{audio_id}.mp3")
    if path is None or not path.is_file():
        abort(404)
    return _media_response(path, "audio/mpeg")


IMAGE_TYPES = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}


@bp.get("/media/<module>/<package_id>/images/<filename>")
def media_image(module: str, package_id: str, filename: str):
    pkg = _package_or_404(module, package_id)
    m = IMAGE_NAME_RE.match(filename)
    if not m or f"images/{filename}" not in catalog.referenced_images(pkg.content):
        abort(404)
    path = safe_join(pkg.build_dir, "images", filename)
    if path is None or not path.is_file():
        abort(404)
    return _media_response(path, IMAGE_TYPES[m.group(1).lower()])


# --- API -------------------------------------------------------------------


def _json_body() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, description="Corpo JSON inválido")
    return body


def _check_revision(pkg: catalog.Package, body: dict) -> None:
    rev = body.get("revision")
    if not isinstance(rev, int) or isinstance(rev, bool):
        abort(400, description="revision ausente ou inválida")
    if rev != pkg.revision:
        resp = jsonify(
            error="revision_mismatch",
            message="Este pacote foi atualizado. Recarregue a página.",
            current_revision=pkg.revision,
        )
        resp.status_code = 409
        abort(resp)


@bp.post("/api/m/<module>/<package_id>/progress")
def save_progress(module: str, package_id: str):
    pkg = _package_or_404(module, package_id)
    body = _json_body()
    _check_revision(pkg, body)
    position = body.get("position", {})
    completed = body.get("completed", False)
    if not isinstance(position, dict) or not isinstance(completed, bool):
        abort(400, description="position deve ser objeto e completed booleano")
    position_json = json.dumps(position, ensure_ascii=False, separators=(",", ":"))
    if len(position_json.encode("utf-8")) > MAX_POSITION_BYTES:
        abort(400, description="position grande demais")
    db = get_db()
    db.execute(
        """
        INSERT INTO progress (module, package_id, revision, position_json, completed, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (module, package_id, revision) DO UPDATE SET
            position_json = excluded.position_json,
            completed = MAX(progress.completed, excluded.completed),
            updated_at = excluded.updated_at
        """,
        (module, package_id, pkg.revision, position_json, int(completed), utc_now()),
    )
    return jsonify(ok=True, revision=pkg.revision)


# --- erros -----------------------------------------------------------------


@bp.app_errorhandler(HTTPException)
def http_error(exc: HTTPException):
    if exc.response is not None:  # resposta já montada (ex.: 409 com JSON)
        return exc.response
    if request.path.startswith("/api/"):
        return jsonify(error=exc.name, message=exc.description), exc.code
    return render_template("error.html", code=exc.code, name=exc.name, message=exc.description), exc.code
