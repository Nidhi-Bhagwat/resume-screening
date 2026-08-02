"""
report_engine.py — Generate individual candidate feedback reports.

Features:
  - Structured feedback generation
  - Strengths and gaps analysis
  - Improvement suggestions
  - JSON report format
  - XSS-safe HTML output (all user content is escaped)
"""

import json
import html
import logging

logger = logging.getLogger(__name__)


def generate_candidate_report(candidate_data: dict, jd_skills: list) -> dict:
    """
    Generate a comprehensive feedback report for a candidate.

    Args:
        candidate_data: Candidate dict with name, email, skills, and scores.
        jd_skills:      List of job description skills (from real JD, not hardcoded).

    Returns:
        dict: Report with score, strengths, gaps, and suggestions.
    """
    name              = candidate_data.get("name", "Unknown")
    skills            = candidate_data.get("skills", "")
    score             = candidate_data.get("score", 0)
    similarity        = candidate_data.get("similarity_score", 0)
    project_relevance = candidate_data.get("project_relevance", 0)

    # Parse skills string (stored as CSV in DB)
    if isinstance(skills, str):
        skills_list = [s.strip() for s in skills.split(",") if s.strip()]
    else:
        skills_list = list(skills)

    # Skill matching
    jd_skills_lower  = [s.lower() for s in jd_skills]
    matching_skills  = [s for s in skills_list if s.lower() in jd_skills_lower]
    missing_skills   = [s for s in jd_skills if s.lower() not in {sk.lower() for sk in skills_list}]

    # --- Strengths ---
    strengths = []
    if similarity >= 70:
        strengths.append("Strong semantic match with job description")
    if len(jd_skills) > 0 and len(matching_skills) >= len(jd_skills) * 0.7:
        strengths.append(f"Has {len(matching_skills)} out of {len(jd_skills)} required skills")
    if project_relevance >= 60:
        strengths.append("Good project experience relevant to role")
    if not strengths:
        strengths.append("Candidate has foundational skills for the role")

    # --- Gaps ---
    gaps = []
    if similarity < 70:
        gaps.append(f"Limited semantic match ({round(similarity, 1)}%) with job description")
    if missing_skills:
        gaps.append(f"Missing key skills: {', '.join(missing_skills[:3])}")
    if project_relevance < 50:
        gaps.append("Limited project experience in this domain")
    if not gaps:
        gaps.append("Candidate demonstrates competency in all assessed areas")

    # --- Suggestions ---
    suggestions = []
    if missing_skills:
        suggestions.append(f"Learn or strengthen: {', '.join(missing_skills[:3])}")
    if similarity < 70:
        suggestions.append("Gain more focused experience in this specific role")
    if project_relevance < 50:
        suggestions.append("Take on projects with similar scope and complexity")
    if not suggestions:
        suggestions.append("Continue current career trajectory")

    return {
        "candidate_name":  name,
        "overall_score":   round(score, 1),
        "match_breakdown": {
            "semantic_match":    round(similarity, 1),
            "project_relevance": round(project_relevance, 1),
        },
        "matching_skills": matching_skills,
        "missing_skills":  missing_skills,
        "strengths":       strengths,
        "gaps":            gaps,
        "suggestions":     suggestions,
    }


def format_report_html(report: dict) -> str:
    """
    Format the report dict as safe HTML for web display.

    All user-supplied values (name, skills) are HTML-escaped to prevent XSS.

    Args:
        report: Report data dict from generate_candidate_report().

    Returns:
        Safe HTML string.
    """
    def esc(value) -> str:
        """HTML-escape any value."""
        return html.escape(str(value) if value is not None else "")

    def skill_tags(skills: list, css_class: str = "") -> str:
        if not skills:
            return "<em>None</em>"
        return " ".join(
            f'<span class="skill-tag {css_class}">{esc(s)}</span>'
            for s in skills
        )

    def list_items(items: list) -> str:
        return "".join(f"<li>{esc(item)}</li>" for item in items)

    matching_html = skill_tags(report["matching_skills"])
    missing_html  = skill_tags(report["missing_skills"], "missing")

    html_out = f"""
    <div class="report-container">
        <h2>Feedback Report for {esc(report['candidate_name'])}</h2>

        <div class="score-section">
            <h3>Overall Match Score</h3>
            <div class="score-display">{esc(report['overall_score'])}%</div>
        </div>

        <div class="breakdown-section">
            <h3>Score Breakdown</h3>
            <ul>
                <li>Semantic Match: {esc(report['match_breakdown']['semantic_match'])}%</li>
                <li>Project Relevance: {esc(report['match_breakdown']['project_relevance'])}%</li>
            </ul>
        </div>

        <div class="skills-section">
            <h3>Matching Skills</h3>
            <div class="skill-tags">{matching_html}</div>

            <h3>Missing Skills</h3>
            <div class="skill-tags">{missing_html}</div>
        </div>

        <div class="analysis-section">
            <h3>Strengths</h3>
            <ul>{list_items(report['strengths'])}</ul>

            <h3>Areas for Improvement</h3>
            <ul>{list_items(report['gaps'])}</ul>
        </div>

        <div class="suggestions-section">
            <h3>Recommendations</h3>
            <ul>{list_items(report['suggestions'])}</ul>
        </div>

        <div class="disclaimer">
            <p><strong>Disclaimer:</strong> This report is generated by an automated AI system.
            For official hiring decisions, please contact the recruiter directly.</p>
        </div>
    </div>
    """
    return html_out


def format_report_json(report: dict) -> str:
    """
    Serialise the report dict to a formatted JSON string.

    Args:
        report: Report data dict.

    Returns:
        JSON string.
    """
    return json.dumps(report, indent=2)
