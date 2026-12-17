"""Recruiter mode: many CVs ranked against one job description, nothing stored."""
from pathlib import Path

import docx

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
JD = (SAMPLES / "sample-job-description.txt").read_text(encoding="utf-8")


def _weak_cv(path):
    d = docx.Document()
    d.add_paragraph("Sita Rai")
    d.add_paragraph("sita.rai@example.com | 9800000000")
    d.add_paragraph("Skills")
    d.add_paragraph("Photoshop, Illustrator, Figma, Canva")
    d.add_paragraph("Experience")
    d.add_paragraph("Graphic Designer at Print House, 2022 - 2024")
    d.save(path)
    return path


def test_rank_orders_candidates_and_reports_bad_files(client, auth_headers, tmp_path):
    weak = _weak_cv(tmp_path / "sita.docx")
    files = [
        ("files", ("sita.docx", weak.read_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
        ("files", ("aarav.pdf", (SAMPLES / "sample-resume.pdf").read_bytes(), "application/pdf")),
        ("files", ("notes.pdf", b"not really a pdf", "application/pdf")),
    ]
    r = client.post("/api/v1/recruiter/rank", data={"job_description": JD}, files=files, headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    names = [c["file"] for c in body["candidates"]]
    assert names == ["aarav.pdf", "sita.docx"]
    top, low = body["candidates"]
    assert top["rank"] == 1 and top["score"] > low["score"]
    assert top["found"] + len(top["partial"]) + len(top["missing"]) == top["total"]
    assert [f["file"] for f in body["failed"]] == ["notes.pdf"]


def test_rank_needs_login_and_a_real_jd(client, auth_headers):
    pdf = ("files", ("a.pdf", (SAMPLES / "sample-resume.pdf").read_bytes(), "application/pdf"))
    assert client.post("/api/v1/recruiter/rank", data={"job_description": JD}, files=[pdf]).status_code in (401, 403)
    r = client.post("/api/v1/recruiter/rank", data={"job_description": "python"}, files=[pdf], headers=auth_headers)
    assert r.status_code == 400
