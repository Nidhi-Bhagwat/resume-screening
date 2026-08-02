"""
explanation.py — Explainable AI module for candidate scoring.

Generates human-readable explanations for why a candidate received
a particular score, including strengths, weaknesses, and insights.
"""


def generate_explanation(candidate_data, jd_skills, rank=None, total_candidates=None):
    """
    Generate a human-readable explanation for a candidate's score.

    Args:
        candidate_data (dict): Result from matcher.calculate_weighted_score()
            Must contain: score, semantic_score, skill_ratio, project_relevance,
                         impact_detected, matching_skills, missing_skills, name, email
        jd_skills (set): Set of skills extracted from job description
        rank (int): Candidate's rank in the results (optional, for context)
        total_candidates (int): Total number of candidates analyzed (optional)

    Returns:
        dict: {
            "summary": str,           # 1-2 line executive summary
            "decision": str,          # "Recommended", "Consider", "Not Suitable"
            "decision_color": str,    # "green", "yellow", "red"
            "strengths": [str],       # List of strength statements
            "weaknesses": [str],      # List of weakness statements
            "key_insights": [str],    # Additional insights
        }
    """
    score = candidate_data.get("final_score", 0)
    semantic = candidate_data.get("semantic_score", 0)
    skill_ratio = candidate_data.get("skill_ratio", 0)
    project_relevance = candidate_data.get("project_relevance", 0)
    impact_detected = candidate_data.get("impact_detected", False)
    matching_skills = candidate_data.get("matching_skills", [])
    missing_skills = candidate_data.get("missing_skills", [])
    name = candidate_data.get("name", "Unknown")

    # --- Decision Category ---
    if score >= 75:
        decision = "Recommended"
        decision_color = "green"
    elif score >= 50:
        decision = "Consider"
        decision_color = "yellow"
    else:
        decision = "Not Suitable"
        decision_color = "red"

    # --- Strengths ---
    strengths = []

    # Skill match strength
    if skill_ratio >= 70:
        strengths.append(f"✔ Strong skill alignment: {skill_ratio:.0f}% of required skills matched")
    elif skill_ratio >= 50:
        strengths.append(f"✔ Good skill alignment: {skill_ratio:.0f}% of required skills matched")
    elif skill_ratio > 20:
        strengths.append(f"✔ Some relevant skills: {skill_ratio:.0f}% matched")

    # Matching skills highlight
    if matching_skills:
        if len(matching_skills) > 3:
            skills_str = ", ".join(matching_skills[:3]) + f", + {len(matching_skills) - 3} more"
        else:
            skills_str = ", ".join(matching_skills)
        strengths.append(f"✔ Proficient in: {skills_str}")

    # Semantic similarity
    if semantic >= 70:
        strengths.append(f"✔ Strong semantic match with job description ({semantic:.0f}%)")
    elif semantic >= 50:
        strengths.append(f"✔ Good overall fit with job description")

    # Project relevance
    if project_relevance >= 60:
        strengths.append(f"✔ Relevant project experience aligned with role")

    # Impact bonus
    if impact_detected:
        strengths.append(f"✔ Demonstrates quantified achievements and impact")

    # If no strengths, at least mention something
    if not strengths:
        strengths.append(f"✔ Resume processed and analyzed")

    # --- Weaknesses ---
    weaknesses = []

    # Missing skills
    if missing_skills:
        if len(missing_skills) > 4:
            missing_str = ", ".join(missing_skills[:4]) + f", + {len(missing_skills) - 4} more"
        else:
            missing_str = ", ".join(missing_skills)
        weaknesses.append(f"✖ Missing skills: {missing_str}")

    # Skill gap severity
    if skill_ratio < 30:
        weaknesses.append(f"✖ Limited skill overlap: only {skill_ratio:.0f}% match")

    # Semantic fit issues
    if semantic < 50:
        weaknesses.append(f"✖ Moderate semantic gap ({semantic:.0f}%): resume may not fully align with role requirements")

    # Project relevance
    if project_relevance < 30 and project_relevance > 0:
        weaknesses.append(f"✖ Projects don't strongly align with job description")
    elif project_relevance == 0:
        weaknesses.append(f"✖ No identifiable project section in resume")

    # No impact
    if not impact_detected:
        weaknesses.append(f"✖ Resume lacks quantified achievements—consider adding metrics")

    # If no weaknesses, add feedback
    if not weaknesses:
        weaknesses.append("→ Well-rounded profile with no major gaps")

    # --- Key Insights ---
    key_insights = []

    # Rank context
    if rank and total_candidates:
        key_insights.append(f"Ranked #{rank} out of {total_candidates} candidates")

    # Score breakdown explanation
    key_insights.append(
        f"Score breakdown: Semantic ({semantic:.0f}%) + Skills ({skill_ratio:.0f}%) + Projects ({project_relevance:.0f}%)"
    )

    # Specific recommendations context
    if score >= 75:
        key_insights.append("→ Strong candidate—recommend for interview")
    elif score >= 50:
        key_insights.append("→ Viable candidate—worth further evaluation with questions about skill gaps")
    else:
        key_insights.append("→ Consider other candidates or assess for re-training potential")

    # --- Summary ---
    summary = f"Score: {score:.1f}/100 — {_get_summary_statement(score, skill_ratio, semantic, impact_detected)}"

    return {
        "summary": summary,
        "decision": decision,
        "decision_color": decision_color,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "key_insights": key_insights,
    }


