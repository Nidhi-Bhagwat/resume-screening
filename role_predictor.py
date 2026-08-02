"""
role_predictor.py — Predict best-fit role based on skills and projects.

Infers candidate's best path:
  - Data Scientist / ML Engineer
  - Backend Engineer
  - Frontend Developer
  - Full Stack Developer
  - DevOps / Cloud Engineer
  - Data Engineer
  - QA Engineer
  - Product Manager

Uses rule-based classification of skills and project content.
"""

import re


# ============================================================
# ROLE DEFINITIONS (Skill Mappings)
# ============================================================

ROLE_PROFILES = {
    "Data Scientist": {
        "primary_skills": [
            "python", "machine learning", "tensorflow", "pytorch",
            "pandas", "numpy", "scikit-learn", "statistics", "sql"
        ],
        "secondary_skills": [
            "data visualization", "tableau", "power bi", "matplotlib",
            "r", "spark", "deep learning", "nlp"
        ],
        "keywords": [
            "machine learning", "model", "predict", "analysis",
            "statistical", "experiment", "algorithm", "classification"
        ]
    },

    "ML Engineer": {
        "primary_skills": [
            "python", "machine learning", "tensorflow", "pytorch",
            "deep learning", "nlp", "computer vision", "keras"
        ],
        "secondary_skills": [
            "mlops", "docker", "kubernetes", "cloud", "aws",
            "model deployment", "spark", "scala"
        ],
        "keywords": [
            "model", "training", "optimization", "production",
            "deployment", "inference", "pipeline", "experiment"
        ]
    },

    "Backend Engineer": {
        "primary_skills": [
            "python", "java", "node.js", "sql", "rest api",
            "microservices", "django", "flask", "spring boot"
        ],
        "secondary_skills": [
            "docker", "kubernetes", "postgresql", "mongodb",
            "redis", "message queue", "aws", "gcp"
        ],
        "keywords": [
            "api", "service", "database", "architecture", "server",
            "deployment", "scalability", "performance"
        ]
    },

    "Frontend Developer": {
        "primary_skills": [
            "javascript", "react", "html", "css", "typescript",
            "vue", "angular", "web development"
        ],
        "secondary_skills": [
            "next.js", "webpack", "jest", "redux", "graphql",
            "responsive design", "ux"
        ],
        "keywords": [
            "ui", "component", "design", "user experience",
            "interface", "responsive", "performance", "accessibility"
        ]
    },

    "Full Stack Developer": {
        "primary_skills": [
            "javascript", "python", "react", "node.js", "sql",
            "html", "css", "rest api", "database"
        ],
        "secondary_skills": [
            "docker", "aws", "mongodb", "typescript", "next.js",
            "express", "django", "flask"
        ],
        "keywords": [
            "full stack", "end-to-end", "frontend", "backend",
            "database", "api", "deployment"
        ]
    },

    "DevOps Engineer": {
        "primary_skills": [
            "docker", "kubernetes", "aws", "ci/cd", "terraform",
            "jenkins", "linux", "bash", "monitoring"
        ],
        "secondary_skills": [
            "ansible", "gcp", "azure", "infrastructure", "automation",
            "logging", "prometheus", "deployment"
        ],
        "keywords": [
            "deployment", "infrastructure", "automation", "monitoring",
            "scale", "reliability", "pipeline", "deployment"
        ]
    },

    "Cloud Engineer": {
        "primary_skills": [
            "aws", "gcp", "azure", "terraform", "docker",
            "kubernetes", "cloud architecture", "networking"
        ],
        "secondary_skills": [
            "automation", "infrastructure", "security", "monitoring",
            "ci/cd", "microservices"
        ],
        "keywords": [
            "cloud", "infrastructure", "scalability", "availability",
            "security", "networking", "cost optimization"
        ]
    },

    "Data Engineer": {
        "primary_skills": [
            "python", "sql", "spark", "hadoop", "etl",
            "data warehousing", "kafka", "airflow"
        ],
        "secondary_skills": [
            "scala", "aws", "gcp", "docker", "postgres",
            "snowflake", "data pipeline"
        ],
        "keywords": [
            "data pipeline", "etl", "warehouse", "integration",
            "processing", "scale", "reliability"
        ]
    },

    "QA Engineer": {
        "primary_skills": [
            "testing", "automation", "selenium", "pytest",
            "test case", "qa", "quality assurance", "bug"
        ],
        "secondary_skills": [
            "performance testing", "load testing", "api testing",
            "cypress", "junit", "test framework"
        ],
        "keywords": [
            "test", "quality", "automation", "bug", "regression",
            "coverage", "release"
        ]
    }
}


