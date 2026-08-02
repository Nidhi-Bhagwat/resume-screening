"""
app.py — Flask application for the Intelligent Resume Screening System.

Smart recruiter tool with:
  - Multi-resume batch upload
  - Weighted scoring (semantic + skills + projects + impact)
  - Email deduplication
  - Ranking dashboard
  - Persistent session history (multi-batch)
  - Soft skills analysis
  - Bias detection (JD + resume)
  - ATS compatibility scoring
  - Rule-based interview question generation
  - Experience timeline parsing
  - Multi-JD comparison
  - Analytics dashboard
  - Language detection

Security hardening:
  - secure_filename() on all uploads (prevents path traversal)
  - MAX_CONTENT_LENGTH: 16 MB per request
  - Input length validation
  - HTML-escaped output in report engine

API Endpoints:
    GET  /                              → Serve the frontend UI
    POST /upload                        → Upload and parse multiple resumes
    POST /analyze-all                   → Batch-compare resumes against a JD
    GET  /candidates                    → Get all candidates (ranked)
    GET  /summary                       → Get summary stats
    GET  /download-csv                  → Download candidates as CSV
    POST /jd-insights                   → Extract insights from a JD
    POST /candidate-analyze             → Single-resume candidate mode analysis
    POST /get-explanations              → Batch explanations for analyzed candidates
    POST /save-template                 → Save email template
    GET  /get-template                  → Load email template
    POST /set-decision                  → Set hiring decision for a candidate
    GET  /report/<id>                   → HTML feedback report for a candidate
    GET  /get-candidate-report/<id>     → JSON feedback report for a candidate
    POST /send-feedback                 → Send bulk feedback emails

    [NEW] POST /soft-skills             → Soft skills analysis for a resume
    [NEW] POST /bias-check              → Bias detection on JD or resume
    [NEW] POST /ats-score               → ATS compatibility score for a resume
    [NEW] POST /interview-questions     → Generate interview questions for a candidate
    [NEW] POST /multi-jd-analyze        → Compare one resume against multiple JDs
    [NEW] GET  /analytics               → Dashboard analytics and statistics
    [NEW] GET  /sessions                → List all saved batch sessions
    [NEW] GET  /sessions/<id>           → Get candidates for a specific session
    [NEW] DELETE /sessions/<id>         → Delete a session
    [NEW] POST /language-detect         → Detect language of a resume
"""

import os
import csv
import io
import logging
from flask import Flask, request, jsonify, render_template, Response
from werkzeug.utils import secure_filename

from parser import parse_resume
from matcher import batch_calculate, calculate_similarity, get_skill_gap, get_jd_skills
from database import (
    init_db, save_candidate, get_all_candidates, get_summary, clear_candidates,
    update_decision, get_candidate_by_id, get_candidates_by_decision,
    save_email_template, load_email_template, mark_email_sent,
    save_session, get_all_sessions, get_session_by_id,
    get_candidates_by_session, delete_session, get_analytics,
)
from utils import UPLOAD_FOLDER, allowed_file
from explanation import generate_explanation, generate_fit_report
from suggestions import generate_suggestions, generate_jd_requirements_summary
from skill_analyzer import get_skills_with_depth, get_skill_depth_summary
from project_analyzer import extract_project_sections, analyze_all_projects
from role_predictor import predict_best_role
from risk_analyzer import analyze_hiring_risk
from email_handler import render_email_template, send_bulk_feedback_emails, validate_template
from report_engine import generate_candidate_report, format_report_html, format_report_json
from skill_extractor import extract_skills
from soft_skills_analyzer import analyze_soft_skills
from bias_detector import detect_bias_in_jd, detect_resume_bias_signals, anonymize_candidate
from ats_scorer import calculate_ats_score
from interview_generator import generate_interview_questions
from experience_timeline import extract_experience_timeline
from language_detector import detect_language

# ============================================================
# Logging
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ============================================================
# Flask App Setup
# ============================================================
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

