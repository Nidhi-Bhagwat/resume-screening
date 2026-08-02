import pytest
from matcher import calculate_weighted_score, calculate_similarity

class TestMatcher:
    def test_calculate_similarity(self):
        # We just test the basic similarity. Because of mocked transformer it might return generic values,
        # but the function shouldn't crash.
        jd = "Looking for a Python developer with Django"
        resume = "I am a Python developer. I know Django."
        res = calculate_similarity(resume, jd)
        assert isinstance(res, float)
        assert 0 <= res <= 100
        
    def test_calculate_weighted_score(self):
        resume = "Python Java SQL developer"
        jd = "Python SQL React developer"
        res = calculate_weighted_score(resume, jd)
        assert "final_score" in res
        assert "skill_ratio" in res
        assert "semantic_score" in res
        assert "impact_detected" in res
        assert "matching_skills" in res
        assert "missing_skills" in res

        # Semantic should be > 0
        assert res["semantic_score"] >= 0
