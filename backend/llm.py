"""
Thin wrapper around the LLM provider so the rest of the app never talks
to a vendor SDK directly. Swapping providers means editing only this file.

Set ANTHROPIC_API_KEY in your environment (or a .env file) before running.
"""
import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

_client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-4-6"


def call_llm(prompt: str, max_tokens: int = 1024) -> str:
    """Send a single-turn prompt to the LLM and return the text response."""
    response = _client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(parts)


MATCH_PROMPT = """You are an expert technical recruiter. Compare the candidate's
resume data with the job description below and rate the fit on a scale of 1-10.

Return ONLY valid JSON (no markdown fences, no commentary) with this exact shape:
{{
  "score": <integer 1-10>,
  "justification": "<2-4 sentence explanation citing specific overlaps and gaps>"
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

    import json
    try:
        result = json.loads(cleaned)
        result["score"] = int(result.get("score", 0))
    except (json.JSONDecodeError, ValueError):
        result = {"score": 0, "justification": "Could not parse LLM response."}

    return result
