"""
SQLModel table definitions for the Smart Resume Screener.

Tables:
- Resume: stores raw + parsed resume data
- JobDescription: stores raw + parsed job description data
- MatchResult: stores the LLM-generated match score + justification
              for a (resume, job) pair
"""
from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field
def utcnow():
    return datetime.now(timezone.utc)

class Resume(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str
    raw_text: str
    skills: str = ""          # JSON-encoded list[str]
    experience: str = ""      # JSON-encoded list[dict]
    education: str = ""       # JSON-encoded list[dict]
    created_at: datetime = Field(default_factory=utcnow)


class JobDescription(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    raw_text: str
    required_skills: str = ""  # JSON-encoded list[str]
    created_at: datetime = Field(default_factory=utcnow)


class MatchResult(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resume.id")
    job_id: int = Field(foreign_key="jobdescription.id")
    score: int                 # 1-10
    strength: str = ""         # one specific matching skill/experience
    gap: str = ""              # one specific missing requirement/weakness
    created_at: datetime = Field(default_factory=utcnow)
