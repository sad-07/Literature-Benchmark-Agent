# Literature Benchmark Agent

A modular, dark-themed Streamlit application for uploading research paper PDFs, extracting their text and structure, comparing document metrics side by side, and searching across loaded papers.

> **Note on Analysis Results:** This initial foundation performs real PDF text extraction, metadata parsing, section-heading detection, and keyword matching. It does **not** fabricate synthetic summaries, scores, or AI answers—LLM-powered synthesis fields remain explicitly unconfigured until you connect a model provider in `analyzer.py`.

## Project Structure

```text
literature_benchmark_agent/
├── .streamlit/
│   └── config.toml      # Dark theme configuration for Streamlit
├── app.py               # Main Streamlit dashboard and navigation
├── pdf_processor.py     # Multiple PDF upload and text extraction via pypdf
├── analyzer.py          # Deterministic paper inspection & LLM integration hooks
├── benchmark.py         # Side-by-side paper comparison tables
├── requirements.txt     # Python dependencies
└── README.md            # Project documentation
```

## Features

- **Dark-Themed Dashboard**: Clean slate/obsidian UI with KPI cards and document inventory tables.
- **Four Navigation Views**:
  - `Dashboard`: Live overview of uploaded papers, page/word totals, and abstract/section inspection.
  - `Upload Papers`: Multi-PDF uploader with in-memory text extraction, metadata display, and raw text preview.
  - `Benchmark Analysis`: Side-by-side factual comparison of uploaded papers (pages, words, average words/page, detected sections, and section coverage matrix).
  - `Research Assistant`: Chat interface that performs transparent verbatim keyword search across extracted PDFs until an LLM provider is connected.

## Setup & Installation

1. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the Streamlit app:

   ```bash
   streamlit run app.py
   ```

## Extending with an LLM Provider

To add AI-powered paper summarization, methodology extraction, or conversational Q&A:

1. Add your preferred SDK (e.g., `google-genai`, `openai`, or `anthropic`) to `requirements.txt`.
2. Update `analyze_paper()` in `analyzer.py` to populate `ai_summary`, `research_objective`, `methodology`, `datasets_used`, `key_findings`, and `limitations` on `PaperAnalysis`.
3. Update `benchmark.py` and the `Research Assistant` handler in `app.py` to surface those fields.
