"""
database.py — SQLite database for storing candidate records and sessions.

Features:
  - Safe schema migration (no DROP TABLE — data is preserved across restarts)
  - Context manager pattern for all connections (no leaked handles)
  - UNIQUE constraint on email (deduplication)
  - Upsert: replaces old entry if same email uploaded again
  - Stores weighted score, project relevance, impact flag
  - Stores JD text per analysis session for accurate report generation
  - Persistent session history (multiple batch runs stored)
  - Analytics aggregation queries
  - Summary stats endpoint
"""

import sqlite3
import logging
import os
from contextlib import contextmanager
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "candidates.db")


# ============================================================
# Connection Helper
# ============================================================

@contextmanager
def get_connection():
    """
    Context manager that yields a SQLite connection and ensures it is
    always closed — even if an exception occurs inside the block.

    Usage:
        with get_connection() as conn:
            conn.execute(...)
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ============================================================
# Schema Initialisation (safe — never drops existing data)
# ============================================================

def init_db():
    """
    Initialise the database schema safely.

    Uses CREATE TABLE IF NOT EXISTS so that existing data is NEVER
    lost on server restart.  New columns are added via ALTER TABLE
    when they don't exist yet (safe migration).
    """
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS candidates (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT    NOT NULL,
                email            TEXT    UNIQUE,
                skills           TEXT,
                skill_count      INTEGER DEFAULT 0,
                similarity_score REAL,
                project_relevance REAL   DEFAULT 0,
                impact_detected  INTEGER DEFAULT 0,
                final_score      REAL,
                upload_date      TEXT,
                decision         TEXT    DEFAULT 'pending',
                feedback_report  TEXT,
                email_sent       INTEGER DEFAULT 0,
                jd_text          TEXT,
                session_id       INTEGER DEFAULT NULL
            )
        """)

        # ---- Sessions table (persistent batch history) ----
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                label        TEXT,
                jd_snippet   TEXT,
                jd_text      TEXT,
                candidate_count INTEGER DEFAULT 0,
                avg_score    REAL    DEFAULT 0,
                top_candidate TEXT,
                created_at   TEXT
            )
        """)

        # Safe migrations — add columns that may not exist in older DBs
        _add_column_if_missing(conn, "decision", "TEXT DEFAULT 'pending'")
        _add_column_if_missing(conn, "feedback_report", "TEXT")
        _add_column_if_missing(conn, "email_sent", "INTEGER DEFAULT 0")
        _add_column_if_missing(conn, "jd_text", "TEXT")
        _add_column_if_missing(conn, "session_id", "INTEGER DEFAULT NULL")

    logger.info("Database initialised (safe migration, data preserved).")


def _add_column_if_missing(conn, column_name: str, column_type: str) -> None:
    """Add a column to the candidates table only if it does not already exist."""
    cursor = conn.execute("PRAGMA table_info(candidates)")
    existing = {row["name"] for row in cursor.fetchall()}
    if column_name not in existing:
        conn.execute(f"ALTER TABLE candidates ADD COLUMN {column_name} {column_type}")
        logger.info("Migrated DB: added column '%s'.", column_name)


# ============================================================
# Write Operations
# ============================================================

def save_candidate(
    name: str,
    email: str,
    skills: list,
    similarity_score: float,
    project_relevance: float = 0.0,
    impact_detected: bool = False,
    final_score: float = 0.0,
    decision: str = "pending",
    feedback_report: str = None,
    jd_text: str = None,
    session_id: int = None,
) -> None:
    """
    Save or upsert a candidate record (keyed on email).

    If a candidate with the same email already exists, all fields are
    updated with the new values.

    Args:
        name:              Candidate full name.
        email:             Candidate email address (unique key).
        skills:            List of skill strings.
        similarity_score:  Raw semantic similarity score (percentage, 0-100).
        project_relevance: Project section relevance score (percentage, 0-100).
        impact_detected:   Whether quantified achievements were found.
        final_score:       Weighted final score (percentage, 0-100).
        decision:          Hiring decision: 'pending' | 'suitable' | 'not_suitable'.
        feedback_report:   Optional JSON string of the feedback report.
        jd_text:           Job description text used for this analysis.
    """
    skill_str   = ", ".join(skills) if isinstance(skills, list) else str(skills)
    skill_count = len(skills)       if isinstance(skills, list) else 0

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO candidates
                (name, email, skills, skill_count, similarity_score,
                 project_relevance, impact_detected, final_score, upload_date,
                 decision, feedback_report, jd_text, session_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                name              = excluded.name,
                skills            = excluded.skills,
                skill_count       = excluded.skill_count,
                similarity_score  = excluded.similarity_score,
                project_relevance = excluded.project_relevance,
                impact_detected   = excluded.impact_detected,
                final_score       = excluded.final_score,
                upload_date       = excluded.upload_date,
                decision          = excluded.decision,
                feedback_report   = excluded.feedback_report,
                jd_text           = excluded.jd_text,
                session_id        = excluded.session_id
        """, (
            name,
            email,
            skill_str,
            skill_count,
            round(similarity_score, 2),
            round(project_relevance, 2),
            1 if impact_detected else 0,
            round(final_score, 2),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            decision,
            feedback_report,
            jd_text,
            session_id,
        ))


