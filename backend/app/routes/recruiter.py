"""Recruiter mode: rank many CVs against one job description.

Nothing is stored. Each file is written to a temp file, parsed with the
rule-based parser (no AI, so 20 CVs take seconds), scored with the same ATS
matcher the Critique tab uses, and deleted again.
"""
import asyncio
import os
import tempfile

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from app.agents.ats import compute_match, extract_requirements
from app.agents.parser import run_parser_agent
from app.constants import MAX_FILE_SIZE_BYTES, RATE_LIMIT_AGENT
from app.middleware.rate_limit import limiter
from app.routes.resume import get_current_user
from app.utils.files import resume_extension
from app.utils.resume_text import UnreadableResume

router = APIRouter(prefix="/recruiter", tags=["Recruiter"])

MAX_CVS = 20
MAX_JD_CHARS = 20_000


def _parse_file(contents: bytes, ext: str) -> dict:
    fd, path = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(contents)
        return run_parser_agent(path, use_llm=False)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _row(filename: str, parsed: dict, match: dict) -> dict:
    info = parsed.get("personal_info") or {}
    return {
        "file": filename,
        "name": info.get("name") or "",
        "email": info.get("email") or "",
        "phone": info.get("phone") or "",
        "score": match["score"],
        "verdict": match["verdict"],
        "found": len(match["matched"]),
        "total": match["total"],
        "matched": [i["requirement"] for i in match["matched"]],
        "partial": [i["requirement"] for i in match["partial"]],
        "missing": [i["requirement"] for i in match["missing"]],
        "skills": (parsed.get("skills") or [])[:15],
        "experience_count": len(parsed.get("experience") or []),
        "error": None,
    }


@router.post("/rank", summary="Rank several CVs against one job description")
@limiter.limit(RATE_LIMIT_AGENT)
async def rank_cvs(
    request: Request,
    job_description: str = Form(...),
    files: list[UploadFile] = File(...),
    current_user: dict = Depends(get_current_user),
):
    jd = job_description.strip()
    if len(jd) < 30:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Paste the full job description (at least a few lines).")
    if len(jd) > MAX_JD_CHARS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The job description is too long.")
    if not files:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Add at least one CV.")
    if len(files) > MAX_CVS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"At most {MAX_CVS} CVs at a time.")

    requirements = extract_requirements(jd)
    if not requirements:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "No requirements found in that job description. List them as bullet points or name the skills.",
        )

    loop = asyncio.get_running_loop()
    ranked, failed = [], []
    for upload in files:
        name = os.path.basename(upload.filename or "cv")
        contents = await upload.read()
        try:
            if len(contents) > MAX_FILE_SIZE_BYTES:
                raise ValueError(f"Larger than {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.")
            ext = resume_extension(name, contents)
            parsed = await loop.run_in_executor(None, _parse_file, contents, ext)
            ranked.append(_row(name, parsed, compute_match(requirements, parsed)))
        except (ValueError, UnreadableResume) as e:
            failed.append({"file": name, "error": str(e)})
        except Exception:
            failed.append({"file": name, "error": "Could not read this file."})

    ranked.sort(key=lambda r: (-r["score"], -r["found"], r["name"].lower()))
    for i, row in enumerate(ranked, 1):
        row["rank"] = i

    return {
        "requirements": requirements,
        "candidates": ranked,
        "failed": failed,
    }
