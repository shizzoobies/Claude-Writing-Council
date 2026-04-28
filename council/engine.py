"""Top-level orchestrator: ingest, run all stages, write output."""
import asyncio
from pathlib import Path
from typing import Optional

from .client import CouncilClient
from .config import CouncilConfig, COUNCIL_PERSONAS, SYNTHESIZER
from .ingest import read_manuscript, split_into_chapters, warn_oversize_chapters
from .personas import load_personas
from .stages import (
    ChapterDeliberation,
    run_draft_stage,
    run_review_stage,
    run_synthesis_stage,
)


async def run_council(
    manuscript_path: Path,
    config: CouncilConfig,
    api_key: Optional[str] = None,
) -> str:
    """Run the full pipeline against a manuscript and return the revision document."""
    text = read_manuscript(manuscript_path)
    chapters = split_into_chapters(text)
    warn_oversize_chapters(chapters, max_tokens=config.max_chapter_tokens)

    client = CouncilClient(api_key=api_key)
    active_keys = config.active_personas()
    personas = load_personas(active_keys, config.genre)
    showrunner = load_personas([SYNTHESIZER], config.genre)[SYNTHESIZER]

    deliberations: list[ChapterDeliberation] = []
    continuity_state: Optional[str] = None

    for chapter in chapters:
        print(f"[council] Stage 1 (draft), Chapter {chapter.index}")
        drafts = await run_draft_stage(
            client=client,
            chapter=chapter,
            personas=personas,
            series_context=config.series_context,
            continuity_state=continuity_state,
        )

        print(f"[council] Stage 2 (review), Chapter {chapter.index}")
        reviews, label_map = await run_review_stage(
            client=client,
            chapter=chapter,
            personas=personas,
            drafts=drafts,
            adversarial=config.adversarial_reviews,
        )

        deliberation = ChapterDeliberation(
            chapter=chapter,
            drafts=drafts,
            reviews=reviews,
            anonymization_map=label_map,
        )
        deliberations.append(deliberation)

        # Continuity Auditor's draft becomes the running state for the next chapter.
        if "continuity_auditor" in drafts:
            continuity_state = drafts["continuity_auditor"]

    print("[council] Stage 3 (synthesis)")
    revision_doc = await run_synthesis_stage(
        client=client,
        deliberations=deliberations,
        showrunner=showrunner,
        config=config,
        continuity_ledger=continuity_state or "",
    )

    if config.output_path:
        config.output_path.write_text(revision_doc, encoding="utf-8")
        print(f"[council] Wrote {config.output_path}")

    return revision_doc


def run_council_sync(*args, **kwargs) -> str:
    """Synchronous wrapper for CLI use."""
    return asyncio.run(run_council(*args, **kwargs))