# Maximum characters allowed for JD / resume text inputs
_MAX_TEXT_LENGTH = 50_000


# ============================================================
# Helper: validate text input length
# ============================================================
def _validate_text(text: str, field_name: str, max_len: int = _MAX_TEXT_LENGTH):
    """Return a 400 error response tuple if text exceeds allowed length."""
    if len(text) > max_len:
        return jsonify({
            "error": f"{field_name} is too long (max {max_len:,} characters)."
        }), 400
    return None


# ============================================================
# Routes
# ============================================================

@app.route("/")
def index():
    """Serve the main frontend page."""
    return render_template("index.html")


# ------------------------------------------------------------
# Upload & Parse
# ------------------------------------------------------------

@app.route("/upload", methods=["POST"])
def upload_resumes():
    """
    Upload one or more resume files and extract structured data.

    Returns: JSON with array of parsed resumes including project_text.
    """
    files = request.files.getlist("resumes")

    if not files or all(f.filename == "" for f in files):
        return jsonify({"error": "No files uploaded."}), 400

    results = []
    errors  = []

    for file in files:
        if file.filename == "":
            continue

        if not allowed_file(file.filename):
            errors.append(f"{file.filename}: Invalid file type (only .pdf and .docx allowed).")
            continue

        try:
            # secure_filename prevents path-traversal attacks
            safe_name = secure_filename(file.filename)
            file_path = os.path.join(UPLOAD_FOLDER, safe_name)
            file.save(file_path)

            parsed = parse_resume(file_path)

            if parsed is None:
                errors.append(f"{file.filename}: Could not extract text.")
                continue

            results.append({
                "filename":         file.filename,
                "name":             parsed["name"],
                "email":            parsed["email"],
                "skills":           parsed["skills"],
                "experience_years": parsed["experience_years"],
                "raw_text":         parsed["raw_text"],
                "project_text":     parsed.get("project_text", ""),
            })

        except Exception as exc:
            logger.exception("Failed to process file '%s'", file.filename)
            errors.append(f"{file.filename}: {str(exc)}")

    if not results and errors:
        return jsonify({"error": "All files failed.", "details": errors}), 400

    return jsonify({"resumes": results, "count": len(results), "errors": errors})


# ------------------------------------------------------------
# Batch Analyse
# ------------------------------------------------------------

