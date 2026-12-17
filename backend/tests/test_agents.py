import pytest
from unittest.mock import patch, MagicMock
from app.agents.profiler import compute_scores
from app.agents.parser import clean_skills

class TestProfilerAgent:

    def test_compute_trait_scores_empty(self):
        parsed_data = {
            "experience": [],
            "projects": [],
            "skills": [],
            "ner_entities": {}
        }
        scores = compute_scores(parsed_data)
        assert scores["leadership"] == 0
        assert scores["problem_solving"] == 0
        assert scores["composite"] == 0

    def test_compute_trait_scores_with_leadership(self):
        parsed_data = {
            "experience": [
                {"title": "Led team of 5 developers", "description": "Managed and coordinated the team"}
            ],
            "projects": [],
            "skills": ["Python", "React"],
            "ner_entities": {"skills": ["led", "managed"]}
        }
        scores = compute_scores(parsed_data)
        assert scores["leadership"] > 0
        assert scores["composite"] > 0

    def test_compute_trait_scores_with_problem_solving(self):
        parsed_data = {
            "experience": [
                {"title": "Senior Developer", "description": "Optimized database queries reducing response time by 40%"}
            ],
            "projects": [{"name": "API System", "description": "Built and deployed REST API", "technologies": ["Python"]}],
            "skills": ["Python", "Django", "MySQL"],
            "ner_entities": {}
        }
        scores = compute_scores(parsed_data)
        assert scores["problem_solving"] > 0
        assert scores["technical_depth"] > 0

    def test_scores_bounded_0_to_100(self):
        parsed_data = {
            "experience": [
                {"title": "Led managed coordinated directed mentored supervised", "description": "optimized debugged resolved redesigned architected improved fixed diagnosed engineered automated"}
            ],
            "projects": [
                {"name": f"Project {i}", "description": "built developed", "technologies": ["Python", "React", "Docker"]}
                for i in range(10)
            ],
            "skills": [f"skill{i}" for i in range(20)],
            "ner_entities": {"skills": ["led", "managed", "presented", "published"]}
        }
        scores = compute_scores(parsed_data)
        numeric_keys = [
            "leadership", "problem_solving", "communication",
            "adaptability", "technical_depth", "composite"
        ]
        for key in numeric_keys:
            value = scores[key]
            assert 0 <= value <= 100, f"{key} score {value} out of bounds"

    def test_composite_is_average(self):
        parsed_data = {
            "experience": [],
            "projects": [],
            "skills": ["Python"],
            "ner_entities": {}
        }
        scores = compute_scores(parsed_data)
        expected = (
            scores["leadership"] +
            scores["problem_solving"] +
            scores["communication"] +
            scores["adaptability"] +
            scores["technical_depth"]
        ) / 5
        # composite is round(mean) (an int); compare against the rounded
        # expectation rather than the raw float mean, since a non-integer
        # mean (e.g. 2.4) would never satisfy a tight float tolerance.
        assert scores["composite"] == round(expected)

class TestSkillsCleaning:

    def test_clean_skills_removes_prefixes(self):
        skills = ["Frontend: React.js", "Backend: Django", "Database: MySQL"]
        result = clean_skills(skills)
        assert "React.js" in result
        assert "Django" in result
        assert "MySQL" in result
        assert "Frontend: React.js" not in result

    def test_clean_skills_splits_comma_separated(self):
        skills = ["Python, JavaScript, PHP"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "JavaScript" in result
        assert "PHP" in result

    def test_clean_skills_splits_semicolon_separated(self):
        skills = ["React.js; Node.js; Docker"]
        result = clean_skills(skills)
        assert "React.js" in result
        assert "Node.js" in result
        assert "Docker" in result

    def test_clean_skills_removes_noise(self):
        skills = ["Python", "Participant", "English", "Nepali", "lead", "present"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "Participant" not in result
        assert "English" not in result

    def test_clean_skills_removes_duplicates(self):
        skills = ["Python", "python", "PYTHON", "React.js", "React.js"]
        result = clean_skills(skills)
        python_count = sum(1 for s in result if s.lower() == "python")
        assert python_count == 1

    def test_clean_skills_removes_short_items(self):
        skills = ["Python", "a", "b", "JS"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "a" not in result
        assert "b" not in result

    def test_clean_skills_removes_emails(self):
        skills = ["Python", "test@email.com", "React.js"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "test@email.com" not in result

    def test_clean_skills_removes_urls(self):
        skills = ["Python", "https://github.com", "React.js"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "https://github.com" not in result

    def test_clean_skills_empty_input(self):
        result = clean_skills([])
        assert result == []

    def test_clean_skills_none_values(self):
        skills = ["Python", None, "", "React.js"]
        result = clean_skills(skills)
        assert "Python" in result
        assert "React.js" in result