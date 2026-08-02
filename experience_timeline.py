"""
experience_timeline.py — Parse work history date ranges from resume text.

Extracts:
  - Individual role date ranges (start date, end date, duration)
  - Total calculated years of experience
  - Current employer detection
  - Gap detection between roles

Supported date formats:
  - "Jan 2020 – Dec 2022"
  - "2019 – 2022"
  - "January 2018 – Present"
  - "2020 – Current"
  - "03/2021 – 09/2023"
  - "2018 to 2020"
"""

import re
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)

# ============================================================
# Date Parsing Helpers
# ============================================================

MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "april": 4,
    "june": 6, "july": 7, "august": 8, "september": 9,
    "october": 10, "november": 11, "december": 12,
}

PRESENT_TOKENS = {"present", "current", "now", "today", "ongoing", "till date"}

# Regex patterns for date range detection
_DATE_RANGE_PATTERNS = [
    # "Jan 2020 – Dec 2022" or "January 2020 - December 2022"
    re.compile(
        r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
        r"[\s,]+(\d{4})\s*[-–—to]+\s*"
        r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
        r"present|current|now|today|ongoing)[\s,]*(\d{4})?",
        re.IGNORECASE,
    ),
    # "2019 – 2022" or "2019 - present"
    re.compile(
        r"\b(\d{4})\s*[-–—to]+\s*(\d{4}|present|current|now|today|ongoing)\b",
        re.IGNORECASE,
    ),
    # "03/2021 – 09/2023"
    re.compile(
        r"(\d{1,2})/(\d{4})\s*[-–—to]+\s*(\d{1,2})/(\d{4}|present|current)",
        re.IGNORECASE,
    ),
]


# ============================================================
# Core Functions
# ============================================================

def extract_experience_timeline(resume_text: str) -> dict:
    """
    Parse experience timeline from resume text.

    Args:
        resume_text: Full resume text.

    Returns:
        dict: {
            "roles":             [{"start": str, "end": str, "duration_months": int}],
            "total_months":      int,
            "total_years":       float,
            "is_currently_employed": bool,
            "employment_gaps":   [str],
            "career_span_years": float,
        }
    """
    if not resume_text:
        return _empty_result()

    text_lower = resume_text.lower()
    roles = []
    is_currently_employed = False
    current_year = datetime.now().year
    current_month = datetime.now().month

    # Try each pattern
    for pattern in _DATE_RANGE_PATTERNS:
        for match in pattern.finditer(text_lower):
            parsed = _parse_match(match, current_year, current_month)
            if parsed:
                roles.append(parsed)
                if parsed["is_current"]:
                    is_currently_employed = True

    # Deduplicate overlapping matches
    roles = _deduplicate_roles(roles)
    roles.sort(key=lambda x: x["start_year"] * 100 + x["start_month"])

    # Calculate total experience
    total_months = _sum_non_overlapping_months(roles)
    total_years  = round(total_months / 12, 1)

    # Career span (from first role to now)
    career_span_years = 0.0
    if roles:
        first_start = roles[0]["start_year"] + roles[0]["start_month"] / 12
        career_span_years = round(current_year + current_month / 12 - first_start, 1)

    # Detect gaps
    gaps = _detect_gaps(roles)

    # Format for output
    formatted_roles = [
        {
            "start":            role["start_label"],
            "end":              role["end_label"],
            "duration_months":  role["duration_months"],
            "duration_display": _format_duration(role["duration_months"]),
            "is_current":       role["is_current"],
        }
        for role in roles
    ]

    return {
        "roles":                 formatted_roles,
        "total_months":          total_months,
        "total_years":           total_years,
        "is_currently_employed": is_currently_employed,
        "employment_gaps":       gaps,
        "career_span_years":     career_span_years,
        "roles_detected":        len(formatted_roles),
    }


# ============================================================
# Internal helpers
# ============================================================

