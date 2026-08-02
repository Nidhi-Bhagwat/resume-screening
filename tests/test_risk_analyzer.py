import pytest
from risk_analyzer import analyze_hiring_risk, assess_onboarding_readiness

class TestRiskAnalyzer:
    def test_hiring_risk_scale_mismatch_fix(self):
        # We pass 65 (percentage) rather than 0.65
        candidate_data = {
            "skill_ratio": 65.0,
            "project_relevance": 55.0,
            "semantic_score": 60.0,
            "final_score": 65.0,
            "impact_detected": True,
            "missing_skills": [],
            "skills": ["A", "B", "C", "D"],
        }
        
        # If the bug was present, 65.0 wouldn't trigger < 0.3 but < 30 logic is different
        # Let's test a very low score
        candidate_data_low = candidate_data.copy()
        candidate_data_low["skill_ratio"] = 25.0 # This should trigger < 30
        
        res = analyze_hiring_risk(candidate_data_low, set())
        assert any("Critical: Only 25% of required skills matched" in c for c in res["critical_issues"])

    def test_onboarding_readiness(self):
        candidate_data_high = {
            "skill_ratio": 80.0,
            "project_relevance": 70.0,
            "semantic_score": 80.0,
            "impact_detected": True,
        }
        res = assess_onboarding_readiness(candidate_data_high)
        assert res["ready_immediately"] is True
        assert res["ramp_up_time"] == "2 weeks"

        candidate_data_low = {
            "skill_ratio": 20.0,
            "project_relevance": 10.0,
            "semantic_score": 20.0,
            "impact_detected": False,
        }
        res_low = assess_onboarding_readiness(candidate_data_low)
        assert res_low["ready_immediately"] is False
        assert "Significant skill gaps" in res_low["gaps_to_address"]
