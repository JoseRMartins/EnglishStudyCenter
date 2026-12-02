"""Publicação por build + ponteiro, e rollback."""

from __future__ import annotations

import json

import pytest

from app import catalog
from tools import publish as pub
from tools.publish import PublishError, list_builds, publish, rollback


def pointer(env, pkg_id="fixture-past", module="guided_audio"):
    return json.loads((env.content_dir / module / pkg_id / "current.json").read_text(encoding="utf-8"))


def test_publish_creates_build_and_pointer(env):
    staging = env.staging(env.package_doc())
    (staging / "review.html").write_text("<p>revisão</p>", encoding="utf-8")  # não deve ser publicado
    res = publish(staging, env.content_dir, env.paths)
    assert pointer(env) == {"build": res.build, "revision": 1}
    files = sorted(p.relative_to(res.build_dir).as_posix() for p in res.build_dir.rglob("*") if p.is_file())
    assert "content.json" in files and "audio_build.json" in files
    assert "review.html" not in files
    assert len([f for f in files if f.startswith("audio/")]) == len(env.package_doc()["audio"])
    assert not list((env.content_dir / "guided_audio" / "fixture-past").glob("*.tmp"))
    pkg = catalog.load_package(env.content_dir, "guided_audio", "fixture-past")
    assert pkg.ok and pkg.revision == 1


def test_invalid_staging_publishes_nothing(env):
    staging = env.staging(env.package_doc(), audio=False)  # sem MP3 → falha --ready
    with pytest.raises(PublishError) as exc:
        publish(staging, env.content_dir, env.paths)
    assert exc.value.report is not None and exc.value.report.errors
    assert not (env.content_dir / "guided_audio" / "fixture-past" / "current.json").exists()


def test_new_revision_then_rollback(env):
    first = publish(env.staging(env.package_doc()), env.content_dir, env.paths)
    doc2 = env.package_doc(revision=2)
    doc2["title"] = "Demo — revisão 2"
    second = publish(env.staging(doc2), env.content_dir, env.paths)
    pkg_dir = env.content_dir / "guided_audio" / "fixture-past"
    assert second.build != first.build and second.previous_build == first.build
    assert pointer(env) == {"build": second.build, "revision": 2}
    assert catalog.load_package(env.content_dir, "guided_audio", "fixture-past").title == "Demo — revisão 2"

    back = rollback("guided_audio", "fixture-past", env.content_dir, env.paths)
    assert back.build == first.build
    assert pointer(env) == {"build": first.build, "revision": 1}
    pkg = catalog.load_package(env.content_dir, "guided_audio", "fixture-past")
    assert pkg.ok and pkg.revision == 1 and pkg.title == env.package_doc()["title"]
    # Builds nunca são apagados nem sobrescritos.
    assert list_builds(pkg_dir) == sorted([first.build, second.build])
    with pytest.raises(PublishError, match="anterior"):
        rollback("guided_audio", "fixture-past", env.content_dir, env.paths)


def test_rollback_refuses_broken_previous_build(env):
    first = publish(env.staging(env.package_doc()), env.content_dir, env.paths)
    publish(env.staging(env.package_doc(revision=2)), env.content_dir, env.paths)
    (first.build_dir / "audio" / "intro.mp3").unlink()
    before = pointer(env)
    with pytest.raises(PublishError, match="íntegro"):
        rollback("guided_audio", "fixture-past", env.content_dir, env.paths)
    assert pointer(env) == before


def test_revision_rules(env):
    publish(env.staging(env.package_doc(revision=2)), env.content_dir, env.paths)
    with pytest.raises(PublishError, match="menor"):
        publish(env.staging(env.package_doc(revision=1)), env.content_dir, env.paths)
    changed = env.package_doc(revision=2)
    changed["objectives"] = ["Outro objetivo."]
    with pytest.raises(PublishError, match="incremente revision"):
        publish(env.staging(changed), env.content_dir, env.paths)
    # Mesma revisão com troca só de voz é permitida (novo build, mesma revision).
    voice_only = env.package_doc(revision=2)
    voice_only["audio"]["intro"]["voice"] = "pm_alex"
    res = publish(env.staging(voice_only), env.content_dir, env.paths)
    assert res.revision == 2


def test_failed_destination_keeps_pointer_and_removes_partial_build(env, monkeypatch):
    first = publish(env.staging(env.package_doc()), env.content_dir, env.paths)
    staging = env.staging(env.package_doc(revision=2))
    real_validate = pub.validate

    def failing_on_destination(target, level, paths=None, **kw):
        rep = real_validate(target, level, paths, **kw)
        if "builds" in str(target):
            rep.error("falha simulada no destino")
        return rep

    monkeypatch.setattr(pub, "validate", failing_on_destination)
    with pytest.raises(PublishError, match="ponteiro mantido"):
        publish(staging, env.content_dir, env.paths)
    assert pointer(env)["build"] == first.build
    assert list_builds(env.content_dir / "guided_audio" / "fixture-past") == [first.build]


def test_publish_while_old_build_file_is_open(env):
    """No Windows um MP3 aberto não pode ser trocado; o build novo não toca no antigo."""
    first = publish(env.staging(env.package_doc()), env.content_dir, env.paths)
    with (first.build_dir / "audio" / "base.mp3").open("rb") as playing:
        playing.read(100)
        second = publish(env.staging(env.package_doc(revision=2)), env.content_dir, env.paths)
    assert pointer(env)["build"] == second.build


def test_build_names_never_collide(env):
    from datetime import datetime, timezone

    pkg_dir = env.content_dir / "guided_audio" / "x"
    (pkg_dir / "builds").mkdir(parents=True)
    now = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    a = pub.new_build_name(pkg_dir, now)
    (pkg_dir / "builds" / a).mkdir()
    b = pub.new_build_name(pkg_dir, now)
    assert (a, b) == ("20261202-120000", "20261202-120000-1") and a < b
