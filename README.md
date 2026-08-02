# 🤖 AI Resume Intelligence Platform

An AI-powered, **explainable recruiter decision support system** with **offline AI**, **skill gap analysis**, and **candidate feedback capability**. Transform resume screening from a black-box score into a transparent, actionable process.

---

## ✨ Platform Features

| Category | Features |
|---|---|
| **🔍 Explainable AI** | Why candidate got this score—strengths, weaknesses, recommendations |
| **👔 Recruiter Mode** | Multi-resume batch upload, ranking, detailed analysis, CSV export |
| **📝 Candidate Mode** | Single resume upload, get match score, improvement suggestions |
| **📊 Smart Scoring** | Weighted formula: `0.6×Semantic + 0.2×SkillMatch + 0.2×ProjectRelevance + ImpactBonus` |
| **💡 Improvement Suggestions** | Auto-generate actionable feedback (learn skills, add metrics, improve projects) |
| **📌 JD Insights** | Extract top required skills, role type, seniority level from job description |
| **🎯 Decision Categories** | Recommended (75+) / Consider (50-75) / Not Suitable (<50) |
| **📈 Score Breakdown** | Visual breakdown of all score components (semantic, skills, projects, impact) |
| **⚡ Project Analysis** | Extract & score project sections for job relevance |
| **📍 Skill Gap Detection** | Matching ✔ and missing ✖ skills for each candidate |
| **✉️ Email Deduplication** | Same email? Keeps only highest-scoring resume |
| **📥 CSV Export** | Download full rankings as spreadsheet |
| **🌐 100% Offline** | No APIs, no cloud—runs entirely on your machine |

---

## 🎯 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the platform
python app.py

# 3. Open browser
http://127.0.0.1:5000
```

Choose **Recruiter Mode** (batch hiring) or **Candidate Mode** (self-assessment).

---

## 🖥️ How to Use

### **Recruiter Mode** (Multi-Resume Batch Processing)

1. **Step 1** — Paste job description
   - Auto-extracts skills, role type, seniority level
2. **Step 2** — Upload resumes (PDF/DOCX)
   - Drag-and-drop or browse multiple files
3. **Step 3** — Click "Analyze All Resumes"
   - Computes weighted scores for all candidates
4. **View Results**
   - Rankings, summary stats, candidate detail cards
   - Score breakdown visualization
   - Explainable AI (strengths, weaknesses, recommendations)
5. **Export** — Download rankings as CSV

### **Candidate Mode** (Single Resume Self-Assessment)

1. **Step 1** — Paste job description
2. **Step 2** — Upload your resume
3. **Step 3** — Get match score
   - Visual score breakdown
   - Why you got this score (explanation)
   - Fit report (strengths vs weaknesses)
   - 3-5 improvement suggestions
4. **Improve** — Follow actionable recommendations

---

## 📐 Scoring Formula

```
Final Score = 0.60 × Semantic Similarity
            + 0.20 × Skill Match Ratio
            + 0.20 × Project Relevance
            + Impact Bonus (0-5%)
```

**Decision Badges:**
- 🟢 **Recommended** (75+%) → Fast-track to interview
- 🟡 **Consider** (50-75%) → Further evaluation
- 🔴 **Not Suitable** (<50%) → Keep searching

---

## 📂 New Features (v2.0)

✨ **Explainable AI Engine** (`explanation.py`)
- Transparent candidate scoring explanations
- Strengths & weaknesses analysis
- Decision category badges
- Ranked recommendations

💡 **Smart Suggestions** (`suggestions.py`)
- Auto-generated improvement feedback
- Prioritized by impact (High/Medium/Low)
- JD insights panel (skills, role type, seniority)

🎯 **Dual Mode UI**
- Recruiter Mode: Batch hiring workflow
- Candidate Mode: Self-assessment feedback

📈 **Score Visualization**
- Component breakdown bars (semantic, skills, projects, impact)
- Color-coded decision categories
- Real-time JD insights panel

---

## 🏗️ Architecture

```
AI Resume Intelligence Platform
    ├── Parser (PDF/DOCX + OCR)
    ├── Matcher (Weighted Scoring Engine)
    ├── Skill Extractor (Regex)
    ├── Explanation Engine (NEW)
    ├── Suggestion Generator (NEW)
    ├── Database (SQLite, upsert by email)
    └── Dual-Mode Frontend (Recruiter + Candidate)