@app.route("/analyze-all", methods=["POST"])
def analyze_all():
    """
    Batch-compare resumes against a JD using weighted scoring.

    Scoring formula: 0.6×semantic + 0.2×skill_ratio + 0.2×project + impact_bonus
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resumes  = data.get("resumes", [])
    jd_text  = data.get("jd_text", "").strip()

    if not resumes:
        return jsonify({"error": "No resumes provided."}), 400
    if not jd_text:
        return jsonify({"error": "Job description is empty."}), 400

    err = _validate_text(jd_text, "Job description")
    if err:
        return err

    try:
        # Clear old results for a fresh comparison
        clear_candidates()

        all_results = batch_calculate(resumes, jd_text)

        # --- Email deduplication ---
        # Per email keep only the resume with the highest final score.
        best_by_email:  dict = {}
        duplicates_removed    = 0

        for r in all_results:
            email = (r.get("email") or "").strip().lower()
            email_key = email if (email and email != "not found") else f"__no_email_{id(r)}"

            if email_key in best_by_email:
                if r["score"] > best_by_email[email_key]["score"]:
                    best_by_email[email_key] = r
                duplicates_removed += 1
            else:
                best_by_email[email_key] = r

        results = sorted(best_by_email.values(), key=lambda x: x["score"], reverse=True)

        for r in results:
            r["duplicate_resolved"] = duplicates_removed > 0

        # Persist to DB — include jd_text so reports can use real skills
        avg_score_val = (
            sum(r["score"] for r in results) / len(results)
            if results else 0.0
        )
        top_name = results[0]["name"] if results else "N/A"

        # Save persistent session (multi-batch history)
        from datetime import datetime as _dt
        session_label = f"Batch {_dt.now().strftime('%b %d, %Y %H:%M')}"
        session_id = save_session(
            label           = session_label,
            jd_text         = jd_text,
            candidate_count = len(results),
            avg_score       = avg_score_val,
            top_candidate   = top_name,
        )

        for r in results:
            save_candidate(
                name              = r["name"],
                email             = r["email"],
                skills            = r["skills"],
                similarity_score  = r["semantic_score"],
                project_relevance = r["project_relevance"],
                impact_detected   = r["impact_detected"],
                final_score       = r["score"],
                jd_text           = jd_text,
                session_id        = session_id,
            )

        summary = get_summary()

        return jsonify({
            "results":           results,
            "summary":           summary,
            "duplicates_removed":duplicates_removed,
            "session_id":        session_id,
            "session_label":     session_label,
        })

    except Exception as exc:
        logger.exception("Analysis failed")
        return jsonify({"error": f"Analysis failed: {str(exc)}"}), 500


# ------------------------------------------------------------
# Legacy single-resume match (kept for backward compatibility)
# ------------------------------------------------------------

@app.route("/match", methods=["POST"])
def match_resume():
    """Legacy single-resume match endpoint."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    jd_text     = data.get("jd_text",     "").strip()
    name        = data.get("name",        "Unknown")
    email       = data.get("email",       "Not found")
    skills      = data.get("skills",      [])

    if not resume_text:
        return jsonify({"error": "Resume text is missing."}), 400
    if not jd_text:
        return jsonify({"error": "Job description is missing."}), 400

    try:
        score     = calculate_similarity(resume_text, jd_text)
        skill_gap = get_skill_gap(resume_text, jd_text)
        # Pass all required keyword arguments so defaults are applied correctly
        save_candidate(
            name             = name,
            email            = email,
            skills           = skills,
            similarity_score = score,
            final_score      = score,
        )
        return jsonify({"score": score, "skill_gap": skill_gap, "name": name})
    except Exception as exc:
        logger.exception("Match endpoint failed")
        return jsonify({"error": str(exc)}), 500


# ------------------------------------------------------------
# Candidates & Summary
# ------------------------------------------------------------

@app.route("/candidates", methods=["GET"])
def get_candidates():
    """Retrieve all candidates sorted by final score."""
    try:
        return jsonify(get_all_candidates())
    except Exception as exc:
        logger.exception("get_candidates failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/summary", methods=["GET"])
def summary():
    """Get summary statistics."""
    try:
        return jsonify(get_summary())
    except Exception as exc:
        logger.exception("summary failed")
        return jsonify({"error": str(exc)}), 500


# ------------------------------------------------------------
# CSV download
# ------------------------------------------------------------

@app.route("/download-csv", methods=["GET"])
def download_csv():
    """Download candidate records as CSV."""
    try:
        candidates = get_all_candidates()
        output     = io.StringIO()
        writer     = csv.writer(output)

        writer.writerow([
            "Rank", "Name", "Email", "Skills", "Skill Count",
            "Final Score (%)", "Semantic (%)", "Project Relevance (%)",
            "Impact", "Uploaded At",
        ])

        for rank, c in enumerate(candidates, 1):
            writer.writerow([
                rank,
                c["name"],
                c["email"],
                c["skills"],
                c["skill_count"],
                c["score"],
                c["similarity_score"],
                c["project_relevance"],
                "Yes" if c["impact_detected"] else "No",
                c["uploaded_at"],
            ])

        csv_content = output.getvalue()
        output.close()

        return Response(
            csv_content,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=candidate_rankings.csv"},
        )
    except Exception as exc:
        logger.exception("download_csv failed")
        return jsonify({"error": str(exc)}), 500


# ============================================================
# Explainable AI & Candidate Mode
# ============================================================

