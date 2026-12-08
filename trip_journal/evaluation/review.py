# ADDED [PROMPT #50]: U6 manual review sheets (US-24, BR-M1..M3, D-7; step 10).
"""Review sheets for the team's manual check of the demo journals.

The script only proposes candidate facts (stop names, times, ratings); people decide whether
each one is correct or invented (FR-11.4).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from trip_journal.domain.grounding import CITATION_RE, extract_citations, split_sentences
from trip_journal.evaluation.scoring import JournalDayOutcome, normalize

FactKind = Literal["stop name", "time", "rating"]

# BR-M2: who reviews which day (day number) of which trip.
REVIEWERS: Final[Mapping[str, Mapping[int, str]]] = {
    "kyoto-2026-04": {1: "Edwin Chen", 2: "Edwin Chen", 3: "Edwin Chen"},
    "taipei-2026-10": {1: "Ivan Huang", 2: "Ivan Huang", 3: "Zarif Karim", 4: "Zarif Karim"},
}

_TIME_RE = re.compile(
    r"\b(?:[01]?\d|2[0-3]):[0-5]\d(?:\s?[ap]\.?m\.?)?\b|\b(?:1[0-2]|0?[1-9])\s?[ap]\.?m\.?\b",
    re.IGNORECASE,
)
_RATING_RE = re.compile(
    r"\b\d{1,2}(?:\.\d)?\s?/\s?(?:5|10)\b|\b\d\s?(?:out of|of)\s?(?:5|10)\b|\b\d\s?stars?\b"
    r"|\brated\s\d{1,2}\b(?!\s?/)|\d\s?分",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Fact:
    kind: FactKind
    value: str


def find_facts(sentence: str, stop_names: Sequence[str]) -> list[Fact]:
    """Candidate stop names, clock times and scores in one sentence (citation tags ignored)."""
    text = CITATION_RE.sub(" ", sentence)
    folded = normalize(text)
    # CHANGED [PROMPT #52]: one row per name, even when two stops share it (B&T finding 5).
    names = dict.fromkeys(name for name in stop_names if name)
    facts = [Fact("stop name", name) for name in names if normalize(name) in folded]
    facts += [Fact("time", m.group(0)) for m in _TIME_RE.finditer(text)]
    facts += [Fact("rating", m.group(0)) for m in _RATING_RE.finditer(text)]
    return facts


# ADDED [PROMPT #52]: the sentence without its citation tags and the space they leave (finding 5).
_SPACE_BEFORE_MARK = re.compile(r"\s+([.,;:!?])")
_CITATION_RUN = re.compile(rf"(?:\s*,?\s*(?:{CITATION_RE.pattern}))+")


def without_citations(sentence: str) -> str:
    text = _CITATION_RUN.sub("", sentence)
    return _SPACE_BEFORE_MARK.sub(r"\1", re.sub(r"[ \t]+", " ", text)).strip()


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def review_sheet(
    trip_id: str,
    title: str,
    days: Sequence[JournalDayOutcome],
    stop_names: Sequence[str],
    run_label: str,
) -> str:
    """Markdown sheet (domain-entities §5) for one trip and one full run."""
    reviewers = REVIEWERS.get(trip_id, {})
    lines = [
        f"# Manual review: {title} (`{trip_id}`)",
        "",
        f"Run: {run_label}. Check every stop name, time and rating in the journals against the "
        "cited records (use the citation panels in the app). Write `correct` or `invented` in "
        "the Verdict column, add anything the table missed under *Other invented facts*, and "
        "fill your row of the summary. Target: 0 invented (US-24).",
        "",
        "## Summary",
        "",
        "| Day | Reviewer | Facts checked | Invented |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {d.day_number} ({d.day}) | {reviewers.get(d.day_number, '')} |  |  |" for d in days
    ]
    for d in days:
        lines += [
            "",
            f"## Day {d.day_number} ({d.day}) - reviewer: {reviewers.get(d.day_number, '')}",
            "",
        ]
        if d.state != "done":
            lines.append(f"Journal not generated ({d.error_code or d.state}); nothing to review.")
            continue
        lines += ["### Journal", ""]
        lines += [f"> {_cell(p)}" for p in d.paragraphs if p.strip()]
        lines += [
            "",
            "### Facts",
            "",
            "| # | Fact | Kind | Sentence | Cited records | Verdict | Comment |",
            "|---|---|---|---|---|---|---|",
        ]
        number = 0
        for paragraph in d.paragraphs:
            for sentence in split_sentences(paragraph):
                cites = ", ".join(str(c) for c in extract_citations(sentence)) or "none"
                for fact in find_facts(sentence, stop_names):
                    number += 1
                    lines.append(
                        f"| {number} | {_cell(fact.value)} | {fact.kind} | "
                        f"{_cell(without_citations(sentence))} | {cites} |  |  |"
                    )
        if number == 0:
            lines.append("| - | (no stop name, time or rating found) |  |  |  |  |  |")
        lines += ["", "### Other invented facts", "", "- (none yet)"]
    return "\n".join(lines) + "\n"


def write_review_sheet(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path
