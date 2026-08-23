"""
Smart Resume Screener API.

Endpoints:
- POST /resumes/upload        -> upload + parse a resume (PDF or .txt)
- POST /jobs                  -> create a job description
- POST /match                 -> score a resume against a job
- GET  /jobs/{job_id}/shortlist -> ranked candidates for a job
"""
import json
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select

from database import init_db, get_session
from models import Resume, JobDescription, MatchResult
from parser import extract_text_from_pdf, extract_structured_fields
from llm import score_match

app = FastAPI(title="Smart Resume Screener")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.post("/resumes/upload")
async def upload_resume(file: UploadFile = File(...), session: Session = Depends(get_session)):
    contents = await file.read()

    if file.filename.lower().endswith(".pdf"):
        raw_text = extract_text_from_pdf(contents)
    else:
        raw_text = contents.decode("utf-8", errors="ignore")

    if not raw_text.strip():
        raise HTTPException(400, "Could not extract any text from the uploaded file.")

    structured = extract_structured_fields(raw_text)

    resume = Resume(
        filename=file.filename,
        raw_text=raw_text,
        skills=json.dumps(structured["skills"]),
        experience=json.dumps(structured["experience"]),
        education=json.dumps(structured["education"]),
    )
    session.add(resume)
    session.commit()
    session.refresh(resume)

    return {
        "id": resume.id,
        "filename": resume.filename,
        "skills": structured["skills"],
        "experience": structured["experience"],
        "education": structured["education"],
    }


@app.post("/jobs")
def create_job(title: str = Form(...), description: str = Form(...), session: Session = Depends(get_session)):
    job = JobDescription(title=title, raw_text=description)
    session.add(job)
    session.commit()
    session.refresh(job)
    return {"id": job.id, "title": job.title}


@app.post("/jobs/upload")
async def upload_job(title: str = Form(...), file: UploadFile = File(...), session: Session = Depends(get_session)):
    """Create a job description from an uploaded PDF or text file instead of pasted text."""
    contents = await file.read()

    if file.filename.lower().endswith(".pdf"):
        raw_text = extract_text_from_pdf(contents)
    else:
        raw_text = contents.decode("utf-8", errors="ignore")

    if not raw_text.strip():
        raise HTTPException(400, "Could not extract any text from the uploaded file.")

    job = JobDescription(title=title, raw_text=raw_text)
    session.add(job)
    session.commit()
    session.refresh(job)
    return {"id": job.id, "title": job.title}


@app.post("/match")
def match_resume_to_job(resume_id: int = Form(...), job_id: int = Form(...), session: Session = Depends(get_session)):
    resume = session.get(Resume, resume_id)
    job = session.get(JobDescription, job_id)
    if not resume or not job:
        raise HTTPException(404, "Resume or job not found.")

    result = score_match(
        job_text=job.raw_text,
        skills=json.loads(resume.skills or "[]"),
        experience=json.loads(resume.experience or "[]"),
        education=json.loads(resume.education or "[]"),
    )

    match = MatchResult(
        resume_id=resume.id,
        job_id=job.id,
        score=result["score"],
        strength=result["strength"],
        gap=result["gap"],
    )
    session.add(match)
    session.commit()
    session.refresh(match)

    return {
        "resume_id": resume.id,
        "job_id": job.id,
        "score": match.score,
        "strength": match.strength,
        "gap": match.gap,
    }


@app.get("/jobs/{job_id}/shortlist")
def get_shortlist(job_id: int, session: Session = Depends(get_session)):
    statement = (
        select(MatchResult, Resume)
        .where(MatchResult.job_id == job_id)
        .where(MatchResult.resume_id == Resume.id)
        .order_by(MatchResult.score.desc())
    )
    rows = session.exec(statement).all()

    return [
        {
            "resume_id": resume.id,
            "filename": resume.filename,
            "score": match.score,
            "strength": match.strength,
            "gap": match.gap,
        }
        for match, resume in rows
    ]


@app.get("/health")
def health():
    return {"status": "ok"}
