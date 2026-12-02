"""Leitura dos pacotes publicados em `content/<module>/<id>/`.

`current.json` é lido a cada request (a troca de ponteiro do `publish` vale
imediatamente). O `content.json` do build é validado contra o schema e guardado
num cache leve por (caminho, mtime, tamanho), que morre com o processo.
Pacotes quebrados são devolvidos com `error`, nunca derrubam a home.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from pathlib import Path

from app.contract import load_json_strict, schema_errors
from app.modules import MODULE_KEYS
from app.safety import is_safe_build, is_safe_id, safe_join

MAX_JSON_BYTES = 20 * 1024 * 1024


@dataclass
class Package:
    module: str
    id: str
    build: str | None = None
    revision: int | None = None
    build_dir: Path | None = None
    content: dict | None = field(default=None, repr=False)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.content is not None

    @property
    def title(self) -> str:
        return (self.content or {}).get("title") or self.id

    @property
    def sort_key(self) -> tuple:
        if self.module == "grammar_lab" and self.ok:
            return (0, self.content["topic"]["order"], self.id)
        return (0 if self.ok else 1, 0, self.id)


_cache: dict[str, tuple[int, int, dict | None, str | None]] = {}
_cache_lock = threading.Lock()


def _load_content(path: Path, module: str) -> tuple[dict | None, str | None]:
    st = path.stat()
    key = str(path)
    with _cache_lock:
        hit = _cache.get(key)
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return hit[2], hit[3]
    content: dict | None = None
    error: str | None = None
    if st.st_size > MAX_JSON_BYTES:
        error = "content.json grande demais"
    else:
        try:
            doc = load_json_strict(path)
        except (UnicodeDecodeError, ValueError) as exc:
            error = f"content.json ilegível: {exc}"
        else:
            errs = schema_errors(doc, module)
            if errs:
                error = f"content.json fora do schema ({len(errs)} erro(s)): {errs[0]}"
            else:
                content = doc
    with _cache_lock:
        _cache[key] = (st.st_mtime_ns, st.st_size, content, error)
    return content, error


def read_pointer(pkg_dir: Path) -> tuple[dict | None, str | None]:
    path = pkg_dir / "current.json"
    if not path.is_file():
        return None, "current.json ausente"
    try:
        ptr = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return None, f"current.json ilegível: {exc}"
    if (
        not isinstance(ptr, dict)
        or not is_safe_build(ptr.get("build"))
        or not isinstance(ptr.get("revision"), int)
        or isinstance(ptr.get("revision"), bool)
        or ptr["revision"] < 1
    ):
        return None, "current.json inválido (esperado {build, revision})"
    return ptr, None


def load_package(content_root: Path, module: str, package_id: str) -> Package | None:
    """Pacote publicado (com `error` se quebrado) ou None se não existe."""
    if module not in MODULE_KEYS or not is_safe_id(package_id):
        return None
    pkg_dir = safe_join(content_root, module, package_id) if content_root.is_dir() else None
    if pkg_dir is None or not pkg_dir.is_dir():
        return None
    pkg = Package(module=module, id=package_id)
    ptr, err = read_pointer(pkg_dir)
    if err:
        pkg.error = err
        return pkg
    pkg.build, pkg.revision = ptr["build"], ptr["revision"]
    build_dir = safe_join(pkg_dir, "builds", pkg.build)
    content_path = safe_join(pkg_dir, "builds", pkg.build, "content.json")
    if build_dir is None or content_path is None or not content_path.is_file():
        pkg.error = f"build {pkg.build} sem content.json"
        return pkg
    pkg.build_dir = build_dir
    try:
        content, err = _load_content(content_path, module)
    except OSError as exc:
        content, err = None, f"erro de leitura: {exc}"
    if err:
        pkg.error = err
        return pkg
    if content["id"] != package_id or content["module"] != module:
        pkg.error = "id/module do content.json não batem com a pasta"
    elif content["revision"] != pkg.revision:
        pkg.error = f"revision {content['revision']} ≠ current.json ({pkg.revision})"
    else:
        pkg.content = content
    return pkg


def list_packages(content_root: Path, module: str) -> list[Package]:
    base = content_root / module
    if module not in MODULE_KEYS or not base.is_dir():
        return []
    found = []
    for child in base.iterdir():
        if child.is_dir() and is_safe_id(child.name):
            pkg = load_package(content_root, module, child.name)
            if pkg is not None:
                found.append(pkg)
    return sorted(found, key=lambda p: p.sort_key)


def summary(content_root: Path) -> dict[str, dict[str, int]]:
    out = {}
    for module in MODULE_KEYS:
        pkgs = list_packages(content_root, module)
        out[module] = {"ok": sum(p.ok for p in pkgs), "broken": sum(not p.ok for p in pkgs)}
    return out


def referenced_images(content: dict) -> set[str]:
    """Arquivos `images/...` citados em `stimulus.image.file`."""
    found: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            img = node.get("image")
            if isinstance(img, dict) and isinstance(img.get("file"), str):
                found.add(img["file"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(content)
    return found
