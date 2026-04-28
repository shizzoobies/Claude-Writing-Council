"""Read a manuscript and split it into council-sized chunks."""
import re
from pathlib import Path

from .stages import Chapter

CHAPTER_PATTERNS = [
    re.compile(r"^\s*chapter\s+\d+", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*chapter\s+[ivxlcdm]+", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*\d+\s*$", re.MULTILINE),
]


def read_manuscript(path: Path) -> str:
    """Read .docx, .md, or .txt manuscript."""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError as e:
            raise ImportError(
                "python-docx is required to read .docx files. "
                "Install with: pip install python-docx"
            ) from e
        doc = Document(str(path))
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return path.read_text(encoding="utf-8")


def split_into_chapters(text: str) -> list[Chapter]:
    """Split a manuscript on chapter headings; fall back to a single chunk."""
    for pattern in CHAPTER_PATTERNS:
        matches = list(pattern.finditer(text))
        if len(matches) >= 2:
            chapters = []
            for i, m in enumerate(matches):
                start = m.start()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                chunk = text[start:end].strip()
                first_line, _, body = chunk.partition("\n")
                chapters.append(
                    Chapter(index=i + 1, title=first_line.strip(), text=body.strip())
                )
            return chapters

    # Single chunk fallback.
    return [Chapter(index=1, title="Manuscript", text=text.strip())]


# Rough chars-per-token heuristic for English prose. The council's default
# max_chapter_tokens of 12000 maps to about 48000 chars (~9000 words).
CHARS_PER_TOKEN = 4


def warn_oversize_chapters(
    chapters: list[Chapter], max_tokens: int = 12000
) -> list[tuple[int, int]]:
    """Print a warning for any chapter that likely exceeds the per-call limit.

    Returns a list of (chapter_index, estimated_tokens) for the offenders.
    The caller can decide whether to split further or accept the risk.
    """
    offenders: list[tuple[int, int]] = []
    for ch in chapters:
        est_tokens = len(ch.text) // CHARS_PER_TOKEN
        if est_tokens > max_tokens:
            offenders.append((ch.index, est_tokens))
            print(
                f"[council] WARNING: Chapter {ch.index} '{ch.title}' is "
                f"~{est_tokens} tokens, over the {max_tokens} per-call limit. "
                f"The persona call may truncate or fail. Consider splitting "
                f"the chapter or raising max_chapter_tokens in the config."
            )
    return offenders
