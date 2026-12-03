"""Paper comparison and benchmarking module.

Builds factual comparison tables from extracted PDF metadata and structural
inspection results. Placeholder columns for AI-evaluated criteria explicitly
report that an LLM backend is not connected yet rather than fabricating data.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from analyzer import STANDARD_SECTIONS, PaperAnalysis, analyze_paper
from pdf_processor import ExtractedPaper, format_file_size


@dataclass
class BenchmarkComparison:
    """Container for multi-paper comparison outputs."""

    summary_table: pd.DataFrame
    section_matrix: pd.DataFrame
    ai_benchmark_configured: bool = False
    status_note: str = (
        "Showing factual document metrics and detected sections only. "
        "Qualitative benchmark dimensions (e.g., methodology rigor, dataset "
        "coverage, novelty) require connecting an LLM analysis backend."
    )


def build_summary_table(
    papers: list[ExtractedPaper],
    analyses: dict[str, PaperAnalysis],
) -> pd.DataFrame:
    """Create a comparison DataFrame of factual PDF metrics across papers."""
    rows: list[dict[str, object]] = []
    for paper in papers:
        analysis = analyses.get(paper.file_name) or analyze_paper(paper)
        avg_words = (
            round(paper.word_count / paper.page_count)
            if paper.page_count > 0
            else 0
        )
        rows.append(
            {
                "File Name": paper.file_name,
                "PDF Title": paper.title if paper.title else "—",
                "Pages": paper.page_count,
                "Words": paper.word_count,
                "Avg Words/Page": avg_words,
                "File Size": format_file_size(paper.file_size_bytes),
                "Detected Sections": (
                    ", ".join(analysis.detected_sections)
                    if analysis.detected_sections
                    else "None detected"
                ),
                "Extraction": paper.extraction_status,
                "AI Benchmark": "Not evaluated",
            }
        )
    return pd.DataFrame(rows)


def build_section_matrix(
    papers: list[ExtractedPaper],
    analyses: dict[str, PaperAnalysis],
) -> pd.DataFrame:
    """Create a matrix showing which standard academic sections appear in each PDF."""
    section_names = [label for label, _ in STANDARD_SECTIONS]
    rows: list[dict[str, str]] = []

    for paper in papers:
        analysis = analyses.get(paper.file_name) or analyze_paper(paper)
        row: dict[str, str] = {"File Name": paper.file_name}
        detected_set = set(analysis.detected_sections)
        for section in section_names:
            row[section] = "Detected" if section in detected_set else "—"
        rows.append(row)

    return pd.DataFrame(rows)


def compare_papers(
    papers: list[ExtractedPaper],
    analyses: dict[str, PaperAnalysis] | None = None,
) -> BenchmarkComparison:
    """Compare two or more extracted papers side by side."""
    resolved_analyses = dict(analyses or {})
    for paper in papers:
        if paper.file_name not in resolved_analyses:
            resolved_analyses[paper.file_name] = analyze_paper(paper)

    summary_table = build_summary_table(papers, resolved_analyses)
    section_matrix = build_section_matrix(papers, resolved_analyses)

    return BenchmarkComparison(
        summary_table=summary_table,
        section_matrix=section_matrix,
        ai_benchmark_configured=False,
    )
