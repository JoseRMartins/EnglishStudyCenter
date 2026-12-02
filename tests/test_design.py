"""Padrão visual (docs/DESIGN.md): ativos locais, shell comum e cards da home."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from tools import build_icon_sprite

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"
MODULE_ICONS = {
    "guided_audio": "headphones",
    "interactive_practice": "puzzle-piece",
    "flashcards": "layer-group",
    "grammar_lab": "flask",
}
# docs/DESIGN.md 2.4: cor fixa de cada módulo (forte).
MODULE_STRONG = {
    "guided_audio": "#4A90E2",
    "interactive_practice": "#8E6CEF",
    "flashcards": "#E8618C",
    "grammar_lab": "#F2B705",
}
RESERVED = ("#3DBE7A", "#F28B5B", "#D7F5E3", "#FFE2D1", "#1E6B45", "#8A3E18")  # menta e pêssego


def test_vendor_files_match_manifest():
    manifest = json.loads((STATIC / "vendor.json").read_text(encoding="utf-8"))
    assert manifest["files"], "vendor.json vazio"
    for f in manifest["files"]:
        data = (STATIC / f["path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == f["sha256"], f["path"]
        assert f["url"].startswith(("https://raw.githubusercontent.com/google/fonts/",
                                    "https://raw.githubusercontent.com/FortAwesome/Font-Awesome/"))
    paths = {f["path"] for f in manifest["files"]}
    assert {"fonts/Fredoka-OFL.txt", "fonts/RobotoMono-OFL.txt", "icons/LICENSE.txt"} <= paths


def test_fonts_are_truetype():
    for name in ("Fredoka-Variable.ttf", "RobotoMono-Variable.ttf"):
        assert (STATIC / "fonts" / name).read_bytes()[:4] == b"\x00\x01\x00\x00"


def test_icon_sprite_is_up_to_date():
    assert (STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8") == build_icon_sprite.build()
    sprite = (STATIC / "icons" / "sprite.svg").read_text(encoding="utf-8")
    for name in ("house", *MODULE_ICONS.values()):
        assert f'<symbol id="{name}"' in sprite


@pytest.mark.parametrize("key", list(MODULE_STRONG))
def test_illustrations_use_only_module_color_and_neutrals(key):
    svg = (STATIC / "img" / f"{key}.svg").read_text(encoding="utf-8")
    colors = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}", svg)}
    assert MODULE_STRONG[key] in colors
    assert not colors & set(RESERVED)
    other_modules = {v for k, v in MODULE_STRONG.items() if k != key}
    assert not colors & other_modules
    assert "<image" not in svg and "href=" not in svg and "<script" not in svg
    assert "Gradient" not in svg


def test_css_uses_local_fonts_and_tokens():
    css = (STATIC / "css" / "app.css").read_text(encoding="utf-8")
    assert 'url("../fonts/Fredoka-Variable.ttf")' in css
    assert 'url("../fonts/RobotoMono-Variable.ttf")' in css
    assert css.count("font-display: swap") == 2
    for token in ("--font-text", "--font-mono", "--ink: #3A3550", "--bg-soft: #F6F5FA", "--line: #E6E4EE"):
        assert token in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "@media (max-width: 899px)" in css


def test_home_shell_and_cards(client):
    html = client.get("/").get_data(as_text=True)
    assert 'class="theme-home"' in html
    assert 'class="sidebar"' in html and 'class="appbar"' in html
    assert html.count('class="side-item') == 1
    assert 'class="side-item is-active"' in html and 'aria-current="page"' in html
    assert '<p class="appbar-title">English Study Center</p>' in html
    assert "Font Awesome Free, CC BY 4.0" in html
    assert "sprite.svg#house" in html
    for key, icon in MODULE_ICONS.items():
        card = re.search(rf'<a class="press module-card mod-{key}" href="/m/{key}">(.*?)</a>', html, re.S)
        assert card, key
        body = card.group(1)
        assert f'src="/static/img/{key}.svg"' in body
        assert f"sprite.svg#{icon}" in body
        assert 'class="pill pill-soft"' in body


def test_no_inline_styles_or_scripts(client):
    # A CSP proíbe style/script inline; nada no HTML deve depender deles.
    html = client.get("/").get_data(as_text=True)
    assert "style=" not in html and "<style" not in html and "<script" not in html


@pytest.mark.parametrize("url", ["/m/flashcards", "/nao-existe"])
def test_other_pages_use_same_shell(client, url):
    html = client.get(url).get_data(as_text=True)
    assert 'class="sidebar"' in html and 'class="appbar"' in html
    assert 'class="side-item"' in html  # Home presente, não ativo fora da home
    assert 'aria-current="page"' not in html


def test_catalog_page_uses_module_theme(client):
    html = client.get("/m/grammar_lab").get_data(as_text=True)
    assert 'class="theme-grammar_lab"' in html


@pytest.mark.parametrize(
    "path",
    ["css/app.css", "fonts/Fredoka-Variable.ttf", "fonts/RobotoMono-Variable.ttf",
     "icons/sprite.svg", "img/guided_audio.svg"],
)
def test_static_assets_served_locally(client, path):
    resp = client.get(f"/static/{path}")
    assert resp.status_code == 200
    assert resp.data
