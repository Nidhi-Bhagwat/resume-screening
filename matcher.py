"""
matcher.py — Smart scoring engine with weighted formula + advanced intelligence.

Scoring formula:
    Final Score = 0.60 * SemanticSimilarity
                + 0.20 * SkillMatchRatio
                + 0.20 * ProjectRelevance
                + Impact Bonus (max 5%)

Now integrated with:
    - Skill depth analysis (HIGH/MEDIUM/LOW)
    - Project impact scoring
    - Role fit prediction
    - Hiring risk assessment

Model loaded ONCE at import time — never reloaded inside loops.
"""

import re
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from skill_extractor import extract_skills
from skill_analyzer import analyze_skill_depth, get_skills_with_depth, get_skill_depth_summary
from project_analyzer import extract_project_sections, analyze_all_projects
from role_predictor import predict_best_role
from risk_analyzer import analyze_hiring_risk

# ============================================================
# Load model once at import time
# ============================================================
print("[INFO] Loading sentence-transformer model (all-MiniLM-L6-v2)...")
model = SentenceTransformer("all-MiniLM-L6-v2")
print("[INFO] Model loaded successfully!")


# ============================================================
# Embedding
# ============================================================

def get_embedding(text):
    """Generate a 384-dimensional embedding vector."""
    return model.encode(text)


# ============================================================
# Impact Detection
# ============================================================

# Patterns that indicate quantified achievements
_IMPACT_PATTERNS = [
    re.compile(r'\b\d+\s*%', re.IGNORECASE),               # "20%", "50 %"
    re.compile(r'\b\d+x\b', re.IGNORECASE),                 # "3x", "10x"
    re.compile(r'\b\d{2,}[+]?\s*(users?|customers?|clients?|requests?)', re.IGNORECASE),
    re.compile(r'(reduced|increased|improved|boosted|grew|saved|cut)\s+.*?\b\d+', re.IGNORECASE),
    re.compile(r'\$\s*\d+', re.IGNORECASE),                  # "$50K", "$1M"
    re.compile(r'\b\d+\s*(million|billion|thousand|k)\b', re.IGNORECASE),
]


def detect_impact(text):
    """
    Detect quantified achievements in resume text.

    Returns:
        tuple: (has_impact: bool, bonus: float)
          bonus is between 0 and 5 (percentage points).
    """
    if not text:
        return False, 0.0

    matches = 0
    for pattern in _IMPACT_PATTERNS:
        if pattern.search(text):
            matches += 1

    if matches == 0:
        return False, 0.0

    # Scale: 1 match = 2%, 2 = 3.5%, 3+ = 5%
    bonus = min(5.0, 1.5 + matches * 1.5)
    return True, round(bonus, 2)


# ============================================================
# Weighted Scoring
# ============================================================

def calculate_weighted_score(resume_text, jd_text, project_text=""):
    """
    Calculate the weighted final score for a single resume.

    Formula:
        Final = 0.60 * semantic_sim
              + 0.20 * skill_match_ratio
              + 0.20 * project_relevance
              + impact_bonus (max 5%)

    Args:
        resume_text (str): Full resume text.
        jd_text (str): Job description text.
        project_text (str): Extracted project section text.

    Returns:
        dict: {
            semantic_score, skill_ratio, project_relevance,
            impact_detected, impact_bonus, final_score,
            matching_skills, missing_skills
        }
    """
    jd_embedding = get_embedding(jd_text)
    jd_vec = jd_embedding.reshape(1, -1)

    # --- Semantic similarity (resume vs JD) ---
    resume_embedding = get_embedding(resume_text)
    resume_vec = resume_embedding.reshape(1, -1)
    semantic_sim = float(cosine_similarity(resume_vec, jd_vec)[0][0])
    semantic_score = max(0, min(1.0, semantic_sim))

    # --- Skill match ratio ---
    resume_skills = set(s.lower() for s in extract_skills(resume_text))
    jd_skills = set(s.lower() for s in extract_skills(jd_text))

    matching = resume_skills & jd_skills
    skill_ratio = len(matching) / len(jd_skills) if jd_skills else 0.0

    matching_display = sorted(s.title() for s in matching)
    missing_display = sorted(s.title() for s in jd_skills - resume_skills)

    # --- Project relevance (project_text vs JD) ---
    project_relevance = 0.0
    if project_text and project_text.strip():
        proj_embedding = get_embedding(project_text)
        proj_vec = proj_embedding.reshape(1, -1)
        proj_sim = float(cosine_similarity(proj_vec, jd_vec)[0][0])
        project_relevance = max(0, min(1.0, proj_sim))

    # --- Impact bonus ---
    impact_detected, impact_bonus = detect_impact(resume_text)

    # --- Weighted formula ---
    raw_score = (
        0.60 * semantic_score +
        0.20 * skill_ratio +
        0.20 * project_relevance
    )

    # Convert to percentage and add impact bonus
    final_score = round(raw_score * 100 + impact_bonus, 2)
    final_score = max(0, min(100, final_score))

    return {
        "semantic_score": round(semantic_score * 100, 2),
        "skill_ratio": round(skill_ratio * 100, 2),
        "project_relevance": round(project_relevance * 100, 2),
        "impact_detected": impact_detected,
        "impact_bonus": impact_bonus,
        "final_score": final_score,
        "matching_skills": matching_display,
        "missing_skills": missing_display,
    }


