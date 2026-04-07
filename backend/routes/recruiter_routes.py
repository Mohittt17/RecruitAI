"""
backend/routes/recruiter_routes.py
Recruiter dashboard, screening history, and analytics.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Recruiter, Screening, Notification
from backend.schemas import (
    RecruiterDashboard, ScreeningSaveRequest, ScreeningResponse,
    CompanyResponse, NotificationResponse,
)
from backend.routes.auth_routes import get_current_user

router = APIRouter(prefix="/recruiter", tags=["recruiter"])


def _require_recruiter(user: User, db: Session) -> Recruiter:
    if user.role != "recruiter":
        raise HTTPException(403, "Recruiter access required")
    rec = db.query(Recruiter).filter(Recruiter.user_id == user.id).first()
    if not rec:
        raise HTTPException(404, "Recruiter profile not found")
    return rec


@router.get("/dashboard", response_model=RecruiterDashboard)
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = _require_recruiter(user, db)
    screenings = (
        db.query(Screening)
        .filter(Screening.user_id == user.id)
        .order_by(Screening.created_at.desc())
        .limit(10)
        .all()
    )
    company = None
    if rec.company:
        company = CompanyResponse.model_validate(rec.company)
    return RecruiterDashboard(
        total_screenings=rec.total_screenings,
        total_candidates_scored=rec.total_candidates_scored,
        company=company,
        recent_screenings=[ScreeningResponse.model_validate(s) for s in screenings],
    )


@router.post("/screening", response_model=ScreeningResponse)
def save_screening(req: ScreeningSaveRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = _require_recruiter(user, db)
    screening = Screening(
        user_id=user.id,
        job_description=req.job_description[:500],
        candidate_count=req.candidate_count,
        top_score=req.top_score,
        top_candidate=req.top_candidate,
        results_json=req.results_json,
    )
    db.add(screening)
    rec.total_screenings += 1
    rec.total_candidates_scored += req.candidate_count
    db.commit()
    db.refresh(screening)
    return ScreeningResponse.model_validate(screening)


@router.get("/screenings", response_model=list[ScreeningResponse])
def list_screenings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_recruiter(user, db)
    return [
        ScreeningResponse.model_validate(s)
        for s in db.query(Screening)
        .filter(Screening.user_id == user.id)
        .order_by(Screening.created_at.desc())
        .limit(50)
        .all()
    ]


@router.get("/notifications", response_model=list[NotificationResponse])
def get_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [
        NotificationResponse.model_validate(n)
        for n in db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    ]


@router.post("/notifications/{notif_id}/read")
def mark_read(notif_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(404, "Notification not found")
    n.is_read = True
    db.commit()
    return {"ok": True}
