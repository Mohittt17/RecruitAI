"""
backend/routes/company_routes.py
Company search and listing.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Company
from backend.schemas import CompanyResponse

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("/search", response_model=list[CompanyResponse])
def search_companies(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """Auto-suggest companies by name prefix."""
    return [
        CompanyResponse.model_validate(c)
        for c in db.query(Company)
        .filter(Company.name.ilike(f"{q}%"))
        .order_by(Company.total_recruiters.desc())
        .limit(10)
        .all()
    ]


@router.get("/", response_model=list[CompanyResponse])
def list_companies(db: Session = Depends(get_db)):
    """List all companies on the platform."""
    return [
        CompanyResponse.model_validate(c)
        for c in db.query(Company)
        .order_by(Company.total_recruiters.desc())
        .limit(50)
        .all()
    ]
