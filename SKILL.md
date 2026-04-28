---
name: writing-council
description: "Use this skill when the user wants a deep multi-perspective editorial pass on fiction, manuscript critique, chapter review, revision planning, or genre-specific feedback (romance heat calibration, KU optimization, AI-tell removal, continuity audit, comedy beats, trope tactics). Trigger on requests like 'review my manuscript,' 'edit this chapter,' 'is my book KU-ready,' 'does this sound AI-written,' 'check continuity across my series,' or any structured editorial feedback request on novels, novellas, or long-form fiction. Especially relevant for self-published authors targeting Kindle Unlimited. Do NOT use for short-form copy (blurbs, ad copy, social posts), those have separate single-purpose skills."
---

# Writing Council

A ten-persona editorial council that runs specialist passes over fiction manuscripts in parallel, peer-reviews anonymously and adversarially, then synthesizes a prioritized revision plan.

## Two ways to run

This skill has two execution modes. **Prefer Mode A** when running inside Claude Code.

### Mode A: Orchestrate via parallel Agent calls (preferred, no API key needed)

You (the Claude Code orchestrator) spawn parallel sub-agents, one per persona. No `ANTHROPIC_API_KEY` required. Uses the user's existing Claude Code session.

### Mode B: Python CLI fallback

If the user does not have Claude Code or asks for the standalone tool, point them at `council/cli.py`. That path requires `pip install -e .` plus `ANTHROPIC_API_KEY`. See `README.md` for the CLI usage. Do NOT default to this mode.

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

## What the user must provide

1. The manuscript or chapter (file path or pasted text)
2. The genre, one of: `why-choose-paranormal`, `sports-romance`, `contemporary-romance`, `epic-fantasy`, or `other` (with a short description)
3. Optional: which personas to skip, series context, a specific question

If any of these are missing, ask once and proceed. Do not block on perfect inputs.

---

## Mode A orchestration: step-by-step

You are the orchestrator. Follow these steps in order. Do NOT shell out to the Python CLI.

### Step 1: Ingest

Read the manuscript file using the appropriate tool (Read for `.md`/`.txt`; for `.docx` either ask the user to convert or use a small Python snippet via Bash with `python-docx`).

Split into chapters. Look for headings matching any of these regex patterns (case-insensitive, multiline):
- `^\s*chapter\s+\d+`
- `^\s*chapter\s+[ivxlcdm]+`
- `^\s*\d+\s*$`

If no headings match, treat the whole text as Chapter 1.

For each chapter, capture: `index`, `title` (first non-empty line), `text` (rest of the chunk).

If a chapter is over ~12,000 tokens (~48,000 characters), warn the user before proceeding — the persona calls may truncate. Either ask to split it manually or proceed at risk.

### Step 2: Load persona system prompts

The 9 specialist personas + the Showrunner live in `personas/*.md`. Read them once at the start of the run.

Genre calibration: read `personas/_registry.yaml`. For the user's genre, look up any per-persona calibration strings. When you build a persona's system prompt, append:

```
## Genre calibration for this manuscript

<calibration string for that persona under that genre>
```

If no calibration exists for a (genre, persona) pair, use the persona body alone.

The 9 specialists (run in parallel for drafts and reviews):
- `developmental_editor` — structure, pacing, arcs
- `line_editor` — prose texture, voice preservation
- `continuity_auditor` — names, timeline, lore, series callbacks (special-cased; see below)
- `heat_editor` — romance heat calibration, intimacy choreography
- `comedy_editor` — banter, beat structure, callback mechanics
- `humanizer` — AI-tell removal tuned for KDP scrutiny
- `ku_optimizer` — page-read economics, swipe rhythm, read-through
- `reader_advocate` — one-star prevention, promise-keeping
- `trope_tactician` — trope leverage and subversion

The synthesizer (runs once at the end):
- `showrunner` — synthesis, prioritization, final call

### Step 3: Per-chapter draft fan-out (PARALLEL)

For each chapter, in chapter order:

Build 9 Agent calls — one per specialist persona — and send them in a **single message** so they execute in parallel. Each call:

- `description`: `"Draft notes: {persona_key}, Ch {n}"`
- `subagent_type`: `"oh-my-claudecode:executor"` if available, else `"general-purpose"`
- `model`: `"sonnet"`
- `prompt`: the contents of `prompts/draft.txt` with placeholders filled in:
  - `{chapter_index}` → chapter number
  - `{chapter_title}` → chapter title
  - `{chapter_text}` → full chapter text
  - `{series_context}` → user-provided series context, or `(none provided)`
  - `{continuity_state}` → for `continuity_auditor`, the running ledger from prior chapters; for everyone else, `(continuity state is maintained by the Continuity Auditor; you do not need it for your specialist lens)`

The persona system prompt should be embedded INTO the user prompt as a preamble, since sub-agents inherit the parent's system context, not arbitrary system messages. Format:

```
SYSTEM CONTEXT (your persona definition; treat as your operating instructions):

<persona body + genre calibration>

---

USER TASK:

<contents of prompts/draft.txt with placeholders filled>
```

