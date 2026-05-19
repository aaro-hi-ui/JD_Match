# Project 3 (QUICK WIN) — JD Match: Resume vs Job-Description Scorer

> **One-line pitch:** A single-page web app where you paste a job description and upload a resume, and get back a fit score, top-3 strengths, top-3 gaps, and 3 concrete bullet-point rewrites — in under 10 seconds.

## How this is different from Projects 1 and 2

| | Project 1 (RAG) | Project 2 (Agent) | Project 3 (Quick win) |
|---|---|---|---|
| Tech | Hybrid retrieval + rerank | Tool calling + Pydantic | **One LLM call. JSON mode. Done.** |
| Build time | 3 days | 2 days | **1 day** |
| Hero metric | 90% retrieval recall | 5 reliable tool flows | **< 10s response, live URL** |
| LOC | ~600 | ~300 | **~100** |
| Demo moment | Eval table | Trace panel | **Phone-pull-up: "play with it right now"** |

**The point of this project is NOT technical depth.** It's to prove she can ship and pick the right tool for the problem. The simplicity is the feature.

## Why this project specifically

Three reasons:

1. **She's actively job-hunting** — the story writes itself: "I built this for myself first, used it on the application for this role." That last sentence wins offers.
2. **Universal relatability** — recruiter, HR, CTO all have screened thousands of resumes. They get it instantly.
3. **The phone moment** — when an interviewer says "show me something live," she pulls up the URL on her phone and the room spends 90 seconds playing with it. That memory > any GitHub repo.

## Definition of Done (6 boxes)

- [ ] Single-page Streamlit app, mobile-friendly
- [ ] Upload resume PDF + paste JD textarea
- [ ] Output cards: Match Score (0-100), Top 3 Strengths, Top 3 Gaps, 3 Rewrite Suggestions
- [ ] Total round-trip < 10 seconds
- [ ] Deployed on Streamlit Community Cloud (free)
- [ ] Live URL paste-able in resume

## Tech stack (deliberately minimal)

| Layer | Choice | Why |
|---|---|---|
| UI | Streamlit | One file, mobile works out of the box |
| PDF extract | `pdfplumber` | Most reliable for resume formats |
| LLM | Gemini `gemini-1.5-flash`, JSON mode | Single call, structured response |
| Validation | Pydantic v2 | Catches malformed LLM output |
| Deploy | Streamlit Community Cloud | Free, 5-min deploy from GitHub |

**No vector DB. No agent. No RAG.** That simplicity-discipline is what makes this project look senior.

## Architecture

```
PDF upload ─► pdfplumber.extract_text() ─► resume_text
                                              │
JD textarea ─► jd_text ─► combined prompt ────┤
                                              ▼
                              gemini-1.5-flash (response_mime_type=application/json)
                                              │
                                              ▼
                                      Pydantic-validated JSON
                                              │
                                              ▼
                                  Streamlit cards (st.metric, columns)
```

That's the whole thing. ~100 lines of code.

## The prompt (this IS the product)

```
SYSTEM: You are an expert technical recruiter. You analyze resume-JD fit
and give actionable, specific feedback. Always respond in valid JSON.

USER:
JOB DESCRIPTION:
{jd_text}

RESUME:
{resume_text}

Return a JSON object with this exact schema:
{
  "match_score": int (0-100, be honest, not generous),
  "strengths": [
    {"point": str, "evidence_from_resume": str}, ...exactly 3
  ],
  "gaps": [
    {"missing_skill": str, "importance": "high|medium|low"}, ...exactly 3
  ],
  "rewrite_suggestions": [
    {"original_bullet": str, "suggested_rewrite": str, "why": str}, ...exactly 3
  ]
}
```

She should iterate on this prompt for ~30 minutes. **That prompt engineering IS the value of the project.** In the interview: *"I tried four prompt versions before this one. Earlier ones gave generic feedback like 'add more keywords.' Forcing it to quote evidence from the resume and explain why each suggestion would help grounded the model."*

## File structure (target)

```
03-jd-match/
├── README.md
├── SPEC.md             # this file
├── requirements.txt
├── .env.example
├── app.py              # the entire app, ~100 lines
└── examples/
    ├── sample_resume.pdf
    └── sample_jd.txt
```

## Build plan (1 day, ~9 hours)

- **Hrs 1-3:** Streamlit skeleton — PDF upload, JD textarea, basic LLM call returning string
- **Hrs 4-6:** Add JSON mode, Pydantic schema, structured output rendering as cards
- **Hrs 7-8:** Iterate on prompt; polish UI (`st.metric` for score, color-code gap importance); test on 3 different JDs
- **Hr 9:** Deploy to Streamlit Cloud, push to GitHub, record 30-second phone demo. Done.

## Interview pitch (30 seconds)

> "One-day project. I built it because I was tired of guessing whether my resume matched the JD I was applying to. The interesting bit was the prompt design. First versions gave generic advice. The unlock was forcing the model to quote evidence from my resume and explain why each suggestion would help. Once it had to be specific, the output became genuinely useful. Used it on the application for this role, actually."

That last sentence will get a smile. That smile gets the offer.
