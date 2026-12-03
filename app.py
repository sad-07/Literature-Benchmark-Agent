"""Main Streamlit dashboard for the Literature Benchmark Agent."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from analyzer import PaperAnalysis, analyze_paper, search_papers_text
from benchmark import compare_papers
from pdf_processor import ExtractedPaper, format_file_size, process_uploaded_pdfs

NAV_ITEMS = (
    "Dashboard",
    "Upload Papers",
    "Benchmark Analysis",
    "Research Assistant",
)


def configure_page() -> None:
    """Configure Streamlit page settings and inject dark-theme styling."""
    st.set_page_config(
        page_title="Literature Benchmark Agent",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
            .stApp {
                background-color: #0B1120;
                color: #F3F4F6;
            }
            section[data-testid="stSidebar"] {
                background-color: #0F172A;
                border-right: 1px solid #1E293B;
            }
            .lba-header {
                padding: 0.25rem 0 1.25rem 0;
                border-bottom: 1px solid #1E293B;
                margin-bottom: 1.5rem;
            }
            .lba-title {
                font-size: 1.85rem;
                font-weight: 700;
                color: #F8FAFC;
                margin: 0;
                letter-spacing: -0.02em;
            }
            .lba-subtitle {
                font-size: 0.95rem;
                color: #94A3B8;
                margin-top: 0.35rem;
            }
            .lba-card {
                background-color: #111827;
                border: 1px solid #1F2937;
                border-radius: 12px;
                padding: 1.15rem 1.25rem;
                margin-bottom: 1rem;
            }
            .lba-metric-label {
                font-size: 0.8rem;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                color: #94A3B8;
                margin-bottom: 0.35rem;
            }
            .lba-metric-value {
                font-size: 1.65rem;
                font-weight: 700;
                color: #F8FAFC;
                line-height: 1.2;
            }
            .lba-metric-note {
                font-size: 0.8rem;
                color: #64748B;
                margin-top: 0.35rem;
            }
            .lba-badge {
                display: inline-block;
                padding: 0.2rem 0.6rem;
                border-radius: 9999px;
                font-size: 0.75rem;
                font-weight: 600;
                background-color: #1E293B;
                color: #93C5FD;
                border: 1px solid #334155;
            }
            .lba-badge-warn {
                background-color: #292014;
                color: #FCD34D;
                border: 1px solid #78350F;
            }
            .lba-sidebar-box {
                background-color: #111827;
                border: 1px solid #1E293B;
                border-radius: 10px;
                padding: 0.85rem 1rem;
                margin-top: 1rem;
                font-size: 0.85rem;
                color: #CBD5E1;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    """Initialize session state containers if they do not exist."""
    if "papers" not in st.session_state:
        st.session_state["papers"] = {}
    if "analyses" not in st.session_state:
        st.session_state["analyses"] = {}
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent dark-themed page header."""
    st.markdown(
        f"""
        <div class="lba-header">
            <h1 class="lba-title">{title}</h1>
            <div class="lba-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str, note: str) -> None:
    """Render a styled dark KPI card."""
    st.markdown(
        f"""
        <div class="lba-card">
            <div class="lba-metric-label">{label}</div>
            <div class="lba-metric-value">{value}</div>
            <div class="lba-metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> str:
    """Render sidebar navigation and current workspace summary."""
    with st.sidebar:
        st.markdown("### 📚 Literature Benchmark")
        st.caption("Research Paper Workspace")

        selected_page = st.radio(
            "Navigation",
            options=NAV_ITEMS,
            label_visibility="collapsed",
        )

        papers: dict[str, ExtractedPaper] = st.session_state["papers"]
        total_pages = sum(p.page_count for p in papers.values())
        total_words = sum(p.word_count for p in papers.values())

        st.markdown(
            f"""
            <div class="lba-sidebar-box">
                <div><strong>Loaded Papers:</strong> {len(papers)}</div>
                <div><strong>Total Pages:</strong> {total_pages}</div>
                <div><strong>Extracted Words:</strong> {total_words:,}</div>
                <div style="margin-top:0.5rem;">
                    <span class="lba-badge lba-badge-warn">LLM: Not Connected</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if papers:
            st.write("")
            if st.button("Clear Loaded Papers", use_container_width=True):
                st.session_state["papers"] = {}
                st.session_state["analyses"] = {}
                st.session_state["chat_history"] = []
                st.rerun()

    return selected_page


def render_dashboard_page() -> None:
    """Render the main overview dashboard using real session data only."""
    render_page_header(
        "Dashboard",
        "Real-time overview of uploaded research papers and extraction status.",
    )

    papers: dict[str, ExtractedPaper] = st.session_state["papers"]
    analyses: dict[str, PaperAnalysis] = st.session_state["analyses"]

    total_papers = len(papers)
    total_pages = sum(p.page_count for p in papers.values())
    total_words = sum(p.word_count for p in papers.values())
    ready_count = sum(1 for p in papers.values() if p.extraction_status == "success")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_metric_card("Uploaded Papers", str(total_papers), "PDFs in current session")
    with col2:
        render_metric_card("Text Extracted", str(ready_count), "Readable PDFs processed")
    with col3:
        render_metric_card("Total Pages", str(total_pages), "Across uploaded documents")
    with col4:
        render_metric_card("Total Words", f"{total_words:,}", "Extracted verbatim text")

    if not papers:
        st.markdown(
            """
            <div class="lba-card">
                <h3 style="margin-top:0; color:#F8FAFC;">No papers loaded yet</h3>
                <p style="color:#CBD5E1; margin-bottom:0.5rem;">
                    Start by opening <strong>Upload Papers</strong> in the sidebar to upload one or more PDF files.
                </p>
                <p style="color:#94A3B8; margin-bottom:0; font-size:0.9rem;">
                    This workspace displays strictly real data extracted from your uploaded documents
                    and never generates synthetic or placeholder analysis results.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.subheader("Document Inventory")
    inventory_rows = []
    for paper in papers.values():
        analysis = analyses.get(paper.file_name)
        sections_str = (
            ", ".join(analysis.detected_sections)
            if analysis and analysis.detected_sections
            else "None detected"
        )
        inventory_rows.append(
            {
                "File Name": paper.file_name,
                "PDF Title": paper.title or "—",
                "Author": paper.author or "—",
                "Pages": paper.page_count,
                "Words": paper.word_count,
                "Size": format_file_size(paper.file_size_bytes),
                "Status": paper.extraction_status,
                "Detected Sections": sections_str,
            }
        )

    st.dataframe(
        pd.DataFrame(inventory_rows),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Paper Inspection")
    selected_name = st.selectbox(
        "Select a paper to inspect",
        options=list(papers.keys()),
    )
    selected_paper = papers[selected_name]
    selected_analysis = analyses.get(selected_name)

    with st.container():
        st.info(
            selected_analysis.status_message
            if selected_analysis
            else "No structural analysis record found yet."
        )
        if selected_analysis and selected_analysis.abstract_excerpt:
            st.markdown("**Detected Abstract Excerpt**")
            st.write(selected_analysis.abstract_excerpt)
        elif selected_paper.extraction_status == "success":
            st.caption("No explicit 'Abstract' heading was detected in the extracted text.")
        elif selected_paper.error_message:
            st.warning(selected_paper.error_message)


def render_upload_page() -> None:
    """Render the multiple PDF upload and text extraction interface."""
    render_page_header(
        "Upload Papers",
        "Upload multiple research paper PDFs to extract text, metadata, and section structure.",
    )

    uploaded_files = st.file_uploader(
        "Select one or more PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="Files are processed in memory and stored in the current Streamlit session.",
    )

    if uploaded_files:
        st.caption(f"{len(uploaded_files)} file(s) staged for extraction.")
        if st.button("Extract Text & Add to Workspace", type="primary"):
            with st.spinner("Extracting text from uploaded PDFs..."):
                extracted_papers = process_uploaded_pdfs(uploaded_files)
                for paper in extracted_papers:
                    st.session_state["papers"][paper.file_name] = paper
                    st.session_state["analyses"][paper.file_name] = analyze_paper(paper)
            st.success(f"Processed {len(extracted_papers)} PDF file(s).")

    papers: dict[str, ExtractedPaper] = st.session_state["papers"]
    analyses: dict[str, PaperAnalysis] = st.session_state["analyses"]

    st.divider()
    st.subheader(f"Loaded Papers ({len(papers)})")

    if not papers:
        st.info("No PDFs have been processed yet. Upload files above and click 'Extract Text & Add to Workspace'.")
        return

    for file_name in list(papers.keys()):
        paper = papers[file_name]
        analysis = analyses.get(file_name)

        with st.expander(
            f"{paper.file_name} — {paper.page_count} pages | {paper.word_count:,} words | {paper.extraction_status}",
            expanded=False,
        ):
            meta_col1, meta_col2, meta_col3 = st.columns(3)
            meta_col1.metric("Pages", paper.page_count)
            meta_col2.metric("Words", f"{paper.word_count:,}")
            meta_col3.metric("File Size", format_file_size(paper.file_size_bytes))

            if paper.title:
                st.write(f"**PDF Title Metadata:** {paper.title}")
            if paper.author:
                st.write(f"**PDF Author Metadata:** {paper.author}")

            if paper.error_message:
                st.warning(paper.error_message)

            if analysis:
                sections_text = (
                    ", ".join(analysis.detected_sections)
                    if analysis.detected_sections
                    else "None detected"
                )
                st.write(f"**Detected Sections:** {sections_text}")
                st.caption(analysis.status_message)

            if paper.full_text:
                preview_limit = 3000
                preview = paper.full_text[:preview_limit]
                if len(paper.full_text) > preview_limit:
                    preview += "\n\n... [Preview truncated to first 3,000 characters]"
                st.text_area(
                    "Extracted Text Preview",
                    value=preview,
                    height=220,
                    key=f"preview_{paper.file_name}",
                    disabled=True,
                )

            if st.button("Remove Paper", key=f"remove_{paper.file_name}"):
                del st.session_state["papers"][file_name]
                st.session_state["analyses"].pop(file_name, None)
                st.rerun()


def render_benchmark_page() -> None:
    """Render side-by-side factual comparison across uploaded papers."""
    render_page_header(
        "Benchmark Analysis",
        "Compare extracted document metrics and structural coverage across uploaded papers.",
    )

    papers: dict[str, ExtractedPaper] = st.session_state["papers"]
    analyses: dict[str, PaperAnalysis] = st.session_state["analyses"]

    if len(papers) < 2:
        st.info(
            "Upload and process at least 2 PDF papers in 'Upload Papers' to run a side-by-side comparison."
        )
        return

    selected_names = st.multiselect(
        "Select papers to compare",
        options=list(papers.keys()),
        default=list(papers.keys()),
    )

    if len(selected_names) < 2:
        st.warning("Select at least 2 papers to display the comparison tables.")
        return

    selected_papers = [papers[name] for name in selected_names]
    comparison = compare_papers(selected_papers, analyses)

    st.info(comparison.status_note)

    st.subheader("Document Metrics Comparison")
    st.dataframe(
        comparison.summary_table,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Detected Section Coverage")
    st.dataframe(
        comparison.section_matrix,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Qualitative AI Benchmark Dimensions")
    st.markdown(
        """
        <div class="lba-card">
            <span class="lba-badge lba-badge-warn">Awaiting LLM Integration</span>
            <p style="color:#CBD5E1; margin-top:0.75rem; margin-bottom:0;">
                Qualitative criteria such as <strong>Methodology Comparison</strong>,
                <strong>Datasets &amp; Metrics</strong>, <strong>Key Contributions</strong>, and
                <strong>Reported Limitations</strong> will appear here once an AI provider is wired
                into <code>analyzer.py</code> and <code>benchmark.py</code>.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_assistant_page() -> None:
    """Render the Research Assistant interface without fabricating AI responses."""
    render_page_header(
        "Research Assistant",
        "Search verbatim passages across uploaded papers or prepare LLM-backed Q&A.",
    )

    papers: dict[str, ExtractedPaper] = st.session_state["papers"]
    st.info(
        f"Loaded papers in context: {len(papers)}. "
        "No LLM provider is connected yet—queries below run a direct keyword search "
        "over extracted PDF text and never generate fabricated answers."
    )

    for message in st.session_state["chat_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_prompt = st.chat_input("Enter keywords or a research question...")
    if not user_prompt:
        return

    st.session_state["chat_history"].append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    if not papers:
        reply = (
            "No papers are currently loaded. Please upload and extract at least one PDF "
            "in **Upload Papers** first."
        )
    else:
        matches = search_papers_text(list(papers.values()), user_prompt)
        if matches:
            lines = [
                "**Direct Text Matches (No LLM connected):**\n",
            ]
            for match in matches:
                lines.append(
                    f"- **{match['file_name']}** (Page {match['page']}, matched `{match['matched_term']}`): "
                    f"{match['snippet']}"
                )
            lines.append(
                "\n_Connect an LLM provider in `analyzer.py` to enable synthesized answers._"
            )
            reply = "\n".join(lines)
        else:
            reply = (
                "No exact keyword matches were found in the extracted text of your uploaded PDFs. "
                "Synthesized natural-language answers require connecting an LLM backend in `analyzer.py`."
            )

    st.session_state["chat_history"].append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)


def main() -> None:
    """Run the Streamlit application."""
    configure_page()
    init_session_state()

    selected_page = render_sidebar()

    if selected_page == "Dashboard":
        render_dashboard_page()
    elif selected_page == "Upload Papers":
        render_upload_page()
    elif selected_page == "Benchmark Analysis":
        render_benchmark_page()
    elif selected_page == "Research Assistant":
        render_assistant_page()


if __name__ == "__main__":
    main()