def _parse_match(match, current_year: int, current_month: int) -> dict | None:
    """Parse a regex match into a role dict."""
    groups = match.groups()

    try:
        # Pattern 1: "Jan 2020 – Dec 2022" (4 groups: month_start, year_start, month_end/present, year_end?)
        if len(groups) == 4:
            start_month_str, start_year_str, end_token, end_year_str = groups
            if start_month_str and start_year_str:
                start_m = MONTH_MAP.get(start_month_str[:3].lower(), 1)
                start_y = int(start_year_str)
                is_current = end_token.lower() in PRESENT_TOKENS if end_token else False
                end_y  = current_year  if is_current else (int(end_year_str) if end_year_str else start_y + 1)
                end_m  = current_month if is_current else 12
                end_m_mapped = MONTH_MAP.get(end_token[:3].lower(), end_m) if (end_token and not is_current) else end_m

                duration = max(1, (end_y - start_y) * 12 + (end_m_mapped - start_m))
                return {
                    "start_year": start_y, "start_month": start_m,
                    "end_year": end_y, "end_month": end_m_mapped,
                    "duration_months": duration,
                    "is_current": is_current,
                    "start_label": f"{start_month_str.title()} {start_y}",
                    "end_label": "Present" if is_current else f"{end_token.title()} {end_y}",
                }

        # Pattern 2: "2019 – 2022" or "2019 – present" (2 groups)
        elif len(groups) == 2:
            start_str, end_str = groups
            start_y = int(start_str)
            is_current = end_str.lower() in PRESENT_TOKENS
            end_y = current_year if is_current else int(end_str)
            duration = max(1, (end_y - start_y) * 12)
            return {
                "start_year": start_y, "start_month": 1,
                "end_year": end_y, "end_month": 12,
                "duration_months": duration,
                "is_current": is_current,
                "start_label": str(start_y),
                "end_label": "Present" if is_current else str(end_y),
            }

        # Pattern 3: "03/2021 – 09/2023" (4 groups: m1, y1, m2, y2)
        elif len(groups) == 4 and all(g and g.isdigit() or (g and g.lower() in PRESENT_TOKENS) for g in groups if g):
            start_m, start_y_str, end_m, end_y_str = groups
            start_y = int(start_y_str)
            is_current = isinstance(end_y_str, str) and end_y_str.lower() in PRESENT_TOKENS
            end_y = current_year if is_current else int(end_y_str)
            sm = int(start_m)
            em = current_month if is_current else int(end_m)
            duration = max(1, (end_y - start_y) * 12 + (em - sm))
            return {
                "start_year": start_y, "start_month": sm,
                "end_year": end_y, "end_month": em,
                "duration_months": duration,
                "is_current": is_current,
                "start_label": f"{sm:02d}/{start_y}",
                "end_label": "Present" if is_current else f"{em:02d}/{end_y}",
            }

    except (ValueError, TypeError, AttributeError):
        pass

    return None


def _deduplicate_roles(roles: list) -> list:
    """Remove duplicate/overlapping roles that were double-matched."""
    if not roles:
        return roles
    seen = set()
    unique = []
    for role in roles:
        key = (role["start_year"], role["start_month"], role["end_year"])
        if key not in seen:
            seen.add(key)
            unique.append(role)
    return unique


def _sum_non_overlapping_months(roles: list) -> int:
    """Sum up months excluding overlapping periods."""
    if not roles:
        return 0
    total = 0
    prev_end_abs = 0  # year * 12 + month
    for role in roles:
        start_abs = role["start_year"] * 12 + role["start_month"]
        end_abs   = role["end_year"] * 12 + role["end_month"]
        if start_abs < prev_end_abs:
            start_abs = prev_end_abs  # Skip overlapping period
        contribution = max(0, end_abs - start_abs)
        total += contribution
        prev_end_abs = max(prev_end_abs, end_abs)
    return total


def _detect_gaps(roles: list) -> list:
    """Detect employment gaps > 3 months between roles."""
    gaps = []
    for i in range(1, len(roles)):
        prev_end = roles[i - 1]["end_year"] * 12 + roles[i - 1]["end_month"]
        curr_start = roles[i]["start_year"] * 12 + roles[i]["start_month"]
        gap_months = curr_start - prev_end
        if gap_months > 3:
            gap_years = round(gap_months / 12, 1)
            gaps.append(
                f"~{gap_months}-month gap between "
                f"{roles[i-1]['end_label']} and {roles[i]['start_label']}"
                + (f" ({gap_years} years)" if gap_years >= 1 else "")
            )
    return gaps


def _format_duration(months: int) -> str:
    years = months // 12
    m     = months % 12
    parts = []
    if years:
        parts.append(f"{years} yr{'s' if years > 1 else ''}")
    if m:
        parts.append(f"{m} mo{'s' if m > 1 else ''}")
    return " ".join(parts) if parts else "< 1 mo"


def _empty_result() -> dict:
    return {
        "roles":                 [],
        "total_months":          0,
        "total_years":           0.0,
        "is_currently_employed": False,
        "employment_gaps":       [],
        "career_span_years":     0.0,
        "roles_detected":        0,
    }
