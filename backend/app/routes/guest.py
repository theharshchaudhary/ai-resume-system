from fastapi import APIRouter, UploadFile, File, HTTPException, status, Request
from app.services.resume_service import process_guest_resume
from app.middleware.rate_limit import limiter
from app.constants import RATE_LIMIT_GUEST

router = APIRouter(prefix="/guest", tags=["Guest"])

@router.post("/analyze", summary="Analyse a resume without an account")
@limiter.limit(RATE_LIMIT_GUEST)
async def guest_analyze(request: Request, file: UploadFile = File(...)):
    """No history is saved. Critique, recommendations, and chat require signing up."""
    # File type (PDF or .docx, by its real bytes) is checked in process_guest_resume.
    result = await process_guest_resume(file)
    return result