# Smart Resume Screener

Intelligently parses resumes, extracts structured skills/experience/education,
and uses an LLM to compute a match score (1-10) with justification against a
job description.

## Architecture

```
┌─────────────┐      upload PDF/txt       ┌──────────────────┐
│  Frontend   │ ─────────────────────────▶│   FastAPI Backend │
│ (index.html)│                            │     (main.py)     │
└─────────────┘                            └────────┬──────────┘
                                                     │
                        ┌────────────────────────────┼─────────────────────────┐
                        ▼                            ▼                         ▼
                ┌───────────────┐           ┌─────────────────┐      ┌──────────────────┐
                │  parser.py    │           │     llm.py       │      │  database.py      │
                │ (pdfplumber + │──uses────▶│ (Anthropic API   │      │  (SQLite via      │
                │  LLM extract) │           │  wrapper)        │      │   SQLModel)        │
                └───────────────┘           └─────────────────┘      └──────────────────┘
```

**Flow:**
1. User uploads a resume (PDF/txt) → `parser.py` extracts raw text (`pdfplumber`)
   and then asks the LLM to structure it into `skills`, `experience`, `education` JSON.
2. User creates a job description (plain text).
3. `/match` pulls the stored resume + job, sends both to `llm.py::score_match`,
   which prompts the LLM to return a `{score, justification}` JSON object.
4. Results are stored in `MatchResult` and can be queried per-job as a
   ranked shortlist (`/jobs/{id}/shortlist`).

## Tech Stack
- **Backend:** FastAPI (Python)
- **Database:** SQLite via SQLModel (swap `DATABASE_URL` for Postgres in production)
- **PDF parsing:** pdfplumber
- **LLM:** Google Gemini API (free tier via AI Studio; `llm.py` is a thin wrapper — swap providers easily)
- **Frontend:** Static HTML/JS dashboard (optional, talks to the API via `fetch`)

## LLM Prompts Used

### 1. Structured field extraction (`parser.py`)
Extracts skills/experience/education from raw resume text into strict JSON.
This uses the LLM instead of regex because resume formats vary too widely for
reliable rule-based parsing.

### 2. Match scoring (`llm.py`)
```
You are an expert technical recruiter. Compare the candidate's resume data
with the job description below and rate the fit on a scale of 1-10.

Return ONLY valid JSON with this exact shape:
{
  "score": <integer 1-10>,
  "strength": "<one specific matching skill/experience>",
  "gap": "<one specific missing requirement or weakness>"
}
```
Strength and gap are returned as separate fields (not a combined paragraph) so the
frontend can render them as distinct table columns for easy scanning across candidates.
Both prompts force strict JSON output so responses can be parsed reliably
without brittle string-matching, and both include a fallback path in code
in case the model returns malformed JSON.

## Setup

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# set your API key (get a free one at https://aistudio.google.com/app/apikey)
export GEMINI_API_KEY=AIza...

uvicorn main:app --reload --port 8000
```

Then open `frontend/index.html` directly in your browser (it calls
`http://localhost:8000`).

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/resumes/upload` | Upload + parse a resume (PDF/txt) |
| POST | `/jobs` | Create a job description from pasted text |
| POST | `/jobs/upload` | Create a job description from an uploaded PDF/txt file |
| POST | `/match` | Score a resume against a job |
| GET | `/jobs/{job_id}/shortlist` | Ranked candidates for a job |

## Deliverables Checklist
- [x] GitHub repo with commit history
- [x] README with architecture & LLM prompts
- [x] 2-3 min demo video: https://www.loom.com/share/dded6629bfe0431191d3e565799b235e


## Next Steps / Possible Extensions
- Batch resume upload + async processing queue
- Auth (per-recruiter workspaces)
- Configurable scoring weights (skills vs. experience vs. education)
- Deploy backend (Render/Railway) + frontend (Vercel/Netlify) for the demo video