@app.route("/jd-insights", methods=["POST"])
def jd_insights():
    """
    Extract insights from a job description.

    Returns: top required skills, role type, seniority level.
    """
    data    = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    jd_text = data.get("jd_text", "").strip()
    if not jd_text:
        return jsonify({"error": "Job description is empty."}), 400

    err = _validate_text(jd_text, "Job description")
    if err:
        return err

    try:
        jd_skills = get_jd_skills(jd_text)
        insights  = generate_jd_requirements_summary(jd_skills, jd_text)
        return jsonify({
            "top_skills":       insights["top_skills"],
            "role_type":        insights["role_type"],
            "seniority_level":  insights["seniority_level"],
            "key_requirements": insights["key_requirements"],
        })
    except Exception as exc:
        logger.exception("jd_insights failed")
        return jsonify({"error": f"Failed to extract insights: {str(exc)}"}), 500


@app.route("/candidate-analyze", methods=["POST"])
def candidate_analyze():
    """
    Candidate Mode: analyse a single resume against a JD.

    Returns: score, explanation, suggestions, fit report, and advanced intelligence metrics.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    jd_text     = data.get("jd_text",     "").strip()
    name        = data.get("name",   "Candidate")
    email       = data.get("email",  "Not provided")
    skills      = data.get("skills", [])

    if not resume_text:
        return jsonify({"error": "Resume text is missing."}), 400
    if not jd_text:
        return jsonify({"error": "Job description is missing."}), 400

    for field, label in [(jd_text, "Job description"), (resume_text, "Resume text")]:
        err = _validate_text(field, label)
        if err:
            return err

    try:
        from matcher import calculate_weighted_score

        scores    = calculate_weighted_score(resume_text, jd_text)
        jd_skills = get_jd_skills(jd_text)

        candidate_data = {
            "name":             name,
            "email":            email,
            "final_score":      scores["final_score"],
            "semantic_score":   scores["semantic_score"],
            "skill_ratio":      scores["skill_ratio"],
            "project_relevance":scores["project_relevance"],
            "impact_detected":  scores["impact_detected"],
            "matching_skills":  scores["matching_skills"],
            "missing_skills":   scores["missing_skills"],
        }

        # Advanced intelligence
        all_skills        = list(set(scores["matching_skills"] + scores["missing_skills"]))
        skills_with_depth = get_skills_with_depth(resume_text, all_skills)
        skill_depth_summary = get_skill_depth_summary(skills_with_depth)

        project_sections = extract_project_sections(resume_text)
        project_analysis = analyze_all_projects(project_sections) if project_sections else {
            "projects": [], "overall_impact": 0.0, "high_impact_count": 0,
            "avg_impact_score": 0.0, "total_projects": 0,
        }

        role_prediction = predict_best_role(all_skills, resume_text, "")

        candidate_risk_data = {
            "skill_ratio":      scores["skill_ratio"],
            "project_relevance":scores["project_relevance"],
            "semantic_score":   scores["semantic_score"],
            "final_score":      scores["final_score"],
            "impact_detected":  scores["impact_detected"],
            "missing_skills":   scores["missing_skills"],
            "skills":           all_skills,
        }
        hiring_risk = analyze_hiring_risk(candidate_risk_data, jd_skills)

        explanation  = generate_explanation(candidate_data, jd_skills)
        suggestions  = generate_suggestions(candidate_data, jd_skills, resume_text)
        fit_report   = generate_fit_report(candidate_data, jd_skills)

        return jsonify({
            "score":             scores["final_score"],
            "semantic_score":    scores["semantic_score"],
            "skill_ratio":       scores["skill_ratio"],
            "project_relevance": scores["project_relevance"],
            "impact_detected":   scores["impact_detected"],
            "impact_bonus":      scores["impact_bonus"],
            "matching_skills":   scores["matching_skills"],
            "missing_skills":    scores["missing_skills"],
            "skill_depth": {
                "analysis": skills_with_depth[:8],
                "summary":  skill_depth_summary,
            },
            "project_impact": project_analysis,
            "role_fit":       role_prediction,
            "hiring_risk":    hiring_risk,
            "explanation":    explanation,
            "suggestions":    suggestions,
            "fit_report":     fit_report,
        })

    except Exception as exc:
        logger.exception("candidate_analyze failed")
        return jsonify({"error": f"Analysis failed: {str(exc)}"}), 500


@app.route("/get-explanations", methods=["POST"])
def get_explanations():
    """
    Generate explanations for batch-analyzed candidates.

    Input:  { candidates: [...], jd_text: "..." }
    Output: { explanations: [...] }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    candidates = data.get("candidates", [])
    jd_text    = data.get("jd_text",    "").strip()

    if not candidates or not jd_text:
        return jsonify({"error": "Missing candidates or job description."}), 400

    try:
        jd_skills = get_jd_skills(jd_text)
        total     = len(candidates)

        explanations = []
        for idx, candidate in enumerate(candidates, 1):
            exp = generate_explanation(candidate, jd_skills, rank=idx, total_candidates=total)
            explanations.append({
                "name":        candidate.get("name"),
                "email":       candidate.get("email"),
                "score":       candidate.get("final_score"),
                "rank":        idx,
                "explanation": exp,
            })

        return jsonify({"explanations": explanations})

    except Exception as exc:
        logger.exception("get_explanations failed")
        return jsonify({"error": f"Failed to generate explanations: {str(exc)}"}), 500


