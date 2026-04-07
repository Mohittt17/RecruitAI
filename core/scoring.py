"""
core/scoring.py
===============
All scoring and ranking logic for RecruitAI.

Hybrid Score  = 0.50 × BERT + 0.20 × TF-IDF + 0.20 × SkillMatch + 0.10 × Experience
Resume Strength assesses overall resume quality independent of the JD.
Hiring Readiness categorises candidates into three actionable tiers.
"""

from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer


# ─────────────────────────────────────────────────────────────────────────────
# Model (loaded once per session via LRU cache)
# ─────────────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _bert_model() -> SentenceTransformer:
    """Load and cache the BERT embedding model."""
    return SentenceTransformer("all-mpnet-base-v2")


# ─────────────────────────────────────────────────────────────────────────────
# Similarity functions
# ─────────────────────────────────────────────────────────────────────────────

def compute_tfidf_similarity(job_desc: str, resume_texts: list[str]) -> np.ndarray:
    """
    TF-IDF cosine similarity between the job description and each resume.

    Returns
    -------
    np.ndarray  shape (n_resumes,) with values in [0, 1]
    """
    docs = [job_desc] + resume_texts
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=8000)
    tfidf_matrix = vec.fit_transform(docs)
    sims = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])
    return sims[0]


def compute_bert_similarity(job_desc: str, resume_texts: list[str]) -> np.ndarray:
    """
    Sentence-BERT cosine similarity between the job description and each resume.

    Long texts are truncated to the first 512 tokens by the model internally.

    Returns
    -------
    np.ndarray  shape (n_resumes,) with values approximately in [0, 1]
                (can be slightly negative for very different texts; clipped below)
    """
    model = _bert_model()
    # Truncate input text to keep things fast; BERT truncates anyway but
    # slicing here avoids encoding thousands of tokens in the tokeniser.
    MAX_CHARS = 2000
    job_emb = model.encode([job_desc[:MAX_CHARS]])
    res_embs = model.encode([t[:MAX_CHARS] for t in resume_texts])
    sims = cosine_similarity(job_emb, res_embs)[0]
    return np.clip(sims, 0.0, 1.0)


# ─────────────────────────────────────────────────────────────────────────────
# Composite scoring
# ─────────────────────────────────────────────────────────────────────────────

_WEIGHTS = {
    "bert":        0.50,
    "tfidf":       0.20,
    "skill_match": 0.20,
    "experience":  0.10,
}


def compute_hybrid_score(
    bert_score: float,
    tfidf_score: float,
    skill_match_ratio: float,
    experience_component: float,
) -> float:
    """
    Weighted hybrid ATS score in [0, 1].

    Parameters
    ----------
    bert_score          : BERT cosine similarity        (0–1)
    tfidf_score         : TF-IDF cosine similarity      (0–1)
    skill_match_ratio   : matched_skills / total_job_skills (0–1)
    experience_component: min(years / 10, 1.0)          (0–1)
    """
    score = (
        _WEIGHTS["bert"]        * bert_score +
        _WEIGHTS["tfidf"]       * tfidf_score +
        _WEIGHTS["skill_match"] * skill_match_ratio +
        _WEIGHTS["experience"]  * experience_component
    )
    return round(float(np.clip(score, 0.0, 1.0)), 4)


def compute_resume_strength(
    resume_text: str,
    experience_years: int,
    unique_skills_count: int,
) -> float:
    """
    Resume Strength Score — quality independent of any specific JD.

    Factors
    -------
    - Text length (proxy for detail / completeness)  weight 20%
    - Years of experience                            weight 40%
    - Unique skills count                            weight 40%

    Returns float in [0, 1].
    """
    length_score  = min(len(resume_text) / 4000, 1.0)
    exp_score     = min(experience_years / 15.0, 1.0)
    skills_score  = min(unique_skills_count / 20.0, 1.0)

    strength = 0.20 * length_score + 0.40 * exp_score + 0.40 * skills_score
    return round(float(np.clip(strength, 0.0, 1.0)), 4)


def compute_hiring_readiness(
    hybrid_score: float,
    skill_match_ratio: float,
    experience_component: float,
) -> str:
    """
    Classify a candidate into one of three actionable tiers.

    Returns
    -------
    "🟢 Ready"       — Strong across all dimensions
    "🟡 Potential"   — Good core match, some gaps
    "🔴 Needs Work"  — Significant gaps or low overall match
    """
    avg = (hybrid_score + skill_match_ratio + experience_component) / 3.0

    if avg >= 0.60 and skill_match_ratio >= 0.50:
        return "🟢 Ready"
    elif avg >= 0.35 or skill_match_ratio >= 0.35:
        return "🟡 Potential"
    else:
        return "🔴 Needs Work"
