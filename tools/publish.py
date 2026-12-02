"""Publica um pacote de staging em content/ com build novo + troca atômica de ponteiro.

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.publish staging/<module>/<id>
    .\\.venv\\Scripts\\python.exe -m tools.publish --rollback <module>/<id>
    .\\.venv\\Scripts\\python.exe -m tools.publish --list <module>/<id>

Publicar (servidor pode estar rodando):
  1. `validate --ready` no staging; falhou → nada muda.
  2. Revisão: menor que a publicada → recusa. Igual → só pode mudar áudio
     (voz/pron); conteúdo pedagógico diferente exige incrementar `revision`.
  3. Copia só o necessário (content.json, audio_build.json, MP3 indexados,
     imagens referenciadas) para `content/<module>/<id>/builds/<AAAAMMDD-HHMMSS>/`
     — pasta nova, nunca sobrescrita.
  4. Valida o destino (--ready). Falhou → apaga só essa pasta nova; ponteiro intacto.
  5. Grava `current.json` em arquivo temporário + os.replace (atômico no volume).

Rollback aponta `current.json` para o build anterior ao atual, depois de conferir
a integridade dele. Builds antigos nunca são apagados automaticamente.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from app.catalog import read_pointer, referenced_images
from app.contract import load_json_strict
from app.modules import MODULE_KEYS
from app.safety import is_safe_build, is_safe_id, safe_join
from tools.validate import Paths, Report, print_report, validate

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"


class PublishError(RuntimeError):
    def __init__(self, message: str, report: Report | None = None) -> None:
        super().__init__(message)
        self.report = report


@dataclass
class Published:
    module: str
    id: str
    build: str
    revision: int
    build_dir: Path
    previous_build: str | None


def write_pointer(pkg_dir: Path, build: str, revision: int) -> None:
    tmp = pkg_dir / f"current.json.{os.getpid()}.tmp"
    data = json.dumps({"build": build, "revision": revision}, indent=1) + "\n"
    with tmp.open("w", encoding="utf-8", newline="\n") as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())
    os.replace(tmp, pkg_dir / "current.json")


def list_builds(pkg_dir: Path) -> list[str]:
    builds = pkg_dir / "builds"
    if not builds.is_dir():
        return []
    return sorted(p.name for p in builds.iterdir() if p.is_dir() and is_safe_build(p.name))


def new_build_name(pkg_dir: Path, now: datetime | None = None) -> str:
    base = (now or datetime.now(timezone.utc)).strftime("%Y%m%d-%H%M%S")
    existing = set(list_builds(pkg_dir))
    name, n = base, 1
    while name in existing or (pkg_dir / "builds" / name).exists():
        name, n = f"{base}-{n}", n + 1
    return name


def pedagogical_view(doc: dict) -> dict:
    """Conteúdo sem o que é só de áudio (voz e pron): base para comparar revisões."""
    view = json.loads(json.dumps(doc))
    for entry in view.get("audio", {}).values():
        entry.pop("voice", None)
        entry.pop("pron", None)
    return view


def package_dir(content_dir: Path, module: str, package_id: str, create: bool = False) -> Path:
    if module not in MODULE_KEYS or not is_safe_id(package_id):
        raise PublishError(f"pacote inválido: {module}/{package_id}")
    if create:
        (content_dir / module / package_id).mkdir(parents=True, exist_ok=True)
    if not content_dir.is_dir():
        raise PublishError(f"{content_dir} não existe")
    pkg_dir = safe_join(content_dir, module, package_id)
    if pkg_dir is None:
        raise PublishError("caminho do pacote sai de content/")
    return pkg_dir


def publish(staging: Path, content_dir: Path = CONTENT_DIR, paths: Paths | None = None) -> Published:
    staging = Path(staging)
    rep = validate(staging, "ready", paths)
    if not rep.ok:
        raise PublishError("staging não passou em --ready; nada foi publicado", rep)
    doc = rep.content
    module, package_id, revision = doc["module"], doc["id"], doc["revision"]

    content_dir.mkdir(parents=True, exist_ok=True)
    pkg_dir = package_dir(content_dir, module, package_id, create=True)
    ptr, err = read_pointer(pkg_dir)
    previous = None
    if ptr is not None:
        previous = ptr["build"]
        if revision < ptr["revision"]:
            raise PublishError(f"revision {revision} é menor que a publicada ({ptr['revision']})")
        if revision == ptr["revision"]:
            current_doc_path = safe_join(pkg_dir, "builds", previous, "content.json")
            if current_doc_path is not None and current_doc_path.is_file():
                current_doc = load_json_strict(current_doc_path)
                if pedagogical_view(current_doc) != pedagogical_view(doc):
                    raise PublishError(
                        f"conteúdo pedagógico mudou mas revision continua {revision}; incremente revision"
                    )
    elif (pkg_dir / "current.json").exists():
        raise PublishError(f"current.json existente está corrompido ({err}); corrija antes de publicar")

    build = new_build_name(pkg_dir)
    build_dir = pkg_dir / "builds" / build
    build_dir.mkdir(parents=True, exist_ok=False)
    try:
        shutil.copy2(staging / "content.json", build_dir / "content.json")
        if (staging / "audio_build.json").is_file():
            shutil.copy2(staging / "audio_build.json", build_dir / "audio_build.json")
        if doc["audio"]:
            (build_dir / "audio").mkdir()
            for aid in doc["audio"]:
                shutil.copy2(staging / "audio" / f"{aid}.mp3", build_dir / "audio" / f"{aid}.mp3")
        images = referenced_images(doc)
        if images:
            (build_dir / "images").mkdir()
            for rel in images:
                name = rel.split("/", 1)[1]
                shutil.copy2(staging / "images" / name, build_dir / "images" / name)
        dest_rep = validate(build_dir, "ready", paths, expect_module=module, expect_id=package_id)
        if not dest_rep.ok:
            raise PublishError("build copiado não passou em --ready; ponteiro mantido", dest_rep)
    except BaseException:
        shutil.rmtree(build_dir, ignore_errors=True)
        raise
    write_pointer(pkg_dir, build, revision)
    return Published(module, package_id, build, revision, build_dir, previous)


def rollback(module: str, package_id: str, content_dir: Path = CONTENT_DIR, paths: Paths | None = None) -> Published:
    pkg_dir = package_dir(content_dir, module, package_id)
    ptr, err = read_pointer(pkg_dir)
    builds = list_builds(pkg_dir)
    if ptr is None:
        raise PublishError(f"sem build atual para voltar ({err})")
    older = [b for b in builds if b < ptr["build"]]
    if not older:
        raise PublishError("não há build anterior ao atual")
    target = older[-1]
    build_dir = pkg_dir / "builds" / target
    # Integridade do build (mídia, índice, schema). A fonte pode ter mudado desde
    # então; para rollback de emergência o hash da fonte não bloqueia.
    rep = validate(build_dir, "ready", paths, expect_module=module, expect_id=package_id, check_source_hash=False)
    if not rep.ok:
        raise PublishError(f"build anterior {target} não está íntegro; ponteiro mantido", rep)
    write_pointer(pkg_dir, target, rep.content["revision"])
    return Published(module, package_id, target, rep.content["revision"], build_dir, ptr["build"])


def _split_ref(ref: str) -> tuple[str, str]:
    parts = ref.replace("\\", "/").strip("/").split("/")
    if len(parts) != 2:
        raise PublishError("use <module>/<id>, por exemplo guided_audio/w4-l061-062")
    return parts[0], parts[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Publica pacotes de staging/ em content/")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("staging", nargs="?", type=Path, help="staging/<module>/<id>")
    g.add_argument("--rollback", metavar="MODULE/ID")
    g.add_argument("--list", metavar="MODULE/ID")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.list:
            module, pid = _split_ref(args.list)
            pkg_dir = package_dir(CONTENT_DIR, module, pid)
            ptr, _ = read_pointer(pkg_dir)
            for b in list_builds(pkg_dir):
                print(("* " if ptr and ptr["build"] == b else "  ") + b)
            return 0
        if args.rollback:
            res = rollback(*_split_ref(args.rollback))
            print(f"Rollback: {res.module}/{res.id} agora aponta para {res.build} (revision {res.revision}); antes {res.previous_build}")
            return 0
        res = publish(args.staging)
    except PublishError as exc:
        if exc.report is not None:
            print_report(exc.report)
        print(f"[FALHA] {exc}")
        return 1
    print(f"Publicado {res.module}/{res.id} revision {res.revision} → build {res.build}")
    builds = list_builds(res.build_dir.parent.parent)
    if len(builds) > 2:
        print(f"{len(builds)} builds guardados; os mais antigos que os dois últimos só são apagados a pedido do usuário.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