```

---

## 📡 API Endpoints

### Recruiter: Batch Analysis
- `POST /upload` → Parse multiple resumes
- `POST /analyze-all` → Batch scoring
- `GET /candidates` → Rankings
- `GET /summary` → Stats
- `GET /download-csv` → Export

### Candidate: Self-Assessment
- `POST /candidate-analyze` → Single resume analysis
- `POST /jd-insights` → Extract JD requirements
- `POST /get-explanations` → Generate explanations

### Reports & Email
- `GET /report/<id>` → HTML candidate feedback report
- `GET /get-candidate-report/<id>` → JSON report
- `POST /save-template` → Save email template
- `GET /get-template` → Load email template
- `POST /set-decision` → Set hiring decision
- `POST /send-feedback` → Send bulk feedback emails

### New Intelligence Features
- `POST /soft-skills` → Soft skills analysis
- `POST /bias-check` → Bias detection (JD + resume)
- `POST /ats-score` → ATS compatibility score
- `POST /interview-questions` → Generate interview questions
- `POST /multi-jd-analyze` → Compare resume vs multiple JDs
- `POST /language-detect` → Detect resume language
- `POST /experience-timeline` → Parse employment timeline

### Sessions & Analytics
- `GET /sessions` → List all batch sessions
- `GET /sessions/<id>` → Get session with candidates
- `DELETE /sessions/<id>` → Delete a session
- `GET /analytics` → Aggregate analytics dashboard

### Legacy
- `POST /match` → Single resume match

---

## 🔧 Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Flask, sentence-transformers, scikit-learn |
| **Parsing** | pdfplumber, python-docx, pytesseract |
| **Database** | SQLite3 (upsert by email) |
| **Frontend** | HTML5, CSS3 (glassmorphism), Vanilla JavaScript |
| **AI Model** | all-MiniLM-L6-v2 (cached locally) |
| **Offline** | ✅ No cloud APIs, no external services |

---

## 📦 Project Structure

```
.
├── app.py                    # Flask API (20+ endpoints)
├── parser.py                 # Resume extraction (PDF/DOCX/OCR)
├── matcher.py                # Weighted scoring engine
├── skill_extractor.py        # Regex-based skill detection
├── skill_analyzer.py         # Skill depth (HIGH/MEDIUM/LOW)
├── database.py               # SQLite storage + session history
├── explanation.py            # Explainable AI engine
├── suggestions.py            # Suggestions + JD insights
├── project_analyzer.py       # Project section scoring
├── role_predictor.py         # Best-role prediction
├── risk_analyzer.py          # Hiring risk + onboarding readiness
├── email_handler.py          # Bulk feedback email sending
├── report_engine.py          # HTML/JSON candidate reports
├── soft_skills_analyzer.py   # [NEW] Soft skills detection
├── bias_detector.py          # [NEW] JD + resume bias detection
├── ats_scorer.py             # [NEW] ATS compatibility scoring
├── interview_generator.py    # [NEW] Interview question generator
├── experience_timeline.py    # [NEW] Employment timeline parser
├── language_detector.py      # [NEW] Resume language detection
├── utils.py                  # Shared helpers & constants
│
├── templates/
│   ├── index.html            # Dual-mode UI (Recruiter + Candidate)
│   └── report.html           # Candidate feedback report page
├── static/
│   ├── script.js             # Mode switching + API calls
│   └── style.css             # Glassmorphism UI styles
│
├── tests/                    # Test suite
│   ├── test_app.py
│   ├── test_database.py
│   ├── test_matcher.py
│   ├── test_new_modules.py
│   ├── test_risk_analyzer.py
│   └── test_skill_extractor.py
│
├── uploads/                  # Temp resume storage (gitignored)
├── .env.example              # SMTP config template
├── Dockerfile                # Docker support
├── docker-compose.yml        # Docker Compose
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

---

## 🚀 Performance

- **Model Load:** ~3s (first run)
- **Parse Resume:** 0.5-2s
- **Score (1 resume):** 0.1-0.3s
- **Batch (10 resumes):** 1-3s
- **Batch (50 resumes):** 5-10s

---

## 📝 Example: Recruiter Flow

```
INPUT:
  JD: "Senior ML Engineer - Python, SQL, TensorFlow, 5+ years..."
  Resumes: alice.pdf, bob.docx, carol.pdf

OUTPUT:
  Ranking:
    1️⃣ Alice (82%) - Recommended
       ✅ Strong ML background, 7 years Python, published papers
       ❌ Missing some cloud experience
       💡 Learn AWS/GCP basics
    
    2️⃣ Bob (71%) - Consider
       ✅ Good Python & SQL, relevant projects
       ❌ Only 3 years experience, no TensorFlow
       💡 Complete TensorFlow course, highlight ML projects
    
    3️⃣ Carol (45%) - Not Suitable
       ✅ Some Python knowledge
       ❌ Switcher, lacking ML background
       💡 Build ML portfolio, take online course
```

---

## 📝 Example: Candidate Mode

```
INPUT:
  JD: "Junior Frontend Engineer - React, TypeScript, CSS..."
  Resume: my_resume.pdf

OUTPUT:
  Match Score: 68%

  Score Breakdown:
    Semantic Match: 72%  [████████░░░░]
    Skill Match: 65%      [██████░░░░░░]
    Projects: 55%         [█████░░░░░░░░]
    Impact Bonus: +2%

  Why This Score:
    ✅ Good JavaScript foundation
    ✅ 2 web projects (not React)
    ❌ No React experience yet
    ❌ Missing TypeScript

  How to Improve:
    1. Learn React (Medium Priority)
    2. Learn TypeScript (High Priority)
    3. Build React project with metrics (High Priority)
    4. Polish portfolio (Low Priority)
```

---

## 🔒 Privacy

- ✅ 100% local processing
- ✅ No data leaves your machine
- ✅ No cloud APIs
- ✅ No external logging
- ✅ SQLite local database

---

## 📚 Dependencies

```
flask==2.3.0
sentence-transformers==2.2.2
scikit-learn==1.2.0
pdfplumber==0.9.0
python-docx==0.8.11
pytesseract==0.3.10
pdf2image==1.16.0
```

---

## 🚀 Deployment

### Development
```bash
python app.py
```

### Docker
```bash
docker build -t resume-ai .
docker run -p 5000:5000 resume-ai
```

### Requirements
- Python 3.8+
- 500MB RAM (minimum)
- 300MB disk (model cache)

---

## 🎯 Roadmap

- [ ] Fine-tune embeddings on resume corpus
- [ ] Multi-language support
- [ ] Batch candidate email feedback
- [ ] Resume template generator
- [ ] LinkedIn profile extraction
- [ ] PostgreSQL for scaling
- [ ] Admin dashboard

---

## 📄 License

MIT License

---

**Transparent, explainable AI for better hiring decisions. 🤖**
