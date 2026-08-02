"""
language_detector.py — Detect the language of resume text.

Uses a lightweight character/word frequency heuristic approach
plus the optional langdetect library as a fallback.

Returns:
  - detected_language: str (e.g., "English", "Spanish")
  - language_code:     str (e.g., "en", "es")
  - confidence:        float (0–1)
  - is_english:        bool
  - recommendation:    str

Fallback chain:
  1. Quick English heuristic (common English function words)
  2. langdetect library (if installed)
  3. Character frequency heuristic (Cyrillic, CJK, Arabic detection)
  4. Default to "Unknown"
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# English heuristics
# ============================================================

# Very common English function words — if many present, likely English
ENGLISH_FUNCTION_WORDS = {
    "the", "and", "for", "are", "with", "this", "that", "have",
    "has", "had", "from", "been", "will", "was", "were", "not",
    "but", "you", "can", "all", "one", "they", "their", "what",
    "which", "who", "when", "how", "about", "experience", "skills",
    "work", "years", "team", "project", "developed", "managed",
}

# Spanish function words
SPANISH_WORDS = {
    "de", "en", "que", "la", "los", "las", "con", "por", "para",
    "una", "un", "como", "más", "años", "trabajo", "experiencia",
}

# French function words
FRENCH_WORDS = {
    "et", "de", "la", "le", "les", "des", "une", "avec", "pour",
    "dans", "ans", "travail", "expérience", "développement",
}

# German function words
GERMAN_WORDS = {
    "und", "der", "die", "das", "des", "mit", "für", "von",
    "in", "zu", "bei", "als", "hat", "haben", "arbeits",
    "erfahrung", "kenntnisse", "entwicklung",
}

# Hindi/Devanagari detection (Unicode range)
DEVANAGARI_RANGE = re.compile(r"[\u0900-\u097F]")
# Arabic detection
ARABIC_RANGE = re.compile(r"[\u0600-\u06FF]")
# CJK (Chinese/Japanese/Korean)
CJK_RANGE = re.compile(r"[\u4E00-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]")
# Cyrillic (Russian, etc.)
CYRILLIC_RANGE = re.compile(r"[\u0400-\u04FF]")


LANGUAGE_MAP = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "hi": "Hindi",
    "zh": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "ar": "Arabic",
    "ru": "Russian",
    "pt": "Portuguese",
    "it": "Italian",
    "nl": "Dutch",
    "pl": "Polish",
    "tr": "Turkish",
}


# ============================================================
# Main Detector
# ============================================================

def detect_language(text: str) -> dict:
    """
    Detect the language of the given text.

    Args:
        text: Resume or any text to analyze.

    Returns:
        dict: {
            "detected_language": str,
            "language_code":     str,
            "confidence":        float (0–1),
            "is_english":        bool,
            "recommendation":    str,
            "script_type":       str,
        }
    """
    if not text or len(text.strip()) < 20:
        return _unknown_result("Text too short for language detection")

    # 1. Script detection first (most reliable for non-Latin scripts)
    script_result = _detect_script(text)
    if script_result:
        return script_result

    # 2. Heuristic word-frequency detection
    heuristic = _heuristic_detect(text)
    if heuristic and heuristic["confidence"] >= 0.6:
        return heuristic

    # 3. Try langdetect library
    langdetect_result = _try_langdetect(text)
    if langdetect_result:
        return langdetect_result

    # 4. Fall back to heuristic even if confidence is low
    if heuristic:
        return heuristic

    return _unknown_result("Unable to reliably detect language")


# ============================================================
# Detection methods
# ============================================================

def _detect_script(text: str) -> dict | None:
    """Detect non-Latin script types by Unicode range."""
    if len(CJK_RANGE.findall(text)) > 10:
        return _make_result("zh", 0.9, "CJK script (Chinese/Japanese/Korean)")
    if len(CYRILLIC_RANGE.findall(text)) > 10:
        return _make_result("ru", 0.85, "Cyrillic script")
    if len(ARABIC_RANGE.findall(text)) > 10:
        return _make_result("ar", 0.9, "Arabic script")
    if len(DEVANAGARI_RANGE.findall(text)) > 10:
        return _make_result("hi", 0.9, "Devanagari script (Hindi)")
    return None


def _heuristic_detect(text: str) -> dict | None:
    """Word frequency heuristic for Latin-script languages."""
    words = set(re.findall(r"\b[a-z]{2,}\b", text.lower()))
    if not words:
        return None

    scores = {
        "en": len(words & ENGLISH_FUNCTION_WORDS) / max(1, len(ENGLISH_FUNCTION_WORDS)),
        "es": len(words & SPANISH_WORDS)          / max(1, len(SPANISH_WORDS)),
        "fr": len(words & FRENCH_WORDS)            / max(1, len(FRENCH_WORDS)),
        "de": len(words & GERMAN_WORDS)            / max(1, len(GERMAN_WORDS)),
    }

    best_lang = max(scores, key=scores.get)
    best_score = scores[best_lang]

    if best_score < 0.05:
        return None

    return _make_result(best_lang, min(0.95, best_score * 4), "Word frequency heuristic")


def _try_langdetect(text: str) -> dict | None:
    """Use langdetect library if available."""
    try:
        from langdetect import detect, DetectorFactory
        DetectorFactory.seed = 42  # Reproducible results
        lang_code = detect(text[:2000])  # First 2000 chars is enough
        return _make_result(lang_code, 0.8, "langdetect library")
    except ImportError:
        logger.debug("langdetect not installed. Using heuristic only.")
    except Exception as e:
        logger.debug("langdetect failed: %s", e)
    return None


def _make_result(lang_code: str, confidence: float, method: str) -> dict:
    lang_name = LANGUAGE_MAP.get(lang_code, lang_code.upper())
    is_english = lang_code.startswith("en")

    if is_english:
        recommendation = "Resume is in English — compatible with standard ATS systems."
    else:
        recommendation = (
            f"Resume detected as {lang_name}. "
            "Consider providing an English version for international roles. "
            "Multilingual screening is supported."
        )

    return {
        "detected_language": lang_name,
        "language_code":     lang_code,
        "confidence":        round(confidence, 2),
        "is_english":        is_english,
        "recommendation":    recommendation,
        "script_type":       method,
    }


def _unknown_result(reason: str) -> dict:
    return {
        "detected_language": "Unknown",
        "language_code":     "unknown",
        "confidence":        0.0,
        "is_english":        False,
        "recommendation":    reason,
        "script_type":       "none",
    }
