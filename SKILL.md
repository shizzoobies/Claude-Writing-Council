---
name: writing-council
description: "Use this skill when the user wants a deep multi-perspective editorial pass on fiction, manuscript critique, chapter review, revision planning, or genre-specific feedback (romance heat calibration, KU optimization, AI-tell removal, continuity audit, comedy beats, trope tactics). Trigger on requests like 'review my manuscript,' 'edit this chapter,' 'is my book KU-ready,' 'does this sound AI-written,' 'check continuity across my series,' or any structured editorial feedback request on novels, novellas, or long-form fiction. Especially relevant for self-published authors targeting Kindle Unlimited. Do NOT use for short-form copy (blurbs, ad copy, social posts), those have separate single-purpose skills."
---

# Writing Council

A ten-persona editorial council that runs specialist passes over fiction manuscripts in parallel, peer-reviews anonymously and adversarially, then synthesizes a prioritized revision plan.

## When to invoke

Trigger when the user asks for:

- Manuscript or chapter review
- "Is this ready to publish?"
- Genre-specific editorial feedback (heat, comedy, trope work)
- KU optimization or page-read analysis
- AI-tell detection and removal
- Continuity audit across a series
- A second opinion they can argue with

Do not trigger for: blurbs, ad copy, query letters, synopses, or non-fiction. Those need different specialists.

## How to invoke

The user should provide:

1. The manuscript or chapter (file or pasted text)
2. The genre, one of: `why-choose-paranormal`, `sports-romance`, `contemporary-romance`, `epic-fantasy`, or `other` (with a description)
3. Optionally: which personas to skip, series context, or a specific question

If any of these are missing, ask once and proceed. Do not block on perfect inputs.

## Pipeline

Run `council/engine.py` with the input. The engine handles:

1. **Chunking**, splits manuscript by chapter (or scene if no chapters)
2. **Stage 1 Draft**, runs 9 specialist personas in parallel against each chunk
3. **Stage 2 Review**, each persona receives the others' notes anonymized as Member A through I, ranks them, and pushes back on weak claims
4. **Stage 3 Synthesize**, the Showrunner reads everything and produces the revision document

Continuity Auditor maintains a running state file across chunks.

## Output format

A markdown revision document:

- Top: Showrunner summary, top 5 priorities, surfaced disagreements
- Body: chapter-by-chapter notes grouped by persona with severity tags (🔴 🟡 🟢)
- Bottom: continuity ledger (characters, timeline, established facts)

Save the document to the output folder and present it to the user. Do not paste the entire revision document inline in chat, it will be long. Summarize the top 5 priorities in chat and link the file.

## Locked rules

These are non-negotiable and override any persona recommendation:

- No em dashes in any output. The user has banned them across all writing.
- The Humanizer never recommends adding em dashes, tricolons for rhythm, or "It wasn't X, it was Y" structures.
- No persona overrides the Developmental Editor's scene protection.
- No persona pushes Heat Editor past the contractual ceiling of the named subgenre without flagging it explicitly as a market-risk note.

## Files in this skill

- `council/engine.py`, orchestrator
- `council/stages.py`, draft, review, synthesize logic
- `council/personas.py`, persona loader
- `personas/*.md`, the ten persona definitions
- `prompts/*.txt`, stage prompt templates
- `personas/_registry.yaml`, genre-to-calibration mapping
