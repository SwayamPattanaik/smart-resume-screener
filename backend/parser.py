"""
Extraction utilities:
1. raw text extraction from PDF or plain text uploads
2. structured field extraction (skills / experience / education) via LLM,
   since free-form resumes vary too much for reliable regex alone.
"""
import json
import io
import pdfplumber

from llm import call_llm

EXTRACTION_PROMPT = """You are a resume parser. Extract structured data from the resume text below.

Return ONLY valid JSON (no markdown fences, no commentary) with this exact shape:
{{
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {{"company": "...", "role": "...", "duration": "...", "summary": "..."}}
  ],
  "education": [
    {{"institution": "...", "degree": "...", "year": "..."}}
  ]
}}

Resume text:
---
{resume_text}
---
"""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from PDF bytes using pdfplumber."""
    text_chunks = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_chunks.append(page_text)
    return "\n".join(text_chunks).strip()


def extract_structured_fields(resume_text: str) -> dict:
    """
    Use the LLM to pull structured skills/experience/education out of raw
    resume text. Falls back to empty structure if the LLM output can't be
    parsed as JSON, so a single bad response doesn't crash the pipeline.
    """
    prompt = EXTRACTION_PROMPT.format(resume_text=resume_text[:12000])
    raw_response = call_llm(prompt)

    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.replace("json", "", 1).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = {"skills": [], "experience": [], "education": []}

    data.setdefault("skills", [])
    data.setdefault("experience", [])
    data.setdefault("education", [])
    return data
