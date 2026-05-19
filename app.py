"""JD Match — paste a job description, upload a resume, get a structured fit report.

Run:
    streamlit run app.py
"""

from __future__ import annotations

import json
import os
import time
from typing import Literal

import google.generativeai as genai
import pdfplumber
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")


# ---------------- schema for the LLM's response ----------------

class Strength(BaseModel):
    point: str = Field(..., description="A specific strength of the candidate for this JD")
    evidence_from_resume: str = Field(..., description="A direct quote or paraphrase from the resume that supports the strength")


class Gap(BaseModel):
    missing_skill: str = Field(..., description="A skill or experience required by the JD but missing/weak in the resume")
    importance: Literal["high", "medium", "low"]


class RewriteSuggestion(BaseModel):
    original_bullet: str = Field(..., description="A bullet from the resume to rewrite (paste it verbatim)")
    suggested_rewrite: str = Field(..., description="The rewritten version, tuned for the JD")
    why: str = Field(..., description="Why the rewrite improves JD fit")


class MatchReport(BaseModel):
    match_score: int = Field(..., ge=0, le=100)
    strengths: list[Strength]
    gaps: list[Gap]
    rewrite_suggestions: list[RewriteSuggestion]


# ---------------- prompt ----------------

SYSTEM_PROMPT = """You are an expert technical recruiter. You analyse resume-JD fit and
give actionable, specific feedback. You ALWAYS quote evidence from the resume verbatim
(do not paraphrase the resume in `evidence_from_resume`). You are honest about gaps —
do not inflate the match score to be kind. Always respond in valid JSON matching the
requested schema exactly."""


SCHEMA_INSTRUCTION = """Return a JSON object with this exact shape:
{
  "match_score": <int 0-100, be honest, not generous>,
  "strengths": [
    {"point": "...", "evidence_from_resume": "..."},
    ... exactly 3 entries
  ],
  "gaps": [
    {"missing_skill": "...", "importance": "high|medium|low"},
    ... exactly 3 entries
  ],
  "rewrite_suggestions": [
    {"original_bullet": "...", "suggested_rewrite": "...", "why": "..."},
    ... exactly 3 entries
  ]
}"""


def build_user_prompt(jd_text: str, resume_text: str) -> str:
    return (
        f"JOB DESCRIPTION:\n{jd_text.strip()}\n\n"
        f"RESUME:\n{resume_text.strip()}\n\n"
        f"{SCHEMA_INSTRUCTION}"
    )


# ---------------- PDF extraction ----------------

def extract_pdf_text(uploaded_file) -> str:
    text_chunks: list[str] = []
    with pdfplumber.open(uploaded_file) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_chunks.append(page_text)
    return "\n\n".join(text_chunks).strip()


# ---------------- LLM call ----------------

def score_match(jd_text: str, resume_text: str) -> tuple[MatchReport, dict]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set.")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=SYSTEM_PROMPT,
    )
    t0 = time.time()
    resp = model.generate_content(
        build_user_prompt(jd_text, resume_text),
        generation_config={
            "temperature": 0.2,
            "response_mime_type": "application/json",
        },
    )
    elapsed_ms = int((time.time() - t0) * 1000)

    raw = resp.text or "{}"
    data = json.loads(raw)
    report = MatchReport.model_validate(data)

    usage = getattr(resp, "usage_metadata", None)
    prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
    completion_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0

    meta = {
        "latency_ms": elapsed_ms,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
    }
    return report, meta


# ---------------- UI ----------------

st.set_page_config(page_title="JD Match", page_icon=":dart:", layout="centered")


def render_report(report: MatchReport, meta: dict) -> None:
    score_color = "normal"
    if report.match_score >= 75:
        score_color = "normal"
    score_str = f"{report.match_score} / 100"

    cols = st.columns([1, 1, 1])
    cols[0].metric("Match Score", score_str)
    cols[1].metric("Latency", f"{meta['latency_ms']} ms")
    cols[2].metric("Tokens", f"{meta['prompt_tokens']} + {meta['completion_tokens']}")

    st.markdown("---")
    st.subheader(":white_check_mark: Top strengths")
    for s in report.strengths:
        with st.container(border=True):
            st.markdown(f"**{s.point}**")
            st.caption(f"From resume: “{s.evidence_from_resume}”")

    st.subheader(":warning: Top gaps")
    badge_color = {"high": ":red", "medium": ":orange", "low": ":gray"}
    for g in report.gaps:
        c = badge_color[g.importance]
        with st.container(border=True):
            st.markdown(f"**{g.missing_skill}**  {c}[{g.importance}]")

    st.subheader(":pencil2: Bullet rewrites")
    for r in report.rewrite_suggestions:
        with st.container(border=True):
            st.markdown(":small_blue_diamond: **Original**")
            st.code(r.original_bullet, language="markdown")
            st.markdown(":small_blue_diamond: **Suggested**")
            st.code(r.suggested_rewrite, language="markdown")
            st.caption(f"Why: {r.why}")


def main() -> None:
    st.title(":dart: JD Match")
    st.caption("Upload a resume PDF + paste a job description. Get a fit score, strengths, gaps, and bullet rewrites.")

    with st.expander("How this works", expanded=False):
        st.markdown(
            """
            1. Resume text is extracted from the PDF using `pdfplumber` (locally — never uploaded to a 3rd party).
            2. The resume + JD are sent to **Gemini 1.5 Flash** with a structured JSON schema.
            3. The response is validated with Pydantic to catch malformed output.
            4. Cards below show the score, evidence-backed strengths, prioritised gaps, and 3 concrete bullet rewrites.
            """
        )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("1. Job description")
        jd_text = st.text_area(
            "Paste the JD here",
            height=320,
            placeholder="Paste the full job description...",
        )
    with col2:
        st.subheader("2. Resume PDF")
        uploaded = st.file_uploader("Upload a PDF resume", type=["pdf"])
        st.caption("Or paste resume text directly below if you don't have a PDF handy.")
        pasted_resume = st.text_area("Pasted resume (optional fallback)", height=180, placeholder="Or paste resume text here...")

    if st.button("Analyze fit", type="primary", use_container_width=True):
        if not jd_text or not jd_text.strip():
            st.error("Please paste a job description.")
            return

        resume_text = ""
        if uploaded is not None:
            with st.spinner("Extracting resume text..."):
                resume_text = extract_pdf_text(uploaded)
        elif pasted_resume.strip():
            resume_text = pasted_resume.strip()
        else:
            st.error("Please upload a PDF resume or paste resume text.")
            return

        if len(resume_text) < 100:
            st.error("Resume text is suspiciously short. Try a different PDF or paste the text directly.")
            return

        with st.spinner("Scoring fit..."):
            try:
                report, meta = score_match(jd_text, resume_text)
            except ValidationError as e:
                st.error("The model returned malformed JSON. Try once more.")
                st.code(str(e))
                return
            except Exception as e:
                st.error(f"Error: {e}")
                return

        render_report(report, meta)


if __name__ == "__main__":
    main()
