"""PDF upload handling and text extraction utilities.

This module reads uploaded PDF files in memory using ``pypdf`` and returns
structured metadata and extracted text without modifying files on disk.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Any, Iterable

from pypdf import PdfReader


@dataclass
class ExtractedPaper:
    """Structured representation of an uploaded PDF research paper."""

    file_name: str
    file_size_bytes: int
    page_count: int = 0
    word_count: int = 0
    char_count: int = 0
    title: str = ""
    author: str = ""
    pages: list[str] = field(default_factory=list)
    full_text: str = ""
    extraction_status: str = "pending"
    error_message: str | None = None


def format_file_size(num_bytes: int) -> str:
    """Return a human-readable file size string."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _read_file_bytes(uploaded_file: Any) -> bytes:
    """Read raw bytes from a Streamlit UploadedFile or standard binary stream."""
    if hasattr(uploaded_file, "getvalue"):
        return uploaded_file.getvalue()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)
    return uploaded_file.read()


def _clean_metadata_value(value: Any) -> str:
    """Safely convert a PDF metadata field to a stripped string."""
    if value is None:
        return ""
    return str(value).strip()


def extract_text_from_pdf(file_bytes: bytes, file_name: str) -> ExtractedPaper:
    """Extract text and basic metadata from raw PDF bytes.

    Args:
        file_bytes: Raw binary content of the PDF file.
        file_name: Original filename for display and tracking.

    Returns:
        An ``ExtractedPaper`` object containing extracted text, counts, and status.
    """
    file_size = len(file_bytes)
    if file_size == 0:
        return ExtractedPaper(
            file_name=file_name,
            file_size_bytes=0,
            extraction_status="error",
            error_message="Uploaded file is empty (0 bytes).",
        )

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        metadata = reader.metadata or {}
        title = _clean_metadata_value(metadata.get("/Title"))
        author = _clean_metadata_value(metadata.get("/Author"))

        pages_text: list[str] = []
        for page in reader.pages:
            page_text = (page.extract_text() or "").strip()
            pages_text.append(page_text)

        full_text = "\n\n".join(text for text in pages_text if text)
        word_count = len(full_text.split()) if full_text else 0
        char_count = len(full_text)
        status = "success" if full_text.strip() else "empty_text"

        return ExtractedPaper(
            file_name=file_name,
            file_size_bytes=file_size,
            page_count=len(reader.pages),
            word_count=word_count,
            char_count=char_count,
            title=title,
            author=author,
            pages=pages_text,
            full_text=full_text,
            extraction_status=status,
            error_message=(
                "No selectable text could be extracted (the PDF may be scanned images)."
                if status == "empty_text"
                else None
            ),
        )
    except Exception as exc:
        return ExtractedPaper(
            file_name=file_name,
            file_size_bytes=file_size,
            extraction_status="error",
            error_message=f"Failed to read PDF: {exc}",
        )


def process_uploaded_pdfs(uploaded_files: Iterable[Any]) -> list[ExtractedPaper]:
    """Process multiple uploaded PDF files and extract text from each.

    Args:
        uploaded_files: Iterable of file objects from ``st.file_uploader``.

    Returns:
        List of ``ExtractedPaper`` results in upload order.
    """
    results: list[ExtractedPaper] = []
    for uploaded_file in uploaded_files:
        file_name = getattr(uploaded_file, "name", "unnamed.pdf")
        file_bytes = _read_file_bytes(uploaded_file)
        results.append(extract_text_from_pdf(file_bytes, file_name))
    return results
