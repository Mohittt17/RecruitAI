"""
ui/styles.py
============
Injects custom CSS that transforms Streamlit's default UI into a
production-grade SaaS dark-mode recruiting platform.

Design direction: Deep-space dark with indigo/violet accent palette,
editorial typography (Sora display + DM Sans body), subtle grain
texture, glowing KPI cards, and smooth transitions.
"""

import streamlit as st


def inject_styles() -> None:
    st.markdown("""
    <style>
    /* ── Google Fonts ───────────────────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@300;400;600;700;800&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;1,9..40,300&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── CSS Variables ──────────────────────────────────────────────── */
    :root {
        --bg-base:       #080c14;
        --bg-surface:    #0e1420;
        --bg-card:       #111827;
        --bg-card-hover: #161f30;
        --border:        #1e2a3a;
        --border-accent: #2d3f56;
        --indigo:        #6366f1;
        --violet:        #8b5cf6;
        --cyan:          #06b6d4;
        --emerald:       #10b981;
        --amber:         #f59e0b;
        --rose:          #f43f5e;
        --text-primary:  #f1f5f9;
        --text-secondary:#94a3b8;
        --text-muted:    #475569;
        --font-display:  'Sora', sans-serif;
        --font-body:     'DM Sans', sans-serif;
        --font-mono:     'JetBrains Mono', monospace;
        --radius:        12px;
        --radius-sm:     8px;
        --glow-indigo:   0 0 24px rgba(99,102,241,.20);
        --glow-cyan:     0 0 24px rgba(6,182,212,.15);
        --shadow-card:   0 4px 24px rgba(0,0,0,.45);
    }

    /* ── Global reset ───────────────────────────────────────────────── */
    html, body, [data-testid="stAppViewContainer"],
    [data-testid="stMain"], .main, .block-container {
        background-color: var(--bg-base) !important;
        color: var(--text-primary) !important;
        font-family: var(--font-body) !important;
    }
    .block-container {
        padding: 2rem 3rem 4rem !important;
        max-width: 1400px !important;
    }

    /* Hide default header / footer */
    #MainMenu, footer, header { visibility: hidden; }

    /* ── Subtle grain overlay on body ───────────────────────────────── */
    [data-testid="stAppViewContainer"]::before {
        content: '';
        position: fixed; inset: 0; z-index: 0; pointer-events: none;
        background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 512 512' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.75' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.035'/%3E%3C/svg%3E");
        opacity: .5;
    }

    /* ── Hero banner ────────────────────────────────────────────────── */
    .hero {
        text-align: center;
        padding: 3.5rem 1rem 2.5rem;
        position: relative;
    }
    .hero::after {
        content: '';
        position: absolute;
        bottom: 0; left: 50%; transform: translateX(-50%);
        width: 60%; height: 1px;
        background: linear-gradient(90deg, transparent, var(--indigo), var(--cyan), transparent);
    }
    .hero-eyebrow {
        font-family: var(--font-mono);
        font-size: .75rem; letter-spacing: .18em;
        color: var(--cyan); text-transform: uppercase;
        margin-bottom: .75rem;
    }
    .hero-title {
        font-family: var(--font-display);
        font-size: clamp(2.2rem, 5vw, 3.8rem);
        font-weight: 800; line-height: 1.1;
        background: linear-gradient(135deg, #e2e8f0 30%, var(--indigo) 60%, var(--cyan) 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text; margin-bottom: .75rem;
    }
    .hero-sub {
        font-size: 1.05rem; color: var(--text-secondary);
        max-width: 600px; margin: 0 auto 1.2rem;
        line-height: 1.7;
    }
    .hero-badges { display: flex; justify-content: center; gap: .6rem; flex-wrap: wrap; }
    .hero-badge {
        font-family: var(--font-mono); font-size: .72rem;
        padding: .3rem .8rem; border-radius: 99px;
        border: 1px solid var(--border-accent);
        color: var(--text-secondary); background: rgba(255,255,255,.03);
        letter-spacing: .05em;
    }

    /* ── Section card ───────────────────────────────────────────────── */
    .section-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 2rem;
        margin-bottom: 1.5rem;
        box-shadow: var(--shadow-card);
    }
    .section-title {
        font-family: var(--font-display);
        font-size: 1.25rem; font-weight: 700;
        color: var(--text-primary); margin: 0 0 1.25rem;
    }
    .field-label {
        font-size: .8rem; font-weight: 600; letter-spacing: .06em;
        text-transform: uppercase; color: var(--text-secondary);
        margin-bottom: .4rem;
    }
    .field-hint {
        font-size: .82rem; color: var(--text-muted); margin-top: .3rem;
    }

    /* ── Textarea ───────────────────────────────────────────────────── */
    .stTextArea textarea {
        background: var(--bg-surface) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-accent) !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
        font-size: .93rem !important; line-height: 1.65 !important;
        resize: vertical !important;
        transition: border-color .2s;
    }
    .stTextArea textarea:focus {
        border-color: var(--indigo) !important;
        box-shadow: var(--glow-indigo) !important;
    }

    /* ── File uploader ──────────────────────────────────────────────── */
    [data-testid="stFileUploader"] {
        border: 2px dashed var(--border-accent) !important;
        border-radius: var(--radius) !important;
        background: var(--bg-surface) !important;
        padding: 1rem !important;
        transition: border-color .2s;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: var(--indigo) !important;
    }

    /* ── Primary button ─────────────────────────────────────────────── */
    .stButton > button[kind="primary"],
    .stButton > button {
        background: linear-gradient(135deg, var(--indigo), var(--violet)) !important;
        color: #fff !important;
        border: none !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-display) !important;
        font-weight: 700 !important; font-size: 1rem !important;
        padding: .8rem 2rem !important; letter-spacing: .04em;
        cursor: pointer !important;
        box-shadow: 0 4px 20px rgba(99,102,241,.4) !important;
        transition: transform .15s, box-shadow .15s !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 30px rgba(99,102,241,.55) !important;
    }

    /* ── Tabs ───────────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: transparent !important;
        border-bottom: 1px solid var(--border) !important;
        gap: .2rem;
    }
    .stTabs [data-baseweb="tab"] {
        font-family: var(--font-display) !important;
        font-weight: 600 !important; font-size: .92rem !important;
        color: var(--text-secondary) !important;
        background: transparent !important;
        border-radius: var(--radius-sm) var(--radius-sm) 0 0 !important;
        padding: .65rem 1.2rem !important;
        border: none !important;
        transition: color .2s !important;
    }
    .stTabs [aria-selected="true"] {
        color: var(--text-primary) !important;
        background: rgba(99,102,241,.1) !important;
        border-bottom: 2px solid var(--indigo) !important;
    }
    .stTabs [data-baseweb="tab-panel"] {
        padding-top: 1.5rem !important;
    }

    /* ── Metric cards ───────────────────────────────────────────────── */
    .metric-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.25rem 1.5rem;
        text-align: center;
        transition: border-color .2s, transform .2s;
        box-shadow: var(--shadow-card);
    }
    .metric-card:hover {
        border-color: var(--indigo);
        transform: translateY(-3px);
        box-shadow: var(--glow-indigo);
    }
    .metric-icon { font-size: 1.6rem; margin-bottom: .4rem; }
    .metric-value {
        font-family: var(--font-display);
        font-size: 2rem; font-weight: 800;
        color: var(--text-primary); line-height: 1;
    }
    .metric-label {
        font-size: .78rem; font-weight: 600;
        color: var(--text-muted); text-transform: uppercase;
        letter-spacing: .07em; margin-top: .4rem;
    }

    /* ── Top candidate banner ───────────────────────────────────────── */
    .top-banner {
        background: linear-gradient(135deg, #0f172a, #1e1b4b);
        border: 1px solid rgba(99,102,241,.4);
        border-radius: var(--radius);
        padding: 1.75rem 2rem;
        display: flex; align-items: center; gap: 1.5rem;
        box-shadow: var(--glow-indigo);
        margin-bottom: 1.5rem;
    }
    .top-banner-crown { font-size: 2.5rem; }
    .top-banner-name {
        font-family: var(--font-display);
        font-size: 1.5rem; font-weight: 800;
        color: var(--text-primary);
    }
    .top-banner-sub { font-size: .9rem; color: var(--text-secondary); margin-top: .2rem; }
    .top-banner-score {
        margin-left: auto;
        font-family: var(--font-display);
        font-size: 2.8rem; font-weight: 800;
        background: linear-gradient(135deg, var(--indigo), var(--cyan));
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    /* ── Candidate cards ────────────────────────────────────────────── */
    .candidate-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.25rem 1.5rem;
        margin-bottom: .85rem;
        display: grid;
        grid-template-columns: 48px 1fr auto;
        gap: 1rem; align-items: start;
        transition: border-color .2s, transform .2s;
        box-shadow: var(--shadow-card);
    }
    .candidate-card:hover {
        border-color: var(--border-accent);
        transform: translateX(3px);
    }
    .candidate-rank {
        width: 44px; height: 44px;
        display: flex; align-items: center; justify-content: center;
        border-radius: 50%;
        background: rgba(99,102,241,.12);
        font-family: var(--font-display);
        font-weight: 800; font-size: 1rem;
        color: var(--indigo);
    }
    .rank-1 { background: rgba(251,191,36,.12) !important; color: #fbbf24 !important; }
    .rank-2 { background: rgba(148,163,184,.1) !important; color: #94a3b8 !important; }
    .rank-3 { background: rgba(234,138,88,.1) !important; color: #ea8a58 !important; }
    .cand-name {
        font-family: var(--font-display);
        font-weight: 700; font-size: 1rem;
        color: var(--text-primary); margin-bottom: .3rem;
    }
    .cand-meta { font-size: .83rem; color: var(--text-secondary); margin-bottom: .5rem; }
    .cand-skills { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .4rem; }
    .skill-chip {
        font-size: .72rem; padding: .2rem .65rem;
        border-radius: 99px;
        font-family: var(--font-mono);
    }
    .chip-matched { background: rgba(16,185,129,.12); color: #6ee7b7; border: 1px solid rgba(16,185,129,.2); }
    .chip-missing { background: rgba(244,63,94,.1); color: #fda4af; border: 1px solid rgba(244,63,94,.2); }
    .chip-tool    { background: rgba(6,182,212,.1);  color: #67e8f9; border: 1px solid rgba(6,182,212,.2); }
    .cand-score-block { text-align: right; }
    .cand-match-pct {
        font-family: var(--font-display);
        font-size: 1.8rem; font-weight: 800;
        color: var(--text-primary); line-height: 1;
    }
    .cand-readiness { font-size: .82rem; color: var(--text-secondary); margin-top: .25rem; }
    .cand-confidence { font-size: .78rem; color: var(--text-muted); margin-top: .15rem; }
    .gap-line {
        font-size: .8rem; color: var(--amber);
        margin-top: .4rem; font-style: italic;
    }

    /* ── Chart containers ───────────────────────────────────────────── */
    .chart-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.25rem;
        margin-bottom: 1.25rem;
        box-shadow: var(--shadow-card);
    }

    /* ── File badges ────────────────────────────────────────────────── */
    .file-badge {
        font-size: .78rem; font-family: var(--font-mono);
        padding: .25rem .7rem; border-radius: 99px;
        background: rgba(99,102,241,.12);
        border: 1px solid rgba(99,102,241,.3);
        color: #a5b4fc;
    }

    /* ── Search result cards ────────────────────────────────────────── */
    .search-result-card {
        display: flex; gap: 1rem; align-items: flex-start;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1rem 1.25rem;
        margin-bottom: .75rem;
        transition: border-color .2s;
    }
    .search-result-card:hover { border-color: var(--cyan); }
    .sr-rank {
        font-family: var(--font-display); font-weight: 800; font-size: 1.1rem;
        color: var(--cyan); min-width: 32px;
    }
    .sr-name {
        font-family: var(--font-display); font-weight: 700;
        font-size: 1rem; color: var(--text-primary); margin-bottom: .4rem;
    }
    .sr-scores { display: flex; gap: .5rem; margin-bottom: .5rem; }
    .score-pill {
        font-size: .72rem; font-family: var(--font-mono);
        padding: .2rem .7rem; border-radius: 99px;
    }
    .score-pill.purple { background: rgba(99,102,241,.15); color: #a5b4fc; border: 1px solid rgba(99,102,241,.3); }
    .score-pill.teal   { background: rgba(6,182,212,.12);  color: #67e8f9; border: 1px solid rgba(6,182,212,.25); }
    .sr-excerpt { font-size: .83rem; color: var(--text-secondary); line-height: 1.6; }

    /* ── Slider ─────────────────────────────────────────────────────── */
    .stSlider [data-baseweb="slider"] { padding: 0 !important; }

    /* ── Select box ─────────────────────────────────────────────────── */
    .stSelectbox > div > div {
        background: var(--bg-surface) !important;
        border-color: var(--border-accent) !important;
        color: var(--text-primary) !important;
        border-radius: var(--radius-sm) !important;
    }

    /* ── DataFrames ─────────────────────────────────────────────────── */
    .stDataFrame { border-radius: var(--radius) !important; }
    .stDataFrame [data-testid="stDataFrameResizable"] {
        background: var(--bg-surface) !important;
    }

    /* ── Progress bar ───────────────────────────────────────────────── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, var(--indigo), var(--cyan)) !important;
        border-radius: 99px !important;
    }

    /* ── Text input ─────────────────────────────────────────────────── */
    .stTextInput input {
        background: var(--bg-surface) !important;
        border: 1px solid var(--border-accent) !important;
        color: var(--text-primary) !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
    }
    .stTextInput input:focus {
        border-color: var(--cyan) !important;
        box-shadow: var(--glow-cyan) !important;
    }

    /* ── Expander ───────────────────────────────────────────────────── */
    .streamlit-expander {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: var(--radius) !important;
    }

    /* ── Alerts / info boxes ────────────────────────────────────────── */
    .stAlert { border-radius: var(--radius-sm) !important; }

    /* ── Download button ────────────────────────────────────────────── */
    .stDownloadButton > button {
        background: transparent !important;
        border: 1px solid var(--border-accent) !important;
        color: var(--text-secondary) !important;
        border-radius: var(--radius-sm) !important;
        font-family: var(--font-body) !important;
        font-weight: 500 !important;
        transition: border-color .2s, color .2s !important;
    }
    .stDownloadButton > button:hover {
        border-color: var(--indigo) !important;
        color: #a5b4fc !important;
    }
    </style>
    """, unsafe_allow_html=True)
