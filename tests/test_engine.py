"""Smoke tests that do not hit the API. Run with: python -m pytest tests/"""
from pathlib import Path

from council.config import CouncilConfig, COUNCIL_PERSONAS, SUPPORTED_GENRES
from council.ingest import split_into_chapters
from council.personas import load_personas


def test_all_personas_load():
    """Every named persona has a markdown file and loads cleanly."""
    personas = load_personas(list(COUNCIL_PERSONAS) + ["showrunner"], "epic-fantasy")
    assert len(personas) == 10
    for key, persona in personas.items():
        assert persona.body, f"{key} has empty body"
        body_lower = persona.body.lower()
        has_never_section = (
            "would never recommend" in body_lower
            or "would never do" in body_lower
        )
        assert has_never_section, f"{key} is missing its 'never' boundary section"


def test_genre_calibration_applies():
    """Genre flag injects calibration into the system prompt."""
    personas = load_personas(["heat_editor"], "why-choose-paranormal")
    prompt = personas["heat_editor"].system_prompt()
    assert "why-choose" in prompt.lower()


def test_chapter_split_basic():
    """Manuscript with chapter headings splits cleanly."""
    text = (
        "Chapter 1\n\nThe first paragraph.\n\n"
        "Chapter 2\n\nThe second chapter begins.\n\n"
        "Chapter 3\n\nThe third chapter."
    )
    chapters = split_into_chapters(text)
    assert len(chapters) == 3
    assert chapters[0].index == 1


def test_chapter_split_fallback():
    """Manuscript without chapter headings falls back to a single chunk."""
    text = "Just a single block of text without any chapter heading."
    chapters = split_into_chapters(text)
    assert len(chapters) == 1


def test_supported_genres():
    """All listed genres exist in the registry-aware config."""
    for genre in SUPPORTED_GENRES:
        config = CouncilConfig(genre=genre)
        assert config.genre == genre


def test_active_personas_respects_skip():
    config = CouncilConfig(genre="epic-fantasy", skip=["heat_editor", "comedy_editor"])
    active = config.active_personas()
    assert "heat_editor" not in active
    assert "comedy_editor" not in active
    assert "developmental_editor" in active