# ============================================================
# Email & Report Endpoints
# ============================================================

@app.route("/save-template", methods=["POST"])
def save_template():
    """
    Save email template from recruiter input.

    Input:  { "template": "Hello {{candidate_name}}, ..." }
    Output: { "success": true, "message": "Template saved" }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    template_text = data.get("template", "").strip()
    if not template_text:
        return jsonify({"error": "Template cannot be empty."}), 400

    validation = validate_template(template_text)
    if not validation["valid"]:
        return jsonify({
            "error":   "Template missing required placeholders",
            "missing": validation["missing"],
        }), 400

    try:
        save_email_template(template_text)
        return jsonify({"success": True, "message": "Email template saved successfully"})
    except Exception as exc:
        logger.exception("save_template failed")
        return jsonify({"error": f"Failed to save template: {str(exc)}"}), 500


@app.route("/get-template", methods=["GET"])
def get_template():
    """
    Retrieve the current email template.

    Output: { "template": "...", "exists": true/false, "is_default": true/false }
    """
    default_template = (
        "Hello {{candidate_name}},\n\n"
        "Thank you for your interest in our organisation.\n\n"
        "We have reviewed your application and would like to share detailed feedback "
        "on your candidacy.\n\n"
        "You can view your personalised feedback report here:\n"
        "{{report_link}}\n\n"
        "This report includes:\n"
        "- Your match score\n"
        "- Key strengths identified from your resume\n"
        "- Areas for development\n"
        "- Recommendations for improvement\n\n"
        "Please note: This is an automated report generated by our AI Resume "
        "Intelligence System.\n"
        "For any questions, feel free to reach out to our recruiting team.\n\n"
        "Best regards,\n"
        "The Hiring Team\n"
        "AI Resume Intelligence Platform"
    )

    try:
        template = load_email_template()
        if template is None:
            return jsonify({"template": default_template, "exists": False, "is_default": True})
        return jsonify({"template": template, "exists": True, "is_default": False})
    except Exception as exc:
        logger.exception("get_template failed")
        return jsonify({"error": f"Failed to retrieve template: {str(exc)}"}), 500


@app.route("/set-decision", methods=["POST"])
def set_decision():
    """
    Set the hiring decision for a candidate.

    Input:  { "candidate_id": int, "decision": "suitable"|"not_suitable"|"pending" }
    Output: { "success": true }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    candidate_id = data.get("candidate_id")
    decision     = data.get("decision", "pending")

    if not candidate_id:
        return jsonify({"error": "Candidate ID required."}), 400

    if decision not in ("suitable", "not_suitable", "pending"):
        return jsonify({
            "error": "Invalid decision. Must be: suitable, not_suitable, or pending"
        }), 400

    try:
        update_decision(candidate_id, decision)
        return jsonify({"success": True})
    except Exception as exc:
        logger.exception("set_decision failed")
        return jsonify({"error": f"Failed to set decision: {str(exc)}"}), 500


