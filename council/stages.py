"""Three-stage pipeline: draft, anonymous adversarial review, synthesis."""
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .client import CouncilClient, CallResult
from .config import CouncilConfig, repo_root
from .personas import Persona


def _load_prompt(name: str) -> str:
    return (repo_root() / "prompts" / name).read_text()


@dataclass
class Chapter:
    """A manuscript chunk."""

    index: int
    title: str
    text: str


@dataclass
class ChapterDeliberation:
    """All council activity for a single chapter."""

    chapter: Chapter
    drafts: dict[str, str] = field(default_factory=dict)
    reviews: dict[str, str] = field(default_factory=dict)
    anonymization_map: dict[str, str] = field(default_factory=dict)


# ---------- Stage 1: Draft ----------

async def run_draft_stage(
    client: CouncilClient,
    chapter: Chapter,
    personas: dict[str, Persona],
    series_context: Optional[str],
    continuity_state: Optional[str],
) -> dict[str, str]:
    """Each persona drafts notes on the chapter in parallel."""
    template = _load_prompt("draft.txt")
    jobs = []
    for key, persona in personas.items():
        # Continuity state is heavy and only the Continuity Auditor needs it
        # in detail. Other personas get a one-line gesture so the prompt slot
        # is non-empty without dumping the full ledger into every call.
        if key == "continuity_auditor":
            ctx = continuity_state or "(no prior state, this is chapter 1)"
        else:
            ctx = (
                "(continuity state is maintained by the Continuity Auditor; "
                "you do not need it for your specialist lens)"
            )
        user_prompt = template.format(
            chapter_index=chapter.index,
            chapter_title=chapter.title or f"Chapter {chapter.index}",
            chapter_text=chapter.text,
            series_context=series_context or "(none provided)",
            continuity_state=ctx,
        )
        jobs.append((key, persona.system_prompt(), user_prompt))

    results = await client.fan_out_drafts(jobs)
    failures = [r for r in results if r.error]
    if failures:
        for r in failures:
            print(
                f"[council] WARNING: persona {r.persona_key} dropped "
                f"after {r.attempts} attempt(s): {r.error}"
            )
    return {r.persona_key: r.text for r in results if not r.error}


# ---------- Stage 2: Anonymous Adversarial Review ----------

def _anonymize_drafts(drafts: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Map persona keys to anonymized labels (Member A, B, C...) for blind review."""
    keys = list(drafts.keys())
    random.shuffle(keys)
    label_to_key = {}
    anonymized = {}
    for i, key in enumerate(keys):
        label = f"Member {chr(ord('A') + i)}"
        label_to_key[label] = key
        anonymized[label] = drafts[key]
    return anonymized, label_to_key


async def run_review_stage(
    client: CouncilClient,
    chapter: Chapter,
    personas: dict[str, Persona],
    drafts: dict[str, str],
    adversarial: bool,
) -> tuple[dict[str, str], dict[str, str]]:
    """Each persona reviews the others' drafts blind. Adversarial mode allowed."""
    anonymized, label_map = _anonymize_drafts(drafts)
    template = _load_prompt("review.txt")

    jobs = []
    for key, persona in personas.items():
        # A persona never reviews their own draft.
        own_label = next(
            (label for label, k in label_map.items() if k == key), None
        )
        peer_drafts = {
            label: text for label, text in anonymized.items() if label != own_label
        }
        peer_block = "\n\n".join(
            f"### {label}\n\n{text}" for label, text in peer_drafts.items()
        )
        user_prompt = template.format(
            chapter_index=chapter.index,
            chapter_title=chapter.title or f"Chapter {chapter.index}",
            peer_drafts=peer_block,
            adversarial_clause=(
                "Be adversarial. Push back hard on weak claims. If another member "
                "is wrong about your domain, say so directly with reasoning."
                if adversarial
                else "Be collegial. Note disagreements but stay respectful."
            ),
        )
        jobs.append((key, persona.system_prompt(), user_prompt))

    results = await client.fan_out_reviews(jobs)
    failures = [r for r in results if r.error]
    if failures:
        for r in failures:
            print(
                f"[council] WARNING: review by {r.persona_key} dropped "
                f"after {r.attempts} attempt(s): {r.error}"
            )
    reviews = {r.persona_key: r.text for r in results if not r.error}
    return reviews, label_map


# ---------- Stage 3: Synthesis ----------

async def run_synthesis_stage(
    client: CouncilClient,
    deliberations: list[ChapterDeliberation],
    showrunner: Persona,
    config: CouncilConfig,
    continuity_ledger: str,
) -> str:
    """Showrunner synthesizes everything into a revision document."""
    template = _load_prompt("synthesize.txt")

    chapter_blocks = []
    for d in deliberations:
        drafts_text = "\n\n".join(
            f"#### {key.replace('_', ' ').title()}\n\n{text}"
            for key, text in d.drafts.items()
        )
        reviews_text = "\n\n".join(
            f"#### {key.replace('_', ' ').title()} (review)\n\n{text}"
            for key, text in d.reviews.items()
        )
        chapter_blocks.append(
            f"## Chapter {d.chapter.index}: {d.chapter.title}\n\n"
            f"### Specialist drafts\n\n{drafts_text}\n\n"
            f"### Peer reviews\n\n{reviews_text}"
        )

    user_prompt = template.format(
        genre=config.genre,
        chapter_count=len(deliberations),
        chapter_blocks="\n\n---\n\n".join(chapter_blocks),
        continuity_ledger=continuity_ledger or "(none assembled)",
    )

    result = await client.synthesize(
        system=showrunner.system_prompt(),
        user=user_prompt,
        max_tokens=12000,
    )
    return result.text
