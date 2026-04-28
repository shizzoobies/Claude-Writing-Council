# The Council, Writing Edition

A Claude-powered editorial council that runs ten specialist personas across your manuscript in parallel, lets them critique each other anonymously and adversarially, then synthesizes a prioritized revision plan.

Built for authors who publish into Kindle Unlimited and need editorial coverage that traditional copyeditors do not provide: heat calibration, AI-tell removal, KU page-read economics, trope tactics, and continuity across series.

## Why this exists

Single-pass AI feedback on a manuscript collapses into mush. Every model wants to praise, then offer the same three notes about "show don't tell." This tool fixes that with three structural moves:

1. **Specialist lenses, not generalist editors.** Each persona has a narrow remit and explicit "would never recommend" boundaries.
2. **Anonymous adversarial peer review.** Personas read each other's notes blind and push back. The Heat Editor is allowed to tell the Reader Advocate they are wrong.
3. **A Showrunner who synthesizes, not averages.** Disagreements are surfaced, not smoothed over. You get the call and the reasoning.

## The council

| # | Persona | Lens |
|---|---------|------|
| 1 | Developmental Editor | Structure, pacing, arcs |
| 2 | Line Editor | Prose texture, voice preservation |
| 3 | Continuity Auditor | Names, timeline, lore, series callbacks |
| 4 | Heat Editor | Romance heat calibration, intimacy choreography |
| 5 | Comedy Editor | Banter, beat structure, callback mechanics |
| 6 | Humanizer | AI-tell removal tuned for KDP scrutiny |
| 7 | KU Optimizer | Page-read economics, swipe rhythm, read-through |
| 8 | Reader Advocate | One-star prevention, promise-keeping |
| 9 | Trope Tactician | Trope leverage and subversion |
| 10 | Showrunner | Synthesis, prioritization, final call |

## Modes

```bash
council write manuscript.docx --genre why-choose-paranormal
council write manuscript.docx --genre sports-romance
council write manuscript.docx --genre epic-fantasy
```

Genre flag changes calibration, not the roster. Heat Editor reads a why-choose chapter very differently than a sports romance chapter.

## Pipeline

```
Stage 1: DRAFT       (parallel, per-chapter, 9 personas)
            ↓
Stage 2: REVIEW      (anonymous + adversarial, 9 personas)
            ↓
Stage 3: SYNTHESIZE  (Showrunner produces revision doc)
```

Continuity Auditor is special: it builds a running state file (character bible, timeline, established facts) and checks each chapter against it.

## Output

A revision document grouped by chapter, with severity tags:

- 🔴 must fix (story-breaking, continuity error, AI-tell, KU dealbreaker)
- 🟡 should fix (craft-level improvement)
- 🟢 nice to have (polish)

Top of document: Showrunner summary with the five highest-leverage revisions and the disagreements worth knowing about.

## Install

```bash
git clone https://github.com/yourusername/the-council
cd the-council
pip install -e .
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

```bash
# Full manuscript
council write manuscript.docx --genre why-choose-paranormal --out revisions.md

# Single chapter, targeted personas
council write chapter12.md --personas heat,humanizer,continuity

# Skip a persona you've already passed
council write manuscript.docx --genre sports-romance --skip heat

# JSON output for piping
council write manuscript.docx --genre epic-fantasy --json > notes.json
```

## As a Claude Skill

Drop the `SKILL.md` and the `personas/`, `prompts/`, and `council/` folders into your skills directory. Claude will invoke the council when you ask for a multi-perspective manuscript review in chat.

## Locked rules

- No em dashes anywhere in output. Ever.
- No persona is allowed to recommend cutting a scene that the Developmental Editor explicitly protected.
- No persona is allowed to push the Heat Editor past the contractual ceiling of the named subgenre.
- Humanizer's job is removing AI tells, not adding them. It will never recommend em dashes, tricolons added for rhythm, or "It wasn't X, it was Y" structures.

## License

MIT for the framework code. Persona prompts are CC-BY-SA so improvements can flow back.