@app.route("/report/<int:candidate_id>", methods=["GET"])
def view_report(candidate_id):
    """
    Display the HTML feedback report for a candidate.

    Uses the JD text stored at analysis time so skill comparisons are accurate.
    """
    try:
        candidate = get_candidate_by_id(candidate_id)

        if not candidate:
            return render_template(
                "report.html",
                error="Report not found",
                candidate_id=candidate_id,
            ), 404

        # Use real JD skills from stored text if available
        stored_jd = candidate.get("jd_text", "")
        if stored_jd:
            jd_skills = list(get_jd_skills(stored_jd))
        else:
            # Fallback: generic common skills
            jd_skills = ["Python", "JavaScript", "SQL", "Git", "REST API", "Docker"]

        report      = generate_candidate_report(candidate, jd_skills)
        report_html = format_report_html(report)

        return render_template(
            "report.html",
            candidate_name=candidate["name"],
            candidate_id=candidate_id,
            report_html=report_html,
            report_data=report,
        )

    except Exception as exc:
        logger.exception("view_report failed for candidate %d", candidate_id)
        return render_template(
            "report.html",
            error=f"Error generating report: {str(exc)}",
            candidate_id=candidate_id,
        ), 500


@app.route("/get-candidate-report/<int:candidate_id>", methods=["GET"])
def get_candidate_report(candidate_id):
    """Return the candidate report as JSON."""
    try:
        candidate = get_candidate_by_id(candidate_id)
        if not candidate:
            return jsonify({"error": "Candidate not found"}), 404

        stored_jd = candidate.get("jd_text", "")
        if stored_jd:
            jd_skills = list(get_jd_skills(stored_jd))
        else:
            jd_skills = ["Python", "JavaScript", "SQL", "Git", "REST API", "Docker"]

        report = generate_candidate_report(candidate, jd_skills)
        return jsonify(report)

    except Exception as exc:
        logger.exception("get_candidate_report failed for candidate %d", candidate_id)
        return jsonify({"error": f"Failed to generate report: {str(exc)}"}), 500


@app.route("/send-feedback", methods=["POST"])
def send_feedback():
    """
    Send bulk feedback emails to candidates with a given hiring decision.

    Each candidate receives ONE individual email (not BCC/CC groups).

    Input: {
        "decision_filter": "not_suitable",
        "subject":         "Your Application Feedback",
        "template":        "Hello {{candidate_name}}..."
    }
    Output: {
        "status":            "completed",
        "sent_count":        int,
        "failed_count":      int,
        "total_candidates":  int,
        "results":           [list of individual email results]
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    decision_filter = data.get("decision_filter", "not_suitable")
    subject         = data.get("subject",   "Your Application Feedback").strip()
    template_text   = data.get("template",  "").strip()

    if not subject:
        return jsonify({"error": "Subject line required."}), 400
    if not template_text:
        return jsonify({"error": "Email template required."}), 400

    validation = validate_template(template_text)
    if not validation["valid"]:
        return jsonify({
            "error":   "Template missing required placeholders",
            "missing": validation["missing"],
        }), 400

    try:
        candidates = get_candidates_by_decision(decision_filter)
        if not candidates:
            return jsonify({
                "status":  "no_candidates",
                "message": f"No candidates found with decision '{decision_filter}'",
            }), 400

        base_url = request.host_url.rstrip("/")
        results  = send_bulk_feedback_emails(candidates, template_text, subject, base_url)

        return jsonify({
            "status":           "completed",
            "sent_count":       results["sent"],
            "failed_count":     results["failed"],
            "total_candidates": len(candidates),
            "results":          results["results"],
        })

    except Exception as exc:
        logger.exception("send_feedback failed")
        return jsonify({"error": f"Failed to send emails: {str(exc)}"}), 500


# ============================================================
# NEW FEATURE ENDPOINTS
# ============================================================


@app.route("/soft-skills", methods=["POST"])
def soft_skills():
    """
    Analyse soft skills present in a resume.

    Input:  { "resume_text": "..." }
    Output: { detected_skills, skill_details, soft_skills_score, summary }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    if not resume_text:
        return jsonify({"error": "resume_text is required."}), 400

    err = _validate_text(resume_text, "Resume text")
    if err:
        return err

    try:
        result = analyze_soft_skills(resume_text)
        return jsonify(result)
    except Exception as exc:
        logger.exception("soft_skills failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/bias-check", methods=["POST"])
