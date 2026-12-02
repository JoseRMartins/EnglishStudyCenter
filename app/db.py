"""SQLite: conexão por request e migrações numeradas via PRAGMA user_version.

Nunca apaga tabelas nem reseta o banco. Antes de migrar um banco existente,
grava um backup com `sqlite3.Connection.backup` em `data/backups/`.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, current_app, g

MODULE_CHECK = "module IN ('guided_audio','interactive_practice','flashcards','grammar_lab')"

# (versão, SQL). Nunca editar uma migração publicada; acrescentar a próxima.
MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        f"""
        CREATE TABLE progress (
            module TEXT NOT NULL CHECK ({MODULE_CHECK}),
            package_id TEXT NOT NULL,
            revision INTEGER NOT NULL CHECK (revision >= 1),
            position_json TEXT NOT NULL DEFAULT '{{}}',
            completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
            updated_at TEXT NOT NULL,
            PRIMARY KEY (module, package_id, revision)
        );
        CREATE TABLE attempts (
            id INTEGER PRIMARY KEY,
            module TEXT NOT NULL CHECK ({MODULE_CHECK}),
            package_id TEXT NOT NULL,
            revision INTEGER NOT NULL CHECK (revision >= 1),
            item_id TEXT NOT NULL,
            answer_json TEXT NOT NULL,
            result TEXT NOT NULL CHECK (result IN ('correct','incorrect','review','revealed','skipped')),
            created_at TEXT NOT NULL
        );
        CREATE INDEX attempts_by_package ON attempts (module, package_id, revision);
        CREATE TABLE flashcard_state (
            package_id TEXT NOT NULL,
            card_id TEXT NOT NULL,
            direction TEXT NOT NULL CHECK (direction IN ('en_pt', 'pt_en')),
            due_at TEXT,
            fsrs_card_json TEXT NOT NULL,
            review_count INTEGER NOT NULL DEFAULT 0 CHECK (review_count >= 0),
            updated_at TEXT NOT NULL,
            PRIMARY KEY (package_id, card_id, direction)
        );
        CREATE INDEX flashcard_state_due ON flashcard_state (package_id, due_at);
        CREATE TABLE flashcard_reviews (
            id INTEGER PRIMARY KEY,
            package_id TEXT NOT NULL,
            card_id TEXT NOT NULL,
            direction TEXT NOT NULL CHECK (direction IN ('en_pt', 'pt_en')),
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 4),
            reviewed_at TEXT NOT NULL,
            fsrs_log_json TEXT NOT NULL
        );
        CREATE INDEX flashcard_reviews_by_card ON flashcard_reviews (package_id, card_id, direction);
        CREATE TABLE settings (
            key TEXT PRIMARY KEY,
            value_json TEXT NOT NULL
        );
        """,
    ),
]

LATEST_VERSION = MIGRATIONS[-1][0]


class DatabaseTooNew(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=5.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def user_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def backup(conn: sqlite3.Connection, backup_dir: Path, label: str) -> Path:
    """Cópia consistente do banco aberto (API de backup, nunca cópia de arquivo)."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    dest = backup_dir / f"study-{stamp}-{label}.sqlite3"
    n = 1
    while dest.exists():
        dest = backup_dir / f"study-{stamp}-{label}-{n}.sqlite3"
        n += 1
    target = sqlite3.connect(dest)
    try:
        conn.backup(target)
    finally:
        target.close()
    return dest


def migrate(path: Path, backup_dir: Path | None = None) -> int:
    """Aplica migrações pendentes; devolve a versão final."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    try:
        current = user_version(conn)
        if current > LATEST_VERSION:
            raise DatabaseTooNew(
                f"{path} tem user_version {current}, mais novo que este código ({LATEST_VERSION})"
            )
        pending = [(v, sql) for v, sql in MIGRATIONS if v > current]
        if pending and current > 0 and backup_dir is not None:
            backup(conn, backup_dir, f"pre-v{pending[0][0]}")
        for version, sql in pending:
            try:
                conn.executescript(f"BEGIN IMMEDIATE;\n{sql}\nPRAGMA user_version={version};\nCOMMIT;")
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
        return user_version(conn)
    finally:
        conn.close()


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(Path(current_app.config["DB_PATH"]))
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_app(app: Flask) -> None:
    migrate(Path(app.config["DB_PATH"]), Path(app.config["BACKUP_DIR"]))
    app.teardown_appcontext(close_db)
