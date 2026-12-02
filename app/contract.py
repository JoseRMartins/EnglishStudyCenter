"""Contratos JSON (schemas/*.schema.json) carregados num registry local.

Os `$id` são identificadores, não URLs a baixar: o registry só contém os cinco
arquivos locais e não tem `retrieve`, então nenhuma referência vai à rede.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from app.modules import MODULE_KEYS

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT / "schemas"


@lru_cache(maxsize=1)
def _load() -> tuple[Registry, dict[str, dict]]:
    registry = Registry()
    by_module: dict[str, dict] = {}
    for path in sorted(SCHEMAS_DIR.glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema, DRAFT202012))
        module = path.name.removesuffix(".schema.json")
        if module in MODULE_KEYS:
            by_module[module] = schema
    missing = set(MODULE_KEYS) - set(by_module)
    if missing:
        raise RuntimeError(f"schemas ausentes: {sorted(missing)}")
    return registry.crawl(), by_module


@lru_cache(maxsize=None)
def validator_for(module: str) -> Draft202012Validator:
    registry, schemas = _load()
    return Draft202012Validator(schemas[module], registry=registry)


def schema_errors(doc: object, module: str | None = None) -> list[str]:
    """Erros de schema legíveis (`caminho: mensagem`). Módulo vem do próprio doc se omitido."""
    if module is None:
        module = doc.get("module") if isinstance(doc, dict) else None
    if module not in MODULE_KEYS:
        return [f"module: valor inválido {module!r} (esperado um de {', '.join(MODULE_KEYS)})"]
    errors = []
    for err in sorted(validator_for(module).iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in err.absolute_path) or "(raiz)"
        errors.append(f"{where}: {err.message}")
    return errors


def load_json_strict(path: Path) -> object:
    """JSON UTF-8 sem chaves duplicadas (um objeto com chave repetida é ambíguo)."""

    def no_dupes(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                raise ValueError(f"chave duplicada {k!r}")
            seen[k] = v
        return seen

    text = path.read_bytes().decode("utf-8")
    return json.loads(text, object_pairs_hook=no_dupes)
