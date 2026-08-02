"""
suggestions.py — Smart suggestion engine for resume improvement.

Generates actionable suggestions based on resume analysis against
a job description.
"""

import logging

logger = logging.getLogger(__name__)


def generate_suggestions(candidate_data: dict, jd_skills: set, resume_text: str) -> list[dict]:
    """
    Generate improvement suggestions for a candidate's resume.

    Args:
        candidate_data: Result from matcher.calculate_weighted_score()
        jd_skills:      Set of skills extracted from the job description.
        resume_text:    Full resume text.

    Returns:
        List of suggestion dicts ordered by priority (high → medium → low).
        Each dict has keys: priority, title, description, impact.
    """
    suggestions   = []
    skill_ratio   = candidate_data.get("skill_ratio", 0)
    missing_skills= candidate_data.get("missing_skills", [])
    impact        = candidate_data.get("impact_detected", False)
    proj_rel      = candidate_data.get("project_relevance", 0)
    semantic      = candidate_data.get("semantic_score", 0)

    # ------------------------------------------------------------------
    # Priority 1 — Critical skill gaps
    # ------------------------------------------------------------------
    if missing_skills:
        suggestions.append({
            "priority":    "high",
            "title":       f"Learn {missing_skills[0]}",
            "description": (
                f"This is a key requirement for the role. Consider adding "
                f"{missing_skills[0]} skills through projects or online courses."
            ),
            "impact": "High",
        })

    if skill_ratio < 30:
        suggestions.append({
            "priority":    "high",
            "title":       "Significant Skill Gap",
            "description": (
                f"Your resume covers only {skill_ratio:.0f}% of required skills. "
                "Focus on learning the top 3–5 missing skills."
            ),
            "impact": "High",
        })

    # ------------------------------------------------------------------
    # Priority 2 — Missing quantified achievements
    # ------------------------------------------------------------------
    if not impact:
        suggestions.append({
            "priority":    "high",
            "title":       "Add Quantified Achievements",
            "description": (
                "Include metrics in your experience: % improvements, time saved, "
                "users impacted, revenue generated, etc. "
                "Example: 'Increased performance by 40%' or 'Reduced costs by $50K'."
            ),
            "impact": "High",
        })

    # ------------------------------------------------------------------
    # Priority 3 — Project alignment
    # NOTE: check == 0 BEFORE < 40 to avoid the dead-code bug.
    # ------------------------------------------------------------------
    if proj_rel == 0:
        suggestions.append({
            "priority":    "medium",
            "title":       "Add Projects Section",
            "description": (
                "Your resume lacks a Projects section. Add 2–3 personal or "
                "professional projects that demonstrate the required skills."
            ),
            "impact": "Medium",
        })
    elif proj_rel < 40:
        suggestions.append({
            "priority":    "medium",
            "title":       "Strengthen Project Relevance",
            "description": (
                "Your projects don't closely align with this role. Add projects "
                "demonstrating skills in the job domain (e.g. ML models for Data "
                "Science roles, web apps for Frontend roles)."
            ),
            "impact": "Medium",
        })

    # ------------------------------------------------------------------
    # Priority 4 — Content & structure
    # ------------------------------------------------------------------
    if semantic < 50:
        suggestions.append({
            "priority":    "medium",
            "title":       "Improve Role Alignment in Description",
            "description": (
                "Rewrite your experience descriptions to emphasise alignment with "
                "this specific role. Use keywords from the job description."
            ),
            "impact": "Medium",
        })

    if len(missing_skills) > 3:
        other_missing = ", ".join(missing_skills[1:4])
        suggestions.append({
            "priority":    "medium",
            "title":       "Develop Additional Skills",
            "description": f"Consider learning: {other_missing}. These will make you more competitive.",
            "impact": "Medium",
        })

    # ------------------------------------------------------------------
    # Priority 5 — Resume polish
    # ------------------------------------------------------------------
    if "project" not in resume_text.lower():
        suggestions.append({
            "priority":    "low",
            "title":       "Highlight Past Projects",
            "description": (
                "Include a 'Projects' section showcasing relevant work. "
                "Add GitHub links if applicable."
            ),
            "impact": "Low",
        })

    action_verbs = ["led", "managed", "improved", "optimized", "designed", "implemented"]
    if not any(v in resume_text.lower() for v in action_verbs):
        suggestions.append({
            "priority":    "low",
            "title":       "Use Action Verbs",
            "description": (
                "Use strong action verbs in your experience: Led, Designed, "
                "Implemented, Optimized, Improved. Avoid passive language."
            ),
            "impact": "Low",
        })

    suggestions.append({
        "priority":    "low",
        "title":       "Request Feedback",
        "description": (
            "Have a mentor or experienced professional review your resume and this "
            "analysis. They may spot additional improvements."
        ),
        "impact": "Low",
    })

    # Sort by priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    suggestions.sort(key=lambda x: priority_order.get(x["priority"], 3))
    return suggestions


