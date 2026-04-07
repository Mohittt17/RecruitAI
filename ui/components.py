"""
ui/components.py
================
Reusable UI components for the RecruitAI Streamlit interface.
All components emit raw HTML via st.markdown(unsafe_allow_html=True).
"""

import streamlit as st
import pandas as pd


# ─────────────────────────────────────────────────────────────────────────────
# Hero
# ─────────────────────────────────────────────────────────────────────────────

def render_hero() -> None:
    st.markdown("""
    <div class="hero">
        <p class="hero-eyebrow">✦ Powered by BERT · FAISS · NLP</p>
        <h1 class="hero-title">RecruitAI</h1>
        <p class="hero-sub">
            Enterprise-grade AI recruiting intelligence. Rank, analyse,
            and compare candidates at scale — from individual PDFs to
            bulk ZIP and CSV pipelines.
        </p>
        <div class="hero-badges">
            <span class="hero-badge">Semantic Similarity</span>
            <span class="hero-badge">Skill Gap Detection</span>
            <span class="hero-badge">FAISS Vector Search</span>
            <span class="hero-badge">Bulk ZIP / CSV</span>
            <span class="hero-badge">Hiring Readiness</span>
        </div>
    </div>
    <br>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# KPI card
# ─────────────────────────────────────────────────────────────────────────────

def render_metric_card(container, label: str, value: str, icon: str) -> None:
    with container:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-icon">{icon}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Top candidate banner
# ─────────────────────────────────────────────────────────────────────────────

def render_top_candidate_banner(top_row: pd.Series) -> None:
    name    = top_row["Name"].replace(".pdf", "").replace("_", " ")
    match   = top_row["Match %"]
    ready   = top_row["Hiring Readiness"]
    exp     = top_row["Experience (yrs)"]
    skills  = top_row["Matched Skills"]
    missing = top_row["Missing Skills"]

    skill_snippet = ", ".join(skills[:5]) if skills else "—"
    gap_note = ""
    if missing:
        gap_str = ", ".join(missing[:3])
        gap_note = f'<div class="gap-line"> Missing: {gap_str}</div>'

    st.markdown(f"""
    <div class="top-banner">
        <div class="top-banner-crown"></div>
        <div>
            <div class="top-banner-name">{name}</div>
            <div class="top-banner-sub">
                {ready} &nbsp;·&nbsp; {exp} yrs experience
                &nbsp;·&nbsp; Skills: {skill_snippet}
            </div>
            {gap_note}
        </div>
        <div class="top-banner-score">{match:.1f}%</div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Candidate card
# ─────────────────────────────────────────────────────────────────────────────

def render_candidate_card(row: pd.Series, rank: int) -> None:
    name       = row["Name"].replace(".pdf", "").replace("_", " ")
    match      = row["Match %"]
    bert       = row["BERT Score"]
    source     = row["Source"]
    exp        = row["Experience (yrs)"]
    ready      = row["Hiring Readiness"]
    confidence = row["Confidence"]
    strength   = row["Resume Strength"]
    matched    = row["Matched Skills"]
    missing    = row["Missing Skills"]
    tools      = [t.strip() for t in row["Tools"].split(",") if t.strip()][:4]

    rank_class = {1: "rank-1", 2: "rank-2", 3: "rank-3"}.get(rank, "")

    # Build skill chips
    matched_chips = "".join(
        f'<span class="skill-chip chip-matched">{s}</span>' for s in matched[:5]
    )
    missing_chips = "".join(
        f'<span class="skill-chip chip-missing">−{s}</span>' for s in missing[:3]
    )
    tool_chips = "".join(
        f'<span class="skill-chip chip-tool">{t}</span>' for t in tools
    )

    gap_note = ""
    if missing:
        gap_str = ", ".join(missing[:3])
        gap_note = f'<div class="gap-line">⚠️ Needs: {gap_str}</div>'

    st.markdown(f"""
    <div class="candidate-card">
        <div class="candidate-rank {rank_class}">#{rank}</div>
        <div>
            <div class="cand-name">{name}</div>
            <div class="cand-meta">
                {source} &nbsp;·&nbsp;
                 {exp} yrs &nbsp;·&nbsp;
                 BERT {bert:.2f} &nbsp;·&nbsp;
                 Strength {strength:.0f}%
            </div>
            <div class="cand-skills">
                {matched_chips}{missing_chips}{tool_chips}
            </div>
            {gap_note}
        </div>
        <div class="cand-score-block">
            <div class="cand-match-pct">{match:.1f}%</div>
            <div class="cand-readiness">{ready}</div>
            <div class="cand-confidence">Confidence {confidence:.0%}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Skill badge (standalone, used in analytics)
# ─────────────────────────────────────────────────────────────────────────────

def render_skill_badge(skill: str, count: int, variant: str = "matched") -> None:
    st.markdown(
        f'<span class="skill-chip chip-{variant}">{skill} ({count})</span>',
        unsafe_allow_html=True,
    )
