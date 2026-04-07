"""
backend/routes/screening_routes.py
Resume upload + AI screening pipeline exposed as REST API.
  POST /api/screening/run  — upload files + job description → ranked JSON results
  GET  /api/screening/history — list past screenings for current user
"""
import io
import os
import zipfile
import tempfile
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Recruiter, Screening
from backend.routes.auth_routes import get_current_user

# Core AI pipeline (reuse existing modules — no duplication)
from core.parser import extract_text_from_pdf, extract_text_from_csv_row
from core.nlp import (
    extract_skills, extract_experience_years,
    extract_tools_technologies, skill_gap_analysis,
)
from core.scoring import (
    compute_tfidf_similarity, compute_bert_similarity,
    compute_hybrid_score, compute_resume_strength,
    compute_hiring_readiness,
)
from core.vector_db import build_faiss_index, search_faiss

import pandas as pd

logger = logging.getLogger("recruitai.screening")
router = APIRouter(prefix="/screening", tags=["screening"])


# ── Helpers ────────────────────────────────────────────────────────────────────

def _collect_resumes(files: List[UploadFile]) -> tuple[list, list]:
    """
    Parse uploaded PDF / ZIP / CSV files and return:
      resume_records: list of {name, text, source}
      errors:         list of warning strings
    """
    resume_records = []
    errors = []

    for uploaded_file in files:
        filename = uploaded_file.filename or "unknown"
        ext = filename.rsplit(".", 1)[-1].lower()
        file_bytes = uploaded_file.file.read()

        if ext == "pdf":
            text = extract_text_from_pdf(io.BytesIO(file_bytes))
            if text.strip():
                resume_records.append({"name": filename, "text": text, "source": "PDF"})
            else:
                errors.append(f"Could not extract text from {filename}")

        elif ext == "zip":
            try:
                with tempfile.TemporaryDirectory() as tmpdir:
                    with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
                        pdf_members = [m for m in zf.namelist() if m.lower().endswith(".pdf")]
                        if not pdf_members:
                            errors.append(f"ZIP {filename} contains no PDF files")
                        for member in pdf_members:
                            zf.extract(member, tmpdir)
                            pdf_path = os.path.join(tmpdir, member)
                            text = extract_text_from_pdf(pdf_path)
                            base_name = os.path.basename(member)
                            if text.strip():
                                resume_records.append({"name": base_name, "text": text, "source": "ZIP"})
                            else:
                                errors.append(f"Could not extract text from {base_name} (inside ZIP)")
            except zipfile.BadZipFile:
                errors.append(f"{filename} is not a valid ZIP file")

        elif ext == "csv":
            try:
                df_csv = pd.read_csv(io.BytesIO(file_bytes))
                df_csv.columns = [c.strip().lower() for c in df_csv.columns]
                for _, row in df_csv.iterrows():
                    text = extract_text_from_csv_row(row)
                    name = str(row.get("name", row.get("candidate", f"Candidate_{len(resume_records)+1}")))
                    resume_records.append({"name": name, "text": text, "source": "CSV"})
            except Exception as exc:
                errors.append(f"Error reading CSV {filename}: {exc}")
        else:
            errors.append(f"Unsupported file type: {filename}")

    return resume_records, errors


