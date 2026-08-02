"""
risk_analyzer.py — Identify hiring risks and classify risk level.

Detects:
  - Weak skill match
  - No projects / experience
  - No impact metrics
  - Generic / shallow resume
  - Inconsistent background
  - Missing critical skills

Classifies risk as: LOW, MEDIUM, HIGH

NOTE: All score inputs (skill_ratio, project_relevance, semantic_score,
final_score) are expected in PERCENTAGE scale (0–100), not decimal (0–1).
"""

import logging

logger = logging.getLogger(__name__)


def analyze_hiring_risk(candidate_data: dict, jd_skills: set) -> dict:
    """
    Analyse hiring risk for a single candidate.

    Args:
        candidate_data: Candidate scoring dict. All score fields must be
                        in percentage scale (0–100).
        jd_skills:      Set of required skills extracted from the JD.

    Returns:
        dict: {
            "risk_level":      "LOW" | "MEDIUM" | "HIGH",
            "risk_score":      float  (0.0–1.0, higher = riskier),
            "risk_factors":    [str],
            "critical_issues": [str],
            "recommendations": [str],
        }
    """
    risk_factors    = []
    critical_issues = []
    risk_score      = 0.0

    # ------------------------------------------------------------------
    # Risk: Low skill match  (values are percentages, 0–100)
    # ------------------------------------------------------------------
    skill_ratio = candidate_data.get("skill_ratio", 0)
    if skill_ratio < 30:
        critical_issues.append(f"Critical: Only {skill_ratio:.0f}% of required skills matched")
        risk_factors.append("Weak skill match")
        risk_score += 0.35
    elif skill_ratio < 50:
        risk_factors.append("Below-average skill coverage")
        risk_score += 0.20
    elif skill_ratio < 70:
        risk_factors.append("Adequate but not strong skill match")
        risk_score += 0.10

    # ------------------------------------------------------------------
    # Risk: No projects / low project relevance
    # ------------------------------------------------------------------
    project_relevance = candidate_data.get("project_relevance", 0)
    if project_relevance == 0:
        critical_issues.append("No projects found on resume")
        risk_factors.append("Lack of project experience")
        risk_score += 0.25
    elif project_relevance < 30:
        risk_factors.append("Project experience doesn't align with role")
        risk_score += 0.15

    # ------------------------------------------------------------------
    # Risk: No impact metrics
    # ------------------------------------------------------------------
    if not candidate_data.get("impact_detected", False):
        risk_factors.append("No quantified achievements (metrics/results)")
        risk_score += 0.15

    # ------------------------------------------------------------------
    # Risk: Low semantic similarity
    # ------------------------------------------------------------------
    semantic_score = candidate_data.get("semantic_score", 0)
    if semantic_score < 40:
        critical_issues.append(
            f"Poor semantic match ({semantic_score:.0f}%) — resume may not align with role"
        )
        risk_score += 0.20
    elif semantic_score < 60:
        risk_factors.append("Moderate semantic gap with job description")
        risk_score += 0.10

    # ------------------------------------------------------------------
    # Risk: Very low final score
    # ------------------------------------------------------------------
    final_score = candidate_data.get("final_score", 0)
    if final_score < 40:
        critical_issues.append(f"Very low score ({final_score:.0f}%) — weak overall fit")
        risk_score += 0.10
    elif final_score < 50:
        risk_factors.append("Below threshold score")
        risk_score += 0.05

    # ------------------------------------------------------------------
    # Risk: Missing critical / common skills
    # ------------------------------------------------------------------
    missing_skills = candidate_data.get("missing_skills", [])
    common_critical = ["sql", "python", "java", "javascript", "cloud",
                       "rest api", "docker", "git", "linux"]
    critical_missing = [
        s for s in missing_skills
        if any(crit in s.lower() for crit in common_critical)
    ]
    if len(critical_missing) >= 2:
        risk_factors.append(f"Missing critical skills: {', '.join(critical_missing[:2])}")
        risk_score += 0.15

    # ------------------------------------------------------------------
    # Risk: Very few skills detected
    # ------------------------------------------------------------------
    total_skills = len(candidate_data.get("skills", []))
    if total_skills < 3:
        risk_factors.append("Very few skills detected (<3) — resume may be incomplete")
        risk_score += 0.20

    # Cap at 1.0
    risk_score = min(1.0, risk_score)

    # ------------------------------------------------------------------
    # Determine risk level
    # ------------------------------------------------------------------
    if critical_issues or risk_score > 0.6:
        risk_level = "HIGH"
    elif risk_score > 0.35:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    recommendations = _generate_risk_recommendations(
        risk_level, risk_factors, critical_issues, candidate_data
    )

    return {
        "risk_level":      risk_level,
        "risk_score":      round(risk_score, 2),
        "risk_factors":    risk_factors,
        "critical_issues": critical_issues,
        "recommendations": recommendations,
    }


