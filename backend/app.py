"""
RecruitAI — Production-Grade AI Resume Intelligence Platform
============================================================
Modular, scalable, and deployment-ready recruiting system powered by
BERT semantic similarity, TF-IDF, FAISS vector search, and Streamlit.
"""

import streamlit as st

# ── Page config MUST be first Streamlit call ──────────────────────────────────
st.set_page_config(
    page_title="RecruitAI",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import os, io, re, zipfile, tempfile
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter

from core.parser    import extract_text_from_pdf, extract_text_from_csv_row
from core.nlp       import (
    extract_skills, extract_experience_years,
    extract_tools_technologies, skill_gap_analysis,
)
from core.scoring   import (
    compute_tfidf_similarity, compute_bert_similarity,
    compute_hybrid_score, compute_resume_strength,
    compute_hiring_readiness,
)
from core.vector_db import build_faiss_index, search_faiss
from ui.styles      import inject_styles
from ui.components  import (
    render_hero, render_metric_card, render_candidate_card,
    render_skill_badge, render_top_candidate_banner,
)

# ── Inject custom CSS ──────────────────────────────────────────────────────────
inject_styles()

# ═══════════════════════════════════════════════════════════════════════════════
#  HERO SECTION
# ═══════════════════════════════════════════════════════════════════════════════
render_hero()

# ═══════════════════════════════════════════════════════════════════════════════
#  INPUT PANEL
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-card">', unsafe_allow_html=True)
st.markdown('<h2 class="section-title">🔍 New Screening Session</h2>', unsafe_allow_html=True)

col_jd, col_upload = st.columns([1.1, 0.9], gap="large")

with col_jd:
    st.markdown('<p class="field-label">Job Description</p>', unsafe_allow_html=True)
    job_description = st.text_area(
        label="job_description",
        label_visibility="collapsed",
        placeholder=(
            "Paste the full job description here…\n\n"
            "e.g. We are looking for a Senior ML Engineer with 5+ years "
            "experience in Python, TensorFlow, NLP, and cloud platforms (AWS/GCP)."
        ),
        height=220,
        key="job_desc_input",
    )

with col_upload:
    st.markdown('<p class="field-label">Upload Resumes</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="field-hint">Supports individual PDFs, a ZIP of PDFs, or a structured CSV</p>',
        unsafe_allow_html=True,
    )
    uploaded_files = st.file_uploader(
        label="upload",
        label_visibility="collapsed",
        type=["pdf", "zip", "csv"],
        accept_multiple_files=True,
        key="file_uploader",
    )

    if uploaded_files:
        counts = {"pdf": 0, "zip": 0, "csv": 0}
        for f in uploaded_files:
            ext = f.name.rsplit(".", 1)[-1].lower()
            if ext in counts:
                counts[ext] += 1
        tags = []
        if counts["pdf"]:  tags.append(f"📄 {counts['pdf']} PDF{'s' if counts['pdf']>1 else ''}")
        if counts["zip"]:  tags.append(f"🗜 {counts['zip']} ZIP")
        if counts["csv"]:  tags.append(f"📊 {counts['csv']} CSV")
        st.markdown(
            " &nbsp; ".join(f'<span class="file-badge">{t}</span>' for t in tags),
            unsafe_allow_html=True,
        )

st.markdown("</div>", unsafe_allow_html=True)

# ── Run button ─────────────────────────────────────────────────────────────────
_, btn_col, _ = st.columns([1, 1, 1])
with btn_col:
    run_screening = st.button(" Run Analytics", use_container_width=True, key="run_btn")

# ═══════════════════════════════════════════════════════════════════════════════
#  SCREENING PIPELINE
# ════════════════════════════════════════════════════════════════════════════
if run_screening:
    if not job_description.strip():
        st.error("Please enter a job description before running the screening.")
        st.stop()
    if not uploaded_files:
        st.error("Please upload at least one resume (PDF / ZIP / CSV).")
        st.stop()

    # ── 1. Collect resume data ──────────────────────────────────────────────
    resume_records = []   # list of {"name": str, "text": str, "source": str}
    errors = []

    progress_bar = st.progress(0, text="Extracting resumes…")

    for uploaded_file in uploaded_files:
        ext = uploaded_file.name.rsplit(".", 1)[-1].lower()

        if ext == "pdf":
            text = extract_text_from_pdf(uploaded_file)
            if text.strip():
                resume_records.append({"name": uploaded_file.name, "text": text, "source": "PDF"})
            else:
                errors.append(f"Could not extract text from {uploaded_file.name}")

        elif ext == "zip":
            with tempfile.TemporaryDirectory() as tmpdir:
                zip_bytes = uploaded_file.read()
                with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
                    pdf_members = [m for m in zf.namelist() if m.lower().endswith(".pdf")]
                    for member in pdf_members:
                        zf.extract(member, tmpdir)
                        pdf_path = os.path.join(tmpdir, member)
                        text = extract_text_from_pdf(pdf_path)
                        base_name = os.path.basename(member)
                        if text.strip():
                            resume_records.append({"name": base_name, "text": text, "source": "ZIP"})
                        else:
                            errors.append(f"Could not extract text from {base_name} (inside ZIP)")

        elif ext == "csv":
            try:
                df_csv = pd.read_csv(uploaded_file)
                df_csv.columns = [c.strip().lower() for c in df_csv.columns]
                for _, row in df_csv.iterrows():
                    text = extract_text_from_csv_row(row)
                    name = str(row.get("name", row.get("candidate", f"Candidate_{len(resume_records)+1}")))
                    resume_records.append({"name": name, "text": text, "source": "CSV"})
            except Exception as e:
                errors.append(f"Error reading CSV {uploaded_file.name}: {e}")

    if errors:
        for err in errors:
            st.warning(f"⚠️ {err}")

    if not resume_records:
        st.error("No resumes could be extracted from the uploaded files.")
        st.stop()

    total = len(resume_records)
    progress_bar.progress(20, text=f"Found {total} resume(s). Running NLP pipeline…")

    # ── 2. NLP extraction ──────────────────────────────────────────────────
    names  = [r["name"]  for r in resume_records]
    texts  = [r["text"]  for r in resume_records]
    sources= [r["source"] for r in resume_records]

    job_skills = extract_skills(job_description)
    total_job_skills = len(job_skills) or 1

    progress_bar.progress(35, text="Computing TF-IDF similarities…")
    tfidf_scores = compute_tfidf_similarity(job_description, texts)

    progress_bar.progress(55, text="Running BERT semantic similarity…")
    bert_scores  = compute_bert_similarity(job_description, texts)

    progress_bar.progress(70, text="Building FAISS vector index…")
    faiss_index  = build_faiss_index(texts)

    progress_bar.progress(80, text="Scoring and ranking candidates…")

    rows = []
    for i, rec in enumerate(resume_records):
        text = rec["text"]
        skills_found   = extract_skills(text)
        exp_years      = extract_experience_years(text)
        tools          = extract_tools_technologies(text)
        matched, missing = skill_gap_analysis(job_description, text)

        skill_match_ratio = len(matched) / total_job_skills
        exp_component     = min(exp_years / 10.0, 1.0)

        hybrid      = compute_hybrid_score(bert_scores[i], tfidf_scores[i], skill_match_ratio, exp_component)
        strength    = compute_resume_strength(text, exp_years, len(skills_found))
        readiness   = compute_hiring_readiness(hybrid, skill_match_ratio, exp_component)
        confidence  = round(min(0.5 + hybrid * 0.5, 1.0), 2)

        rows.append({
            "Name":            rec["name"],
            "Source":          rec["source"],
            "Match %":         round(hybrid * 100, 1),
            "ATS Score":       round(hybrid, 3),
            "BERT Score":      round(bert_scores[i], 3),
            "TFIDF Score":     round(tfidf_scores[i], 3),
            "Skill Match %":   round(skill_match_ratio * 100, 1),
            "Experience (yrs)":exp_years,
            "Resume Strength": round(strength * 100, 1),
            "Hiring Readiness":readiness,
            "Confidence":      confidence,
            "Skills":          ", ".join(skills_found),
            "Tools":           ", ".join(tools),
            "Matched Skills":  matched,
            "Missing Skills":  missing,
            "Resume Text":     text,
        })

    results_df = pd.DataFrame(rows).sort_values("ATS Score", ascending=False).reset_index(drop=True)
    st.session_state["results_df"]  = results_df
    st.session_state["faiss_index"] = faiss_index
    st.session_state["resume_names"]= names
    st.session_state["resume_texts"] = texts
    st.session_state["job_desc"]    = job_description

    progress_bar.progress(100, text="Done!")
    progress_bar.empty()

    st.success(f" Screening complete — {total} candidate(s) ranked.")

# ═══════════════════════════════════════════════════════════════════════════════
#  RESULTS DISPLAY
# ═══════════════════════════════════════════════════════════════════════════════
if "results_df" in st.session_state:
    results_df   = st.session_state["results_df"]
    faiss_index  = st.session_state["faiss_index"]
    resume_texts = st.session_state["resume_texts"]
    resume_names = st.session_state["resume_names"]
    job_desc_saved = st.session_state.get("job_desc", "")

    # ── Tabs ──────────────────────────────────────────────────────────────
    tab_overview, tab_candidates, tab_analytics, tab_search = st.tabs([
        "📊 Overview", "👥 Candidates", "📈 Analytics", "🔎 Semantic Search"
    ])

    # ═══════════════════════════════════════════════════════
    #  TAB 1: OVERVIEW
    # ═══════════════════════════════════════════════════════
    with tab_overview:
        top = results_df.iloc[0]
        render_top_candidate_banner(top)

        st.markdown("<br>", unsafe_allow_html=True)

        # KPI Row
        c1, c2, c3, c4, c5 = st.columns(5)
        threshold = 60.0
        above = int((results_df["Match %"] >= threshold).sum())

        render_metric_card(c1, "Total Resumes",       str(len(results_df)),                          "📁")
        render_metric_card(c2, "Avg Match Score",     f"{results_df['Match %'].mean():.1f}%",        "📊")
        render_metric_card(c3, "Top Score",           f"{results_df['Match %'].max():.1f}%",         "🏆")
        render_metric_card(c4, f"Above {threshold}%", str(above),                                    "✅")
        render_metric_card(c5, "Avg Experience",      f"{results_df['Experience (yrs)'].mean():.1f} yrs","📅")

        st.markdown("<br>", unsafe_allow_html=True)

        # Score distribution
        col_hist, col_pie = st.columns(2, gap="large")

        with col_hist:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            fig_hist = px.histogram(
                results_df, x="Match %", nbins=10,
                title="Score Distribution",
                color_discrete_sequence=["#6366f1"],
                template="plotly_dark",
            )
            fig_hist.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0", title_font_size=16,
                margin=dict(t=40, b=20, l=10, r=10),
                bargap=0.1,
            )
            fig_hist.add_vline(x=threshold, line_dash="dash", line_color="#f59e0b",
                               annotation_text=f"Threshold {threshold}%", annotation_font_color="#f59e0b")
            st.plotly_chart(fig_hist, use_container_width=True, config={"displayModeBar": False})
            st.markdown("</div>", unsafe_allow_html=True)

        with col_pie:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            src_counts = results_df["Source"].value_counts()
            fig_pie = px.pie(
                values=src_counts.values, names=src_counts.index,
                title="Resumes by Source",
                color_discrete_sequence=["#6366f1","#8b5cf6","#06b6d4"],
                template="plotly_dark",
                hole=0.45,
            )
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0",
                title_font_size=16, margin=dict(t=40, b=10, l=10, r=10),
            )
            st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})
            st.markdown("</div>", unsafe_allow_html=True)

        # Top 10 bar chart
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        top10 = results_df.head(10).copy()
        top10["Label"] = top10["Name"].apply(lambda x: x.replace(".pdf","").replace("_"," ")[:30])
        fig_bar = px.bar(
            top10, x="Label", y="Match %", color="Match %",
            color_continuous_scale=["#4f46e5","#8b5cf6","#06b6d4"],
            title="Top 10 Candidate Scores", template="plotly_dark",
            text="Match %",
        )
        fig_bar.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0", title_font_size=16,
            margin=dict(t=50, b=40, l=10, r=10),
            coloraxis_showscale=False, showlegend=False,
        )
        st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    # ═══════════════════════════════════════════════════════
    #  TAB 2: CANDIDATES
    # ═══════════════════════════════════════════════════════
    with tab_candidates:
        col_filter, col_sort = st.columns([2, 1])
        with col_filter:
            min_score = st.slider("Minimum Match %", 0, 100, 0, 5, key="min_score_filter")
        with col_sort:
            sort_by = st.selectbox(
                "Sort by", ["ATS Score", "Skill Match %", "Experience (yrs)", "Resume Strength"],
                key="sort_select"
            )

        filtered = results_df[results_df["Match %"] >= min_score].sort_values(sort_by, ascending=False)

        if filtered.empty:
            st.info("No candidates meet the current filter. Try lowering the minimum score.")
        else:
            for rank, (_, row) in enumerate(filtered.iterrows(), 1):
                render_candidate_card(row, rank)

        st.markdown("<br>", unsafe_allow_html=True)

        # Full data table
        with st.expander("📋 Full Results Table (download-ready)", expanded=False):
            display_cols = [
                "Name","Source","Match %","BERT Score","TFIDF Score",
                "Skill Match %","Experience (yrs)","Resume Strength","Hiring Readiness","Confidence"
            ]
            st.dataframe(
                results_df[display_cols].style.background_gradient(
                    subset=["Match %"], cmap="RdYlGn"
                ).format({"Match %":"{:.1f}%", "Confidence":"{:.0%}"}),
                use_container_width=True,
                height=400,
            )
            csv_bytes = results_df.drop(columns=["Matched Skills","Missing Skills","Resume Text"]).to_csv(index=False).encode()
            st.download_button(
                "⬇️ Export CSV", csv_bytes, "recruitai_results.csv", "text/csv",
                use_container_width=True,
            )

    # ═══════════════════════════════════════════════════════
    #  TAB 3: ANALYTICS
    # ═══════════════════════════════════════════════════════
    with tab_analytics:
        st.markdown('<h3 class="section-title">🧠 Skill Intelligence</h3>', unsafe_allow_html=True)

        # Aggregate skills
        all_skills_flat = []
        all_missing_flat = []
        for _, row in results_df.iterrows():
            all_skills_flat.extend(row["Matched Skills"])
            all_missing_flat.extend(row["Missing Skills"])

        skill_freq    = Counter(all_skills_flat)
        missing_freq  = Counter(all_missing_flat)

        col_sk, col_ms = st.columns(2, gap="large")

        with col_sk:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            if skill_freq:
                top_skills = pd.DataFrame(skill_freq.most_common(12), columns=["Skill","Count"])
                fig_sk = px.bar(
                    top_skills, x="Count", y="Skill", orientation="h",
                    title="Most Common Skills Found", template="plotly_dark",
                    color="Count", color_continuous_scale=["#4f46e5","#06b6d4"],
                )
                fig_sk.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0", title_font_size=15, yaxis=dict(autorange="reversed"),
                    margin=dict(t=40, b=10, l=10, r=10), coloraxis_showscale=False,
                )
                st.plotly_chart(fig_sk, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No matched skills data available.")
            st.markdown("</div>", unsafe_allow_html=True)

        with col_ms:
            st.markdown('<div class="chart-card">', unsafe_allow_html=True)
            if missing_freq:
                top_missing = pd.DataFrame(missing_freq.most_common(12), columns=["Skill","Count"])
                fig_ms = px.bar(
                    top_missing, x="Count", y="Skill", orientation="h",
                    title="Most Common Skill Gaps", template="plotly_dark",
                    color="Count", color_continuous_scale=["#dc2626","#f59e0b"],
                )
                fig_ms.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font_color="#e2e8f0", title_font_size=15, yaxis=dict(autorange="reversed"),
                    margin=dict(t=40, b=10, l=10, r=10), coloraxis_showscale=False,
                )
                st.plotly_chart(fig_ms, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No skill gap data available.")
            st.markdown("</div>", unsafe_allow_html=True)

        # Radar chart — top candidate profile
        st.markdown('<h3 class="section-title">🎯 Top Candidate Radar Profile</h3>', unsafe_allow_html=True)
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        top3 = results_df.head(3)
        categories = ["ATS Score","BERT Score","Skill Match","Resume Strength","Hiring Readiness"]

        def readiness_to_num(val):
            mapping = {"🟢 Ready": 1.0, "🟡 Potential": 0.65, "🔴 Needs Work": 0.3}
            return mapping.get(val, 0.5)

        fig_radar = go.Figure()
        colors = ["#6366f1","#8b5cf6","#06b6d4"]
        for idx, (_, row) in enumerate(top3.iterrows()):
            values = [
                row["ATS Score"],
                row["BERT Score"],
                row["Skill Match %"] / 100,
                row["Resume Strength"] / 100,
                readiness_to_num(row["Hiring Readiness"]),
            ]
            values += values[:1]
            fig_radar.add_trace(go.Scatterpolar(
                r=values,
                theta=categories + [categories[0]],
                fill="toself",
                fillcolor=colors[idx] + "40",
                line_color=colors[idx],
                name=row["Name"].replace(".pdf","")[:20],
                opacity=0.85,
            ))
        fig_radar.update_layout(
            polar=dict(
                bgcolor="rgba(0,0,0,0)",
                radialaxis=dict(visible=True, range=[0,1], gridcolor="#334155", tickfont_color="#94a3b8"),
                angularaxis=dict(gridcolor="#334155", tickfont_color="#e2e8f0", tickfont_size=13),
            ),
            paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0",
            legend=dict(bgcolor="rgba(0,0,0,0)"),
            title=dict(text="Top 3 Candidate Profiles", font_size=16),
            margin=dict(t=60, b=30, l=30, r=30),
        )
        st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

        # Scatter — experience vs match
        st.markdown('<div class="chart-card">', unsafe_allow_html=True)
        fig_scatter = px.scatter(
            results_df, x="Experience (yrs)", y="Match %",
            color="Hiring Readiness", size="Resume Strength",
            hover_name="Name", title="Experience vs Match Score",
            template="plotly_dark",
            color_discrete_map={"🟢 Ready":"#22c55e","🟡 Potential":"#f59e0b","🔴 Needs Work":"#ef4444"},
        )
        fig_scatter.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0", title_font_size=16,
            margin=dict(t=50, b=30, l=10, r=10),
        )
        st.plotly_chart(fig_scatter, use_container_width=True, config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    # ═══════════════════════════════════════════════════════
    #  TAB 4: SEMANTIC SEARCH
    # ═══════════════════════════════════════════════════════
    with tab_search:
        st.markdown('<h3 class="section-title">🔎 Natural Language Candidate Search</h3>', unsafe_allow_html=True)
        st.markdown(
            '<p class="field-hint">Search the talent pool using natural language — '
            'e.g. "Find candidates with NLP and Docker experience"</p>',
            unsafe_allow_html=True,
        )

        query = st.text_input(
            label="search_query",
            label_visibility="collapsed",
            placeholder="e.g. Python developer with cloud experience and leadership skills",
            key="semantic_search_input",
        )

        if query.strip():
            top_k = min(5, len(resume_texts))
            results = search_faiss(query, faiss_index, resume_texts, resume_names, top_k=top_k)
            st.markdown(f"<br><b>Top {top_k} semantic matches for:</b> <em>{query}</em>", unsafe_allow_html=True)
            for i, res in enumerate(results, 1):
                sim_pct = round(res["similarity"] * 100, 1)
                cand_row = results_df[results_df["Name"] == res["name"]]
                match_pct = cand_row["Match %"].values[0] if not cand_row.empty else 0

                st.markdown(f"""
                <div class="search-result-card">
                    <div class="sr-rank">#{i}</div>
                    <div class="sr-body">
                        <div class="sr-name">{res['name'].replace('.pdf','')}</div>
                        <div class="sr-scores">
                            <span class="score-pill purple">Semantic {sim_pct}%</span>
                            <span class="score-pill teal">Job Match {match_pct}%</span>
                        </div>
                        <div class="sr-excerpt">{res['excerpt']}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
