"""
soft_skills_analyzer.py — Detect and score soft skills from resume text.

Identifies:
  - Leadership & Management
  - Communication & Presentation
  - Teamwork & Collaboration
  - Problem Solving & Analytical Thinking
  - Creativity & Innovation
  - Adaptability & Learning
  - Time Management & Organization
  - Mentoring & Coaching

Returns a structured dict with detected skills, evidence, and an overall
soft-skills score (0–100).
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Soft Skill Profiles
# ============================================================

SOFT_SKILL_PROFILES = {
    "Leadership": {
        "keywords": [
            "led", "lead", "leadership", "managed", "manage", "directed",
            "oversaw", "supervised", "headed", "guided", "spearheaded",
            "coordinated", "orchestrated", "drove", "championed", "owned",
        ],
        "phrases": [
            "team lead", "tech lead", "engineering lead", "led a team",
            "managed a team", "team of", "cross-functional team",
        ],
        "weight": 1.5,
    },
    "Communication": {
        "keywords": [
            "presented", "communicated", "documented", "wrote", "authored",
            "published", "reported", "articulated", "conveyed", "briefed",
            "stakeholder", "client-facing", "liaised",
        ],
        "phrases": [
            "technical writing", "presentation skills", "public speaking",
            "written communication", "stakeholder communication",
        ],
        "weight": 1.2,
    },
    "Teamwork": {
        "keywords": [
            "collaborated", "collaboration", "team", "partnered", "cross-functional",
            "worked with", "coordinated with", "interfaced", "joint", "together",
        ],
        "phrases": [
            "worked closely with", "in collaboration with", "team environment",
            "agile team", "scrum team",
        ],
        "weight": 1.0,
    },
    "Problem Solving": {
        "keywords": [
            "solved", "resolved", "debugged", "troubleshot", "diagnosed",
            "investigated", "analyzed", "root cause", "identified", "fixed",
            "overcame", "tackled", "addressed",
        ],
        "phrases": [
            "root cause analysis", "problem solving", "complex problems",
            "performance issues", "system failures",
        ],
        "weight": 1.3,
    },
    "Creativity & Innovation": {
        "keywords": [
            "innovated", "innovation", "invented", "designed", "conceptualized",
            "pioneered", "prototyped", "ideated", "novel", "creative",
            "new approach", "from scratch",
        ],
        "phrases": [
            "from the ground up", "greenfield project", "new solution",
            "innovative approach", "creative solution",
        ],
        "weight": 1.1,
    },
    "Adaptability": {
        "keywords": [
            "adapted", "flexible", "versatile", "fast learner", "self-taught",
            "picked up", "transitioned", "pivoted", "upskilled", "learned quickly",
        ],
        "phrases": [
            "quick learner", "fast learner", "adaptable", "embraced change",
            "new technologies", "rapidly learned",
        ],
        "weight": 1.0,
    },
    "Time Management": {
        "keywords": [
            "deadline", "on-time", "on time", "timely", "delivered",
            "prioritized", "managed time", "schedule", "milestones", "sprint",
        ],
        "phrases": [
            "met deadlines", "on schedule", "project delivery", "time-sensitive",
            "within timeline",
        ],
        "weight": 0.9,
    },
    "Mentoring": {
        "keywords": [
            "mentored", "coached", "trained", "onboarded", "guided",
            "supported", "junior", "intern", "workshop", "knowledge sharing",
        ],
        "phrases": [
            "mentored junior", "trained new", "conducted workshops",
            "knowledge transfer", "code reviews",
        ],
        "weight": 1.2,
    },
}


# ============================================================
# Core Analyzer
# ============================================================

def analyze_soft_skills(resume_text: str) -> dict:
    """
    Detect and score soft skills in resume text.

    Args:
        resume_text: Full resume text.

    Returns:
        dict: {
            "detected_skills":  [str],
            "skill_details":    [{skill, evidence, score, level}],
            "soft_skills_score": float (0–100),
            "top_soft_skill":   str,
            "summary":          str,
        }
    """
    if not resume_text:
        return _empty_result()

    text_lower = resume_text.lower()
    skill_details = []

    for skill_name, profile in SOFT_SKILL_PROFILES.items():
        score, evidence = _score_skill(text_lower, profile)
        if score > 0:
            level = _score_to_level(score)
            skill_details.append({
                "skill":    skill_name,
                "score":    round(score, 2),
                "level":    level,
                "evidence": evidence[:120] + "..." if len(evidence) > 120 else evidence,
            })

    # Sort by score descending
    skill_details.sort(key=lambda x: x["score"], reverse=True)

    detected = [s["skill"] for s in skill_details]

    # Overall soft-skills score (0–100)
    if skill_details:
        raw = sum(s["score"] for s in skill_details) / len(SOFT_SKILL_PROFILES)
        overall_score = round(min(100, raw * 100), 1)
    else:
        overall_score = 0.0

    top = skill_details[0]["skill"] if skill_details else "None detected"
    summary = _build_summary(detected, overall_score)

    return {
        "detected_skills":   detected,
        "skill_details":     skill_details[:6],  # Top 6
        "soft_skills_score": overall_score,
        "top_soft_skill":    top,
        "summary":           summary,
    }


# ============================================================
# Helpers
# ============================================================

def _score_skill(text_lower: str, profile: dict) -> tuple[float, str]:
    """Score a single soft skill. Returns (score 0-1, evidence excerpt)."""
    score = 0.0
    evidence = ""
    weight = profile.get("weight", 1.0)

    for kw in profile["keywords"]:
        pattern = r"\b" + re.escape(kw) + r"\b"
        match = re.search(pattern, text_lower)
        if match:
            score += 0.15
            if not evidence:
                start = max(0, match.start() - 60)
                end   = min(len(text_lower), match.end() + 60)
                evidence = text_lower[start:end].strip()

    for phrase in profile["phrases"]:
        if phrase in text_lower:
            score += 0.25
            if not evidence:
                idx = text_lower.find(phrase)
                evidence = text_lower[max(0, idx-40):min(len(text_lower), idx+80)].strip()

    score = min(1.0, score * weight)
    return score, evidence


def _score_to_level(score: float) -> str:
    if score >= 0.7:
        return "HIGH"
    elif score >= 0.35:
        return "MEDIUM"
    return "LOW"


def _build_summary(detected: list, score: float) -> str:
    count = len(detected)
    if count == 0:
        return "No significant soft skills detected in resume."
    if score >= 70:
        return f"Strong soft-skills profile: {count} skills detected including {', '.join(detected[:3])}."
    elif score >= 40:
        return f"Moderate soft-skills presence ({count} skills). Top: {', '.join(detected[:2])}."
    else:
        return f"Limited soft-skills evidence ({count} detected). Consider enriching resume with collaboration and leadership examples."


def _empty_result() -> dict:
    return {
        "detected_skills":   [],
        "skill_details":     [],
        "soft_skills_score": 0.0,
        "top_soft_skill":    "None detected",
        "summary":           "No resume text provided.",
    }
