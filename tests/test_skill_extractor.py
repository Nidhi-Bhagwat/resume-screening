import pytest
from skill_extractor import extract_skills, normalize_text

class TestSkillExtractor:
    def test_normalize_text(self):
        assert normalize_text("CI/CD pipeline") == "ci cd pipeline"
        assert normalize_text("Node.js and C++") == "node.js and c++"
        assert normalize_text("C# developer") == "c# developer"
        assert normalize_text("  multiple   spaces  ") == "multiple spaces"

    def test_regex_boundary(self):
        # Should not match "C" inside "react" or "Go" inside "Google"
        text = "I have react and google experience."
        skills = extract_skills(text)
        assert "C" not in skills
        assert "Go" not in skills

    def test_exact_matches(self):
        text = "I write in C and Go."
        skills = extract_skills(text)
        assert "C" in skills
        assert "Go" in skills

    def test_cicd_matching(self):
        skills1 = extract_skills("I built a CI/CD pipeline.")
        skills2 = extract_skills("I built a CI CD pipeline.")
        assert "CI/CD" in skills1
        assert "CI/CD" in skills2

    def test_display_names(self):
        skills = extract_skills("I know MYSQL and html.")
        assert "MySQL" in skills
        assert "HTML" in skills
