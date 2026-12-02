"""Registro dos quatro módulos. As telas de estudo de cada um chegam nas etapas 3–6."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleInfo:
    key: str
    title: str
    subtitle: str
    description: str
    source_kind: str  # source.kind exigido pelo schema
    source_dir: str  # pasta de sources/ onde a fonte deve estar
    player_stage: int  # etapa do ROADMAP que entrega a tela de estudo


MODULES: dict[str, ModuleInfo] = {
    m.key: m
    for m in (
        ModuleInfo(
            "guided_audio",
            "Guided Audio",
            "Aula guiada por áudio",
            "Professor por áudio: ouvir, repetir, traduzir e transformar frases nas pausas.",
            "book_txt",
            "books",
            3,
        ),
        ModuleInfo(
            "interactive_practice",
            "Interactive Practice",
            "Exercícios por lição",
            "Exercícios variados de vocabulário, gramática, listening e reading com correção.",
            "book_txt",
            "books",
            4,
        ),
        ModuleInfo(
            "flashcards",
            "Flashcards",
            "Cartões bilíngues",
            "Frases EN ↔ PT com áudio nos dois lados e revisão espaçada (FSRS).",
            "anki_text",
            "anki",
            5,
        ),
        ModuleInfo(
            "grammar_lab",
            "Grammar Lab",
            "Gramática pela grade",
            "Exercícios por tópico da grade gramatical, na ordem da grade.",
            "grammar",
            "grammar",
            6,
        ),
    )
}

MODULE_KEYS: tuple[str, ...] = tuple(MODULES)
