"""Research paper analysis module.

Provides deterministic structural inspection of extracted PDF text and a clean
interface for connecting an LLM-based analysis backend later. This module never
generates fake summaries, scores, or synthetic findings.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from pdf_processor import ExtractedPaper

STANDARD_SECTIONS: tuple[tuple[str, str], ...] = (
    ("Abstract", r"abstract"),
    ("Introduction", r"introduction"),
    ("Related Work", r"(?:related\s+work|literature\s+review|background)"),
    ("Methodology", r"(?:method(?:s|ology)?|approach|proposed\s+(?:method|framework|system))"),
    ("Experiments", r"(?:experiment(?:s|al\s+setup)?|evaluation|implementation)"),
    ("Results", r"(?:results(?:\s+and\s+discussion)?|findings)"),
    ("Discussion", r"discussion"),
    ("Conclusion", r"(?:conclusion(?:s)?(?:\s+and\s+future\s+work)?|summary)"),
    ("References", r"(?:references|bibliography)"),
)


@dataclass
class PaperAnalysis:
    """Analysis record for a single research paper.

    AI-generated fields remain ``None`` until an LLM backend is connected.
    """

    file_name: str
    detected_sections: list[str] = field(default_factory=list)
    abstract_excerpt: str | None = None
    ai_analysis_status: str = "not_configured"
    ai_summary: str | None = None
    research_objective: str | None = None
    methodology: str | None = None
    datasets_used: str | None = None
    key_findings: str | None = None
    limitations: str | None = None
    status_message: str = (
        "AI/LLM analysis backend is not configured yet. "
        "Only deterministic text inspection is shown."
    )


def detect_sections(text: str) -> list[str]:
    """Identify standard academic section headings present in extracted text."""
    if not text or not text.strip():
        return []

    found: list[str] = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for section_label, pattern in STANDARD_SECTIONS:
        heading_regex = re.compile(
            rf"^(?:(?:\d+(?:\.\d+)*|[IVX]+)\.?\s+)?{pattern}\b[:\s]*$",
            re.IGNORECASE,
        )
        if any(heading_regex.match(line) for line in lines):
            found.append(section_label)

    return found


def extract_abstract_excerpt(text: str, max_chars: int = 1200) -> str | None:
    """Extract the abstract section verbatim if an Abstract heading is detected."""
    if not text or not text.strip():
        return None

    abstract_match = re.search(
        r"(?:^|\n)\s*abstract\s*[:\n]\s*(.+?)(?=\n\s*(?:(?:\d+\.?\s+)?introduction|keywords|index\s+terms)\b|\Z)",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not abstract_match:
        return None

    excerpt = " ".join(abstract_match.group(1).split())
    if not excerpt:
        return None
    if len(excerpt) > max_chars:
        return excerpt[:max_chars].rstrip() + "..."
    return excerpt


def analyze_paper(paper: ExtractedPaper) -> PaperAnalysis:
    """Inspect a processed paper and return a structured ``PaperAnalysis``.

    Currently performs deterministic section and abstract detection only.
    Connect an LLM provider here to populate ``ai_summary``, ``methodology``,
    ``key_findings``, and ``limitations``.
    """
    if paper.extraction_status != "success" or not paper.full_text.strip():
        return PaperAnalysis(
            file_name=paper.file_name,
            ai_analysis_status="unavailable",
            status_message=(
                paper.error_message
                or "Paper has no extracted text available to inspect."
            ),
        )

    detected = detect_sections(paper.full_text)
    abstract = extract_abstract_excerpt(paper.full_text)

    return PaperAnalysis(
        file_name=paper.file_name,
        detected_sections=detected,
        abstract_excerpt=abstract,
        ai_analysis_status="not_configured",
    )


def search_papers_text(
    papers: list[ExtractedPaper],
    query: str,
    max_matches_per_paper: int = 2,
    snippet_radius: int = 160,
) -> list[dict[str, str | int]]:
    """Find verbatim keyword matches across uploaded papers' extracted text.

    This helper only returns exact excerpts found in the uploaded PDFs and
    does not synthesize AI answers.
    """
    keywords = [
        word.lower()
        for word in re.findall(r"[A-Za-z0-9_-]{3,}", query)
    ]
    if not keywords:
        return []

    matches: list[dict[str, str | int]] = []
    for paper in papers:
        if paper.extraction_status != "success":
            continue

        paper_hits = 0
        for page_idx, page_text in enumerate(paper.pages, start=1):
            if not page_text:
                continue
            lower_text = page_text.lower()
            hit_pos = -1
            matched_term = ""
            for term in keywords:
                pos = lower_text.find(term)
                if pos != -1:
                    hit_pos = pos
                    matched_term = term
                    break

            if hit_pos != -1:
                start = max(0, hit_pos - snippet_radius)
                end = min(len(page_text), hit_pos + len(matched_term) + snippet_radius)
                snippet = " ".join(page_text[start:end].split())
                if start > 0:
                    snippet = "..." + snippet
                if end < len(page_text):
                    snippet = snippet + "..."

                matches.append(
                    {
                        "file_name": paper.file_name,
                        "page": page_idx,
                        "matched_term": matched_term,
                        "snippet": snippet,
                    }
                )
                paper_hits += 1
                if paper_hits >= max_matches_per_paper:
                    break

    return matches