def update_decision(candidate_id: int, decision: str, feedback_report: str = None) -> None:
    """
    Update the hiring decision (and optionally the feedback report) for a candidate.

    Args:
        candidate_id:    Candidate primary key.
        decision:        'pending' | 'suitable' | 'not_suitable'.
        feedback_report: Optional JSON string of the feedback report.
    """
    with get_connection() as conn:
        conn.execute(
            "UPDATE candidates SET decision = ?, feedback_report = ? WHERE id = ?",
            (decision, feedback_report, candidate_id),
        )


def mark_email_sent(candidate_id: int) -> None:
    """Mark the email_sent flag for a candidate."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE candidates SET email_sent = 1 WHERE id = ?",
            (candidate_id,),
        )


def clear_candidates() -> None:
    """Delete all candidate records (used before a fresh batch analysis)."""
    with get_connection() as conn:
        conn.execute("DELETE FROM candidates")
    logger.info("All candidate records cleared.")


def save_email_template(template_content: str) -> None:
    """Persist the email template to a local config file."""
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_template.txt")
    with open(config_path, "w", encoding="utf-8") as fh:
        fh.write(template_content)


def load_email_template() -> str | None:
    """Load the email template from the config file, or return None if absent."""
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_template.txt")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as fh:
            return fh.read()
    return None


# ============================================================
# Read Operations
# ============================================================

def _row_to_candidate(row) -> dict:
    """Convert a sqlite3.Row to a plain dict (used by multiple queries)."""
    return {
        "id":               row["id"],
        "name":             row["name"],
        "email":            row["email"],
        "skills":           row["skills"],
        "skill_count":      row["skill_count"],
        "score":            row["final_score"],
        "similarity_score": row["similarity_score"],
        "project_relevance":row["project_relevance"],
        "impact_detected":  bool(row["impact_detected"]),
        "uploaded_at":      row["upload_date"],
        "decision":         row["decision"],
        "email_sent":       bool(row["email_sent"]),
    }


def get_all_candidates() -> list[dict]:
    """Return all candidates ordered by final_score descending."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM candidates ORDER BY final_score DESC"
        ).fetchall()
    return [_row_to_candidate(r) for r in rows]


def get_candidate_by_id(candidate_id: int) -> dict | None:
    """Return a single candidate dict by primary key, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM candidates WHERE id = ?", (candidate_id,)
        ).fetchone()

    if not row:
        return None

    candidate = _row_to_candidate(row)
    candidate["feedback_report"] = row["feedback_report"]
    candidate["jd_text"]         = row["jd_text"]
    return candidate


def get_candidates_by_decision(decision: str) -> list[dict]:
    """Return all candidates matching the given hiring decision."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM candidates WHERE decision = ? ORDER BY final_score DESC",
            (decision,),
        ).fetchall()

    return [
        {
            "id":       r["id"],
            "name":     r["name"],
            "email":    r["email"],
            "score":    r["final_score"],
            "decision": r["decision"],
            "email_sent": bool(r["email_sent"]),
        }
        for r in rows
    ]


# ============================================================
# Session History
# ============================================================

def save_session(
    label: str,
    jd_text: str,
    candidate_count: int,
    avg_score: float,
    top_candidate: str,
) -> int:
    """
    Persist a batch analysis session to the sessions table.

    Args:
        label:           Human-readable session label (e.g. 'Batch 3 – Jun 2025').
        jd_text:         Full JD text for this session.
        candidate_count: Number of candidates analyzed.
        avg_score:       Average final score across candidates.
        top_candidate:   Name of the top-ranked candidate.

    Returns:
        int: The new session ID.
    """
    jd_snippet = (jd_text[:120] + "...") if len(jd_text) > 120 else jd_text
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO sessions (label, jd_snippet, jd_text, candidate_count, avg_score, top_candidate, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            label,
            jd_snippet,
            jd_text,
            candidate_count,
            round(avg_score, 2),
            top_candidate,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))
        return cursor.lastrowid


