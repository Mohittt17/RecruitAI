
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean,
    DateTime, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship
from backend.database import Base


def _uuid():
    return str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)  # null for OAuth users
    role = Column(String(20), nullable=False, default="candidate")  # recruiter | candidate | admin
    is_verified = Column(Boolean, default=False)
    avatar_url = Column(String(500), nullable=True)
    auth_provider = Column(String(20), default="email")  # email | google
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    recruiter_profile = relationship("Recruiter", back_populates="user", uselist=False, cascade="all,delete")
    candidate_profile = relationship("Candidate", back_populates="user", uselist=False, cascade="all,delete")
    screenings = relationship("Screening", back_populates="user", cascade="all,delete")
    notifications = relationship("Notification", back_populates="user", cascade="all,delete")
    otp_codes = relationship("OTPCode", back_populates="user", cascade="all,delete")


class Company(Base):
    __tablename__ = "companies"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String(200), nullable=False, index=True)
    domain = Column(String(200), unique=True, nullable=True, index=True)
    industry = Column(String(100), nullable=True)
    size = Column(String(50), nullable=True)  # 1-10, 11-50, 51-200, 201-500, 500+
    total_recruiters = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)

    recruiters = relationship("Recruiter", back_populates="company", cascade="all,delete")


class Recruiter(Base):
    __tablename__ = "recruiters"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    company_id = Column(String, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    job_title = Column(String(120), nullable=True)
    total_screenings = Column(Integer, default=0)
    total_candidates_scored = Column(Integer, default=0)

    user = relationship("User", back_populates="recruiter_profile")
    company = relationship("Company", back_populates="recruiters")


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    resume_url = Column(String(500), nullable=True)
    parsed_skills = Column(JSON, nullable=True)
    parsed_experience = Column(Integer, nullable=True)
    parsed_education = Column(Text, nullable=True)

    user = relationship("User", back_populates="candidate_profile")
    resumes = relationship("Resume", back_populates="candidate", cascade="all,delete")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String, primary_key=True, default=_uuid)
    candidate_id = Column(String, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    version = Column(Integer, default=1)
    raw_text = Column(Text, nullable=True)
    parsed_data = Column(JSON, nullable=True)
    uploaded_at = Column(DateTime, default=_now)

    candidate = relationship("Candidate", back_populates="resumes")


class Screening(Base):
    __tablename__ = "screenings"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    job_description = Column(Text, nullable=False)
    candidate_count = Column(Integer, default=0)
    top_score = Column(Float, default=0.0)
    top_candidate = Column(String(200), nullable=True)
    results_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=_now)

    user = relationship("User", back_populates="screenings")


class OTPCode(Base):
    """Email OTP verification codes, one active code per user at a time."""
    __tablename__ = "otp_codes"

    id         = Column(String, primary_key=True, default=_uuid)
    user_id    = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    code       = Column(String(10), nullable=False)
    purpose    = Column(String(30), nullable=False, default="email_verification")  # email_verification | password_reset
    expires_at = Column(DateTime, nullable=False)
    used       = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_now)

    user = relationship("User", back_populates="otp_codes")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False)
    category = Column(String(50), default="info")  # info | match | view | system
    created_at = Column(DateTime, default=_now)

    user = relationship("User", back_populates="notifications")
