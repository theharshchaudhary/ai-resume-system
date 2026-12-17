from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from app.database import get_db
from app.utils.auth import verify_token
from app.services.resume_service import get_parsed_data, get_owned_result, get_resume_by_id
from app.services.audit_service import record_event
from app.middleware.rate_limit import limiter
from app.constants import (
    OLLAMA_BASE_URL, OLLAMA_MODEL, LLM_MAX_RETRIES,
    LLM_RETRY_DELAY, RATE_LIMIT_AUTH, RATE_LIMIT_GUEST
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_error
import json
import time

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])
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

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Chatbot")


AI_OFFLINE_REPLY = (
    "The AI career coach can't reach its AI model right now. If you run this project "
    "yourself, open /setup to start Ollama or add an API key. Your scores, critique "
    "and job matches above still work without it."
)


def coach_reply(messages: list) -> str:
    try:
        return call_llm_with_retry(messages)
    except LLMUnavailable:
        return AI_OFFLINE_REPLY

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    result_id: int
    message: str
    history: Optional[List[ChatMessage]] = []

class GuestChatRequest(BaseModel):
    message: str

@router.post("/chat", summary="Ask the AI career coach about an analysed resume")
@limiter.limit(RATE_LIMIT_AUTH)
def chat(
    request: Request,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Grounded in the caller's own scores/critique — only operates on result_ids
    they own."""
    result = get_owned_result(chat_request.result_id, int(current_user["sub"]), db)
    resume = get_resume_by_id(result.resume_id, db)
    parsed_data = get_parsed_data(resume)

    name = parsed_data.get("personal_info", {}).get("name", "the candidate")
    skills = ", ".join(parsed_data.get("skills", []))
    projects = ", ".join([p.get("name", "") for p in parsed_data.get("projects", [])])
    critique_high = json.loads(result.critique_high) if result.critique_high else []
    critique_medium = json.loads(result.critique_medium) if result.critique_medium else []

    system_prompt = f"""
You are an expert AI career coach helping {name} improve their resume and career prospects.

TRAIT SCORES (out of 100):
- Leadership: {result.leadership_score}
- Problem Solving: {result.problem_solving_score}
- Communication: {result.communication_score}
- Adaptability: {result.adaptability_score}
- Technical Depth: {result.technical_depth_score}
- Overall ATS Score: {result.composite_score}

SKILLS: {skills}
PROJECTS: {projects}

HIGH PRIORITY IMPROVEMENTS:
{chr(10).join(critique_high[:3]) if critique_high else "No critique run yet"}

BEHAVIORAL SUMMARY:
{result.behavioral_summary}

Answer questions about their resume, scores, and career advice.
Be specific, encouraging, and actionable. Keep responses concise — 3-4 sentences max.
"""

    messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_request.history[-6:]:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": chat_request.message})

    bot_response = coach_reply(messages)
    record_event(db, "chatbot_message", user_id=int(current_user["sub"]), description=f"result_id={chat_request.result_id}")

    return {
        "message": bot_response,
        "context": {
            "name": name,
            "ats_score": result.composite_score
        }
    }

@router.post("/guest/chat", summary="Ask the AI career coach without an account")
@limiter.limit(RATE_LIMIT_GUEST)
def guest_chat(request: Request, payload: GuestChatRequest):
    """Generic career advice only — no resume context, since guest analyses aren't saved."""
    messages = [
        {
            "role": "system",
            "content": """You are an AI career coach.
            Help users with general resume advice and career guidance.
            Encourage them to sign up to get personalized analysis.
            Keep responses concise — 3-4 sentences."""
        },
        {"role": "user", "content": payload.message}
    ]
    return {
        "message": coach_reply(messages),
        "note": "Sign up for personalized resume analysis and career coaching!"
    }