def bias_check():
    """
    Detect biased or exclusionary language in a JD or resume.

    Input:  { "jd_text": "...", "resume_text": "..." (optional) }
    Output: { jd_bias: {...}, resume_signals: {...} }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    jd_text     = data.get("jd_text",     "").strip()
    resume_text = data.get("resume_text", "").strip()

    if not jd_text and not resume_text:
        return jsonify({"error": "Provide at least jd_text or resume_text."}), 400

    try:
        result = {}
        if jd_text:
            result["jd_bias"] = detect_bias_in_jd(jd_text)
        if resume_text:
            result["resume_signals"] = detect_resume_bias_signals(resume_text)
        return jsonify(result)
    except Exception as exc:
        logger.exception("bias_check failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/ats-score", methods=["POST"])
def ats_score():
    """
    Score a resume's ATS compatibility.

    Input:  { "resume_text": "...", "jd_text": "..." (optional) }
    Output: { ats_score, grade, passed_checks, failed_checks, recommendations }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    jd_text     = data.get("jd_text",     "").strip()

    if not resume_text:
        return jsonify({"error": "resume_text is required."}), 400

    err = _validate_text(resume_text, "Resume text")
    if err:
        return err

    try:
        result = calculate_ats_score(resume_text, jd_text)
        return jsonify(result)
    except Exception as exc:
        logger.exception("ats_score failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/interview-questions", methods=["POST"])
def interview_questions():
    """
    Generate targeted interview questions for a candidate.

    Input:  {
        "candidate": { name, final_score, matching_skills, missing_skills },
        "jd_text": "...",
        "role": "Data Scientist" (optional),
        "experience_years": 3 (optional)
    }
    Output: { questions, total_questions, focus_areas, difficulty_level }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    candidate       = data.get("candidate", {})
    jd_text         = data.get("jd_text",        "").strip()
    role            = data.get("role",            "default")
    experience_years= data.get("experience_years", 0)

    if not candidate:
        return jsonify({"error": "candidate data is required."}), 400

    try:
        jd_skills = get_jd_skills(jd_text) if jd_text else set()
        result = generate_interview_questions(
            candidate_data   = candidate,
            jd_skills        = jd_skills,
            role             = role,
            experience_years = int(experience_years),
        )
        return jsonify(result)
    except Exception as exc:
        logger.exception("interview_questions failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/multi-jd-analyze", methods=["POST"])
def multi_jd_analyze():
    """
    Compare a single resume against multiple job descriptions.

    Input:  {
        "resume_text": "...",
        "job_descriptions": [
            {"title": "Data Scientist", "jd_text": "..."},
            {"title": "ML Engineer",    "jd_text": "..."}
        ]
    }
    Output: { results: [...ranked by score], best_fit: {...} }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    jd_list     = data.get("job_descriptions", [])

    if not resume_text:
        return jsonify({"error": "resume_text is required."}), 400
    if not jd_list or len(jd_list) < 2:
        return jsonify({"error": "Provide at least 2 job_descriptions."}), 400
    if len(jd_list) > 10:
        return jsonify({"error": "Maximum 10 job descriptions allowed."}), 400

    err = _validate_text(resume_text, "Resume text")
    if err:
        return err

    try:
        from matcher import calculate_weighted_score

        results = []
        for jd_item in jd_list:
            title    = jd_item.get("title", "Untitled Role")
            jd_text  = jd_item.get("jd_text", "").strip()
            if not jd_text:
                continue

            scores = calculate_weighted_score(resume_text, jd_text)
            results.append({
                "title":             title,
                "final_score":       scores["final_score"],
                "semantic_score":    scores["semantic_score"],
                "skill_ratio":       scores["skill_ratio"],
                "project_relevance": scores["project_relevance"],
                "impact_detected":   scores["impact_detected"],
                "matching_skills":   scores["matching_skills"],
                "missing_skills":    scores["missing_skills"],
            })

        results.sort(key=lambda x: x["final_score"], reverse=True)
        best_fit = results[0] if results else None

        return jsonify({
            "results":  results,
            "best_fit": best_fit,
            "count":    len(results),
        })

    except Exception as exc:
        logger.exception("multi_jd_analyze failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/analytics", methods=["GET"])
