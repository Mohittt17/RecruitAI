"""
core/vector_db.py
=================
FAISS vector index utilities for semantic candidate search.
Uses the same BERT model as scoring.py (loaded once, shared via cache).
"""

import numpy as np
import faiss
from core.scoring import _bert_model


# ─────────────────────────────────────────────────────────────────────────────
# Index
# ─────────────────────────────────────────────────────────────────────────────

MAX_CHARS = 2000   # truncation limit per resume (speed vs. accuracy trade-off)


def build_faiss_index(resume_texts: list[str]) -> faiss.IndexFlatIP:
    """
    Encode *resume_texts* with BERT and store them in a FAISS Inner-Product
    (cosine-equivalent after L2 normalisation) flat index.

    Returns
    -------
    faiss.IndexFlatIP
        Populated index ready for search.
    """
    model = _bert_model()
    embeddings = model.encode([t[:MAX_CHARS] for t in resume_texts], show_progress_bar=False)
    embeddings = np.array(embeddings, dtype="float32")

    # L2-normalise so inner product == cosine similarity
    faiss.normalize_L2(embeddings)

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    return index


def search_faiss(
    query: str,
    index: faiss.IndexFlatIP,
    resume_texts: list[str],
    resume_names: list[str],
    top_k: int = 5,
) -> list[dict]:
    """
    Semantic search over the FAISS index.

    Parameters
    ----------
    query        : Natural-language search string
    index        : Pre-built FAISS index (from build_faiss_index)
    resume_texts : Original text list (same order as the index)
    resume_names : Candidate file names (same order)
    top_k        : Number of results to return

    Returns
    -------
    list of dicts, each with keys:
        name       : str   — candidate file name
        excerpt    : str   — first 300 chars of resume
        similarity : float — cosine similarity (0–1)
    """
    model = _bert_model()
    query_vec = model.encode([query[:MAX_CHARS]])
    query_vec = np.array(query_vec, dtype="float32")
    faiss.normalize_L2(query_vec)

    top_k = min(top_k, index.ntotal)
    distances, indices = index.search(query_vec, top_k)

    results = []
    for dist, idx in zip(distances[0], indices[0]):
        if idx < 0:          # faiss returns -1 for empty slots
            continue
        results.append({
            "name":       resume_names[idx],
            "excerpt":    resume_texts[idx][:300].replace("\n", " ") + "…",
            "similarity": round(float(np.clip(dist, 0.0, 1.0)), 3),
        })

    return results
