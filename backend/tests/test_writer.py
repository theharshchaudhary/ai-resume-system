"""Fix-my-resume and cover letter: endpoints, the no-AI fallbacks and the Word files."""
import io
from pathlib import Path

import docx
import pytest

import app.agents.writer as writer
from app.agents.parser import run_parser_agent
from app.llm import LLMUnavailable
from app.models.resume import AnalysisResult, Resume
from tests.conftest import TestingSessionLocal

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
JD = (SAMPLES / "sample-job-description.txt").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    def unavailable(*a, **k):
        raise LLMUnavailable("tests run without AI")
    monkeypatch.setattr(writer, "llm_chat", unavailable)


@pytest.fixture(scope="module")
def result_id(client, auth_headers):
    from app.models.user import User
    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.email == "test@ncit.edu.np").first()
        parsed = run_parser_agent(str(SAMPLES / "sample-resume.pdf"), use_llm=False)
        resume = Resume(user_id=user.id, file_path="samples/sample-resume.pdf", parsed_data=parsed)
        db.add(resume)
        db.commit()
        result = AnalysisResult(resume_id=resume.id, leadership_score=5, problem_solving_score=5,
                                communication_score=5, adaptability_score=5, technical_depth_score=5,
                                composite_score=5, behavioral_summary="")
        db.add(result)
        db.commit()
        return result.id
    finally:
        db.close()


def _docx_text(content: bytes) -> str:
    return "\n".join(p.text for p in docx.Document(io.BytesIO(content)).paragraphs)


def test_polish_bullet_rules():
    assert writer.polish_bullet("worked on the login page.") == "Built the login page"
    assert writer.polish_bullet("I was responsible for deploying the app") == "Owned deploying the app"
    assert writer.split_bullets("• One thing. Two things\n- Three") == ["One thing.", "Two things", "Three"]


def test_improve_without_ai(client, auth_headers, result_id):
    r = client.post("/api/v1/resume/improve", json={"result_id": result_id, "job_description": JD}, headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ai"] is False
    assert body["summary"]
    assert [i["id"] for i in body["items"]][:2] == ["exp-0", "proj-0"]
    assert "Redis or Celery for background jobs" in body["missing"]


def test_resume_docx_uses_edits(client, auth_headers, result_id):
    r = client.post("/api/v1/resume/improve/docx", headers=auth_headers, json={
        "result_id": result_id, "summary": "My new summary.",
        "entries": [{"id": "exp-0", "text": "Shipped the settlement API\nCut a job from 40 to 6 minutes"}],
    })
    assert r.status_code == 200
    assert 'filename="aarav-shrestha-resume.docx"' in r.headers["content-disposition"]
    text = _docx_text(r.content)
    assert "Aarav Shrestha" in text and "My new summary." in text
    assert "Shipped the settlement API" in text
    assert "Library Management System" in text  # unedited entries keep their own text


def test_cover_letter_without_ai(client, auth_headers, result_id):
    r = client.post("/api/v1/resume/cover-letter", headers=auth_headers, json={
        "result_id": result_id, "job_description": JD, "company": "Example Tech", "role": "Junior Backend Developer"})
    assert r.status_code == 200
    letter = r.json()
    assert letter["ai"] is False
    assert letter["text"].startswith("Dear Hiring Manager,")
    assert "Junior Backend Developer position at Example Tech" in letter["text"]
    assert "Redis" not in letter["text"]
    d = client.post("/api/v1/resume/cover-letter/docx", headers=auth_headers,
                    json={"result_id": result_id, "text": letter["text"]})
    assert d.status_code == 200 and "Dear Hiring Manager," in _docx_text(d.content)


def test_other_users_cannot_use_a_result(client, result_id):
    client.post("/api/v1/auth/register", json={"full_name": "Other", "email": "other@example.com", "password": "other1234"})
    tok = client.post("/api/v1/auth/login", json={"email": "other@example.com", "password": "other1234"}).json()["access_token"]
    r = client.post("/api/v1/resume/improve", json={"result_id": result_id}, headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 404


def test_ai_cannot_add_bullets(monkeypatch):
    parsed = run_parser_agent(str(SAMPLES / "sample-resume.pdf"), use_llm=False)
    first = writer._entries(parsed)[0]
    extra = first["bullets"] + ["Designed a user-friendly interface for everyone"]
    monkeypatch.setattr(writer, "llm_chat", lambda *a, **k: '{"summary": "S", "entries": [{"id": "%s", "bullets": %s}]}'
                        % (first["id"], __import__("json").dumps(extra)))
    item = writer.improve_resume(parsed)["items"][0]
    assert len(item["after"]) == len(item["before"])
    assert "Designed a user-friendly interface for everyone" not in item["after"]


def test_summary_buzzwords_removed():
    s = writer.strip_buzzwords("Results-driven software developer with a passionate interest in APIs")
    assert s == "Software developer with an interest in APIs"
    assert writer.strip_buzzwords("A highly skilled engineer") == "An engineer"


def test_buzzword_strip_leaves_other_articles():
    assert writer.strip_buzzwords("Studied at a university") == "Studied at a university"


def test_ai_cannot_change_numbers(monkeypatch):
    parsed = run_parser_agent(str(SAMPLES / "sample-resume.pdf"), use_llm=False)
    first = writer._entries(parsed)[0]
    changed = ["Optimized PostgreSQL queries to cut the nightly job time by 87%"]
    monkeypatch.setattr(writer, "llm_chat", lambda *a, **k: '{"summary": "S", "entries": [{"id": "%s", "bullets": %s}]}'
                        % (first["id"], __import__("json").dumps(changed)))
    item = writer.improve_resume(parsed)["items"][0]
    assert not any("87%" in b for b in item["after"])
    assert item["after"][0] == writer.polish_bullet(item["before"][0])  # that bullet falls back to the CV's own
