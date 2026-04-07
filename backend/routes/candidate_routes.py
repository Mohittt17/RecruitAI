"""
backend/routes/candidate_routes.py
Candidate profile and resume management.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Candidate, Resume
from backend.routes.auth_routes import get_current_user

router = APIRouter(prefix="/candidate", tags=["candidate"])


def _require_candidate(user: User, db: Session) -> Candidate:
    if user.role != "candidate":
        raise HTTPException(403, "Candidate access required")
    cand = db.query(Candidate).filter(Candidate.user_id == user.id).first()
    if not cand:
        raise HTTPException(404, "Candidate profile not found")
    return cand


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cand = _require_candidate(user, db)
    resumes = db.query(Resume).filter(Resume.candidate_id == cand.id).order_by(Resume.version.desc()).all()
    return {
        "user": {"id": user.id, "name": user.name, "email": user.email},
        "parsed_skills": cand.parsed_skills or [],
        "parsed_experience": cand.parsed_experience or 0,
        "resume_count": len(resumes),
        "resumes": [{"id": r.id, "filename": r.filename, "version": r.version, "uploaded_at": str(r.uploaded_at)} for r in resumes],
    }


@router.get("/resumes")
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cand = _require_candidate(user, db)
    return [
        {"id": r.id, "filename": r.filename, "version": r.version, "uploaded_at": str(r.uploaded_at)}
        for r in db.query(Resume).filter(Resume.candidate_id == cand.id).order_by(Resume.version.desc()).all()
    ]