# ============================================================
# ROLE PREDICTOR
# ============================================================

def predict_best_role(skills, resume_text, project_text=""):
    """
    Predict the best-fit role for a candidate.

    Args:
        skills (list[str]): List of candidate's skills
        resume_text (str): Full resume text (for keyword matching)
        project_text (str): Projects section text (optional)

    Returns:
        dict: {
            "best_role": str,
            "confidence": float (0.0-1.0),
            "secondary_roles": [{"role": str, "confidence": float}],
            "role_analysis": {
                "role_name": str,
                "matched_primary_skills": [str],
                "matched_secondary_skills": [str],
                "matched_keywords": [str],
                "score": float,
            }
        }
    """
    skills_lower = set(s.lower() for s in skills)
    combined_text = (resume_text + " " + project_text).lower()

    role_scores = {}

    # Score each role
    for role_name, profile in ROLE_PROFILES.items():
        score = 0.0
        matched_primary = []
        matched_secondary = []
        matched_keywords = []

        # --- Match primary skills (weighted higher) ---
        for skill in profile["primary_skills"]:
            if skill in skills_lower or skill in combined_text:
                matched_primary.append(skill)
                score += 0.3

        # --- Match secondary skills ---
        for skill in profile["secondary_skills"]:
            if skill in skills_lower or skill in combined_text:
                matched_secondary.append(skill)
                score += 0.15

        # --- Match keywords in resume ---
        for keyword in profile["keywords"]:
            if keyword in combined_text:
                matched_keywords.append(keyword)
                score += 0.05

        # Normalize score
        max_possible = len(profile["primary_skills"]) * 0.3 + \
                      len(profile["secondary_skills"]) * 0.15 + \
                      len(profile["keywords"]) * 0.05
        normalized_score = min(1.0, score / max(1, max_possible)) if max_possible > 0 else 0.0

        role_scores[role_name] = {
            "score": round(normalized_score, 2),
            "matched_primary": matched_primary[:5],
            "matched_secondary": matched_secondary[:5],
            "matched_keywords": matched_keywords[:5],
        }

    # Sort by score
    sorted_roles = sorted(
        role_scores.items(),
        key=lambda x: x[1]["score"],
        reverse=True
    )

    best_role_name, best_score_data = sorted_roles[0]

    secondary_roles = [
        {
            "role": role_name,
            "confidence": score_data["score"]
        }
        for role_name, score_data in sorted_roles[1:4]  # Top 3 secondary
        if score_data["score"] > 0.3  # Minimum threshold
    ]

    return {
        "best_role": best_role_name,
        "confidence": best_score_data["score"],
        "secondary_roles": secondary_roles,
        "role_analysis": {
            "role_name": best_role_name,
            "matched_primary_skills": best_score_data["matched_primary"],
            "matched_secondary_skills": best_score_data["matched_secondary"],
            "matched_keywords": best_score_data["matched_keywords"],
            "score": best_score_data["score"],
        }
    }


def get_role_guidance(role_name):
    """
    Get guidance for a specific role.

    Returns what skills are most important for that role.
    """
    if role_name not in ROLE_PROFILES:
        return None

    profile = ROLE_PROFILES[role_name]

    return {
        "role": role_name,
        "primary_skills": profile["primary_skills"][:5],
        "secondary_skills": profile["secondary_skills"][:5],
        "typical_focus": profile["keywords"][:5],
    }


def get_skill_gaps_for_role(skills, target_role):
    """
    Calculate skill gaps if candidate wants to move to a target role.

    Args:
        skills (list[str]): Candidate's current skills
        target_role (str): Target role name

    Returns:
        dict: {
            "have": [str],
            "need": [str],
            "gap_score": float (0.0-1.0, higher = better fit),
        }
    """
    if target_role not in ROLE_PROFILES:
        return None

    skills_lower = set(s.lower() for s in skills)
    profile = ROLE_PROFILES[target_role]

    required_skills = profile["primary_skills"]
    have = [s for s in required_skills if s in skills_lower]
    need = [s for s in required_skills if s not in skills_lower]

    gap_score = len(have) / len(required_skills) if required_skills else 0.0

    return {
        "target_role": target_role,
        "have": have,
        "need": need,
        "gap_score": round(gap_score, 2),
        "readiness": "Ready" if gap_score >= 0.8 else "With Training" if gap_score >= 0.5 else "Career Change"
    }
