"""ATS match: requirement extraction and matching (no AI involved, so exact)."""
from app.agents.ats import compute_match, coverage, extract_requirements, resume_text_for_matching
from app.agents.critique import gaps_from_match

JD = """Junior Backend Developer

About the role
We build payment APIs for schools.

Requirements
- Bachelor's degree in Computer Science or a related field
- Good knowledge of Python and one web framework (Django or FastAPI)
- Comfortable with Git and code reviews
- Experience with Kubernetes

Nice to have
- Payment gateways (eSewa, Khalti)
- Redis or Celery
"""

RESUME = {
    "personal_info": {"name": "Test Person", "email": "python@example.com"},
    "skills": ["Python", "Django", "Git", "JS"],
    "education": [{"degree": "Bachelor of Engineering in Software Engineering", "institution": "X College"}],
    "projects": [{"name": "Shop", "description": "Online shop with eSewa payments"}],
    "experience": [],
}


def test_requirements_come_from_the_jd_bullets():
    reqs = extract_requirements(JD)
    texts = [r["text"] for r in reqs]
    assert "Experience with Kubernetes" in texts
    assert not any("payment APIs for schools" in t for t in texts)  # "About" text is skipped
    optional = {r["text"] for r in reqs if r["optional"]}
    assert optional == {"Payment gateways (eSewa, Khalti)", "Redis or Celery"}


def test_comma_list_and_paragraph_jds():
    assert {r["text"] for r in extract_requirements("Python, Django, MySQL")} == {"python", "django", "mysql"}
    assert "react" in {r["text"] for r in extract_requirements("We need someone who knows React and AWS.")}


def test_matching_rules():
    text = resume_text_for_matching(RESUME)
    assert coverage("Comfortable with Git and code reviews", text) == 1.0       # tech term decides
    assert coverage("Python and one web framework (Django or FastAPI)", text) == 1.0
    assert coverage("Payment gateways (eSewa, Khalti)", text) == 1.0            # any example is enough
    assert coverage("Experience with Kubernetes", text) == 0.0
    assert coverage("JavaScript", text) == 1.0                                  # JS alias
    assert coverage("Bachelor's degree in Computer Science or a related field", text) == 1.0
    assert coverage("Master's degree in Data Science", text) == 0.0
    # contact details never count: "python@example.com" must not satisfy anything
    assert coverage("Rust", resume_text_for_matching({"personal_info": {"email": "rust@x.com"}})) == 0.0


def test_score_is_repeatable_and_explained():
    reqs = extract_requirements(JD)
    first = compute_match(reqs, RESUME)
    assert first == compute_match(reqs, RESUME)
    assert first["total"] == len(reqs)
    assert {i["requirement"] for i in first["missing"]} >= {"Experience with Kubernetes"}
    # 3 of 4 required found, optional: eSewa yes, Redis/Celery no -> (3 + 0.5) / (4 + 1)
    assert first["score"] == 70
    gaps = gaps_from_match(first)
    assert [g["requirement"] for g in gaps["high"]] == ["Experience with Kubernetes"]
    assert [g["requirement"] for g in gaps["medium"]] == ["Redis or Celery"]
