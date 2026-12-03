"""Validação de pacotes: schema + regras semânticas + fonte + mídia.

Uso:
    .\\.venv\\Scripts\\python.exe -m tools.validate staging/<module>/<id> --draft
    .\\.venv\\Scripts\\python.exe -m tools.validate staging/<module>/<id> --ready
    .\\.venv\\Scripts\\python.exe -m tools.validate examples/guided_audio.json --structural

Níveis (cada um inclui o anterior):
  --structural  schema e coerência interna do JSON (IDs, referências, regras por
                tipo). Não olha o disco: serve para os exemplos fictícios.
  --draft       + fonte real em sources/ com SHA-256 conferido, imagens, mídias
                órfãs e vocabulário (derived/lexicon.json). MP3 pode faltar.
  --ready       + audio_build.json, MP3 de cada item, hashes de entrada e de
                arquivo, encoding e duração via ffprobe. Exigido para publicar.

Código de saída 0 sem erros, 1 com erros. Avisos não bloqueiam.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from app.contract import load_json_strict, schema_errors
from app.grading import normalize_answer
from app.modules import MODULE_KEYS, MODULES
from app.safety import is_reserved_name, safe_relpath
from tools import audio_index, textlang

ROOT = Path(__file__).resolve().parent.parent
LEVELS = ("structural", "draft", "ready")
ZERO_HASH = "0" * 64
MAX_OOV_WORDS = 5
DURATION_TOLERANCE_MS = 150

CHOICE_TYPES = {"multiple_choice", "fill_blank_choice", "listen_choice", "reading_choice"}
TEXT_TYPES = {"fill_blank_text", "dictation", "translation", "transform", "error_correction"}
FILL_TYPES = {"fill_blank_choice", "fill_blank_text"}
BLANK_RE = re.compile(r"_{3,}")


@dataclass
class Paths:
    root: Path = ROOT
    sources: Path = ROOT / "sources"
    lexicon: Path = ROOT / "derived" / "lexicon.json"
    audio_config: Path = ROOT / "config" / "audio.json"
    heteronyms: Path = ROOT / "config" / "heteronyms.json"
    ga_instructions: Path = ROOT / "config" / "guided_audio_instructions.json"


@dataclass
class Report:
    target: str
    level: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    oov_words: list[str] = field(default_factory=list)
    content: dict | None = None

    @property
    def ok(self) -> bool:
        return not self.errors

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


# ---------------------------------------------------------------------------
# Regras estruturais (sem disco)


class Semantics:
    def __init__(self, doc: dict, rep: Report, cfg: dict, heteronyms: set[str]) -> None:
        self.doc, self.rep, self.cfg, self.heteronyms = doc, rep, cfg, heteronyms
        self.audio: dict = doc["audio"]
        self.audio_refs: list[tuple[str, str]] = []  # (onde, audio_id)
        self.nav_ids: list[tuple[str, str]] = []  # (onde, id)

    def run(self) -> None:
        d = self.doc
        self.check_id(d["id"], "id")
        module = d["module"]
        if module == "guided_audio":
            self.guided_audio()
        elif module in ("interactive_practice", "grammar_lab"):
            self.exercise_package()
        elif module == "flashcards":
            self.flashcards()
        self.check_nav_ids()
        self.check_audio_map()

    # -- IDs -------------------------------------------------------------
    def check_id(self, value: str, where: str) -> None:
        if is_reserved_name(value):
            self.rep.error(f"{where}: ID {value!r} é nome reservado do Windows")

    def nav(self, value: str, where: str) -> None:
        self.check_id(value, where)
        self.nav_ids.append((where, value))

    def check_nav_ids(self) -> None:
        counts = Counter(v for _w, v in self.nav_ids)
        for value, n in counts.items():
            if n > 1:
                places = ", ".join(w for w, v in self.nav_ids if v == value)
                self.rep.error(f"ID {value!r} repetido {n}x no pacote ({places})")

    def unique_local(self, items: list[dict], where: str, what: str) -> list[str]:
        ids = [it["id"] for it in items]
        for value, n in Counter(ids).items():
            if n > 1:
                self.rep.error(f"{where}: {what} com ID {value!r} repetido")
        for value in ids:
            self.check_id(value, f"{where}/{what}")
        return ids

    # -- áudio -----------------------------------------------------------
    def ref_audio(self, audio_id: str, where: str) -> None:
        self.audio_refs.append((where, audio_id))
        if audio_id not in self.audio:
            self.rep.error(f"{where}: audio_id {audio_id!r} não existe no mapa audio")

    def check_audio_map(self) -> None:
        used = {a for _w, a in self.audio_refs}
        rejected = set(self.cfg.get("rejected_voices", []))
        for aid, entry in self.audio.items():
            where = f"audio/{aid}"
            self.check_id(aid, where)
            if aid not in used:
                self.rep.error(f"{where}: item de áudio órfão (nenhuma referência no pacote)")
            voice = entry["voice"]
            if voice in rejected:
                self.rep.error(f"{where}: voz {voice} foi reprovada pelo usuário")
            need = audio_index.voice_language(voice, self.cfg)
            if need is None:
                self.rep.error(f"{where}: voz/preset {voice!r} não está em config/audio.json")
            elif need != entry["lang"]:
                self.rep.error(f"{where}: voz/preset {voice} é {need}, mas lang é {entry['lang']}")
            text_words = set(textlang.words(entry["text"]))
            pron = entry.get("pron") or {}
            if pron and entry["lang"] != "en-US":
                self.rep.warn(f"{where}: pron em áudio {entry['lang']}; heterônimos são tratados só em en-US")
            for word in pron:
                if word.casefold() not in text_words:
                    self.rep.warn(f"{where}: pron para {word!r}, que não aparece no texto")
            if entry["lang"] == "en-US":
                missing = sorted((text_words & self.heteronyms) - {w.casefold() for w in pron})
                if missing:
                    self.rep.warn(
                        f"{where}: heterônimo(s) sem pron: {', '.join(missing)} — conferir se a leitura padrão serve"
                    )

    # -- Guided Audio ----------------------------------------------------
    def guided_audio(self) -> None:
        for bi, block in enumerate(self.doc["blocks"]):
            bw = f"blocks/{bi}"
            self.nav(block["id"], bw)
            for ti, track in enumerate(block["tracks"]):
                tw = f"{bw}/tracks/{ti}"
                self.nav(track["id"], tw)
                self.track_events(track["events"], tw)
        self.guided_audio_voices()

    def guided_audio_voices(self) -> None:
        """Frases-modelo e respostas EN usam `en_mix`; instruções e cues, o narrador fixo (GUIDED_AUDIO.md)."""
        roles: dict[str, set[str]] = {}
        for block in self.doc["blocks"]:
            for track in block["tracks"]:
                for ev in track["events"]:
                    if ev["type"] == "play":
                        roles.setdefault(ev["audio_id"], set()).add(ev["role"])
        for aid, rs in roles.items():
            entry = self.audio.get(aid)
            if entry is None:
                continue
            if entry["lang"] != "en-US":
                if "gloss" in entry:
                    self.rep.warn(f"audio/{aid}: gloss em áudio {entry['lang']}; gloss é o significado em PT de um clipe em inglês")
                continue
            sentence = bool(rs & {"model", "answer"})
            if sentence and not entry.get("gloss", "").strip():
                self.rep.error(
                    f"audio/{aid}: clipe {'/'.join(sorted(rs & {'model', 'answer'}))} em inglês sem gloss "
                    "(significado em PT, obrigatório no Guided Audio)"
                )
            forms = joined_forms(entry["text"]) if sentence else None
            if forms:
                self.rep.error(
                    f"audio/{aid}: formas separadas por vírgula no mesmo clipe ({', '.join(forms)}); "
                    "um item por clipe, cada forma no seu (GUIDED_AUDIO.md, geração, item 4)"
                )
            if sentence and entry["voice"] != "en_mix":
                self.rep.warn(
                    f"audio/{aid}: frase EN usada como {'/'.join(sorted(rs & {'model', 'answer'}))} com voz "
                    f"{entry['voice']}; frases-modelo, respostas e diálogos usam en_mix"
                )
            elif not sentence and entry["voice"] == "en_mix":
                self.rep.warn(
                    f"audio/{aid}: en_mix usado só como {'/'.join(sorted(rs))}; instruções e cues usam o narrador "
                    "(en_teacher/pt_teacher)"
                )

    def track_events(self, events: list[dict], tw: str) -> None:
        rep = self.rep
        if events[0]["type"] == "pause" or events[-1]["type"] == "pause":
            rep.error(f"{tw}: a faixa não pode começar nem terminar com pausa")
        for i, ev in enumerate(events):
            ew = f"{tw}/events/{i}"
            nxt = events[i + 1] if i + 1 < len(events) else None
            if ev["type"] == "play":
                self.ref_audio(ev["audio_id"], ew)
                if ev["role"] == "cue":
                    if nxt is None or nxt["type"] != "pause":
                        rep.error(f"{ew}: cue precisa ser seguido de pausa")
                    later = events[i + 1 :]
                    stop = next((k for k, e in enumerate(later) if e.get("role") == "cue"), len(later))
                    if not any(e.get("role") == "answer" for e in later[:stop]):
                        rep.error(f"{ew}: cue sem answer posterior (antes do próximo cue)")
            else:
                if nxt is not None and nxt["type"] == "pause":
                    rep.error(f"{ew}: duas pausas seguidas")
                if ev["seconds"] == "auto" and (
                    nxt is None or nxt["type"] != "play" or nxt["role"] not in ("answer", "model")
                ):
                    rep.error(f'{ew}: pausa "auto" precisa ser seguida de um play answer ou model')

    # -- Interactive Practice / Grammar Lab ------------------------------
    def exercise_package(self) -> None:
        d = self.doc
        if d["module"] == "grammar_lab":
            self.check_id(d["topic"]["id"], "topic/id")
            allowed = d["topic"]["subtopics"]
            label = "subtema"
        else:
            allowed = d["objectives"]
            label = "objetivo"
        targeted: set[str] = set()
        for si, section in enumerate(d["sections"]):
            sw = f"sections/{si}"
            self.nav(section["id"], sw)
            for ei, ex in enumerate(section["exercises"]):
                ew = f"{sw}/exercises/{ei}"
                self.nav(ex["id"], ew)
                for t in ex["targets"]:
                    if t not in allowed:
                        self.rep.error(f"{ew}: target {t!r} não é {label} do pacote (texto exato)")
                    targeted.add(t)
                self.exercise(ex, ew)
        for t in allowed:
            if t not in targeted:
                self.rep.warn(f"{label} {t!r} sem nenhum exercício")

    def exercise(self, ex: dict, ew: str) -> None:
        rep, kind = self.rep, ex["type"]
        stim = ex.get("stimulus") or {}
        if "audio_id" in stim:
            self.ref_audio(stim["audio_id"], f"{ew}/stimulus")
        if "feedback_audio_id" in ex:
            self.ref_audio(ex["feedback_audio_id"], f"{ew}/feedback_audio_id")
        if kind in FILL_TYPES and BLANK_RE.findall(ex["prompt"]) != ["___"]:
            rep.error(f"{ew}: {kind} exige exatamente uma lacuna ___ no prompt")
        if kind in CHOICE_TYPES:
            ids = self.unique_local(ex["options"], ew, "opção")
            texts = Counter(normalize_answer(o["text"]) for o in ex["options"])
            for t, n in texts.items():
                if n > 1:
                    rep.error(f"{ew}: opções com o mesmo texto ({t!r})")
            if ex["correct_option_id"] not in ids:
                rep.error(f"{ew}: correct_option_id {ex['correct_option_id']!r} não é uma opção")
        elif kind in TEXT_TYPES:
            accepted = [normalize_answer(a) for a in ex["accepted_answers"]]
            if normalize_answer(ex["model_answer"]) not in accepted:
                rep.error(f"{ew}: model_answer não está em accepted_answers (após normalização)")
            for t, n in Counter(accepted).items():
                if n > 1:
                    rep.warn(f"{ew}: accepted_answers repetidas após normalização ({t!r})")
        elif kind == "order_tokens":
            ids = self.unique_local(ex["tokens"], ew, "token")
            for oi, order in enumerate(ex["accepted_orders"]):
                if sorted(order) != sorted(ids):
                    rep.error(f"{ew}/accepted_orders/{oi}: precisa usar cada token exatamente uma vez")
        elif kind == "match_pairs":
            left = self.unique_local(ex["left"], ew, "left")
            right = self.unique_local(ex["right"], ew, "right")
            pl = [p["left_id"] for p in ex["pairs"]]
            pr = [p["right_id"] for p in ex["pairs"]]
            if len(left) != len(right) or sorted(pl) != sorted(left) or sorted(pr) != sorted(right):
                rep.error(f"{ew}: pairs precisa ser bijeção (cada left e cada right exatamente uma vez)")

    # -- Flashcards ------------------------------------------------------
    def flashcards(self) -> None:
        seen: dict[tuple[str, str], str] = {}
        for ci, card in enumerate(self.doc["cards"]):
            cw = f"cards/{ci}"
            self.nav(card["id"], cw)
            for side, lang in (("en", "en-US"), ("pt", "pt-BR")):
                aid = card[f"audio_{side}"]
                self.ref_audio(aid, f"{cw}/audio_{side}")
                entry = self.audio.get(aid)
                if entry is None:
                    continue
                if entry["lang"] != lang:
                    self.rep.error(f"{cw}: audio_{side} ({aid}) deveria ser {lang}")
                if entry["text"] != card[side]:
                    self.rep.error(f"{cw}: texto de audio_{side} ({aid}) difere da frase do cartão")
            if card["audio_en"] == card["audio_pt"]:
                self.rep.error(f"{cw}: audio_en e audio_pt não podem ser o mesmo item")
            key = (normalize_answer(card["en"]), normalize_answer(card["pt"]))
            if key in seen:
                self.rep.error(f"{cw}: cartão duplicado de {seen[key]}")
            seen[key] = card["id"]


# ---------------------------------------------------------------------------
# Regras com disco (draft / ready)


FORM_WORD = re.compile(r"^[A-Za-z][A-Za-z'’-]*$")


def joined_forms(text: str) -> list[str] | None:
    """Formas soltas lidas num só clipe ("eat, ate", "remember, remembered.").

    Acusa quando o texto, separado por vírgulas, tem duas ou mais partes e todas
    são uma palavra só. Frases com vírgula ("Yes, he does.") não entram.
    """
    parts = [p.strip().rstrip(".!?;:…").strip() for p in text.split(",")]
    if len(parts) < 2 or not all(FORM_WORD.match(p) for p in parts):
        return None
    return parts


def load_ga_instructions(paths: Paths) -> dict[str, dict]:
    if not paths.ga_instructions.is_file():
        return {}
    return json.loads(paths.ga_instructions.read_text(encoding="utf-8"))["instructions"]


def check_ga_instructions(doc: dict, paths: Paths, rep: Report) -> None:
    """Instruções fixas (docs/modules/GUIDED_AUDIO.md): ID `ins_*` e texto idênticos em todas as aulas."""
    fixed = load_ga_instructions(paths)
    by_text = {(e["text"], e["lang"]): k for k, e in fixed.items()}
    for aid, entry in doc["audio"].items():
        if aid.startswith("ins_"):
            want = fixed.get(aid)
            if want is None:
                rep.error(f"audio/{aid}: prefixo ins_ é reservado às instruções de {paths.ga_instructions.name}")
            elif any(entry.get(k) != want.get(k) for k in ("text", "lang", "voice", "pron")):
                rep.error(f"audio/{aid}: difere da instrução fixa em {paths.ga_instructions.name}")
        elif (entry["text"], entry["lang"]) in by_text:
            rep.warn(f"audio/{aid}: mesmo texto da instrução fixa {by_text[(entry['text'], entry['lang'])]}; use esse ID")


def check_source(doc: dict, paths: Paths, rep: Report) -> str | None:
    src = doc["source"]
    info = MODULES[doc["module"]]
    rel = src["file"]
    parts = rel.split("/")
    if parts[0] != info.source_dir:
        rep.error(f"source.file: {doc['module']} exige fonte em sources/{info.source_dir}/")
        return None
    if any(p in ("", ".", "..") or ":" in p for p in parts):
        rep.error(f"source.file: caminho inseguro {rel!r}")
        return None
    path = safe_relpath(paths.sources, rel) if paths.sources.is_dir() else None
    if path is None:
        rep.error(f"source.file: {rel!r} sai de sources/ ou é inválido")
        return None
    if not path.is_file():
        rep.error(f"source.file: sources/{rel} não existe")
        return None
    if src["sha256"] == ZERO_HASH:
        rep.error("source.sha256: hash ilustrativo de zeros (só para exemplos), não publicável")
        return None
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != src["sha256"]:
        rep.error(f"source.sha256 não confere com sources/{rel} (atual {actual})")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        rep.error(f"source.file: sources/{rel} não é texto UTF-8")
        return None
    if not text.strip():
        rep.error(f"source.file: sources/{rel} está vazio")
        return None
    return text


def check_images(doc: dict, pkg_dir: Path, rep: Report) -> None:
    from app.catalog import referenced_images

    refs = referenced_images(doc)
    for rel in sorted(refs):
        p = safe_relpath(pkg_dir, rel)
        if p is None or not p.is_file():
            rep.error(f"imagem {rel} referenciada mas ausente no pacote")
    img_dir = pkg_dir / "images"
    if img_dir.is_dir():
        for f in sorted(img_dir.iterdir()):
            if f"images/{f.name}" not in refs:
                rep.error(f"images/{f.name}: mídia órfã (não referenciada no JSON)")


def check_audio_dir(doc: dict, pkg_dir: Path, rep: Report) -> None:
    audio_dir = pkg_dir / "audio"
    if not audio_dir.is_dir():
        return
    for f in sorted(audio_dir.iterdir()):
        if not (f.is_file() and f.suffix == ".mp3" and f.stem in doc["audio"]):
            rep.error(f"audio/{f.name}: mídia órfã (fora do mapa audio)")


def english_texts(doc: dict, clf: textlang.Classifier) -> list[str]:
    """Textos em inglês do pacote (áudio en-US, frente EN, campos de exercício)."""
    out = [e["text"] for e in doc["audio"].values() if e["lang"] == "en-US"]
    out += [c["en"] for c in doc.get("cards", [])]
    candidates: list[str] = []
    for section in doc.get("sections", []):
        for ex in section["exercises"]:
            candidates += [ex["instruction"], ex["prompt"]]
            candidates += [(ex.get("stimulus") or {}).get("text", "")]
            for key in ("options", "tokens", "left", "right"):
                candidates += [o["text"] for o in ex.get(key, [])]
            candidates += [ex.get("model_answer", "")] + list(ex.get("accepted_answers", []))
    candidates += (doc.get("reference") or {}).get("examples", [])
    for text in candidates:
        if not text:
            continue
        kind = clf.classify(text)
        if kind == "en" or (kind == "?" and not any(textlang.has_pt_chars(w) for w in textlang.words(text))):
            out.append(text)
    return out


def word_covered(word: str, allowed: set[str]) -> bool:
    if any(f in allowed for f in textlang.candidate_forms(word)):
        return True
    if "-" in word:
        return all(word_covered(p, allowed) for p in word.split("-") if p)
    return False


def chapter_last_lesson(doc: dict, paths: Paths) -> int | None:
    """Última lição do capítulo da fonte (maior Lessons_XX-YY.txt na mesma pasta)."""
    rel = doc["source"]["file"]
    if not rel.startswith("books/") or textlang.lesson_numbers(rel.rsplit("/", 1)[-1]) is None:
        return None
    path = safe_relpath(paths.sources, rel) if paths.sources.is_dir() else None
    if path is None or not path.parent.is_dir():
        return None
    nums = [textlang.lesson_numbers(p.name) for p in path.parent.glob("Lessons_*.txt")]
    return max((n[1] for n in nums if n), default=None)


def check_vocabulary(doc: dict, source_text: str | None, paths: Paths, rep: Report) -> None:
    if not paths.lexicon.is_file():
        rep.error(f"{paths.lexicon.name} ausente: rode .\\.venv\\Scripts\\python.exe -m tools.build_lexicon")
        return
    lex = json.loads(paths.lexicon.read_text(encoding="utf-8"))
    lex_words = set(lex.get("words", []))
    stale = []
    for s in lex.get("sources", []):
        p = safe_relpath(paths.sources, s["file"]) if paths.sources.is_dir() else None
        if p is None or not p.is_file() or audio_index.file_sha256(p) != s["sha256"]:
            stale.append(s["file"])
    if stale:
        rep.warn(f"léxico desatualizado ({len(stale)} fonte(s) mudaram ou sumiram): rode tools.build_lexicon")
    cutoff = chapter_last_lesson(doc, paths)
    first = lex.get("first_lesson") or {}
    if cutoff is not None and first:
        # Regra do CLAUDE.md: só lições até o fim do capítulo alvo; palavras que o
        # livro só introduz depois contam como fora do léxico.
        lex_words = {w for w in lex_words if first.get(w, 0) <= cutoff}
    allowed = lex_words | (set(textlang.words(source_text)) if source_text else set())
    clf = textlang.classifier_for_lexicon(lex_words)
    oov = sorted(
        {w for t in english_texts(doc, clf) for w in textlang.words(t) if len(w) > 1 and not word_covered(w, allowed)}
    )
    rep.oov_words = oov
    if len(oov) > MAX_OOV_WORDS:
        rep.error(f"{len(oov)} palavras fora do léxico e da fonte (máx. {MAX_OOV_WORDS}): {', '.join(oov)}")
    elif oov:
        rep.warn(f"palavras fora do léxico e da fonte ({len(oov)}/{MAX_OOV_WORDS}): {', '.join(oov)}")


def check_ready(doc: dict, pkg_dir: Path, cfg: dict, rep: Report) -> None:
    index_path = pkg_dir / "audio_build.json"
    audio = doc["audio"]
    if not index_path.is_file():
        if audio:
            rep.error("audio_build.json ausente: gere os áudios (etapa 2) antes de --ready")
        return
    try:
        index = load_json_strict(index_path)
    except (UnicodeDecodeError, ValueError) as exc:
        rep.error(f"audio_build.json ilegível: {exc}")
        return
    if not isinstance(index, dict) or index.get("schema_version") != 1 or not isinstance(index.get("assets"), dict):
        rep.error("audio_build.json: esperado {schema_version: 1, assets: {...}}")
        return
    assets = index["assets"]
    for aid in sorted(set(assets) - set(audio)):
        rep.error(f"audio_build.json: asset {aid!r} fora do mapa audio (índice órfão)")
    enc = cfg["encoding"]
    voices = audio_index.resolve_voices(doc, cfg)
    for aid in sorted(audio):
        where = f"audio/{aid}.mp3"
        asset = assets.get(aid)
        if not isinstance(asset, dict):
            rep.error(f"{where}: sem entrada em audio_build.json")
            continue
        if asset.get("file") != f"audio/{aid}.mp3":
            rep.error(f"{where}: campo file deveria ser 'audio/{aid}.mp3'")
            continue
        path = pkg_dir / "audio" / f"{aid}.mp3"
        if not path.is_file():
            rep.error(f"{where}: arquivo ausente")
            continue
        if asset.get("input_sha256") != audio_index.input_sha256(audio[aid], cfg, voices[aid]):
            rep.error(f"{where}: texto/voz/pron/modelo mudaram desde a síntese (input_sha256 diferente); regenerar")
        if asset.get("file_sha256") != audio_index.file_sha256(path):
            rep.error(f"{where}: file_sha256 não confere com o arquivo")
        dur = asset.get("duration_ms")
        if not isinstance(dur, int) or isinstance(dur, bool) or dur <= 0:
            rep.error(f"{where}: duration_ms inválido")
            continue
        try:
            probe = audio_index.probe_mp3(path, cfg)
        except Exception as exc:  # noqa: BLE001
            rep.error(f"{where}: não decodifica ({exc})")
            continue
        if probe["codec"] != "mp3" or probe["channels"] != enc["channels"] or probe["sample_rate"] != enc["sample_rate"]:
            rep.error(
                f"{where}: encoding {probe['codec']}/{probe['channels']}ch/{probe['sample_rate']}Hz "
                f"≠ mp3/{enc['channels']}ch/{enc['sample_rate']}Hz"
            )
        if abs(probe["duration_ms"] - dur) > DURATION_TOLERANCE_MS:
            rep.error(f"{where}: duração real {probe['duration_ms']} ms ≠ índice {dur} ms")


# ---------------------------------------------------------------------------


def validate(
    target: Path,
    level: str = "draft",
    paths: Paths | None = None,
    expect_module: str | None = None,
    expect_id: str | None = None,
    check_source_hash: bool = True,
) -> Report:
    """Valida um pacote (pasta com content.json) ou, no nível structural, um arquivo JSON."""
    if level not in LEVELS:
        raise ValueError(f"nível inválido: {level}")
    paths = paths or Paths()
    target = Path(target)
    rep = Report(target=str(target), level=level)

    if target.is_dir():
        pkg_dir, content_path = target, target / "content.json"
        if expect_module is None and target.parent.name in MODULE_KEYS:
            expect_module, expect_id = target.parent.name, target.name
    else:
        pkg_dir, content_path = None, target
        if level != "structural":
            rep.error(f"--{level} exige a pasta do pacote (com content.json), não um arquivo")
            return rep
    if not content_path.is_file():
        rep.error(f"{content_path} não existe")
        return rep
    try:
        doc = load_json_strict(content_path)
    except (UnicodeDecodeError, ValueError) as exc:
        rep.error(f"content.json ilegível: {exc}")
        return rep
    errs = schema_errors(doc)
    if errs:
        rep.errors += [f"schema: {e}" for e in errs]
        return rep
    rep.content = doc
    if expect_module is not None and doc["module"] != expect_module:
        rep.error(f"module {doc['module']!r} ≠ pasta {expect_module!r}")
    if expect_id is not None and doc["id"] != expect_id:
        rep.error(f"id {doc['id']!r} ≠ pasta {expect_id!r}")

    cfg = audio_index.load_config(paths.audio_config)
    heteronyms = set(json.loads(paths.heteronyms.read_text(encoding="utf-8"))["words"])
    Semantics(doc, rep, cfg, heteronyms).run()
    if doc["module"] == "guided_audio":
        check_ga_instructions(doc, paths, rep)
    if level == "structural":
        return rep

    source_text = None
    if check_source_hash:
        source_text = check_source(doc, paths, rep)
    check_images(doc, pkg_dir, rep)
    check_audio_dir(doc, pkg_dir, rep)
    if check_source_hash:
        check_vocabulary(doc, source_text, paths, rep)
    if level == "ready":
        check_ready(doc, pkg_dir, cfg, rep)
    return rep


def print_report(rep: Report) -> None:
    print(f"Validando {rep.target} (--{rep.level})")
    for e in rep.errors:
        print(f"[ERRO] {e}")
    for w in rep.warnings:
        print(f"[AVISO] {w}")
    print(f"Resultado: {len(rep.errors)} erro(s), {len(rep.warnings)} aviso(s)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Valida pacotes de conteúdo do English Study Center")
    ap.add_argument("targets", nargs="+", type=Path, help="pasta do pacote (ou JSON, com --structural)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--structural", dest="level", action="store_const", const="structural")
    g.add_argument("--draft", dest="level", action="store_const", const="draft")
    g.add_argument("--ready", dest="level", action="store_const", const="ready")
    ap.set_defaults(level="draft")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    failed = 0
    for target in args.targets:
        rep = validate(target, args.level)
        print_report(rep)
        failed += not rep.ok
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