Collect the 9 draft texts indexed by persona key. If any agent fails or returns empty, log the failure and continue without that persona's notes. Do not retry inside the orchestrator (the agent itself can retry).

### Step 4: Anonymous adversarial peer review (PARALLEL)

Anonymize the 9 drafts:
1. Shuffle the persona keys randomly
2. Assign labels Member A, Member B, ..., Member I (one letter per draft)
3. Keep the label-to-persona mapping internally; do not reveal it to the personas

For each persona, build the peer-drafts block: all OTHER members' notes formatted as `### Member X\n\n<their draft>\n\n`. The persona never sees their own draft labeled.

Spawn 9 parallel Agent calls in a single message:
- `description`: `"Review notes: {persona_key}, Ch {n}"`
- `subagent_type`: same as draft stage
- `model`: `"sonnet"`
- `prompt`: persona system context preamble + contents of `prompts/review.txt` with placeholders:
  - `{chapter_index}`, `{chapter_title}` as before
  - `{peer_drafts}` → the constructed peer block
  - `{adversarial_clause}` → use `"Be adversarial. Push back hard on weak claims. If another member is wrong about your domain, say so directly with reasoning."`

Collect the 9 reviews indexed by persona key.

### Step 5: Continuity state passes forward

Whichever draft was the `continuity_auditor`'s output becomes the `continuity_state` for the NEXT chapter's draft fan-out. The auditor builds a running character bible / timeline / fact ledger across the manuscript.

### Step 6: Synthesis (single Opus call)

After every chapter has been drafted and reviewed, spawn ONE final Agent call:
- `description`: `"Showrunner synthesis"`
- `subagent_type`: `"oh-my-claudecode:executor"` or `"general-purpose"`
- `model`: `"opus"`
- `prompt`: showrunner persona system context + contents of `prompts/synthesize.txt` with placeholders:
  - `{genre}` → genre flag
  - `{chapter_count}` → number of chapters processed
  - `{chapter_blocks}` → all chapters concatenated with `## Chapter N: title\n\n### Specialist drafts\n\n...\n\n### Peer reviews\n\n...` separated by `\n\n---\n\n`
  - `{continuity_ledger}` → the final continuity_state from the last chapter

The Showrunner returns the full revision document as markdown.

### Step 7: Save and present

Save the revision document to `<manuscript_basename>-revision.md` in the same directory as the manuscript (or wherever the user specifies). Tell the user the file path. **Do not paste the entire document inline in chat** — it will be long. Summarize the Showrunner's top 5 priorities in chat (3-5 lines) and link the file.

---

## Output format

The Showrunner produces:

- **Top-line verdict** — one paragraph
- **Top five priorities** — ranked, with severity 🔴/🟡, location, why-it-matters, what-to-do
- **Council disagreements worth knowing** — surfaced not smoothed
- **Per-chapter revision plan** — must fix / should fix / nice to have / working well
- **Continuity ledger** — characters, timeline, established facts
- **Author next steps** — sequenced action list

Severity tags throughout:
- 🔴 must fix (story-breaking, continuity error, AI-tell, KU dealbreaker)
- 🟡 should fix (craft-level improvement)
- 🟢 nice to have (polish)

## Locked rules

These are non-negotiable and override any persona recommendation:

- **No em dashes** anywhere in any output. The author has banned them across all writing.
- **The Humanizer never recommends** adding em dashes, tricolons for rhythm, or "It wasn't X, it was Y" structures.
- **No persona overrides the Developmental Editor's scene protection.** When the Dev Editor marks a scene load-bearing, no other persona may recommend cutting it.
- **No persona pushes the Heat Editor past the contractual ceiling** of the named subgenre without flagging it explicitly as a market-risk note.

## Files in this skill

- `personas/*.md` — the ten persona definitions (system prompts)
- `personas/_registry.yaml` — genre-to-calibration mapping
- `prompts/draft.txt` — Stage 1 user prompt template
- `prompts/review.txt` — Stage 2 user prompt template
- `prompts/synthesize.txt` — Stage 3 user prompt template (Showrunner)
- `examples/sample_chapter.md` — illustrative input
- `examples/sample_revision_output.md` — what the user gets back
- `council/` — Python CLI fallback (Mode B); not used by the orchestration path
- `README.md` — full project documentation including the CLI mode

## Quick orchestration recipe

For a single-chapter review (the most common case):

1. Read the chapter
2. Read all 10 persona files + `_registry.yaml`
3. Spawn 9 parallel Agent calls (draft stage)
4. Anonymize drafts; spawn 9 parallel Agent calls (review stage)
5. Spawn 1 Agent call (synthesis stage)
6. Save and summarize

Total: 19 sub-agent invocations, three sequential waves. For a full manuscript, multiply waves 3-4 by chapter count.

## Failure modes and recovery

- **Persona returns empty or errors:** continue without that persona; surface the omission in the final summary
- **Synthesis returns malformed markdown:** ask the Showrunner once to reformat; if it fails again, present what you have
- **Manuscript too large to process in one session:** suggest the user run chapter-by-chapter or split into 5-chapter batches
