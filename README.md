# RecruitAI 🎯

**Production-Grade AI Resume Intelligence Platform**

> Rank, analyse, and compare candidates at scale using BERT semantic similarity, TF-IDF, FAISS vector search, and advanced NLP — packaged as a modern SaaS-quality Streamlit application.

---

## Features

| Feature | Description |
|---|---|
| 🧠 **Hybrid Scoring** | BERT (50%) + TF-IDF (20%) + Skill Match (20%) + Experience (10%) |
| 📄 **PDF Upload** | Single or multiple PDF resumes |
| 🗜 **ZIP Upload** | Bulk upload — auto-extracts all PDFs |
| 📊 **CSV Upload** | Structured candidate data (Name, Skills, Experience, Education) |
| 🔍 **Skill Gap Detection** | Per-candidate matched vs missing skills with NLP |
| 💪 **Resume Strength** | Quality score independent of the job description |
| 🎯 **Hiring Readiness** | 3-tier classification: Ready / Potential / Needs Work |
| 📈 **Analytics Dashboard** | Skill intelligence, radar profiles, scatter plots |
| 🔎 **Semantic Search** | FAISS-powered natural-language candidate search |
| ⬇️ **CSV Export** | One-click download of all results |

---

## Project Structure

```
recruitai/
├── app.py                  # Main Streamlit application
├── core/
│   ├── parser.py           # PDF + CSV text extraction
│   ├── nlp.py              # Skill extraction, experience parsing, gap analysis
│   ├── scoring.py          # TF-IDF, BERT, hybrid scoring, strength, readiness
│   └── vector_db.py        # FAISS index build & semantic search
├── ui/
│   ├── styles.py           # Custom CSS injection
│   └── components.py       # Reusable HTML components
├── requirements.txt
├── Dockerfile
└── .streamlit/config.toml
```

---

## Quick Start

### Local
```bash
# 1. Clone and install
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 2. Run
streamlit run app.py
```

### Docker
```bash
docker build -t recruitai .
docker run -p 8501:8501 recruitai
```

### Streamlit Cloud
1. Push to GitHub
2. Connect repo at share.streamlit.io
3. Set main file: `app.py`

### Render
- Build: `pip install -r requirements.txt && python -m spacy download en_core_web_sm`
- Start: `streamlit run app.py --server.port $PORT`

---

## CSV Format

The CSV uploader accepts any of these column names (case-insensitive):

| Column | Aliases |
|---|---|
| name | candidate, full name |
| skills | skill |
| experience | exp, years |
| education | edu, degree |
| summary | bio, about |
| tools | technologies, tech stack |
| certifications | certs |
| projects | — |

---

## Scoring Weights

```
Final ATS Score = 0.50 × BERT Similarity
               + 0.20 × TF-IDF Similarity
               + 0.20 × Skill Match Ratio
               + 0.10 × Experience Component
```

---

## Future Improvements

- [ ] Multi-language resume support (XLM-RoBERTa)
- [ ] LLM-generated interview question suggestions per candidate
- [ ] Automated JD skill extraction via LLM
- [ ] Candidate pipeline status tracking (CRM-lite)
- [ ] Auth + multi-recruiter support
- [ ] Email shortlisting integration
