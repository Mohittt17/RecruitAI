"""
backend/routes/auth_routes.py
Authentication endpoints:
  POST /api/auth/signup          — register, auto-send OTP
  POST /api/auth/verify-email    — verify OTP code
  POST /api/auth/resend-otp      — resend a fresh OTP
  POST /api/auth/login           — login (returns tokens)
  POST /api/auth/refresh         — rotate tokens via refresh token
  POST /api/auth/google          — Google OAuth sign-in
  GET  /api/auth/me              — get current user profile
"""
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Recruiter, Candidate, Company, OTPCode
from backend.schemas import (
    SignupRequest, LoginRequest, GoogleAuthRequest,
    TokenResponse, RefreshRequest, UserResponse,
    OTPVerifyRequest, ResendOTPRequest,
)
from backend.auth import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, verify_google_token,
)
from backend.email_service import generate_otp, send_otp_email, send_welcome_email
from backend.config import OTP_EXPIRE_MINUTES, OTP_LENGTH

logger = logging.getLogger("recruitai.auth")
router = APIRouter(prefix="/auth", tags=["auth"])


# ── Helpers ────────────────────────────────────────────────────────────────────

def _extract_domain(email: str) -> str:
    return email.split("@")[-1].lower()


def _get_or_create_company(
    db: Session,
    company_name: str,
    domain: str = None,
    industry: str = None,
    size: str = None,
) -> Company:
    if domain:
        existing = db.query(Company).filter(Company.domain == domain).first()
        if existing:
            existing.total_recruiters += 1
            return existing
    if company_name:
        existing = db.query(Company).filter(Company.name == company_name).first()
        if existing:
            existing.total_recruiters += 1
            return existing
    company = Company(
        name=company_name or "Unknown",
        domain=domain,
        industry=industry,
        size=size,
        total_recruiters=1,
    )
    db.add(company)
    db.flush()
    return company


def _build_tokens(user: User) -> TokenResponse:
    data = {"sub": user.id, "email": user.email, "role": user.role}
    return TokenResponse(
        access_token=create_access_token(data),
        refresh_token=create_refresh_token(data),
        user=UserResponse.model_validate(user),
    )


def _create_otp(db: Session, user: User, purpose: str = "email_verification") -> str:
    """Invalidate old codes for this user+purpose and create a fresh one."""
    db.query(OTPCode).filter(
        OTPCode.user_id == user.id,
        OTPCode.purpose == purpose,
        OTPCode.used == False,
    ).update({"used": True})

    code = generate_otp(OTP_LENGTH)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRE_MINUTES)
    otp = OTPCode(user_id=user.id, code=code, purpose=purpose, expires_at=expires_at)
    db.add(otp)
    db.flush()
    return code


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(
    req: SignupRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Register a new user. Sends a 6-digit OTP to their email.
    Account is NOT active until /verify-email is called.
    """
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    user = User(
        name=req.name,
        email=req.email,
        password_hash=hash_password(req.password),
        role=req.role,
        auth_provider="email",
        is_verified=False,
    )
    db.add(user)
    db.flush()

    if req.role == "recruiter":
        domain = req.company_domain or _extract_domain(req.email)
        company = _get_or_create_company(
            db, req.company_name or "Unknown", domain, req.industry, req.company_size
        )
        db.add(Recruiter(user_id=user.id, company_id=company.id, job_title=req.job_title))
    else:
        db.add(Candidate(user_id=user.id))

    otp_code = _create_otp(db, user)
    db.commit()
    db.refresh(user)

    # Send OTP in background so API responds instantly
    background_tasks.add_task(send_otp_email, user.email, user.name, otp_code, OTP_EXPIRE_MINUTES)
    logger.info("Signup: %s (%s) — OTP dispatched", user.email, user.role)

    return {
        "message": f"Account created. A verification code has been sent to {user.email}.",
        "user_id": user.id,
        "email": user.email,
        "requires_verification": True,
    }


@router.post("/verify-email", response_model=TokenResponse)
def verify_email(
    req: OTPVerifyRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Verify email with the OTP code. Returns JWT tokens on success.
    """
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No account found for this email")

    if user.is_verified:
        # Already verified — just log them in
        return _build_tokens(user)

    now = datetime.now(timezone.utc)
    otp = (
        db.query(OTPCode)
        .filter(
            OTPCode.user_id == user.id,
            OTPCode.code == req.code,
            OTPCode.purpose == "email_verification",
            OTPCode.used == False,
        )
        .first()
    )

    if not otp:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid verification code")

    # Make expires_at timezone-aware if it isn't
    exp = otp.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if now > exp:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Verification code has expired. Please request a new one."
        )

    otp.used = True
    user.is_verified = True
    db.commit()
    db.refresh(user)

    background_tasks.add_task(send_welcome_email, user.email, user.name, user.role)
    logger.info("Email verified: %s", user.email)

    return _build_tokens(user)


@router.post("/resend-otp", status_code=status.HTTP_200_OK)
def resend_otp(
    req: ResendOTPRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Resend a fresh OTP to the user's email."""
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No account found for this email")
    if user.is_verified:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email is already verified")

    otp_code = _create_otp(db, user)
    db.commit()

    background_tasks.add_task(send_otp_email, user.email, user.name, otp_code, OTP_EXPIRE_MINUTES)
    logger.info("OTP resent to %s", user.email)

    return {"message": f"A new verification code has been sent to {user.email}."}


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not user.password_hash:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not verify_password(req.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not user.is_verified:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Email not verified. Please check your inbox for the verification code."
        )
    return _build_tokens(user)


@router.post("/google", response_model=TokenResponse)
async def google_auth(req: GoogleAuthRequest, db: Session = Depends(get_db)):
    info = await verify_google_token(req.token)
    if not info:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid Google token")

    user = db.query(User).filter(User.email == info["email"]).first()
    if not user:
        user = User(
            name=info["name"],
            email=info["email"],
            role=req.role or "candidate",
            auth_provider="google",
            avatar_url=info.get("avatar_url"),
            is_verified=True,   # Google verifies the email for us
        )
        db.add(user)
        db.flush()
        if user.role == "recruiter":
            domain = _extract_domain(info["email"])
            company = _get_or_create_company(
                db, req.company_name or f"{info['name']}'s Company", domain
            )
            db.add(Recruiter(user_id=user.id, company_id=company.id))
        else:
            db.add(Candidate(user_id=user.id))
        db.commit()
        db.refresh(user)

    return _build_tokens(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(req: RefreshRequest, db: Session = Depends(get_db)):
    payload = decode_token(req.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return _build_tokens(user)


# ── Auth dependency (used by all protected routes) ─────────────────────────────

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing authorization token")
    payload = decode_token(auth[7:])
    if not payload or payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user)
