"""
project_analyzer.py — Analyse project impact and technical depth.

Classifies projects as:
  - HIGH IMPACT:  Measurable results (%, metrics, numbers, business impact)
  - MEDIUM:       Technical implementation with some context
  - LOW:          Generic description without depth

Also extracts project metadata and key technologies used.
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Impact patterns
# ============================================================
IMPACT_PATTERNS = [
    (r"\d+\s*%",                                          "percentage"),
    (r"\d{2,}",                                           "metric"),
    (r"\$\s*\d+",                                         "revenue"),
    (r"\d+x\s",                                           "multiplier"),
    (r"(reduced|saved|cut)\s+\w+\s+by\s+\d+",            "efficiency"),
    (r"\d+\s*(users?|customers?|clients?|transactions?)", "userbase"),
    (r"(improved|increased|boosted|optimized|accelerated)","performance"),
]

# ============================================================
# Technical keywords
# ============================================================
TECHNICAL_INDICATORS = [
    "architected", "designed", "developed", "built", "created",
    "implemented", "optimize", "refactor", "deploy", "scale",
    "migrate", "integrate", "algorithm", "framework", "api",
    "database", "system", "platform", "service", "pipeline",
]

# Tech stack keywords (deduplicated)
_TECH_KEYWORDS = [
    "python", "javascript", "java", "react", "vue", "angular",
    "node.js", "express", "django", "flask", "postgresql",
    "mysql", "mongodb", "redis", "docker", "kubernetes",
    "aws", "gcp", "azure", "tensorflow", "pytorch",   # "tensorflow" deduped
    "sql", "html", "css", "typescript", "golang", "rust",
    "microservices", "rest api", "graphql", "kafka", "spark",
]


# ============================================================
# Single-project analyser
# ============================================================

def analyze_project_impact(project_text: str) -> dict:
    """
    Analyse a single project description for impact level.

    Args:
        project_text: Project description text.

    Returns:
        dict: {
            "impact_level":        "HIGH" | "MEDIUM" | "LOW",
            "impact_score":        float (0.0–1.0),
            "has_metrics":         bool,
            "has_technical_depth": bool,
            "metrics_found":       [str],
            "technologies":        [str],
            "keywords":            [str],
        }
    """
    if not project_text:
        return {
            "impact_level":        "LOW",
            "impact_score":        0.0,
            "has_metrics":         False,
            "has_technical_depth": False,
            "metrics_found":       [],
            "technologies":        [],
            "keywords":            [],
        }

    text_lower = project_text.lower()
    score      = 0.0

    # --- Detect metrics ---
    metrics     = []
    has_metrics = False
    for pattern, metric_type in IMPACT_PATTERNS:
        found = re.findall(pattern, text_lower)
        if found:
            has_metrics = True
            metrics.extend([f"{m} ({metric_type})" for m in found[:3]])
            score += 0.25

    # --- Detect technical depth ---
    has_technical = False
    keywords      = []
    for indicator in TECHNICAL_INDICATORS:
        if indicator in text_lower:
            has_technical = True
            keywords.append(indicator)
            score += 0.08

    keywords = list(set(keywords))[:5]

    if has_technical:
        score += 0.20

    # --- Detect technology names ---
    technologies = _extract_technologies(project_text)

    score = min(1.0, score)

    if score >= 0.6:
        impact_level = "HIGH"
    elif score >= 0.35:
        impact_level = "MEDIUM"
    else:
        impact_level = "LOW"

    return {
        "impact_level":        impact_level,
        "impact_score":        round(score, 2),
        "has_metrics":         has_metrics,
        "has_technical_depth": has_technical,
        "metrics_found":       metrics[:5],
        "technologies":        technologies[:5],
        "keywords":            keywords,
    }


def _extract_technologies(text: str) -> list[str]:
    """Extract technology names from project text."""
    found     = []
    text_lower = text.lower()
    for tech in _TECH_KEYWORDS:
        if re.search(r"\b" + re.escape(tech) + r"\b", text_lower):
            found.append(tech.title())
    return list(set(found))


# ============================================================
# Multi-project analyser
# ============================================================

def analyze_all_projects(project_sections: list[str]) -> dict:
    """
    Analyse multiple project descriptions.

    Args:
        project_sections: List of project description strings.

    Returns:
        dict: {
            "projects":          list[dict],
            "overall_impact":    float,
            "high_impact_count": int,
            "avg_impact_score":  float,
            "total_projects":    int,
        }
    """
    projects = []
    for idx, proj_text in enumerate(project_sections, 1):
        analysis = analyze_project_impact(proj_text)
        analysis["project_id"] = idx
        projects.append(analysis)

    impact_scores = [p["impact_score"] for p in projects]
    avg_score     = sum(impact_scores) / len(impact_scores) if impact_scores else 0.0
    high_impact   = sum(1 for p in projects if p["impact_level"] == "HIGH")

    return {
        "projects":          projects,
        "overall_impact":    round(avg_score, 2),
        "high_impact_count": high_impact,
        "avg_impact_score":  round(avg_score, 2),
        "total_projects":    len(projects),
    }


# ============================================================
# Project section extractor
# ============================================================

def extract_project_sections(resume_text: str) -> list[str]:
    """
    Extract individual project entries from a resume.

    Splits on common project/experience section headers, then further
    splits on bullet points or numbered lists.

    Args:
        resume_text: Full resume text.

    Returns:
        List of project description strings (max 10).
    """
    sections = re.split(
        r"(?:projects?|portfolio|work|experience|portfolio projects?)\s*:?",
        resume_text,
        flags=re.IGNORECASE,
    )

    if len(sections) <= 1:
        return []

    projects_section = sections[-1]
    items = re.split(
        r"(?:^\s*[•\-\*]|^\s*\d+[\.\)])",
        projects_section,
        flags=re.MULTILINE,
    )

    return [
        item.strip()
        for item in items
        if item.strip() and len(item.strip()) > 30
    ][:10]
