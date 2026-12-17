"""First-run setup, like a web app's install.php.

The /setup page in the browser calls these endpoints to check the system, pick the
AI provider (local Ollama or a cloud API), download the local model, test the
connection and finish. Settings are written to backend/.env.

Safety: on a public server (DEMO_MODE=true) every write endpoint is closed. After
setup is finished, only a browser on this same computer can open it again.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, text

from app import llm
from app.config import settings, update_env
from app.database import SessionLocal

router = APIRouter(prefix="/setup", tags=["Setup"])

LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def _is_local_request(request: Request) -> bool:
    host = request.client.host if request.client else ""
    # Behind a reverse proxy every request looks local, so a forwarded header
    # means "remote" even when the socket peer is 127.0.0.1.
    return host in LOOPBACK and "x-forwarded-for" not in request.headers


def _guard(request: Request) -> None:
    if settings.DEMO_MODE:
        raise HTTPException(403, "Setup is turned off on the public demo.")
    if settings.SETUP_DONE and not _is_local_request(request):
        raise HTTPException(403, "Setup is finished. Open it from the computer running the app.")


def _ollama_binary() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    default = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    return str(default) if default.exists() else None


def _ollama_state() -> dict:
    state = {"installed": _ollama_binary() is not None, "running": False, "models": [],
             "has_model": False, "url": settings.OLLAMA_BASE_URL}
    try:
        from ollama import Client
        listed = Client(host=settings.OLLAMA_BASE_URL, timeout=3).list()
        names = [m.model for m in listed.models]
        state.update(running=True, installed=True, models=names)
        wanted = llm.PROVIDERS["ollama"]["model"] if settings.AI_PROVIDER != "ollama" else llm.model_name()
        state["has_model"] = any(n == wanted or n.split(":")[0] == wanted.split(":")[0] for n in names)
    except Exception:
        pass
    return state


def _database_state() -> dict:
    url = settings.DATABASE_URL
    kind = "SQLite (built in, no setup)" if url.startswith("sqlite") else "MySQL / MariaDB"
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return {"ok": True, "kind": kind}
    except Exception as e:
        return {"ok": False, "kind": kind, "error": type(e).__name__}


def _storage_ok() -> bool:
    try:
        os.makedirs("uploads/profiles", exist_ok=True)
        marker = Path("uploads/.setup_check")
        marker.write_text("ok")
        marker.unlink()
        return True
    except Exception:
        return False


# ─── Public: is setup needed? ─────────────────────────────────────────────────

@router.get("/state", summary="Whether first-run setup is done (no secrets)")
def setup_state():
    return {"setup_done": settings.SETUP_DONE, "demo_mode": settings.DEMO_MODE, "ai": llm.describe()}


# ─── Setup page ───────────────────────────────────────────────────────────────

@router.get("/status", summary="System checks for the setup page")
def setup_status(request: Request):
    _guard(request)
    providers = [
        {"id": pid, "label": p["label"], "kind": p["kind"], "default_model": p["model"],
         "key_url": p.get("key_url"), "needs_key": p["kind"] != "ollama",
         "needs_base_url": pid == "custom"}
        for pid, p in llm.PROVIDERS.items()
    ]
    return {
        "setup_done": settings.SETUP_DONE,
        "python": sys.version.split()[0],
        "python_ok": sys.version_info >= (3, 10),
        "database": _database_state(),
        "storage_ok": _storage_ok(),
        "ollama": _ollama_state(),
        "ai": {**llm.describe(), "has_key": bool(settings.AI_API_KEY),
               "base_url": settings.AI_BASE_URL},
        "providers": providers,
    }


class AIChoice(BaseModel):
    provider: str
    model: str = ""
    api_key: str = ""      # empty = keep the saved key (if the provider didn't change)
    base_url: str = ""


@router.post("/ai", summary="Save the AI provider")
def save_ai(choice: AIChoice, request: Request):
    _guard(request)
    if choice.provider not in llm.PROVIDERS:
        raise HTTPException(400, "Unknown provider")
    values = {"AI_PROVIDER": choice.provider, "AI_MODEL": choice.model.strip()}
    if choice.provider == "ollama":
        values["AI_API_KEY"] = ""
    elif choice.api_key.strip():
        values["AI_API_KEY"] = choice.api_key.strip()
    elif choice.provider != settings.AI_PROVIDER:
        values["AI_API_KEY"] = ""  # never send one company's key to another
    if choice.provider == "custom":
        values["AI_BASE_URL"] = choice.base_url.strip()
    update_env(values)
    _refresh_crew()
    return {"ok": True, "ai": llm.describe()}


@router.post("/test", summary="Send one tiny prompt to the chosen AI")
def test_ai(request: Request):
    _guard(request)
    return llm.test_connection()


@router.post("/ollama/start", summary="Start the local Ollama service")
def start_ollama(request: Request):
    _guard(request)
    binary = _ollama_binary()
    if not binary:
        raise HTTPException(404, "Ollama is not installed. Get it from https://ollama.com/download")
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([binary, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags)
    return {"ok": True}


@router.post("/ollama/pull", summary="Download the local model, streaming progress")
def pull_model(request: Request):
    _guard(request)
    model = llm.model_name() if settings.AI_PROVIDER == "ollama" else llm.PROVIDERS["ollama"]["model"]

    def progress():
        from ollama import Client
        try:
            for part in Client(host=settings.OLLAMA_BASE_URL).pull(model, stream=True):
                yield json.dumps({"status": part.status, "total": part.total or 0,
                                  "completed": part.completed or 0}) + "\n"
            yield json.dumps({"status": "success", "done": True}) + "\n"
        except Exception as e:
            yield json.dumps({"status": "error", "error": str(e), "done": True}) + "\n"

    return StreamingResponse(progress(), media_type="application/x-ndjson")


class MySQLChoice(BaseModel):
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "ai_resume_db"


@router.post("/database/mysql", summary="Switch to MySQL (applies after a restart)")
def use_mysql(choice: MySQLChoice, request: Request):
    _guard(request)
    from urllib.parse import quote_plus
    server = f"mysql+pymysql://{quote_plus(choice.user)}:{quote_plus(choice.password)}@{choice.host}:{choice.port}"
    try:
        engine = create_engine(server, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{choice.database.replace('`', '')}` "
                              "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
        engine.dispose()
    except Exception as e:
        raise HTTPException(400, f"Could not connect to MySQL: {type(e).__name__}. Is XAMPP's MySQL running?")
    update_env({"DATABASE_URL": f"{server}/{choice.database}"})
    return {"ok": True, "restart_needed": True}


@router.post("/finish", summary="Mark setup as done")
def finish(request: Request):
    _guard(request)
    update_env({"SETUP_DONE": "true"})
    return {"ok": True}


def _refresh_crew() -> None:
    """Point the CrewAI agents at the newly chosen provider."""
    try:
        from app import crew
        new_llm = llm.crewai_llm()
        crew.llm = new_llm
        for agent in (crew.parser_agent, crew.profiler_agent, crew.critique_agent, crew.recommendation_agent):
            agent.llm = new_llm
    except Exception:
        pass  # the CrewAI endpoint picks it up on the next restart
