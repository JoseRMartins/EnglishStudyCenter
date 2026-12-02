"""English Study Center — aplicação Flask local.

Não importa nem carrega o motor de voz: áudios são gerados antes, por CLI.
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask

ROOT = Path(__file__).resolve().parent.parent


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        ROOT=ROOT,
        CONTENT_DIR=ROOT / "content",
        DB_PATH=ROOT / "data" / "study.sqlite3",
        BACKUP_DIR=ROOT / "data" / "backups",
        MAX_CONTENT_LENGTH=64 * 1024,
        MAX_FORM_MEMORY_SIZE=64 * 1024,
        SEND_FILE_MAX_AGE_DEFAULT=0,
        JSON_SORT_KEYS=False,
    )
    if config:
        app.config.update(config)
    app.json.ensure_ascii = False

    from app import db, security, views

    db.init_app(app)
    security.init_app(app)
    app.register_blueprint(views.bp)
    return app
