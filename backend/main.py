"""
backend/main.py
FastAPI application entry point.
Mounts all routes, configures CORS, rate limiting, serves frontend, and creates DB tables.
"""
import os
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from backend.database import engine, Base
from backend.config import FRONTEND_URL
from backend.routes.auth_routes import router as auth_router
from backend.routes.recruiter_routes import router as recruiter_router
from backend.routes.candidate_routes import router as candidate_router
from backend.routes.company_routes import router as company_router
from backend.routes.screening_routes import router as screening_router

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("recruitai")

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

# Create tables
Base.metadata.create_all(bind=engine)

# App
app = FastAPI(
    title="RecruitAI API",
    description="Backend API for the RecruitAI talent intelligence platform",
    version="1.0.0",
)

# Rate limit handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS — allow all origins for deployment flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(auth_router,      prefix="/api")
app.include_router(recruiter_router, prefix="/api")
app.include_router(candidate_router, prefix="/api")
app.include_router(company_router,   prefix="/api")
app.include_router(screening_router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "RecruitAI API"}


# ── Serve Frontend Static Files ──
# In production, FastAPI serves the frontend directly (single server)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@app.get("/")
def serve_index():
    return FileResponse(PROJECT_ROOT / "index.html")


@app.get("/{filename:path}")
def serve_static(filename: str):
    """Serve frontend static files (CSS, JS, etc.)."""
    filepath = PROJECT_ROOT / filename
    if filepath.is_file() and not str(filepath).startswith(str(PROJECT_ROOT / "backend")):
        return FileResponse(filepath)
    # Fallback to index.html for SPA routing
    return FileResponse(PROJECT_ROOT / "index.html")


logger.info("RecruitAI API ready — serving frontend from %s", PROJECT_ROOT)

