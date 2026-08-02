import pytest
import sqlite3
import os
from database import init_db, save_candidate, get_all_candidates, get_candidate_by_id, clear_candidates, DB_PATH

@pytest.fixture(autouse=True)
def setup_teardown():
    # Use real DB_PATH but we can clear it before and after tests
    # Wait, it's better to isolate the test DB, but for simple tests, we can clear everything.
    init_db()
    clear_candidates()
    yield
    clear_candidates()

class TestDatabase:
    def test_upsert_behavior(self):
        save_candidate(
            name="John Doe",
            email="johndoe@example.com",
            skills=["Python", "SQL"],
            similarity_score=80.0,
            project_relevance=60.0,
            final_score=75.0
        )
        candidates = get_all_candidates()
        assert len(candidates) == 1
        assert candidates[0]["name"] == "John Doe"

        # Update the same email
        save_candidate(
            name="John C. Doe", # Name changed
            email="johndoe@example.com",
            skills=["Python", "SQL", "Go"],
            similarity_score=90.0,
            project_relevance=70.0,
            final_score=85.0
        )
        candidates = get_all_candidates()
        assert len(candidates) == 1
        assert candidates[0]["name"] == "John C. Doe"
        assert candidates[0]["score"] == 85.0

    def test_save_and_get_candidate(self):
        save_candidate(
            name="Jane Doe",
            email="jane@example.com",
            skills=["React"],
            similarity_score=70.0,
            project_relevance=50.0,
            final_score=60.0,
            jd_text="Need React developer"
        )
        candidates = get_all_candidates()
        c_id = candidates[0]['id']
        c_details = get_candidate_by_id(c_id)
        assert c_details is not None
        assert c_details["email"] == "jane@example.com"
        assert c_details["jd_text"] == "Need React developer"