def get_all_sessions() -> list[dict]:
    """Return all sessions ordered by most recent first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC"
        ).fetchall()
    return [
        {
            "id":              r["id"],
            "label":           r["label"],
            "jd_snippet":      r["jd_snippet"],
            "candidate_count": r["candidate_count"],
            "avg_score":       r["avg_score"],
            "top_candidate":   r["top_candidate"],
            "created_at":      r["created_at"],
        }
        for r in rows
    ]


def get_session_by_id(session_id: int) -> dict | None:
    """Return a single session with its full JD text."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
    if not row:
        return None
    return {
        "id":              row["id"],
        "label":           row["label"],
        "jd_text":         row["jd_text"],
        "jd_snippet":      row["jd_snippet"],
        "candidate_count": row["candidate_count"],
        "avg_score":       row["avg_score"],
        "top_candidate":   row["top_candidate"],
        "created_at":      row["created_at"],
    }


def get_candidates_by_session(session_id: int) -> list[dict]:
    """Return all candidates belonging to a specific session."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM candidates WHERE session_id = ? ORDER BY final_score DESC",
            (session_id,),
        ).fetchall()
    return [_row_to_candidate(r) for r in rows]


def delete_session(session_id: int) -> None:
    """Delete a session and all its associated candidates."""
    with get_connection() as conn:
        conn.execute("DELETE FROM candidates WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    logger.info("Deleted session %d and its candidates.", session_id)


# ============================================================
# Analytics
# ============================================================

def get_analytics() -> dict:
    """
    Return aggregate analytics across all stored candidates.

    Returns:
        dict with score distributions, skill frequency, risk breakdown.
    """
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM candidates").fetchone()["n"]

        if total == 0:
            return {
                "total_candidates":  0,
                "score_distribution": {},
                "avg_score":          0,
                "avg_similarity":     0,
                "decision_breakdown": {},
                "impact_rate":        0,
                "top_sessions":       [],
            }

        # Score buckets
        rows = conn.execute("SELECT final_score FROM candidates").fetchall()
        scores = [r["final_score"] for r in rows]
        dist = {"0-25": 0, "25-50": 0, "50-75": 0, "75-100": 0}
        for s in scores:
            if s < 25:    dist["0-25"]   += 1
            elif s < 50:  dist["25-50"]  += 1
            elif s < 75:  dist["50-75"]  += 1
            else:         dist["75-100"] += 1

        avg_score = round(sum(scores) / len(scores), 2) if scores else 0

        avg_sim = conn.execute(
            "SELECT AVG(similarity_score) AS v FROM candidates"
        ).fetchone()["v"] or 0

        # Decision breakdown
        dec_rows = conn.execute(
            "SELECT decision, COUNT(*) AS cnt FROM candidates GROUP BY decision"
        ).fetchall()
        decision_breakdown = {r["decision"]: r["cnt"] for r in dec_rows}

        # Impact rate
        impact_count = conn.execute(
            "SELECT COUNT(*) AS n FROM candidates WHERE impact_detected = 1"
        ).fetchone()["n"]
        impact_rate = round(impact_count / total * 100, 1) if total > 0 else 0

        # Top sessions
        top_sessions = conn.execute(
            "SELECT id, label, candidate_count, avg_score, created_at "
            "FROM sessions ORDER BY created_at DESC LIMIT 5"
        ).fetchall()

    return {
        "total_candidates":   total,
        "score_distribution": dist,
        "avg_score":          avg_score,
        "avg_similarity":     round(avg_sim, 2),
        "decision_breakdown": decision_breakdown,
        "impact_rate":        impact_rate,
        "top_sessions":       [
            {
                "id":              r["id"],
                "label":           r["label"],
                "candidate_count": r["candidate_count"],
                "avg_score":       r["avg_score"],
                "created_at":      r["created_at"],
            }
            for r in top_sessions
        ],
    }


def get_summary() -> dict:
    """
    Return summary statistics for all candidates.

    Field names match what the frontend expects:
        total_candidates, avg_score, avg_similarity, top_candidate
    """
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) AS total FROM candidates"
        ).fetchone()["total"]

        if total == 0:
            return {
                "total_candidates": 0,
                "avg_score":        0,
                "avg_similarity":   0,
                "top_candidate":    "N/A",
            }

        avg_score = conn.execute(
            "SELECT AVG(final_score) AS v FROM candidates"
        ).fetchone()["v"] or 0

        avg_sim = conn.execute(
            "SELECT AVG(similarity_score) AS v FROM candidates"
        ).fetchone()["v"] or 0

        top = conn.execute(
            "SELECT name FROM candidates ORDER BY final_score DESC LIMIT 1"
        ).fetchone()["name"]

    return {
        "total_candidates": total,
        "avg_score":        round(avg_score, 2),
        "avg_similarity":   round(avg_sim, 2),
        "top_candidate":    top,
    }
