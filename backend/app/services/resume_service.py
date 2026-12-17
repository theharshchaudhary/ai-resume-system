import os
import json
import shutil
import asyncio
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile
from app.models.resume import Resume, AnalysisResult
from app.agents.parser import run_parser_agent, extract_text_from_pdf
from app.agents.profiler import run_profiler_agent
from app.agents.critique import run_critique_agent
from app.agents.recommendation import run_recommendation_agent
from app.crew import run_full_pipeline_async
from app.constants import MAX_FILE_SIZE_BYTES, ALLOWED_MIME_TYPES, UPLOAD_DIR, AGENT_TIMEOUT_SECONDS
from app.utils.files import sanitize_filename, sniff_mime
from app.services.audit_service import record_event

UPLOAD_DIR = "uploads"
MAX_FILE_SIZE_MB = 5

async def save_resume_file(file: UploadFile, user_id: int) -> str:
    # Validate extension
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed"
        )

    # Read contents
    contents = await file.read()

    # Validate file size
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds {MAX_FILE_SIZE_BYTES // (1024*1024)}MB limit"
        )

    # Validate MIME type
    mime_type = sniff_mime(contents)
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type: {mime_type}. Only PDF files allowed."
        )

    # Save file
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    safe_filename = sanitize_filename(file.filename)
    file_path = f"{UPLOAD_DIR}/{user_id}_{safe_filename}"
    with open(file_path, "wb") as f:
        f.write(contents)

    return file_path

def save_resume_to_db(user_id: int, file_path: str, db: Session) -> Resume:
    resume = Resume(user_id=user_id, file_path=file_path)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume

def save_analysis_result(resume_id: int, profile: dict, db: Session) -> AnalysisResult:
    result = AnalysisResult(
        resume_id=resume_id,
        leadership_score=profile["scores"]["leadership"],
        problem_solving_score=profile["scores"]["problem_solving"],
        communication_score=profile["scores"]["communication"],
        adaptability_score=profile["scores"]["adaptability"],
        technical_depth_score=profile["scores"]["technical_depth"],
        composite_score=profile["scores"]["composite"],
        behavioral_summary=profile["narrative"]
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result

def get_resume_by_id(resume_id: int, db: Session) -> Resume:
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    return resume

def get_owned_result(result_id: int, user_id: int, db: Session) -> AnalysisResult:
    """Fetch an AnalysisResult only if it belongs to user_id — 404s (not 403) on any mismatch
    so a guessed ID can't be used to confirm another user's result exists."""
    result = (
        db.query(AnalysisResult)
        .join(Resume, AnalysisResult.resume_id == Resume.id)
        .filter(AnalysisResult.id == result_id, Resume.user_id == user_id)
        .first()
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis result not found"
        )
    return result

def get_parsed_data(resume: Resume) -> dict:
    if resume.parsed_data:
        return resume.parsed_data
    # Fallback — re-parse if not cached
    return run_parser_agent(resume.file_path)

async def run_with_timeout(func, *args, timeout=AGENT_TIMEOUT_SECONDS):
    loop = asyncio.get_event_loop()
    try:
        result = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: func(*args)),
            timeout=timeout
        )
        return result
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail=f"Agent timed out after {timeout} seconds. Please try again."
        )

async def process_resume(file: UploadFile, user_id: int, db: Session) -> dict:
    file_path = await save_resume_file(file, user_id)
    resume = save_resume_to_db(user_id, file_path, db)
    record_event(db, "resume_upload", user_id=user_id, description=file_path)

    # Run agents with timeout
    parsed_data = await run_with_timeout(run_parser_agent, file_path)
    resume.parsed_data = parsed_data
    db.commit()

    profile = await run_with_timeout(run_profiler_agent, parsed_data)
    result = save_analysis_result(resume.id, profile, db)
    db.refresh(result)
    record_event(db, "analysis_completed", user_id=user_id, description=f"result_id={result.id}")

    return {
        "message": "Resume analysed successfully",
        "resume_id": resume.id,
        "result_id": result.id,
        "parsed_data": parsed_data,
        "profile": profile
    }


