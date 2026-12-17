"""Pydantic response models used to document the API and validate outgoing shapes.

Only applied to endpoints with a small, fixed, fully-known response shape (auth,
profile, health, resume listing). The agent-driven endpoints (parsed resume data,
critique, recommendations, chat) return deeply nested, LLM-dependent structures —
those are documented with `summary`/`description` only, deliberately without a
strict `response_model`, so a shape a schema doesn't anticipate can never be
silently filtered out of a real response.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class RegisterResponse(BaseModel):
    message: str
    user_id: int

class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

class LoginResponse(TokenPairResponse):
    user_id: int
    full_name: str

class MessageResponse(BaseModel):
    message: str

class ProfileResponse(BaseModel):
    id: int
    full_name: str
    email: str
    bio: Optional[str] = None
    target_job: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    profile_picture: Optional[str] = None
    created_at: Optional[datetime] = None

class ProfileUpdatedResponse(BaseModel):
    message: str
    profile: dict

class ProfilePictureResponse(BaseModel):
    message: str
    profile_picture: str

class MyResumeItem(BaseModel):
    id: int
    result_id: Optional[int] = None
    file_path: str
    uploaded_at: Optional[datetime] = None

class MyResumesResponse(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int
    resumes: list[MyResumeItem]

class HealthResponse(BaseModel):
    status: str
    database: str
    ollama: str
    storage: str
    version: str