def _run_pipeline(job_description: str, resume_records: list) -> list:
    """Run the full AI scoring pipeline and return a list of result dicts."""
    texts = [r["text"] for r in resume_records]
    job_skills = extract_skills(job_description)
    total_job_skills = len(job_skills) or 1

    tfidf_scores = compute_tfidf_similarity(job_description, texts)
    bert_scores  = compute_bert_similarity(job_description, texts)

    rows = []
    for i, rec in enumerate(resume_records):
        text = rec["text"]
        skills_found       = extract_skills(text)
        exp_years          = extract_experience_years(text)
        tools              = extract_tools_technologies(text)
        matched, missing   = skill_gap_analysis(job_description, text)

        skill_match_ratio  = len(matched) / total_job_skills
        exp_component      = min(exp_years / 10.0, 1.0)

        hybrid    = compute_hybrid_score(bert_scores[i], tfidf_scores[i], skill_match_ratio, exp_component)
        strength  = compute_resume_strength(text, exp_years, len(skills_found))
        readiness = compute_hiring_readiness(hybrid, skill_match_ratio, exp_component)
        confidence = round(min(0.5 + hybrid * 0.5, 1.0), 2)

        rows.append({
            "name":             rec["name"],
            "source":           rec["source"],
            "match_percent":    round(hybrid * 100, 1),
            "ats_score":        round(hybrid, 3),
            "bert_score":       round(bert_scores[i], 3),
            "tfidf_score":      round(tfidf_scores[i], 3),
            "skill_match_pct":  round(skill_match_ratio * 100, 1),
            "experience_years": exp_years,
            "resume_strength":  round(strength * 100, 1),
            "hiring_readiness": readiness,
            "confidence":       confidence,
            "skills_found":     list(skills_found),
            "tools":            list(tools),
            "matched_skills":   list(matched),
            "missing_skills":   list(missing),
        })

    # Sort by ATS score descending
    rows.sort(key=lambda x: x["ats_score"], reverse=True)
    return rows


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/run")
async def run_screening(
    job_description: str = Form(..., description="Full job description text"),
    files: List[UploadFile] = File(..., description="PDF / ZIP / CSV resume files"),
    save: bool = Form(False, description="Save results to history (recruiters only)"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    **Main screening endpoint.**

    Upload resumes and a job description → get back a ranked JSON list of candidates.

    - Accepts: individual PDFs, a ZIP full of PDFs, or a structured CSV
    - Returns: ranked candidates with ATS score, BERT score, skill gap, hiring readiness
    - Optionally saves to screening history if `save=true` (recruiter accounts)
    """
    if not job_description.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Job description cannot be empty")
    if not files:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "At least one resume file is required")

    logger.info("Screening run: user=%s files=%d", user.email, len(files))

    # 1. Parse files
    resume_records, parse_errors = _collect_resumes(files)
    if not resume_records:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"No resumes could be extracted. Errors: {'; '.join(parse_errors) or 'Unknown format'}"
        )

    # 2. AI pipeline
    results = _run_pipeline(job_description, resume_records)

    # 3. Optionally persist results (recruiter only)
    saved_screening_id = None
    if save and user.role == "recruiter":
        rec_profile = db.query(Recruiter).filter(Recruiter.user_id == user.id).first()
        top = results[0] if results else {}
        screening = Screening(
            user_id=user.id,
            job_description=job_description[:500],
            candidate_count=len(results),
            top_score=top.get("ats_score", 0.0),
            top_candidate=top.get("name"),
            results_json=results,
        )
        db.add(screening)
        if rec_profile:
            rec_profile.total_screenings += 1
            rec_profile.total_candidates_scored += len(results)
        db.commit()
        db.refresh(screening)
        saved_screening_id = screening.id
        logger.info("Screening saved: id=%s candidates=%d", screening.id, len(results))

    return {
        "status": "success",
        "total_candidates": len(results),
        "parse_warnings": parse_errors,
        "screening_id": saved_screening_id,
        "results": results,
    }


@router.post("/semantic-search")
async def semantic_search(
    query: str = Form(...),
    files: List[UploadFile] = File(...),
    top_k: int = Form(5),
    user: User = Depends(get_current_user),
):
    """
    Natural-language candidate search using FAISS vector similarity.
    Same file upload as /run but returns top-K semantic matches only.
    """
    resume_records, _ = _collect_resumes(files)
    if not resume_records:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "No resumes could be extracted")

    texts = [r["text"] for r in resume_records]
    names = [r["name"] for r in resume_records]
    faiss_index = build_faiss_index(texts)
    k = min(top_k, len(texts))
    matches = search_faiss(query, faiss_index, texts, names, top_k=k)

    return {
        "query": query,
        "top_k": k,
        "results": [
            {
                "rank": i + 1,
                "name": m["name"],
                "similarity_pct": round(m["similarity"] * 100, 1),
                "excerpt": m["excerpt"],
            }
            for i, m in enumerate(matches)
        ],
    }


@router.get("/history")
def screening_history(
    limit: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the authenticated user's past screening sessions."""
    screenings = (
        db.query(Screening)
        .filter(Screening.user_id == user.id)
        .order_by(Screening.created_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return [
        {
            "id": s.id,
            "job_description_preview": s.job_description[:120] + "…" if len(s.job_description) > 120 else s.job_description,
            "candidate_count": s.candidate_count,
            "top_score": s.top_score,
            "top_candidate": s.top_candidate,
            "created_at": s.created_at.isoformat(),
        }
        for s in screenings
    ]


@router.get("/history/{screening_id}")
def get_screening(
    screening_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve full results for a specific past screening session."""
    screening = db.query(Screening).filter(
        Screening.id == screening_id,
        Screening.user_id == user.id,
    ).first()
    if not screening:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Screening not found")
    return {
        "id": screening.id,
        "job_description": screening.job_description,
        "candidate_count": screening.candidate_count,
        "top_score": screening.top_score,
        "top_candidate": screening.top_candidate,
        "created_at": screening.created_at.isoformat(),
        "results": screening.results_json or [],
    }