def process_critique(result_id: int, job_description: str, user_id: int, db):
    result = get_owned_result(result_id, user_id, db)

    # Get parsed_data from Resume — it lives there, not on AnalysisResult
    resume = db.query(Resume).filter(Resume.id == result.resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    parsed_data = resume.parsed_data or {}

    # Auto-select best matching job if no JD provided
    if not job_description.strip():
        job_description = _get_best_matching_job_description(parsed_data)

    from app.agents.critique import run_critique_agent
    critique = run_critique_agent(parsed_data, job_description)
    return critique

def _get_best_matching_job_description(parsed_data: dict) -> str:
    """Find best matching job from corpus based on candidate skills."""
    try:
        jobs_path = os.path.join(os.path.dirname(__file__), "../data/jobs.json")
        with open(jobs_path, "r") as f:
            jobs = json.load(f)
    except Exception:
        return ""

    candidate_skills = " ".join(parsed_data.get("skills", []))
    if not candidate_skills.strip():
        return jobs[0]["description"] if jobs else ""

    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    job_descriptions = [j["description"] for j in jobs]
    try:
        vectorizer = TfidfVectorizer()
        all_texts = [candidate_skills] + job_descriptions
        vectors = vectorizer.fit_transform(all_texts)
        scores = cosine_similarity(vectors[0:1], vectors[1:])[0]
        best_idx = int(scores.argmax())
        return jobs[best_idx]["description"]
    except Exception:
        return jobs[0]["description"] if jobs else ""

def process_recommendations(result_id: int, user_id: int, db: Session) -> dict:
    result = get_owned_result(result_id, user_id, db)
    resume = get_resume_by_id(result.resume_id, db)

    # Use cached parsed data
    parsed_data = get_parsed_data(resume)
    recommendations = run_recommendation_agent(parsed_data, result.composite_score)

    return {
        "message": "Job recommendations generated successfully",
        "recommendations": recommendations
    }

def _result_scores(result: AnalysisResult) -> dict:
    return {
        "leadership": result.leadership_score,
        "problem_solving": result.problem_solving_score,
        "communication": result.communication_score,
        "adaptability": result.adaptability_score,
        "technical_depth": result.technical_depth_score,
        "composite": result.composite_score,
    }

def compare_results(result_id_from: int, result_id_to: int, user_id: int, db: Session) -> dict:
    """Score deltas and a skill-set diff between two of the caller's own results.
    "from"/"to" is just the order the caller passed them in — no chronology assumed."""
    result_from = get_owned_result(result_id_from, user_id, db)
    result_to = get_owned_result(result_id_to, user_id, db)

    parsed_from = get_parsed_data(get_resume_by_id(result_from.resume_id, db))
    parsed_to = get_parsed_data(get_resume_by_id(result_to.resume_id, db))

    # Case-insensitive diff so "Python" vs "python" isn't reported as both added and removed,
    # but the original casing from whichever side introduced it is preserved in the output.
    skills_from = {s.strip().lower(): s for s in parsed_from.get("skills", []) if s.strip()}
    skills_to = {s.strip().lower(): s for s in parsed_to.get("skills", []) if s.strip()}
    skills_added = [skills_to[k] for k in skills_to if k not in skills_from]
    skills_removed = [skills_from[k] for k in skills_from if k not in skills_to]

    scores_from = _result_scores(result_from)
    scores_to = _result_scores(result_to)
    score_deltas = {field: round(scores_to[field] - scores_from[field], 1) for field in scores_from}

    return {
        "from": {"result_id": result_from.id, "analysed_at": result_from.created_at, "scores": scores_from},
        "to": {"result_id": result_to.id, "analysed_at": result_to.created_at, "scores": scores_to},
        "score_deltas": score_deltas,
        "skills_added": skills_added,
        "skills_removed": skills_removed
    }

def process_interview_prep(result_id: int, job_description: str, user_id: int, db: Session) -> dict:
    from app.agents.interview_agent import run_interview_prep_agent

    result = get_owned_result(result_id, user_id, db)
    resume = get_resume_by_id(result.resume_id, db)
    parsed_data = get_parsed_data(resume)
    profile = {
        "scores": {
            "leadership": result.leadership_score,
            "problem_solving": result.problem_solving_score,
            "communication": result.communication_score,
            "adaptability": result.adaptability_score,
            "technical_depth": result.technical_depth_score,
            "composite": result.composite_score
        }
    }
    return run_interview_prep_agent(parsed_data, profile, job_description)

def get_full_results(result_id: int, user_id: int, db: Session) -> dict:
    from app.agents.profiler import detect_candidate_level

    result = get_owned_result(result_id, user_id, db)
    resume = get_resume_by_id(result.resume_id, db)
    parsed_data = get_parsed_data(resume)

    return {
        "result_id": result.id,
        "resume_id": resume.id,
        "parsed_data": parsed_data,
        "profile": {
            "scores": {
                "leadership": result.leadership_score,
                "problem_solving": result.problem_solving_score,
                "communication": result.communication_score,
                "adaptability": result.adaptability_score,
                "technical_depth": result.technical_depth_score,
                "composite": result.composite_score,
                "candidate_level": detect_candidate_level(parsed_data)
            },
            "narrative": result.behavioral_summary
        }
    }

async def process_guest_resume(file: UploadFile) -> dict:
    import tempfile
    import os

    # Save to temp file
    contents = await file.read()

    # Check size
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds {MAX_FILE_SIZE_MB}MB limit"
        )

    # Write to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        # Run parser/profiler off the event loop with the same timeout ceiling
        # as the authenticated upload path (this is the unauthenticated,
        # highest-traffic endpoint — it must never block the loop).
        parsed_data = await run_with_timeout(run_parser_agent, tmp_path)
        profile = await run_with_timeout(run_profiler_agent, parsed_data)

        return {
            "message": "Resume analyzed successfully — guest mode",
            "note": "Sign up to save results, get job recommendations and critique!",
            "result_id": 0,
            "resume_id": 0,
            "parsed_data": parsed_data,
            "profile": profile,
            "locked_features": [
                "Detailed critique against job description",
                "Job recommendations with compatibility %",
                "Resume history and progress tracking",
                "CrewAI full pipeline analysis",
                "Chatbot for resume questions"
            ]
        }
    finally:
        # Always delete temp file
        os.unlink(tmp_path)