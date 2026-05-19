# JD Match — Resume vs Job-Description Scorer

> One page. One LLM call. Returns a fit score, top strengths, top gaps, and 3 concrete bullet rewrites — in under 10 seconds.

**Live demo:** _add Streamlit Cloud URL after deploy_
**Demo video:** _embed Loom or phone-screen recording here_

## Motivation

I built this project out of personal necessity while actively job hunting. I wanted a fast, reliable way to analyze my resume's fit against specific job descriptions to instantly identify gaps and tailor my applications. 

It also serves as a deliberate demonstration of **picking the right tool for the problem** instead of over-engineering. There is no vector DB, no agent, and no RAG—just one well-designed prompt with a structured-output schema and a polished UI solving a real, immediate problem.

See [`SPEC.md`](SPEC.md) for the full PRD.

## Architecture

```
PDF upload --> pdfplumber.extract_text() --> resume_text
                                                |
JD textarea --> jd_text --> combined prompt ----+
                                                |
                                                v
                            gemini-1.5-flash  (response_mime_type=application/json)
                                                |
                                                v
                                  Pydantic-validated MatchReport
                                                |
                                                v
                              Streamlit cards (score / strengths / gaps / rewrites)
```

The entire application is lightweight, consisting of approximately 250 lines of code.

## Setup

```bash
cd 03-jd-match
python -m venv .venv
.venv\Scripts\activate           # Windows
# source .venv/bin/activate      # macOS/Linux
pip install -r requirements.txt
copy .env.example .env           # Windows
# cp .env.example .env           # macOS/Linux
# Add your GEMINI_API_KEY
```

## Run

```bash
streamlit run app.py
```

Open http://localhost:8501. Upload a resume PDF + paste a JD → click "Analyze fit".

## Test inputs (in this repo)

`examples/sample_jd.txt` — A realistic JD for a junior GenAI Engineer role
`examples/sample_resume.txt` — A matching candidate resume

Paste the sample JD into the JD textarea, paste the sample resume text into the "Pasted resume" fallback area, and click Analyze. You should see a high match score (~85+) with evidence-backed strengths.

## Prompt Design

See `SYSTEM_PROMPT` and the schema instruction in [`app.py`](app.py). Notes on the design:

- **Evidence-backed strengths.** The schema requires `evidence_from_resume` for each strength. This forces the model to quote rather than paraphrase, which grounds output and prevents flattery.
- **Honest scoring.** The system prompt explicitly tells the model "do not inflate" — without this, the model defaults to ~85 for nearly everything.
- **Importance-prioritised gaps.** Each gap is tagged high/medium/low so the candidate knows what to fix first.
- **Rewrite + why.** Each rewrite suggestion comes with a justification. Without "why", the rewrites tend to be generic keyword-stuffing.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| UI | Streamlit | Single file, mobile-friendly, 5-min deploy |
| PDF | pdfplumber | Best reliability for resume layouts |
| LLM | Gemini `gemini-1.5-flash` (JSON mode) | Strong instruction-following, low cost |
| Validation | Pydantic v2 | Catches schema drift |
| Deploy | Streamlit Community Cloud | Free, GitHub-integrated |

The architecture strictly avoids unnecessary complexity (**no vector databases, no agents, no RAG**), relying entirely on prompt engineering and structured generation to solve the core problem efficiently.

## Limitations

- Single LLM call → if the JD is huge (>50k chars), latency climbs.
- PDF extraction is text-only. Resumes with critical info embedded as images (logos, infographics) will under-extract.
- The match score is calibrated through prompt iteration, not against a labelled dataset. For a hiring-team-grade tool, you would benchmark against human recruiter scores on N>=50 pairs.

## Next steps

- Add "rewrite my full resume for this JD" as a second mode (longer prompt, may need GPT-4o)
- Cache results per (resume, JD) pair to support iterative editing
- Browser extension that auto-grabs the JD from a LinkedIn job page

## Project layout

```
03-jd-match/
├── README.md
├── SPEC.md
├── requirements.txt
├── .env.example
├── .gitignore
├── app.py              # the entire app
└── examples/
    ├── sample_jd.txt
    └── sample_resume.txt
```