def analytics():
    """
    Return aggregate analytics across all stored candidates.

    Output: { total_candidates, score_distribution, avg_score,
              decision_breakdown, impact_rate, top_sessions }
    """
    try:
        return jsonify(get_analytics())
    except Exception as exc:
        logger.exception("analytics failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/sessions", methods=["GET"])
def list_sessions():
    """List all saved batch analysis sessions."""
    try:
        return jsonify({"sessions": get_all_sessions()})
    except Exception as exc:
        logger.exception("list_sessions failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/sessions/<int:session_id>", methods=["GET"])
def get_session(session_id):
    """Get a specific session with its candidates."""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return jsonify({"error": "Session not found"}), 404
        candidates = get_candidates_by_session(session_id)
        return jsonify({"session": session, "candidates": candidates})
    except Exception as exc:
        logger.exception("get_session failed for id %d", session_id)
        return jsonify({"error": str(exc)}), 500


@app.route("/sessions/<int:session_id>", methods=["DELETE"])
def remove_session(session_id):
    """Delete a session and all its candidates."""
    try:
        session = get_session_by_id(session_id)
        if not session:
            return jsonify({"error": "Session not found"}), 404
        delete_session(session_id)
        return jsonify({"success": True, "message": f"Session {session_id} deleted."})
    except Exception as exc:
        logger.exception("remove_session failed for id %d", session_id)
        return jsonify({"error": str(exc)}), 500


@app.route("/language-detect", methods=["POST"])
def language_detect():
    """
    Detect the language of a resume.

    Input:  { "resume_text": "..." }
    Output: { detected_language, language_code, confidence, is_english, recommendation }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    if not resume_text:
        return jsonify({"error": "resume_text is required."}), 400

    try:
        result = detect_language(resume_text)
        return jsonify(result)
    except Exception as exc:
        logger.exception("language_detect failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/experience-timeline", methods=["POST"])
def experience_timeline():
    """
    Parse employment timeline from resume text.

    Input:  { "resume_text": "..." }
    Output: { roles, total_years, is_currently_employed, employment_gaps }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided."}), 400

    resume_text = data.get("resume_text", "").strip()
    if not resume_text:
        return jsonify({"error": "resume_text is required."}), 400

    try:
        result = extract_experience_timeline(resume_text)
        return jsonify(result)
    except Exception as exc:
        logger.exception("experience_timeline failed")
        return jsonify({"error": str(exc)}), 500


# ============================================================
# Entry Point
# ============================================================
if __name__ == "__main__":
    init_db()

    print("\n" + "=" * 50)
    print("  Intelligent Resume Screening System v2.0")
    print("  Running at: http://127.0.0.1:5000")
    print("  New Features: Soft Skills, Bias Detection,")
    print("  ATS Scoring, Interview Questions, Multi-JD,")
    print("  Analytics, Session History, Language Detection")
    print("=" * 50 + "\n")

    app.run(debug=True, host="127.0.0.1", port=5000)
