from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.database import engine, Base
import app.models  # noqa: F401 — registers every model on Base before create_all runs
from app.routes import auth, resume
from app.routes.guest import router as guest_router
from app.routes.chatbot import router as chatbot_router
from app.routes.setup import router as setup_router
from app.routes.site import router as site_router
from app.routes.recruiter import router as recruiter_router
from app.middleware.rate_limit import limiter, rate_limit_exceeded_handler
from app.utils.logger import log_info, log_error
from app.constants import APP_NAME, APP_VERSION, API_V1_PREFIX
from app.config import BACKEND_DIR, settings
from app.schemas import HealthResponse
from fastapi.staticfiles import StaticFiles
import os



Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=APP_NAME,
    description="AI Multi-Agent Resume Analysis & Job Recommendation System — NCIT, Pokhara University",
    version=APP_VERSION,
    docs_url=f"{API_V1_PREFIX}/docs",
    redoc_url=f"{API_V1_PREFIX}/redoc",
    openapi_url=f"{API_V1_PREFIX}/openapi.json"
)

os.makedirs("uploads/profiles", exist_ok=True)
# Only profile pictures are meant to be publicly accessible — resume PDFs are
# never linked to directly by the frontend and must stay behind auth.
app.mount("/uploads/profiles", StaticFiles(directory="uploads/profiles"), name="profile_pictures")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

from app.utils.resume_text import UnreadableResume


@app.exception_handler(UnreadableResume)
async def unreadable_resume_handler(request: Request, exc: UnreadableResume):
    # A file we can't get text out of (blank scan, broken .docx): say so plainly.
    return JSONResponse(status_code=422, content={"detail": str(exc)})


# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    log_error(f"Unhandled error on {request.url}", exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "Something went wrong. Please try again.",
            "path": str(request.url)
        }
    )

# Routes with versioning
app.include_router(auth.router, prefix=API_V1_PREFIX)
app.include_router(resume.router, prefix=API_V1_PREFIX)
app.include_router(guest_router, prefix=API_V1_PREFIX)
app.include_router(chatbot_router, prefix=API_V1_PREFIX)
app.include_router(setup_router, prefix=API_V1_PREFIX)
app.include_router(site_router, prefix=API_V1_PREFIX)
app.include_router(recruiter_router, prefix=API_V1_PREFIX)

@app.on_event("startup")
async def startup_event():
    log_info(f"{APP_NAME} v{APP_VERSION} started successfully")
    log_info(f"API docs available at {API_V1_PREFIX}/docs")

@app.on_event("shutdown")
async def shutdown_event():
    log_info(f"{APP_NAME} shutting down")

# The built React app (frontend/dist). START.bat ships it pre-built, so the whole
# project runs as one app on http://localhost:8000 with no Node.js needed.
FRONTEND_DIST = BACKEND_DIR.parent / "frontend" / "dist"


@app.get("/", include_in_schema=False)
def root():
    if (FRONTEND_DIST / "index.html").exists():
        from fastapi.responses import FileResponse
        return FileResponse(FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
    return {
        "message": f"{APP_NAME} is running!",
        "version": APP_VERSION,
        "docs": f"{API_V1_PREFIX}/docs"
    }

@app.get("/health", response_model=HealthResponse, summary="Check DB, Ollama, and storage health")
async def health():
    import asyncio
    from sqlalchemy import text
    from app.database import SessionLocal
    from ollama import Client

    # Check database
    db_status = "healthy"
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception as e:
        log_error("Health check: database unhealthy", e)
        db_status = f"unhealthy: {type(e).__name__}"

    # Check storage — a real write+delete, since a permissions probe like
    # os.access() is unreliable on Windows.
    storage_status = "healthy"
    try:
        marker_path = "uploads/.health_check"
        with open(marker_path, "w") as f:
            f.write("ok")
        os.remove(marker_path)
    except Exception as e:
        log_error("Health check: storage unhealthy", e)
        storage_status = f"unhealthy: {type(e).__name__}"

    # Check the AI. Local Ollama is pinged (bounded so a stuck daemon can't hang
    # this check); a cloud API isn't called here, since every call can cost money.
    from app import llm as ai
    ollama_status = "healthy"
    if ai.is_local():
        try:
            client = Client(host=settings.OLLAMA_BASE_URL)
            loop = asyncio.get_event_loop()
            await asyncio.wait_for(loop.run_in_executor(None, client.list), timeout=3)
        except asyncio.TimeoutError:
            ollama_status = "unhealthy: timeout after 3s"
        except Exception as e:
            log_error("Health check: Ollama unhealthy", e)
            ollama_status = f"unhealthy: {type(e).__name__}"
    elif not settings.AI_API_KEY and settings.AI_PROVIDER != "custom":
        ollama_status = "unhealthy: no API key set"
    else:
        ollama_status = f"configured: {settings.AI_PROVIDER}"

    if db_status != "healthy":
        # Nearly every route needs the database — treat this as a hard outage.
        overall, status_code = "unhealthy", 503
    elif ollama_status.startswith("unhealthy") or storage_status != "healthy":
        overall, status_code = "degraded", 200
    else:
        overall, status_code = "healthy", 200

    return JSONResponse(
        status_code=status_code,
        content={
            "status": overall,
            "database": db_status,
            "ollama": ollama_status,
            "storage": storage_status,
            "version": APP_VERSION
        }
    )


# Last, so it never shadows the API routes above.
if (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