def _generate_risk_recommendations(
    risk_level: str,
    risk_factors: list,
    critical_issues: list,
    candidate_data: dict,
) -> list[str]:
    """Generate actionable interview/hiring recommendations based on risk level."""
    recommendations = []

    if risk_level == "HIGH":
        if critical_issues:
            recommendations.append(
                f"⚠️ Address critical issues before proceeding: {critical_issues[0]}"
            )
        recommendations.append(
            "Consider requesting additional materials (portfolio, GitHub, references)"
        )
        recommendations.append("Conduct thorough phone screening to assess potential")
        missing = candidate_data.get("missing_skills")
        if missing:
            recommendations.append(f"Verify understanding of {missing[0]} or similar skills")

    elif risk_level == "MEDIUM":
        recommendations.append("Proceed with caution — conduct detailed technical assessment")
        if risk_factors:
            recommendations.append(f"Address during interview: {risk_factors[0]}")
        recommendations.append("Request work samples or GitHub portfolio")
        if not candidate_data.get("impact_detected"):
            recommendations.append("Ask candidate about specific achievements and metrics")

    else:  # LOW
        recommendations.append("✅ Low risk profile — good candidate fit")
        if candidate_data.get("final_score", 0) >= 75:
            recommendations.append("Strong candidate — schedule interview promptly")
        else:
            recommendations.append("Proceed with standard interviews and assessment")

    return recommendations


def get_risk_summary(candidates: list[dict]) -> dict:
    """
    Aggregate risk statistics across all candidates.

    Args:
        candidates: List of candidate analysis dicts (each containing 'hiring_risk').

    Returns:
        dict with counts and candidate name lists by risk level.
    """
    low_risk    = []
    medium_risk = []
    high_risk   = []

    for cand in candidates:
        risk  = cand.get("hiring_risk", {})
        level = risk.get("risk_level", "MEDIUM")
        name  = cand.get("name", "Unknown")

        if level == "LOW":
            low_risk.append(name)
        elif level == "MEDIUM":
            medium_risk.append(name)
        else:
            high_risk.append(name)

    return {
        "total_candidates":       len(candidates),
        "low_risk_count":         len(low_risk),
        "medium_risk_count":      len(medium_risk),
        "high_risk_count":        len(high_risk),
        "recommended_candidates": low_risk,
        "candidates_needing_review": medium_risk,
        "high_risk_candidates":   high_risk,
    }


def assess_onboarding_readiness(candidate_data: dict) -> dict:
    """
    Assess whether a candidate is ready for immediate onboarding.

    All score inputs must be in percentage scale (0–100).

    Returns:
        dict: {
            "ready_immediately": bool,
            "onboarding_score":  float (0.0–1.0),
            "gaps_to_address":   [str],
            "training_needs":    [str],
            "ramp_up_time":      str,
        }
    """
    score          = 0.0
    gaps           = []
    training_needs = []

    # Skill match (percentage scale)
    skill_ratio = candidate_data.get("skill_ratio", 0)
    if skill_ratio >= 70:
        score += 0.30
    elif skill_ratio >= 50:
        score += 0.15
        training_needs.append("Some skill development needed")
    else:
        gaps.append("Significant skill gaps")
        training_needs.append("Extensive training required")

    # Project experience (percentage scale)
    project_relevance = candidate_data.get("project_relevance", 0)
    if project_relevance >= 60:
        score += 0.25
    elif project_relevance >= 30:
        score += 0.15
        training_needs.append("Needs mentoring on relevant projects")
    else:
        gaps.append("Limited project experience in domain")

    # Semantic match (percentage scale)
    semantic = candidate_data.get("semantic_score", 0)
    if semantic >= 75:
        score += 0.25
    elif semantic >= 60:
        score += 0.15
    else:
        gaps.append("Resume doesn't strongly align with role")

    # Impact metrics
    if candidate_data.get("impact_detected"):
        score += 0.20
    else:
        training_needs.append("Will need guidance on impact-driven work")

    ready = score >= 0.75 and len(gaps) == 0

    if score >= 0.80:
        ramp_up = "2 weeks"
    elif score >= 0.60:
        ramp_up = "4 weeks"
    else:
        ramp_up = "8+ weeks"

    return {
        "ready_immediately": ready,
        "onboarding_score":  round(score, 2),
        "gaps_to_address":   gaps,
        "training_needs":    training_needs,
        "ramp_up_time":      ramp_up,
    }
