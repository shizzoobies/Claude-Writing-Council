"""Configuration for the writing council."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Models. Drafts and reviews use Sonnet (cheap and fast); the Showrunner uses Opus.
# These are model aliases that resolve to the current latest versions; pin to
# specific dated snapshots if you want reproducibility.
DRAFT_MODEL = "claude-sonnet-4-5"
REVIEW_MODEL = "claude-sonnet-4-5"
SYNTHESIS_MODEL = "claude-opus-4-5"

# All personas in canonical order. Showrunner is excluded from drafts and reviews.
COUNCIL_PERSONAS = [
    "developmental_editor",
    "line_editor",
    "continuity_auditor",
    "heat_editor",
    "comedy_editor",
    "humanizer",
    "ku_optimizer",
    "reader_advocate",
    "trope_tactician",
]
SYNTHESIZER = "showrunner"

# Genre keys used to look up calibration in _registry.yaml.
SUPPORTED_GENRES = {
    "why-choose-paranormal",
    "sports-romance",
    "contemporary-romance",
    "epic-fantasy",
    "other",
}


@dataclass
class CouncilConfig:
    """Runtime config for a council session."""

    genre: str
    personas: list[str] = field(default_factory=lambda: list(COUNCIL_PERSONAS))
    skip: list[str] = field(default_factory=list)
    parallel: int = 9
    output_format: str = "markdown"
    output_path: Optional[Path] = None
    series_context: Optional[str] = None
    adversarial_reviews: bool = True
    max_chapter_tokens: int = 12000  # roughly 9000 words per chunk

    def active_personas(self) -> list[str]:
        return [p for p in self.personas if p not in self.skip]


def repo_root() -> Path:
    """Locate the directory containing personas/ and prompts/.

    Walks up from this file looking for a parent that has both directories
    as children. This works whether the package is run from a clone (siblings
    of the package), pip install -e . (same), or copied into a Claude Code
    skill directory (still siblings).
    """
    for parent in Path(__file__).resolve().parents:
        if (parent / "personas").is_dir() and (parent / "prompts").is_dir():
            return parent
    # Fallback to the original assumption if the search fails.
    return Path(__file__).resolve().parent.parent