def generate_jd_requirements_summary(jd_skills: set, jd_text: str) -> dict:
    """
    Extract and summarise job description requirements.

    Args:
        jd_skills: Set of extracted skills from the JD.
        jd_text:   Full job description text.

    Returns:
        dict: {
            "top_skills":       [str],
            "role_type":        str,
            "seniority_level":  str,
            "key_requirements": [str],
        }
    """
    top_skills = sorted(list(jd_skills))[:10]
    return {
        "top_skills":       top_skills,
        "role_type":        _infer_role_type(jd_skills),
        "seniority_level":  _estimate_seniority(jd_text),
        "key_requirements": _extract_key_requirements(jd_text),
    }


# ============================================================
# Private helpers
# ============================================================

def _infer_role_type(skills: set) -> str:
    """Infer the most likely role type based on the skill set."""
    skills_lower = {s.lower() for s in skills}

    role_indicators = {
        "Data Science":        {"python", "machine learning", "tensorflow", "pytorch", "pandas", "numpy"},
        "Web Development":     {"javascript", "react", "node.js", "html", "css", "vue", "angular"},
        "DevOps":              {"docker", "kubernetes", "aws", "jenkins", "terraform", "ci/cd"},
        "Data Engineering":    {"spark", "hadoop", "kafka", "etl", "data warehousing", "snowflake"},
        "Backend Engineering": {"python", "java", "node.js", "sql", "rest api", "microservices"},
        "Frontend Development":{"javascript", "react", "css", "html", "vue", "angular"},
        "Cloud Engineering":   {"aws", "azure", "gcp", "docker", "kubernetes"},
    }

    best_match = "Software Engineer"
    best_score = 0
    for role, indicators in role_indicators.items():
        score = len(skills_lower & indicators)
        if score > best_score:
            best_score = score
            best_match = role

    return best_match


def _estimate_seniority(jd_text: str) -> str:
    """Estimate seniority level from JD language."""
    jd_lower = jd_text.lower()
    senior_keywords = ["senior", "lead", "architect", "principal", "staff", "10+ years", "8+ years"]
    mid_keywords    = ["mid-level", "3+ years", "5+ years", "experienced"]

    senior_count = sum(1 for kw in senior_keywords if kw in jd_lower)
    mid_count    = sum(1 for kw in mid_keywords    if kw in jd_lower)

    if senior_count > mid_count:
        return "Senior"
    if mid_count > 0:
        return "Mid-Level"
    return "Junior/Entry-Level"


def _extract_key_requirements(jd_text: str) -> list[str]:
    """Extract key requirement lines from the job description."""
    requirements = []
    lines        = jd_text.split("\n")
    trigger_kws  = ["requirement", "must have", "required", "should have", "responsibilities"]

    for line in lines:
        if any(kw in line.lower().strip() for kw in trigger_kws):
            idx = jd_text.find(line)
            if idx >= 0:
                section = jd_text[idx: idx + 1000]
                for req_line in section.split("\n")[1:6]:
                    req = req_line.strip()
                    if req and not req.startswith("#") and len(req) > 10:
                        requirements.append(req[:100])

    # Fallback: first few substantial lines
    if not requirements:
        for line in lines[:10]:
            line = line.strip()
            if line and len(line) > 20 and len(requirements) < 5:
                requirements.append(line[:100])

    return requirements[:5]
