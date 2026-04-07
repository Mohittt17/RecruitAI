"""
backend/email_service.py
SMTP email service — sends OTP verification codes and welcome emails.
Supports Gmail SMTP (TLS) or any SMTP provider via .env config.
"""
import smtplib
import logging
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from backend.config import (
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
    SMTP_FROM_NAME, SMTP_FROM_EMAIL, SMTP_ENABLED,
)

logger = logging.getLogger("recruitai.email")


# ── OTP generation ─────────────────────────────────────────────────────────────

def generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP code."""
    return "".join(random.choices(string.digits, k=length))


# ── HTML templates ─────────────────────────────────────────────────────────────

def _otp_html(name: str, otp: str, expiry_minutes: int = 15) -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #0f172a; margin: 0; padding: 0; }}
    .wrapper {{ max-width: 560px; margin: 40px auto; background: #1e293b; border-radius: 16px; overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); padding: 32px 40px; text-align: center; }}
    .header h1 {{ color: #fff; margin: 0; font-size: 28px; letter-spacing: -0.5px; }}
    .header p {{ color: #c4b5fd; margin: 6px 0 0; font-size: 14px; }}
    .body {{ padding: 40px; color: #e2e8f0; }}
    .body h2 {{ color: #f1f5f9; font-size: 20px; margin-top: 0; }}
    .otp-box {{ background: #0f172a; border: 2px solid #6366f1; border-radius: 12px;
                text-align: center; padding: 24px; margin: 24px 0; letter-spacing: 12px;
                font-size: 38px; font-weight: 700; color: #a5b4fc; font-family: monospace; }}
    .note {{ background: #1a2744; border-left: 4px solid #f59e0b; padding: 12px 16px;
             border-radius: 0 8px 8px 0; color: #fcd34d; font-size: 13px; margin: 16px 0; }}
    .footer {{ padding: 20px 40px; border-top: 1px solid #334155; color: #64748b; font-size: 12px; text-align: center; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="header">
      <h1>🤖 RecruitAI</h1>
      <p>AI-Powered Talent Intelligence Platform</p>
    </div>
    <div class="body">
      <h2>Hi {name},</h2>
      <p>Please verify your email address using the code below to activate your RecruitAI account.</p>
      <div class="otp-box">{otp}</div>
      <div class="note">
        ⏱ This code expires in <strong>{expiry_minutes} minutes</strong>. Do not share it with anyone.
      </div>
      <p style="color:#94a3b8;font-size:13px;">
        If you didn't create a RecruitAI account, you can safely ignore this email.
      </p>
    </div>
    <div class="footer">© 2025 RecruitAI · AI Resume Intelligence Platform</div>
  </div>
</body>
</html>
"""


def _welcome_html(name: str, role: str) -> str:
    role_label = "Recruiter" if role == "recruiter" else "Candidate"
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #0f172a; margin: 0; padding: 0; }}
    .wrapper {{ max-width: 560px; margin: 40px auto; background: #1e293b; border-radius: 16px; overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); padding: 32px 40px; text-align: center; }}
    .header h1 {{ color: #fff; margin: 0; font-size: 28px; }}
    .body {{ padding: 40px; color: #e2e8f0; }}
    .badge {{ display: inline-block; background: #6366f1; color: #fff; padding: 4px 14px;
              border-radius: 99px; font-size: 13px; font-weight: 600; margin-bottom: 16px; }}
    .cta {{ display: block; width: fit-content; margin: 24px auto; padding: 14px 32px;
            background: linear-gradient(135deg,#6366f1,#8b5cf6); color: #fff !important;
            text-decoration: none; border-radius: 8px; font-weight: 600; text-align: center; }}
    .footer {{ padding: 20px 40px; border-top: 1px solid #334155; color: #64748b; font-size: 12px; text-align: center; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="header"><h1>🎉 Welcome to RecruitAI</h1></div>
    <div class="body">
      <span class="badge">{role_label}</span>
      <h2 style="color:#f1f5f9;margin-top:0;">You're all set, {name}!</h2>
      <p>Your account has been verified. You now have full access to the RecruitAI platform.</p>
      <p>
        {'As a <strong>Recruiter</strong>, you can upload candidate resumes, run AI-powered screening, and rank talent instantly.' 
         if role == 'recruiter' 
         else 'As a <strong>Candidate</strong>, you can upload your resume and get matched to job opportunities.'}
      </p>
    </div>
    <div class="footer">© 2025 RecruitAI · AI Resume Intelligence Platform</div>
  </div>
</body>
</html>
"""


# ── Core send function ─────────────────────────────────────────────────────────

def _send_email(to_email: str, subject: str, html_body: str) -> bool:
    """Send an HTML email via SMTP. Returns True on success."""
    if not SMTP_ENABLED:
        logger.warning("Email disabled (SMTP_ENABLED=false). Would have sent to %s: %s", to_email, subject)
        return True  # Soft-fail so dev flow still works

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM_EMAIL, to_email, msg.as_string())

        logger.info("Email sent to %s — %s", to_email, subject)
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed. Check SMTP_USER / SMTP_PASSWORD in .env")
        return False
    except smtplib.SMTPException as exc:
        logger.error("SMTP error sending to %s: %s", to_email, exc)
        return False
    except Exception as exc:
        logger.error("Unexpected email error: %s", exc)
        return False


# ── Public helpers ─────────────────────────────────────────────────────────────

def send_otp_email(to_email: str, name: str, otp: str, expiry_minutes: int = 15) -> bool:
    return _send_email(
        to_email,
        subject="Your RecruitAI Verification Code",
        html_body=_otp_html(name, otp, expiry_minutes),
    )


def send_welcome_email(to_email: str, name: str, role: str) -> bool:
    return _send_email(
        to_email,
        subject="Welcome to RecruitAI 🎉",
        html_body=_welcome_html(name, role),
    )
