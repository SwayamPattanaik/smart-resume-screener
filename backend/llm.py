"""
Thin wrapper around the LLM provider so the rest of the app never talks
to a vendor SDK directly. Swapping providers means editing only this file.

Set GEMINI_API_KEY in your environment (or a .env file) before running.
Get a free key at https://aistudio.google.com/app/apikey
"""
import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
MODEL = "gemini-3.6-flash"  # fast + free-tier friendly, good enough for extraction/scoring


def call_llm(prompt: str, max_tokens: int = 1024) -> str:
    """Send a single-turn prompt to the LLM and return the text response."""
    response = _client.models.generate_content(
        model=MODEL,
        contents=prompt,
    )
    return response.text


MATCH_PROMPT = """You are an expert technical recruiter. Compare the candidate's
resume data with the job description below and rate the fit on a scale of 1-10.

Return ONLY valid JSON (no markdown fences, no commentary) with this exact shape:
{{
  "score": <integer 1-10>,
  "strength": "<one short sentence naming a specific matching skill/experience from the resume and why it's relevant>",
  "gap": "<one short sentence naming a specific missing requirement or weakness and why it matters for this role>"
}}

Job Description:
---
{job_text}
---

Candidate Resume (structured):
---
Skills: {skills}
Experience: {experience}
Education: {education}
---
"""


def score_match(job_text: str, skills: list, experience: list, education: list) -> dict:
    """Call the LLM to score a resume against a job description."""
    prompt = MATCH_PROMPT.format(
        job_text=job_text[:6000],
        skills=skills,
        experience=experience,
        education=education,
    )
    raw_response = call_llm(prompt)

    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.replace("json", "", 1).strip()

    try:
        result = json.loads(cleaned)
        result["score"] = int(result.get("score", 0))
        result.setdefault("strength", "Not specified")
        result.setdefault("gap", "Not specified")
    except (json.JSONDecodeError, ValueError):
        result = {"score": 0, "strength": "Could not parse", "gap": "Could not parse LLM response."}

    return result
