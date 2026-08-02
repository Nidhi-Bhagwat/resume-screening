"""
skill_analyzer.py — Advanced skill depth and usage level analysis.

Determines whether each skill is:
  - HIGH:   Used in projects with strong evidence (built, developed, implemented)
  - MEDIUM: Mentioned with some context but not deeply
  - LOW:    Only listed or mentioned casually

Uses contextual analysis of resume content around skill mentions.
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# HIGH depth indicators
# ============================================================
HIGH_DEPTH_VERBS = [
    "architected", "built", "created", "developed", "designed",
    "engineered", "implemented", "optimized", "deployed", "launched",
    "released", "shipped", "scaled", "refactored",
    "owned", "spearheaded", "pioneered", "contributed",   # "pioneered" deduped
    "led", "managed", "maintained", "improved", "enhanced",
]

HIGH_DEPTH_CONTEXT = [
    "project", "application", "system", "framework", "library",
    "tool", "platform", "pipeline", "infrastructure", "service",
    "api", "database", "algorithm", "solution", "prototype",
]

HIGH_DEPTH_METRICS = [
    r"\d+%", r"\d+x", r"\$\d+", r"\d+\s*(million|thousand|k|b)",
    "improved", "increased", "reduced", "saved", "boosted",
    "optimized", "accelerated", "gained", "achieved",
]

# ============================================================
# MEDIUM depth indicators
# ============================================================
MEDIUM_DEPTH_CONTEXT = [
    "experience with", "worked with", "familiar with", "knowledge of",
    "proficient in", "versed in", "trained in", "studied", "used",
    "applied", "employed", "utilized", "leveraged",
]


# ============================================================
# Core analyser
# ============================================================

def analyze_skill_depth(resume_text: str, skill: str) -> dict:
    """
    Analyse the depth of a single skill within a resume.

    Args:
        resume_text: Full resume text.
        skill:       Skill name to analyse.

    Returns:
        dict: {
            "skill":    str,
            "depth":    "HIGH" | "MEDIUM" | "LOW",
            "evidence": str  (excerpt from resume),
            "score":    float (0.0–1.0),
        }
    """
    _empty = {"skill": skill, "depth": "LOW", "evidence": "", "score": 0.0}

    if not skill or not resume_text:
        return _empty

    skill_lower  = skill.lower()
    resume_lower = resume_text.lower()

    pattern = r"\b" + re.escape(skill_lower) + r"\b"
    matches = list(re.finditer(pattern, resume_lower))

    if not matches:
        return _empty

    depth_scores: list[float] = []
    best_evidence = ""

    for match in matches:
        start   = max(0, match.start() - 150)
        end     = min(len(resume_text), match.end() + 150)
        context = resume_text[start:end].lower()

        score = _calculate_depth_score(context, skill_lower)
        depth_scores.append(score)

        # Keep the highest-scored excerpt as evidence
        avg_so_far = sum(depth_scores[:-1]) / max(1, len(depth_scores) - 1)
        if score > avg_so_far:
            best_evidence = context.strip()

    avg_score = sum(depth_scores) / len(depth_scores) if depth_scores else 0.0

    if avg_score >= 0.7:
        depth_level = "HIGH"
    elif avg_score >= 0.4:
        depth_level = "MEDIUM"
    else:
        depth_level = "LOW"

    evidence_display = best_evidence[:100] + "..." if len(best_evidence) > 100 else best_evidence

    return {
        "skill":    skill,
        "depth":    depth_level,
        "evidence": evidence_display,
        "score":    round(avg_score, 2),
    }


def _calculate_depth_score(context: str, skill: str) -> float:
    """
    Calculate a depth score (0.0–1.0) for a skill within its surrounding context.

    Checks for:
    - Action verbs (built, developed, …)
    - Technical nouns (project, application, …)
    - Quantified results (%, metrics, …)
    - Medium-depth language (experience with, …)
    """
    score = 0.0

    for verb in HIGH_DEPTH_VERBS:
        if verb in context:
            score += 0.25
            break

    for ctx in HIGH_DEPTH_CONTEXT:
        if ctx in context:
            score += 0.20
            break

    for metric_pattern in HIGH_DEPTH_METRICS:
        if re.search(metric_pattern, context):
            score += 0.25
            break

    # Medium indicators only if score is still low
    if score < 0.3:
        for ctx in MEDIUM_DEPTH_CONTEXT:
            if ctx in context:
                score += 0.15
                break

    return min(1.0, score)


def get_skills_with_depth(resume_text: str, skills: list[str]) -> list[dict]:
    """
    Analyse depth for multiple skills.

    Args:
        resume_text: Resume text.
        skills:      List of skill names.

    Returns:
        Skills sorted HIGH → MEDIUM → LOW, then by score descending.
    """
    results = [analyze_skill_depth(resume_text, skill) for skill in skills]

    depth_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    results.sort(key=lambda x: (depth_order.get(x["depth"], 3), -x["score"]))
    return results


def get_skill_depth_summary(skills_with_depth: list[dict]) -> dict:
    """
    Summarise skill depth distribution.

    Args:
        skills_with_depth: Result from get_skills_with_depth().

    Returns:
        dict: {
            "high_depth_count":   int,
            "medium_depth_count": int,
            "low_depth_count":    int,
            "high_depth_skills":  [str],
            "depth_ratio":        float (0.0–1.0),
        }
    """
    high   = [s for s in skills_with_depth if s["depth"] == "HIGH"]
    medium = [s for s in skills_with_depth if s["depth"] == "MEDIUM"]
    low    = [s for s in skills_with_depth if s["depth"] == "LOW"]
    total  = len(skills_with_depth)

    depth_ratio = (len(high) + 0.5 * len(medium)) / total if total > 0 else 0.0

    return {
        "high_depth_count":   len(high),
        "medium_depth_count": len(medium),
        "low_depth_count":    len(low),
        "high_depth_skills":  [s["skill"] for s in high],
        "depth_ratio":        round(depth_ratio, 2),
    }