def _get_summary_statement(score, skill_ratio, semantic, impact):
    """Generate a one-line summary statement based on key metrics."""
    if score >= 75:
        return "Excellent fit for the role"
    elif score >= 60:
        return "Good candidate with strong fundamentals" if skill_ratio > 50 else "Promising but skills need development"
    elif score >= 50:
        return "Moderate alignment—has potential with guidance"
    else:
        return "Limited alignment with role requirements"


def generate_fit_report(candidate_data, jd_skills):
    """
    Generate a structured "Fit Report" for a candidate.

    Returns:
        dict: {
            "candidate_name": str,
            "match_score": float,
            "strengths_detailed": [str],
            "weaknesses_detailed": [str],
            "recommendations": [str],
        }
    """
    name = candidate_data.get("name", "Unknown")
    score = candidate_data.get("final_score", 0)
    skill_ratio = candidate_data.get("skill_ratio", 0)
    matching_skills = candidate_data.get("matching_skills", [])
    missing_skills = candidate_data.get("missing_skills", [])
    impact_detected = candidate_data.get("impact_detected", False)
    project_relevance = candidate_data.get("project_relevance", 0)

    strengths = []
    weaknesses = []
    recommendations = []

    # --- Strengths ---
    if matching_skills:
        strengths.append(f"Skilled in: {', '.join(matching_skills[:5])}")
    if skill_ratio >= 50:
        strengths.append(f"Good skill alignment ({skill_ratio:.0f}% of required skills)")
    if project_relevance >= 50:
        strengths.append("Relevant project experience in related domain")
    if impact_detected:
        strengths.append("Resume includes quantified achievements and metrics")

    # --- Weaknesses ---
    if missing_skills:
        top_missing = missing_skills[:3]
        weaknesses.append(f"Missing key skills: {', '.join(top_missing)}")
    if skill_ratio < 50:
        weaknesses.append(f"Skill overlap is below 50% ({skill_ratio:.0f}%)")
    if project_relevance < 40:
        weaknesses.append("Project experience doesn't align strongly with job requirements")
    if not impact_detected:
        weaknesses.append("Lacks measurable metrics and quantified achievements in resume")

    # --- Recommendations ---
    if missing_skills:
        top_gap = missing_skills[0] if missing_skills else "relevant skills"
        recommendations.append(f"Develop proficiency in {top_gap}")

    if not impact_detected:
        recommendations.append("Enhance resume with quantified achievements (metrics, percentages, dollar amounts)")

    if len(missing_skills) > 0:
        recommendations.append("Consider taking courses or projects to close skill gaps")

    if project_relevance < 40:
        recommendations.append("Add projects demonstrating experience in similar domains")

    recommendations.append("Tailor resume to highlight most relevant experience and skills for this role")

    return {
        "candidate_name": name,
        "match_score": score,
        "strengths_detailed": strengths or ["Processed and analyzed"],
        "weaknesses_detailed": weaknesses or ["No major concerns"],
        "recommendations": recommendations or ["Profile looks complete"],
    }
