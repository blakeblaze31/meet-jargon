import html
import io
import os
import re
from typing import Optional

import pandas as pd
import streamlit as st
from docx import Document
from dotenv import load_dotenv

from utils.jargon_analyzer import analyze_jargon
from utils.transcript_parser import parse_transcript

load_dotenv()

# ── Page config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Jar-gone",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    div.stButton > button[kind="primaryFormSubmit"],
    div.stButton > button[kind="primary"] {
        background-color: #001f5b;
        border-color: #001f5b;
        color: white;
    }
    div.stButton > button[kind="primaryFormSubmit"]:hover,
    div.stButton > button[kind="primary"]:hover {
        background-color: #00308f;
        border-color: #00308f;
        color: white;
    }
    header[data-testid="stHeader"] { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Jar-gone")
st.caption(
    "Upload a meeting transcript (or paste text), add optional domain context, "
    "and get a glossary of technical terms with college-level definitions."
)

# ── API key check ─────────────────────────────────────────────────────────────

if not os.getenv("ANTHROPIC_API_KEY"):
    st.error(
        "**ANTHROPIC_API_KEY not found.**  \n"
        "Create a `.env` file in the project folder with:  \n"
        "`ANTHROPIC_API_KEY=your_key_here`"
    )
    st.stop()

# ── Helper ────────────────────────────────────────────────────────────────────


def render_transcript(text: str, selected_term: Optional[str]) -> str:
    """Return HTML for the transcript, optionally highlighting a term."""
    escaped = html.escape(text)

    if selected_term:
        escaped_term = html.escape(selected_term)

        def _mark(m: re.Match) -> str:
            return (
                f'<mark style="background-color:#FFD700;padding:0 2px;'
                f'border-radius:2px;">{m.group(0)}</mark>'
            )

        escaped = re.sub(re.escape(escaped_term), _mark, escaped, flags=re.IGNORECASE)

    body = escaped.replace("\n", "<br>")
    return (
        f'<div style="height:560px;overflow-y:auto;padding:14px 16px;'
        f"border:1px solid #ddd;border-radius:8px;font-size:14px;"
        f'line-height:1.7;">{body}</div>'
    )


# ── Input section ─────────────────────────────────────────────────────────────

upload_col, context_col = st.columns(2)

with upload_col:
    st.subheader("1. Transcript or Notes")
    uploaded_file = st.file_uploader(
        "Drag and drop your file here",
        type=["txt", "vtt", "srt", "docx"],
        help="Supported formats: .txt, .vtt (WebVTT), .srt, .docx",
    )
    pasted_text = st.text_area(
        "Or paste text here",
        height=130,
        placeholder="Paste your meeting transcript or notes here…",
    )

with context_col:
    st.subheader("2. Domain Context (Optional)")
    context = st.text_area(
        "Help Claude focus on the right terms",
        height=190,
        placeholder=(
            "e.g. 'This is a demo of a Kubernetes-based CI/CD platform. "
            "Focus on cloud infrastructure, DevOps, and software engineering terms.'"
        ),
    )

analyze_btn = st.button("Analyze Transcript", type="primary", use_container_width=True)

# ── Run analysis ──────────────────────────────────────────────────────────────

if analyze_btn:
    transcript_text = ""
    if uploaded_file:
        transcript_text = parse_transcript(uploaded_file.read(), uploaded_file.name)
    elif pasted_text.strip():
        transcript_text = pasted_text.strip()
    else:
        st.warning("Please upload a file or paste some text first.")
        st.stop()

    st.session_state.transcript = transcript_text
    st.session_state.context = context
    st.session_state.selected_term = None
    st.session_state.pop("terms", None)

    with st.spinner("Analyzing with Claude…"):
        try:
            terms = analyze_jargon(transcript_text, context)
            st.session_state.terms = terms
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")
            st.stop()

# ── Results ───────────────────────────────────────────────────────────────────

if st.session_state.get("terms"):
    terms: list[dict] = st.session_state.terms
    transcript: str = st.session_state.transcript

    st.divider()

    left_col, right_col = st.columns(2)

    # ── Right panel: glossary table ───────────────────────────────────────────

    with right_col:
        term_count = len(terms)
        st.subheader(f"Glossary — {term_count} term{'s' if term_count != 1 else ''} found")

        df = pd.DataFrame(terms)
        df["occurrences"] = df["term"].apply(
            lambda t: len(re.findall(re.escape(t), transcript, re.IGNORECASE))
        )

        display_df = df[["term", "definition", "occurrences"]].rename(
            columns={
                "term": "Term",
                "definition": "Definition",
                "occurrences": "Found",
            }
        )

        st.caption("Click a row to see its full definition.")

        event = st.dataframe(
            display_df,
            selection_mode="single-row",
            on_select="rerun",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Term": st.column_config.TextColumn(width="small"),
                "Definition": st.column_config.TextColumn(width="large"),
                "Found": st.column_config.NumberColumn(width="small"),
            },
        )

        # Update selected term from table click
        if event.selection.rows:
            st.session_state.selected_term = df.iloc[event.selection.rows[0]]["term"]

        # ── Definition card for selected term ─────────────────────────────────
        selected_term: Optional[str] = st.session_state.get("selected_term")
        if selected_term and selected_term in df["term"].values:
            row = df[df["term"] == selected_term].iloc[0]
            with st.container(border=True):
                st.markdown(f"**{html.escape(selected_term)}**")
                st.write(row["definition"])
                st.caption(f'In context: *"{row["first_occurrence"]}"*')

        st.divider()

        # ── Download buttons ───────────────────────────────────────────────────
        st.caption("Download glossary as:")

        # Build content for all formats from the full (unfiltered) df
        md_lines = ["# Technical Glossary\n"]
        txt_lines = ["Technical Glossary", "=" * 40, ""]
        for _, r in df.iterrows():
            md_lines.append(f"### {r['term']}\n{r['definition']}\n")
            txt_lines += [r["term"], f"  {r['definition']}", ""]
        md_text = "\n".join(md_lines)
        txt_text = "\n".join(txt_lines)

        doc = Document()
        doc.add_heading("Technical Glossary", 0)
        for _, r in df.iterrows():
            doc.add_heading(r["term"], level=2)
            doc.add_paragraph(r["definition"])
        docx_buf = io.BytesIO()
        doc.save(docx_buf)
        docx_buf.seek(0)

        dl1, dl2, dl3 = st.columns(3)
        with dl1:
            st.download_button(
                "Download .md",
                data=md_text,
                file_name="glossary.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with dl2:
            st.download_button(
                "Download .txt",
                data=txt_text,
                file_name="glossary.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with dl3:
            st.download_button(
                "Download .docx",
                data=docx_buf,
                file_name="glossary.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )

    # ── Left panel: transcript viewer ─────────────────────────────────────────

    with left_col:
        st.subheader("Transcript")
        if selected_term:
            count = df.loc[df["term"] == selected_term, "occurrences"].values[0]
            st.caption(f"Highlighting **{selected_term}** — {count} occurrence(s)")
        else:
            st.caption("Select a term from the glossary to highlight it here.")

        st.markdown(
            render_transcript(transcript, selected_term),
            unsafe_allow_html=True,
        )
