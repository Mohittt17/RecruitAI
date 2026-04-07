"""
core/parser.py
==============
Text extraction utilities for PDF, CSV, and ZIP sources.
All functions return plain UTF-8 strings suitable for NLP processing.
"""

import io
import os
import re

import pdfplumber


# ─────────────────────────────────────────────────────────────────────────────
# PDF
# ─────────────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(source) -> str:
    """
    Extract plain text from a PDF.

    Parameters
    ----------
    source : str | pathlib.Path | file-like
        A filesystem path OR a Streamlit UploadedFile / BytesIO object.

    Returns
    -------
    str
        Concatenated text from all pages.  Empty string on failure.
    """
    try:
        if isinstance(source, (str, os.PathLike)):
            cm = pdfplumber.open(source)
        else:
            # Streamlit UploadedFile or BytesIO → read bytes first
            raw = source.read() if hasattr(source, "read") else source
            cm = pdfplumber.open(io.BytesIO(raw))

        text_parts = []
        with cm as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        return "\n".join(text_parts)

    except Exception:
        return ""


# ─────────────────────────────────────────────────────────────────────────────
# CSV  (structured candidate data)
# ─────────────────────────────────────────────────────────────────────────────

# Column aliases (lowercase) → canonical field names
_FIELD_MAP: dict[str, str] = {
    "name":         "name",
    "candidate":    "name",
    "full name":    "name",
    "skills":       "skills",
    "skill":        "skills",
    "experience":   "experience",
    "exp":          "experience",
    "years":        "experience",
    "education":    "education",
    "edu":          "education",
    "degree":       "education",
    "summary":      "summary",
    "bio":          "summary",
    "about":        "summary",
    "tools":        "tools",
    "technologies": "tools",
    "tech stack":   "tools",
    "certifications":"certifications",
    "certs":        "certifications",
    "projects":     "projects",
}


def extract_text_from_csv_row(row) -> str:
    """
    Convert a pandas Series (one CSV row) into a prose-style text block
    that the NLP pipeline can score exactly like a parsed PDF.

    Unknown column names are still included as generic key-value pairs
    so no information is lost.
    """
    canonical: dict[str, list[str]] = {}
    extras: list[str] = []

    for raw_col, value in row.items():
        if not isinstance(value, str):
            value = "" if (value != value) else str(value)  # NaN → ""
        value = value.strip()
        if not value:
            continue

        col_lower = str(raw_col).lower().strip()
        field = _FIELD_MAP.get(col_lower)

        if field:
            canonical.setdefault(field, []).append(value)
        else:
            extras.append(f"{raw_col}: {value}")

    lines: list[str] = []

    if "name" in canonical:
        lines.append(f"Candidate: {' '.join(canonical['name'])}")

    if "summary" in canonical:
        lines.append("Summary: " + " ".join(canonical["summary"]))

    if "experience" in canonical:
        lines.append("Experience: " + " ".join(canonical["experience"]))

    if "education" in canonical:
        lines.append("Education: " + " ".join(canonical["education"]))

    if "skills" in canonical:
        lines.append("Skills: " + " ".join(canonical["skills"]))

    if "tools" in canonical:
        lines.append("Tools and Technologies: " + " ".join(canonical["tools"]))

    if "certifications" in canonical:
        lines.append("Certifications: " + " ".join(canonical["certifications"]))

    if "projects" in canonical:
        lines.append("Projects: " + " ".join(canonical["projects"]))

    lines.extend(extras)

    return "\n".join(lines)
