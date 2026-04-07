
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# ── Auth ──

class SignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6)
    role: str = Field("candidate", pattern="^(recruiter|candidate)$")
    # Recruiter-specific
    company_name: Optional[str] = None
    company_domain: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    job_title: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    token: str
    role: Optional[str] = "candidate"
    company_name: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class RefreshRequest(BaseModel):
    refresh_token: str


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=10)


class ResendOTPRequest(BaseModel):
    email: EmailStr

# ── User ──

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    is_verified: bool
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Company ──

class CompanyResponse(BaseModel):
    id: str
    name: str
    domain: Optional[str] = None
    industry: Optional[str] = None
    size: Optional[str] = None
    total_recruiters: int

    class Config:
        from_attributes = True


class CompanySearch(BaseModel):
    query: str = Field(..., min_length=1)


# ── Recruiter ──

class RecruiterDashboard(BaseModel):
    total_screenings: int
    total_candidates_scored: int
    company: Optional[CompanyResponse] = None
    recent_screenings: list = []


# ── Screening ──

class ScreeningSaveRequest(BaseModel):
    job_description: str
    candidate_count: int
    top_score: float
    top_candidate: Optional[str] = None
    results_json: Optional[list] = None


class ScreeningResponse(BaseModel):
    id: str
    job_description: str
    candidate_count: int
    top_score: float
    top_candidate: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Notification ──

class NotificationResponse(BaseModel):
    id: str
    title: str
    body: Optional[str] = None
    is_read: bool
    category: str
    created_at: datetime

    class Config:
        from_attributes = True
