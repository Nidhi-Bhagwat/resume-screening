"""
bias_detector.py — Detect potentially biased or exclusionary language
in job descriptions and resumes.

Detects:
  - Gendered language in JD (masculine/feminine-coded words)
  - Age-related signals (young, energetic, digital native, recent graduate)
  - Nationality/cultural exclusion patterns
  - Discriminatory requirements

Also provides:
  - Anonymized candidate name (for blind hiring)
  - Bias severity score (LOW / MEDIUM / HIGH)
  - Specific line-level flags with suggestions

References:
  - Gaucher et al. (2011) evidence-based gender-coded word lists
  - EEOC guidelines for non-discriminatory JD language
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# Word Lists
# ============================================================

# Masculine-coded words (may deter women from applying — Gaucher et al.)
MASCULINE_CODED = [
    "aggressive", "ambitious", "analytical", "assertive", "autonomous",
    "battle", "boast", "challenge", "champion", "competitive",
    "confident", "courageous", "decisive", "dominant", "driven",
    "fearless", "fierce", "headstrong", "hierarchical", "independent",
    "individual", "leader", "ninja", "outspoken", "rock star",
    "self-reliant", "strong", "superior", "warrior", "win",
]

# Feminine-coded words (may deter men from applying — Gaucher et al.)
FEMININE_CODED = [
    "collaborate", "committed", "communal", "compassionate", "connect",
    "considerate", "cooperate", "dependable", "empower", "enthusiastic",
    "flexible", "friendly", "gentle", "honest", "inclusive",
    "interpersonal", "kind", "nurturing", "patient", "polite",
    "responsible", "sensitive", "sociable", "supportive", "sympathetic",
    "together", "trust", "understanding", "warm", "yield",
]

# Age discrimination signals
AGE_SIGNALS = [
    "young", "energetic", "digital native", "recent graduate",
    "new graduate", "fresh graduate", "entry level only",
    "under 30", "20s", "youthful", "millennial", "gen z",
    "less than 2 years", "0-2 years", "age 25", "age 30",
]

# Nationality/cultural exclusion signals
NATIONALITY_SIGNALS = [
    "native english", "born in", "citizenship required",
    "u.s. citizen only", "no visa sponsorship", "must be local",
    "local candidates only", "no relocation",
]

# Disability-unfriendly signals
DISABILITY_SIGNALS = [
    "must be able to lift", "physically fit", "active lifestyle",
    "standing for long periods", "no disabilities",
]


# ============================================================
# Core Detector
# ============================================================

def detect_bias_in_jd(jd_text: str) -> dict:
    """
    Scan a job description for potentially biased language.

    Args:
        jd_text: Full job description text.

    Returns:
        dict: {
            "bias_score":       float (0–100, higher = more biased),
            "severity":         "LOW" | "MEDIUM" | "HIGH",
            "masculine_coded":  [str],
            "feminine_coded":   [str],
            "age_signals":      [str],
            "nationality_flags":[str],
            "disability_flags": [str],
            "total_flags":      int,
            "recommendations":  [str],
            "summary":          str,
        }
    """
    if not jd_text:
        return _empty_jd_result()

    text_lower = jd_text.lower()

    masculine  = _find_matches(text_lower, MASCULINE_CODED)
    feminine   = _find_matches(text_lower, FEMININE_CODED)
    age_flags  = _find_phrase_matches(text_lower, AGE_SIGNALS)
    nat_flags  = _find_phrase_matches(text_lower, NATIONALITY_SIGNALS)
    dis_flags  = _find_phrase_matches(text_lower, DISABILITY_SIGNALS)

    total_flags = len(masculine) + len(age_flags) + len(nat_flags) + len(dis_flags)

    # Bias score: age/nationality flags count more heavily
    raw_score = (
        len(masculine) * 2 +
        len(age_flags) * 8 +
        len(nat_flags) * 10 +
        len(dis_flags) * 10
    )
    bias_score = round(min(100, raw_score * 3), 1)

    if bias_score >= 50 or nat_flags or dis_flags:
        severity = "HIGH"
    elif bias_score >= 20 or age_flags:
        severity = "MEDIUM"
    else:
        severity = "LOW"

    recommendations = _generate_jd_recommendations(
        masculine, feminine, age_flags, nat_flags, dis_flags
    )

    summary = _jd_summary(severity, total_flags, masculine, age_flags)

    return {
        "bias_score":        bias_score,
        "severity":          severity,
        "masculine_coded":   masculine[:8],
        "feminine_coded":    feminine[:8],
        "age_signals":       age_flags,
        "nationality_flags": nat_flags,
        "disability_flags":  dis_flags,
        "total_flags":       total_flags,
        "recommendations":   recommendations,
        "summary":           summary,
    }


def anonymize_candidate(candidate_data: dict) -> dict:
    """
    Return an anonymized version of candidate data for blind review.

    Removes: name, email
    Replaces with: Candidate_<ID>

    Args:
        candidate_data: Dict with 'name', 'email', 'id'.

    Returns:
        dict with name and email replaced for blind hiring.
    """
    cid = candidate_data.get("id", "X")
    anon = dict(candidate_data)
    anon["name"]  = f"Candidate_{cid}"
    anon["email"] = f"candidate_{cid}@anonymous.com"
    return anon


def detect_resume_bias_signals(resume_text: str) -> dict:
    """
    Scan a resume for signals that could introduce unconscious evaluator bias.

    Detects: Photo mentions, nationality, religion references, marital status.

    Args:
        resume_text: Full resume text.

    Returns:
        dict: {
            "flags": [str],
            "count": int,
            "advice": [str],
        }
    """
    text_lower = resume_text.lower()
    flags = []
    advice = []

    # Photo / appearance
    if any(w in text_lower for w in ["photo", "photograph", "picture", "headshot"]):
        flags.append("Resume mentions a photo — may introduce appearance bias")
        advice.append("Remove photo references for fair screening")

    # Marital status
    if any(w in text_lower for w in ["married", "single", "divorced", "spouse", "husband", "wife"]):
        flags.append("Marital status mentioned — not relevant to job fit")
        advice.append("Marital status should not influence hiring decisions")

    # Religion
    if any(w in text_lower for w in ["church", "mosque", "temple", "pastor", "imam", "rabbi", "religious"]):
        flags.append("Religious affiliation present — protected characteristic")
        advice.append("Religious affiliation should not factor into hiring decisions")

    # Nationality / citizenship in resume
    if re.search(r"\b(citizen|nationality|national of|born in|country of origin)\b", text_lower):
        flags.append("Nationality/citizenship explicitly stated")
        advice.append("Focus on work authorization status, not nationality")

    # Age signals
    if re.search(r"\b(19[5-9][0-9]|200[0-5])\b", text_lower):
        flags.append("Birth year may be inferable — potential age signal")
        advice.append("Evaluate candidates based on skills and experience, not age")

    return {
        "flags":  flags,
        "count":  len(flags),
        "advice": advice,
    }


# ============================================================
# Private helpers
# ============================================================

def _find_matches(text: str, word_list: list) -> list:
    found = []
    for word in word_list:
        pattern = r"\b" + re.escape(word) + r"\b"
        if re.search(pattern, text):
            found.append(word)
    return found


def _find_phrase_matches(text: str, phrase_list: list) -> list:
    return [p for p in phrase_list if p in text]


def _generate_jd_recommendations(masculine, feminine, age, nationality, disability) -> list:
    recs = []
    if masculine:
        recs.append(
            f"Consider replacing masculine-coded words: {', '.join(masculine[:4])}. "
            "These may discourage diverse applicants."
        )
    if age:
        recs.append(
            f"Remove age-related language: {', '.join(age[:3])}. "
            "Age discrimination is illegal in most jurisdictions."
        )
    if nationality:
        recs.append(
            f"Review nationality/location requirements: {', '.join(nationality[:2])}. "
            "Focus on work authorization rather than citizenship."
        )
    if disability:
        recs.append(
            "Physical requirements should only be listed if genuinely essential to the role."
        )
    if not recs:
        recs.append("JD language appears inclusive. No major bias signals detected.")
    return recs


def _jd_summary(severity: str, total: int, masculine: list, age: list) -> str:
    if severity == "HIGH":
        return (
            f"High bias risk detected ({total} flags). "
            "Recommend revising JD language before posting."
        )
    elif severity == "MEDIUM":
        return (
            f"Moderate bias signals found ({total} flags). "
            "Consider inclusive language alternatives."
        )
    else:
        return f"Low bias risk. {total} minor flag(s) — JD is generally inclusive."


def _empty_jd_result() -> dict:
    return {
        "bias_score":        0.0,
        "severity":          "LOW",
        "masculine_coded":   [],
        "feminine_coded":    [],
        "age_signals":       [],
        "nationality_flags": [],
        "disability_flags":  [],
        "total_flags":       0,
        "recommendations":   ["No text provided."],
        "summary":           "Empty JD.",
    }
