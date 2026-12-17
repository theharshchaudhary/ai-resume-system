from fastapi import APIRouter, Depends, UploadFile, File, Request, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel
from app.database import get_db
from app.utils.auth import verify_token
from app.services.resume_service import (
    process_resume,
    process_critique,
    process_recommendations,
    process_interview_prep,
    compare_results,
    get_full_results,
    run_with_timeout
)
from app.crew import run_full_pipeline_async
from app.agents.parser import extract_text_from_pdf
from app.middleware.rate_limit import limiter
from app.constants import (
    RATE_LIMIT_UPLOAD, RATE_LIMIT_AGENT, RATE_LIMIT_AUTH,
    DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
)
from app.schemas import MyResumesResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import json

router = APIRouter(prefix="/resume", tags=["Resume"])
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    return payload

@router.post("/upload", summary="Upload and analyse a resume PDF")
@limiter.limit(RATE_LIMIT_UPLOAD)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Runs the parser + profiler agents and persists the result to the
    caller's history. Returns the full parsed resume data and trait scores."""
    return await process_resume(file, int(current_user["sub"]), db)

@router.get("/my-resumes", response_model=MyResumesResponse, summary="List the current user's resume history")
@limiter.limit(RATE_LIMIT_AUTH)
def my_resumes(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    offset = (page - 1) * page_size
    from app.models.resume import Resume
    total = db.query(Resume).filter(Resume.user_id == int(current_user["sub"])).count()
    # joinedload avoids one lazy-loaded query per resume row (N+1) for the
    # `r.results` access below — a single page of 50 resumes previously
    # meant 51 queries instead of 1.
    resumes = db.query(Resume).options(joinedload(Resume.results)).filter(
        Resume.user_id == int(current_user["sub"])
    ).order_by(Resume.id.desc()).offset(offset).limit(page_size).all()
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": (total + page_size - 1) // page_size,
        "resumes": [
            {
                "id": r.id,
                "result_id": r.results[-1].id if r.results else None,
                "file_path": r.file_path,
                "uploaded_at": r.upload_timestamp
            } for r in resumes
        ]
    }

class CritiqueRequest(BaseModel):
    result_id: int
    job_description: str

@router.post("/critique", summary="Critique a resume against a job description")
@limiter.limit(RATE_LIMIT_AUTH)
def critique_resume(
    request: Request,
    critique_request: CritiqueRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Only operates on result_ids owned by the caller. If job_description is
    blank, the best-matching job in the local corpus is auto-selected."""
    return process_critique(critique_request.result_id, critique_request.job_description, int(current_user["sub"]), db)

class RecommendationRequest(BaseModel):
    result_id: int

@router.post("/recommend", summary="Get job recommendations for an analysed resume")
@limiter.limit(RATE_LIMIT_AUTH)
def recommend_jobs(
    request: Request,
    rec_request: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """TF-IDF cosine similarity against the local job corpus. Only operates
    on result_ids owned by the caller."""
    return process_recommendations(rec_request.result_id, int(current_user["sub"]), db)

class InterviewPrepRequest(BaseModel):
    result_id: int
    job_description: str = ""

@router.post("/interview-prep", summary="Generate AI interview questions for an analysed resume")
@limiter.limit(RATE_LIMIT_AGENT)
def interview_prep(
    request: Request,
    prep_request: InterviewPrepRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Technical + behavioral questions grounded in the candidate's actual skills and
    projects (and target role, if a job_description is given). Only operates on
    result_ids owned by the caller."""
    return process_interview_prep(prep_request.result_id, prep_request.job_description, int(current_user["sub"]), db)

@router.get("/compare", summary="Compare two of your analysed resumes")
@limiter.limit(RATE_LIMIT_AUTH)
def compare_resumes(
    request: Request,
    result_id_from: int,
    result_id_to: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Score deltas and a skill-set diff between two results. Both must be owned
    by the caller — 404s otherwise."""
    return compare_results(result_id_from, result_id_to, int(current_user["sub"]), db)

@router.get("/results/{result_id}", summary="Fetch a previously analysed result")
@limiter.limit(RATE_LIMIT_AUTH)
def get_results(
    request: Request,
    result_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Only returns a result owned by the caller — 404s otherwise."""
    return get_full_results(result_id, int(current_user["sub"]), db)

class CrewRequest(BaseModel):
    result_id: int
    job_description: str = None

@router.post("/crew/analyze", summary="Run the full CrewAI multi-agent pipeline")
@limiter.limit(RATE_LIMIT_AGENT)
async def crew_analyze(
    request: Request,
    crew_request: CrewRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    from app.models.resume import Resume, AnalysisResult
    result = (
        db.query(AnalysisResult)
        .join(Resume, AnalysisResult.resume_id == Resume.id)
        .filter(AnalysisResult.id == crew_request.result_id, Resume.user_id == int(current_user["sub"]))
        .first()
    )
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")

    resume = db.query(Resume).filter(Resume.id == result.resume_id).first()
    # pdfplumber extraction is synchronous CPU/IO work — running it directly
    # on an `async def` route blocks the event loop for every other request
    # in flight, unlike the upload paths which already offload via this
    # helper.
    resume_text = await run_with_timeout(extract_text_from_pdf, resume.file_path)

    trait_scores = {
        "leadership": result.leadership_score,
        "problem_solving": result.problem_solving_score,
        "communication": result.communication_score,
        "adaptability": result.adaptability_score,
        "technical_depth": result.technical_depth_score,
        "composite": result.composite_score
    }

    crew_result = await run_full_pipeline_async(
        resume_text=resume_text,
        job_description=crew_request.job_description,
        trait_scores=trait_scores
    )

    return {
        "message": "CrewAI pipeline completed",
        "result": crew_result
    }