# ============================================================
# Batch Processing
# ============================================================

def get_jd_skills(jd_text):
    """
    Extract skills from job description.

    Args:
        jd_text (str): Job description text.

    Returns:
        set: Set of extracted skills in lowercase.
    """
    return set(s.lower() for s in extract_skills(jd_text))


def batch_calculate(resumes, jd_text):
    """
    Batch-compare multiple resumes against a single job description.

    Now includes advanced intelligence:
    - Skill depth analysis (HIGH/MEDIUM/LOW)
    - Project impact scoring
    - Role fit prediction
    - Hiring risk assessment

    Args:
        resumes (list[dict]): Each must have 'raw_text', optionally 'project_text'.
        jd_text (str): Job description text.

    Returns:
        list[dict]: Ranked results with all scoring components + advanced analysis.
    """
    # Extract JD skills once for efficiency
    jd_skills = get_jd_skills(jd_text)

    results = []

    for resume in resumes:
        raw_text = resume.get("raw_text", "")
        project_text = resume.get("project_text", "")
        skills_list = resume.get("skills", [])

        # --- Basic scoring ---
        scores = calculate_weighted_score(raw_text, jd_text, project_text)

        # --- NEW: Skill depth analysis ---
        skills_with_depth = get_skills_with_depth(raw_text, skills_list)
        skill_depth_summary = get_skill_depth_summary(skills_with_depth)

        # --- NEW: Project impact analysis ---
        project_sections = extract_project_sections(raw_text)
        project_analysis = analyze_all_projects(project_sections) if project_sections else {
            "projects": [],
            "overall_impact": 0.0,
            "high_impact_count": 0,
            "avg_impact_score": 0.0,
            "total_projects": 0,
        }

        # --- NEW: Role prediction ---
        role_prediction = predict_best_role(skills_list, raw_text, project_text)

        # --- NEW: Hiring risk assessment ---
        candidate_data_for_risk = {
            "skill_ratio": scores["skill_ratio"],
            "project_relevance": scores["project_relevance"],
            "semantic_score": scores["semantic_score"],
            "final_score": scores["final_score"],
            "impact_detected": scores["impact_detected"],
            "missing_skills": scores["missing_skills"],
            "skills": skills_list,
        }
        hiring_risk = analyze_hiring_risk(candidate_data_for_risk, jd_skills)

        result = {
            "name": resume.get("name", "Unknown"),
            "email": resume.get("email", "Not found"),
            "skills": resume.get("skills", []),
            "experience_years": resume.get("experience_years", 0),
            "final_score": scores["final_score"],
            "semantic_score": scores["semantic_score"],
            "skill_ratio": scores["skill_ratio"],
            "project_relevance": scores["project_relevance"],
            "impact_detected": scores["impact_detected"],
            "impact_bonus": scores["impact_bonus"],
            "matching_skills": scores["matching_skills"],
            "missing_skills": scores["missing_skills"],
            "score": scores["final_score"],  # Keep for backward compat
            "skill_gap": {
                "matching": scores["matching_skills"],
                "missing": scores["missing_skills"],
            },
            "jd_skills": list(jd_skills),

            # NEW: Advanced Intelligence
            "skill_depth": {
                "analysis": skills_with_depth[:8],  # Top 8 skills with depth
                "summary": skill_depth_summary,
            },
            "project_impact": project_analysis,
            "role_fit": role_prediction,
            "hiring_risk": hiring_risk,
        }

        results.append(result)

    # Sort by final score descending
    results.sort(key=lambda x: x["final_score"], reverse=True)
    return results


# ============================================================
# Legacy single-match helpers (kept for backward compat)
# ============================================================

def calculate_similarity(resume_text, jd_text):
    """Simple cosine similarity (legacy, returns percentage)."""
    resume_vec = get_embedding(resume_text).reshape(1, -1)
    jd_vec = get_embedding(jd_text).reshape(1, -1)
    sim = cosine_similarity(resume_vec, jd_vec)[0][0]
    return max(0, min(100, round(float(sim) * 100, 2)))


def get_skill_gap(resume_text, jd_text):
    """Skill gap analysis (legacy)."""
    resume_skills = set(s.lower() for s in extract_skills(resume_text))
    jd_skills = set(s.lower() for s in extract_skills(jd_text))
    return {
        "matching": sorted(s.title() for s in resume_skills & jd_skills),
        "missing": sorted(s.title() for s in jd_skills - resume_skills),
    }
