"""
core/nlp.py
===========
NLP utilities: skill extraction, experience parsing, tool detection,
and skill-gap analysis.  Uses spaCy + a curated skills database.
"""

import re
from functools import lru_cache

import spacy


# ─────────────────────────────────────────────────────────────────────────────
# Skills / Tools database
# ─────────────────────────────────────────────────────────────────────────────

SKILLS_DB: list[str] = [
    # Languages
    "python", "java", "javascript", "typescript", "r", "scala", "go", "rust",
    "c++", "c#", "swift", "kotlin", "ruby", "php", "matlab",
    # ML / DL
    "machine learning", "deep learning", "nlp", "natural language processing",
    "computer vision", "reinforcement learning", "transfer learning",
    "generative ai", "llm", "large language models",
    # Frameworks
    "tensorflow", "pytorch", "keras", "scikit-learn", "xgboost", "lightgbm",
    "hugging face", "transformers", "bert", "gpt", "spacy", "nltk",
    "fastai", "jax", "onnx",
    # Data
    "sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch",
    "bigquery", "snowflake", "databricks", "spark", "hadoop", "kafka",
    "airflow", "dbt", "pandas", "numpy", "matplotlib", "seaborn", "plotly",
    # Cloud / DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "terraform",
    "ci/cd", "github actions", "jenkins", "ansible", "linux",
    # Web / API
    "fastapi", "flask", "django", "react", "vue", "angular", "node.js",
    "graphql", "rest api", "microservices",
    # Tools
    "git", "jira", "confluence", "tableau", "power bi", "excel",
    "looker", "superset", "jupyter", "vscode",
    # Soft / process
    "agile", "scrum", "product management", "data analysis",
    "statistical analysis", "a/b testing", "mlops", "data engineering",
    "data science", "business intelligence",
]

TOOLS_DB: list[str] = [
    "git", "docker", "kubernetes", "jira", "confluence", "airflow",
    "kafka", "spark", "aws", "azure", "gcp", "terraform", "jenkins",
    "github", "gitlab", "bitbucket", "figma", "postman", "notion",
    "tableau", "power bi", "looker", "snowflake", "databricks",
    "elasticsearch", "redis", "nginx", "linux", "bash",
]


# ─────────────────────────────────────────────────────────────────────────────
# Model loading (cached so spaCy loads only once per session)
# ─────────────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_nlp():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        # Fallback: blank model — entity recognition won't work but skill
        # extraction via PhraseMatcher still will.
        return spacy.blank("en")


@lru_cache(maxsize=1)
def _get_matcher():
    from spacy.matcher import PhraseMatcher
    nlp = _get_nlp()
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(s) for s in SKILLS_DB]
    matcher.add("SKILLS", patterns)
    return matcher


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def extract_skills(text: str) -> list[str]:
    """
    Return a de-duplicated list of skills found in *text* using
    PhraseMatcher against SKILLS_DB.
    """
    nlp = _get_nlp()
    matcher = _get_matcher()
    doc = nlp(text.lower())
    found = set()
    for _, start, end in matcher(doc):
        found.add(doc[start:end].text)
    return sorted(found)


def extract_experience_years(text: str) -> int:
    """
    Heuristically extract the maximum years-of-experience mentioned in *text*.
    Uses regex patterns that cover common resume phrasings.

    Returns 0 when no years are detected.
    """
    patterns = [
        r"(\d+)\s*\+?\s*(?:year|yr)s?\s*of\s*(?:professional\s+)?experience",
        r"experience\s*(?:of\s*)?(\d+)\s*\+?\s*(?:year|yr)s?",
        r"(\d+)\s*\+?\s*(?:year|yr)s?\s*(?:in|of)",
        r"(?:worked|working)\s+for\s+(\d+)\s*(?:year|yr)s?",
    ]
    years: list[int] = []
    text_lower = text.lower()

    for pat in patterns:
        for m in re.findall(pat, text_lower):
            try:
                val = int(m)
                if 0 < val < 50:   # sanity check
                    years.append(val)
            except ValueError:
                pass

    # spaCy DATE entities as fallback
    try:
        nlp = _get_nlp()
        doc = nlp(text[:3000])          # limit for speed
        for ent in doc.ents:
            if ent.label_ == "DATE" and re.search(r"\d", ent.text):
                if "year" in ent.text.lower() or "yr" in ent.text.lower():
                    digits = re.findall(r"\d+", ent.text)
                    for d in digits:
                        val = int(d)
                        if 0 < val < 50:
                            years.append(val)
    except Exception:
        pass

    return max(years) if years else 0


def extract_tools_technologies(text: str) -> list[str]:
    """
    Return de-duplicated tools / technologies mentioned in *text*
    by checking against TOOLS_DB (a subset / extension of SKILLS_DB).
    """
    combined = list(set(SKILLS_DB + TOOLS_DB))
    text_lower = text.lower()
    found = {tool for tool in combined if tool in text_lower}
    return sorted(found)


def skill_gap_analysis(job_description: str, resume_text: str):
    """
    Compare skills required by the job against those found in the resume.

    Returns
    -------
    matched  : list[str]   Skills present in both
    missing  : list[str]   Skills required but absent from the resume
    """
    job_skills    = set(extract_skills(job_description))
    resume_skills = set(extract_skills(resume_text))
    matched = sorted(job_skills & resume_skills)
    missing = sorted(job_skills - resume_skills)
    return matched, missing
