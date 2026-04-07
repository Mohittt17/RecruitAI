
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# ── JWT ────────────────────────────────────
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# ── Database ───────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./recruitai.db")

# ── Google OAuth ───────────────────────────
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

# ── Frontend ───────────────────────────────
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8502")

# ── Email / SMTP ────────────────────────────
SMTP_ENABLED  = os.getenv("SMTP_ENABLED", "false").lower() == "true"
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", SMTP_USER)
SMTP_FROM_NAME  = os.getenv("SMTP_FROM_NAME", "RecruitAI")

# ── OTP ────────────────────────────────────
OTP_EXPIRE_MINUTES = int(os.getenv("OTP_EXPIRE_MINUTES", "15"))
OTP_LENGTH         = int(os.getenv("OTP_LENGTH", "6"))
