"""
skill_extractor.py — Regex-based skill extraction (no false positives).

Uses word-boundary matching (\\b) to prevent false matches for
short skills like "C", "R", "Go". Replaces the old substring-based
skills.py approach.

CI/CD note: the normaliser replaces "/" with a space, so "CI/CD" becomes
"CI CD" in the normalised text.  We therefore match BOTH "ci/cd" (in
case the text isn't normalised) AND "ci cd" (for normalised text).
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Predefined Skill List
# ============================================================
SKILL_LIST = [
    # Programming Languages
    "python", "java", "javascript", "typescript", "c", "c++", "c#",
    "ruby", "go", "rust", "php", "swift", "kotlin", "scala", "r",
    "matlab", "perl", "bash", "shell scripting",

    # Web Development
    "html", "css", "react", "angular", "vue", "node.js", "express",
    "django", "flask", "fastapi", "spring boot", "asp.net",
    "next.js", "tailwind",

    # Data Science & ML
    "machine learning", "deep learning", "nlp",
    "natural language processing", "computer vision",
    "tensorflow", "pytorch", "keras", "scikit-learn", "pandas",
    "numpy", "matplotlib", "seaborn", "opencv",

    # Databases
    "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite",
    "oracle", "cassandra", "elasticsearch", "dynamodb",

    # Cloud & DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "jenkins", "ci/cd", "ci cd", "terraform", "ansible",

    # Tools & Platforms
    "git", "github", "gitlab", "jira", "confluence",
    "linux", "windows server", "postman",

    # Data Engineering
    "spark", "hadoop", "kafka", "airflow", "etl",
    "data warehousing", "snowflake",

    # Other
    "rest api", "graphql", "microservices", "agile", "scrum",
    "power bi", "tableau", "excel", "figma",
]


# ============================================================
# Display-name corrections (title-case → canonical display name)
# ============================================================
_DISPLAY_FIXES = {
    "Sql":          "SQL",
    "Mysql":        "MySQL",
    "Postgresql":   "PostgreSQL",
    "Mongodb":      "MongoDB",
    "Redis":        "Redis",
    "Sqlite":       "SQLite",
    "Aws":          "AWS",
    "Gcp":          "GCP",
    "Azure":        "Azure",
    "Html":         "HTML",
    "Css":          "CSS",
    "Nlp":          "NLP",
    "Etl":          "ETL",
    # Both normalised forms collapse to one canonical display name
    "Ci/Cd":        "CI/CD",
    "Ci Cd":        "CI/CD",
    "Node.Js":      "Node.js",
    "Next.Js":      "Next.js",
    "Asp.Net":      "ASP.NET",
    "Rest Api":     "REST API",
    "Graphql":      "GraphQL",
    "Opencv":       "OpenCV",
    "Tensorflow":   "TensorFlow",
    "Pytorch":      "PyTorch",
    "Scikit-Learn": "Scikit-Learn",
    "Dynamodb":     "DynamoDB",
    "Elasticsearch":"Elasticsearch",
    "C++":          "C++",
    "C#":           "C#",
    "Power Bi":     "Power BI",
}


# ============================================================
# Text Normalisation
# ============================================================

def normalize_text(text: str) -> str:
    """
    Normalise text for reliable skill matching.

    Steps:
      1. Lowercase everything
      2. Replace "/" with a space  (e.g. "CI/CD" → "CI CD")
      3. Remove special chars except + # .  (keeps "C++", "C#", "Node.js")
      4. Collapse multiple spaces

    Args:
        text: Raw text.

    Returns:
        Normalised text string.
    """
    text = text.lower()
    text = text.replace("/", " ")
    text = re.sub(r"[^a-z0-9\s+#.]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ============================================================
# Pre-compile regex patterns once at import time
# ============================================================
_SKILL_PATTERNS: list[tuple[str, re.Pattern]] = []

for _skill in SKILL_LIST:
    _norm = _skill.lower().replace("/", " ")          # normalise the skill itself
    _esc  = re.escape(_norm)
    _pat  = re.compile(r"\b" + _esc + r"\b", re.IGNORECASE)
    # Store canonical (pre-normalisation) name and compiled pattern
    # De-duplicate: skip if an identical pattern is already registered
    if not any(p.pattern == _pat.pattern for _, p in _SKILL_PATTERNS):
        _SKILL_PATTERNS.append((_skill, _pat))


# ============================================================
# Skill Extraction
# ============================================================

def extract_skills(text: str, debug: bool = False) -> list[str]:
    """
    Extract skills from text using word-boundary regex matching.

    Prevents false positives for short skills like "C", "R", "Go"
    by requiring they appear as standalone words.

    Args:
        text:  Text to search (resume or JD content).
        debug: If True, print matched patterns.

    Returns:
        Sorted, deduplicated list of canonical skill display names.
    """
    if not text:
        return []

    normalised = normalize_text(text)

    if debug:
        logger.debug("Normalised text (first 500 chars): %s", normalised[:500])

    found: set[str] = set()

    for skill_name, pattern in _SKILL_PATTERNS:
        if pattern.search(normalised):
            display = _fix_display_name(skill_name.title())
            found.add(display)

            if debug:
                logger.debug("MATCH '%s' → pattern: %s", skill_name, pattern.pattern)

    return sorted(found)


def _fix_display_name(name: str) -> str:
    """Map title-cased skill names to their canonical display form."""
    return _DISPLAY_FIXES.get(name, name)
