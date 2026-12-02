"""IDs seguros e resolução de caminhos sem traversal (inclusive symlinks/junctions)."""

from __future__ import annotations

import re
from pathlib import Path

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,79}$")
BUILD_RE = re.compile(r"^\d{8}-\d{6}(?:-\d{1,3})?$")
IMAGE_NAME_RE = re.compile(r"^[a-zA-Z0-9_-]+\.(png|jpg|jpeg|webp|svg)$")

# Nomes de dispositivo reservados do Windows (com ou sem extensão).
WINDOWS_RESERVED = frozenset(
    ["con", "prn", "aux", "nul", "conin$", "conout$"]
    + [f"com{i}" for i in range(10)]
    + [f"lpt{i}" for i in range(10)]
    + ["com¹", "com²", "com³", "lpt¹", "lpt²", "lpt³"]
)


def is_reserved_name(name: str) -> bool:
    return name.split(".", 1)[0].casefold() in WINDOWS_RESERVED


def is_safe_id(value: object) -> bool:
    return isinstance(value, str) and bool(ID_RE.match(value)) and not is_reserved_name(value)


def is_safe_build(value: object) -> bool:
    return isinstance(value, str) and bool(BUILD_RE.match(value))


def safe_join(base: Path, *parts: str) -> Path | None:
    """`base/parts...` resolvido, ou None se sair de `base` (.., absoluto, drive, symlink).

    Cada parte precisa ser um nome simples; o resultado é comparado depois de
    `resolve()`, então symlinks e junctions que apontam para fora são recusados.
    """
    for part in parts:
        if (
            not part
            or part in (".", "..")
            or "/" in part
            or "\\" in part
            or ":" in part
            or "\x00" in part
            or is_reserved_name(part)
        ):
            return None
    try:
        root = base.resolve(strict=True)
        target = root.joinpath(*parts).resolve(strict=False)
    except (OSError, RuntimeError):
        return None
    if target != root and not target.is_relative_to(root):
        return None
    return target


def safe_relpath(base: Path, rel: str) -> Path | None:
    """Caminho relativo POSIX (`books/W4/x.txt`) resolvido dentro de `base`, ou None."""
    if not isinstance(rel, str) or rel.startswith("/") or "\\" in rel:
        return None
    return safe_join(base, *rel.split("/"))
