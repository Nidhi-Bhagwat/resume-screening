"""
Quick smoke tests for all new modules added in v2.0.
Run with: python tests/test_new_modules.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# ---- Soft Skills Analyzer ----
from soft_skills_analyzer import analyze_soft_skills

def test_soft_skills_basic():
    text = "Led a team of 5 engineers. Collaborated with cross-functional stakeholders. Mentored 3 junior developers."
    result = analyze_soft_skills(text)
    assert result["soft_skills_score"] > 0
    assert len(result["detected_skills"]) > 0
    assert "Leadership" in result["detected_skills"] or "Mentoring" in result["detected_skills"]
    print(f"  [PASS] soft_skills: score={result['soft_skills_score']}, detected={result['detected_skills'][:3]}")

def test_soft_skills_empty():
    result = analyze_soft_skills("")
    assert result["soft_skills_score"] == 0.0
    print("  [PASS] soft_skills: empty text handled")

# ---- Bias Detector ----
from bias_detector import detect_bias_in_jd, detect_resume_bias_signals, anonymize_candidate

def test_bias_jd_clean():
    jd = "We are looking for an experienced software engineer to join our inclusive team."
    result = detect_bias_in_jd(jd)
    assert "severity" in result
    assert result["bias_score"] >= 0
    print(f"  [PASS] bias_jd: severity={result['severity']}, score={result['bias_score']}")

def test_bias_jd_flagged():
    jd = "Looking for a young energetic ninja rockstar developer. Must be a digital native."
    result = detect_bias_in_jd(jd)
    assert result["severity"] in ("LOW", "MEDIUM", "HIGH")
    print(f"  [PASS] bias_jd_flagged: severity={result['severity']}, flags={result['total_flags']}")

def test_anonymize():
    cand = {"id": 42, "name": "John Doe", "email": "john@example.com", "score": 85}
    anon = anonymize_candidate(cand)
    assert anon["name"] == "Candidate_42"
    assert "anonymous" in anon["email"]
    print("  [PASS] anonymize: works correctly")

# ---- ATS Scorer ----
from ats_scorer import calculate_ats_score

def test_ats_good_resume():
    resume = (
        "John Smith | john@example.com | +1-555-0123\n\n"
        "EXPERIENCE\n"
        "Software Engineer at Google, Jan 2020 - Dec 2022\n"
        "Built scalable microservices. Led a team of 4 engineers. Reduced latency by 30 percent.\n\n"
        "EDUCATION\n"
        "B.S. Computer Science, MIT, 2019\n\n"
        "SKILLS\n"
        "Python, Docker, Kubernetes, AWS, REST API, Git\n"
    )
    result = calculate_ats_score(resume)
    assert result["ats_score"] >= 0
    assert result["grade"] in ("A", "B", "C", "D", "F")
    print(f"  [PASS] ats_score: score={result['ats_score']}, grade={result['grade']}, passed={len(result['passed_checks'])}")

def test_ats_empty():
    result = calculate_ats_score("")
    assert result["ats_score"] == 0
    print("  [PASS] ats_score: empty text handled")

# ---- Interview Generator ----
from interview_generator import generate_interview_questions

def test_interview_questions():
    candidate = {
        "name": "Alice",
        "final_score": 78,
        "matching_skills": ["Python", "SQL", "Docker"],
        "missing_skills": ["Kubernetes", "Spark"],
    }
    result = generate_interview_questions(candidate, set(), role="Backend Engineer", experience_years=5)
    assert result["total_questions"] >= 4
    assert len(result["questions"]) >= 4
    assert result["difficulty_level"] in ("Advanced", "Intermediate", "Foundational")
    print(f"  [PASS] interview_gen: {result['total_questions']} questions, difficulty={result['difficulty_level']}")

def test_interview_empty_candidate():
    result = generate_interview_questions({}, set())
    assert result["total_questions"] >= 2
    print("  [PASS] interview_gen: empty candidate handled")

# ---- Experience Timeline ----
from experience_timeline import extract_experience_timeline

def test_timeline_year_only():
    text = "Worked at Google 2019 - 2022. Currently at Meta 2022 - Present."
    result = extract_experience_timeline(text)
    assert result["total_years"] >= 0
    assert result["roles_detected"] >= 0
    print(f"  [PASS] timeline: years={result['total_years']}, roles={result['roles_detected']}, current={result['is_currently_employed']}")

def test_timeline_empty():
    result = extract_experience_timeline("")
    assert result["total_years"] == 0.0
    print("  [PASS] timeline: empty text handled")

# ---- Language Detector ----
from language_detector import detect_language

def test_language_english():
    text = "Experienced software engineer with expertise in Python and machine learning. Led cross-functional teams."
    result = detect_language(text)
    assert result["is_english"] == True
    assert result["confidence"] > 0
    print(f"  [PASS] language: detected='{result['detected_language']}', confidence={result['confidence']}")

def test_language_short():
    result = detect_language("Hi")
    assert result["language_code"] == "unknown"
    print("  [PASS] language: short text handled")

# ---- Database Session Functions ----
def test_database_imports():
    from database import (
        save_session, get_all_sessions, get_session_by_id,
        get_candidates_by_session, delete_session, get_analytics
    )
    print("  [PASS] database: all new session/analytics functions importable")


# ---- Run all ----
if __name__ == "__main__":
    tests = [
        ("Soft Skills - Basic",          test_soft_skills_basic),
        ("Soft Skills - Empty",          test_soft_skills_empty),
        ("Bias JD - Clean",              test_bias_jd_clean),
        ("Bias JD - Flagged",            test_bias_jd_flagged),
        ("Anonymize Candidate",          test_anonymize),
        ("ATS Score - Good Resume",      test_ats_good_resume),
        ("ATS Score - Empty",            test_ats_empty),
        ("Interview Questions",          test_interview_questions),
        ("Interview Questions - Empty",  test_interview_empty_candidate),
        ("Experience Timeline - Years",  test_timeline_year_only),
        ("Experience Timeline - Empty",  test_timeline_empty),
        ("Language Detect - English",    test_language_english),
        ("Language Detect - Short",      test_language_short),
        ("Database New Imports",         test_database_imports),
    ]

    passed = 0
    failed = 0
    print("\n" + "="*55)
    print("  Resume Screening v2.0 - New Modules Test Suite")
    print("="*55)
    for name, fn in tests:
        print(f"\n[TEST] {name}")
        try:
            fn()
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {e}")
            import traceback; traceback.print_exc()
            failed += 1

    print("\n" + "="*55)
    print(f"  Results: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("="*55 + "\n")
    sys.exit(0 if failed == 0 else 1)
