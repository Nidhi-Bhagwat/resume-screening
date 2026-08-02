"""
ats_scorer.py — ATS (Applicant Tracking System) Compatibility Checker.

Scores a resume on how well it will parse through common ATS software
(Taleo, Workday, Greenhouse, Lever, iCIMS, etc.).

Checks:
  - Section headers present (Experience, Education, Skills, etc.)
  - Contact info completeness (email, phone)
  - No graphics / tables (ATS unfriendly)
  - Proper date formats detected
  - Reasonable resume length
  - Keyword density vs JD
  - File format recommendation
  - Action verb usage
  - Consistent formatting signals

Returns:
  - ats_score: 0–100
  - grade: A / B / C / D / F
  - passed_checks: [str]
  - failed_checks: [str]
  - recommendations: [str]
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Expected Resume Sections
# ============================================================

REQUIRED_SECTIONS = [
    ("experience",     ["experience", "work experience", "professional experience",
                        "employment", "career history", "work history"]),
    ("education",      ["education", "academic background", "qualifications",
                        "academic qualifications"]),
    ("skills",         ["skills", "technical skills", "core competencies",
                        "technologies", "competencies", "expertise"]),
]

OPTIONAL_SECTIONS = [
    ("summary",        ["summary", "objective", "profile", "about me",
                        "professional summary", "career objective"]),
    ("projects",       ["projects", "portfolio", "personal projects",
                        "academic projects", "side projects"]),
    ("certifications", ["certifications", "certificates", "licenses",
                        "accreditations"]),
    ("contact",        ["contact", "contact information", "get in touch"]),
]

# Patterns that suggest ATS-unfriendly formatting
TABLE_PATTERNS = [re.compile(r"\|.*\|"), re.compile(r"\+[-+]+\+")]

GRAPHICS_SIGNALS = [
    "see attached image", "see figure", "refer to chart",
    "[image]", "[photo]", "[logo]",
]

# Date format patterns
DATE_PATTERNS = [
    re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s,]+\d{4}\b", re.IGNORECASE),
    re.compile(r"\b\d{4}\s*[-–—]\s*(\d{4}|present|current|now)\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}/\d{4}\b"),
]

# Action verbs — ATS scores higher for strong verbs
ACTION_VERBS = [
    "achieved", "built", "collaborated", "created", "delivered", "designed",
    "developed", "drove", "engineered", "executed", "improved", "implemented",
    "increased", "launched", "led", "managed", "optimized", "reduced",
    "resolved", "scaled", "shipped", "spearheaded", "streamlined",
]


# ============================================================
# Main ATS Scorer
# ============================================================

def calculate_ats_score(resume_text: str, jd_text: str = "") -> dict:
    """
    Compute the ATS compatibility score for a resume.

    Args:
        resume_text: Full extracted resume text.
        jd_text:     Job description text (optional, used for keyword density).

    Returns:
        dict: {
            "ats_score":        int (0–100),
            "grade":            str ("A" | "B" | "C" | "D" | "F"),
            "passed_checks":    [str],
            "failed_checks":    [str],
            "recommendations":  [str],
            "section_coverage": dict,
            "keyword_density":  float,
        }
    """
    if not resume_text:
        return _empty_result()

    text_lower  = resume_text.lower()
    passed      = []
    failed      = []
    recs        = []
    score       = 0

    # ---- 1. Required section headers (30 pts) ----
    section_coverage = {}
    for sec_name, aliases in REQUIRED_SECTIONS:
        found = any(
            re.search(r"\b" + re.escape(alias) + r"\b", text_lower)
            for alias in aliases
        )
        section_coverage[sec_name] = found
        if found:
            score += 10
            passed.append(f"Section '{sec_name.title()}' found ✓")
        else:
            failed.append(f"Missing '{sec_name.title()}' section")
            recs.append(f"Add a clear '{sec_name.title()}' section header")

    for sec_name, aliases in OPTIONAL_SECTIONS:
        found = any(
            re.search(r"\b" + re.escape(alias) + r"\b", text_lower)
            for alias in aliases
        )
        section_coverage[sec_name] = found
        if found:
            score += 3
            passed.append(f"Optional section '{sec_name.title()}' found ✓")

    # ---- 2. Contact information (15 pts) ----
    has_email = bool(re.search(r"[\w.+-]+@[\w.-]+\.\w{2,}", resume_text))
    has_phone = bool(re.search(r"(\+?\d[\d\s\-().]{7,}\d)", resume_text))

    if has_email:
        score += 8
        passed.append("Email address present ✓")
    else:
        failed.append("No email address detected")
        recs.append("Include a professional email address at the top of your resume")

    if has_phone:
        score += 7
        passed.append("Phone number present ✓")
    else:
        failed.append("No phone number detected")
        recs.append("Add a phone number for recruiter contact")

    # ---- 3. Date formats (10 pts) ----
    has_dates = any(pat.search(resume_text) for pat in DATE_PATTERNS)
    if has_dates:
        score += 10
        passed.append("Employment dates detected ✓")
    else:
        failed.append("No employment dates found")
        recs.append("Add start/end dates to all positions (e.g., Jan 2020 – Dec 2022)")

    # ---- 4. Tables / Graphics detection (10 pts penalty) ----
    has_tables = any(pat.search(resume_text) for pat in TABLE_PATTERNS)
    has_graphics = any(sig in text_lower for sig in GRAPHICS_SIGNALS)

    if not has_tables:
        score += 5
        passed.append("No table formatting detected ✓")
    else:
        failed.append("Table formatting detected — may break ATS parsing")
        recs.append("Replace tables with plain bullet points")

    if not has_graphics:
        score += 5
        passed.append("No graphic elements detected ✓")
    else:
        failed.append("Graphic elements detected — ATS cannot parse images")
        recs.append("Remove all images, charts, and logos from resume")

    # ---- 5. Resume length (5 pts) ----
    word_count = len(resume_text.split())
    if 300 <= word_count <= 1000:
        score += 5
        passed.append(f"Good resume length ({word_count} words) ✓")
    elif word_count < 150:
        failed.append(f"Resume too short ({word_count} words) — may appear incomplete")
        recs.append("Expand resume to at least 300 words with detailed experience")
    elif word_count > 1200:
        failed.append(f"Resume may be too long ({word_count} words) for ATS")
        recs.append("Aim for 1–2 pages; focus on recent and relevant experience")

    # ---- 6. Action verbs (10 pts) ----
    action_matches = [v for v in ACTION_VERBS if v in text_lower]
    if len(action_matches) >= 5:
        score += 10
        passed.append(f"Strong action verb usage ({len(action_matches)} verbs) ✓")
    elif len(action_matches) >= 2:
        score += 5
        passed.append(f"Some action verbs present ({len(action_matches)}) ✓")
    else:
        failed.append("Very few action verbs — resume may appear passive")
        recs.append("Start bullet points with strong action verbs: Led, Built, Achieved, Optimized")

    # ---- 7. Keyword density vs JD (10 pts) ----
    keyword_density = 0.0
    if jd_text:
        jd_words = set(re.findall(r"\b[a-z]{4,}\b", jd_text.lower()))
        resume_words = set(re.findall(r"\b[a-z]{4,}\b", text_lower))
        if jd_words:
            overlap = jd_words & resume_words
            keyword_density = round(len(overlap) / len(jd_words), 2)
            if keyword_density >= 0.5:
                score += 10
                passed.append(f"Good keyword alignment with JD ({keyword_density*100:.0f}%) ✓")
            elif keyword_density >= 0.3:
                score += 5
                passed.append(f"Moderate keyword alignment ({keyword_density*100:.0f}%)")
            else:
                failed.append(f"Low keyword overlap with JD ({keyword_density*100:.0f}%)")
                recs.append("Mirror key terms from the job description in your resume")

    # ---- Final Score ----
    score = max(0, min(100, score))
    grade = _score_to_grade(score)

    if not recs:
        recs.append("✅ Your resume is well-optimized for ATS systems.")

    return {
        "ats_score":        score,
        "grade":            grade,
        "passed_checks":    passed,
        "failed_checks":    failed,
        "recommendations":  recs,
        "section_coverage": section_coverage,
        "keyword_density":  keyword_density,
        "word_count":       word_count,
    }


def _score_to_grade(score: int) -> str:
    if score >= 85:  return "A"
    if score >= 70:  return "B"
    if score >= 55:  return "C"
    if score >= 40:  return "D"
    return "F"


def _empty_result() -> dict:
    return {
        "ats_score":        0,
        "grade":            "F",
        "passed_checks":    [],
        "failed_checks":    ["No resume text provided"],
        "recommendations":  ["Please provide resume text for ATS analysis"],
        "section_coverage": {},
        "keyword_density":  0.0,
        "word_count":       0,
    }
