from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.database import get_db
from app.services.auth_service import register_user, login_user
from app.services.token_service import rotate_refresh_token, revoke_refresh_token
from app.services.audit_service import record_event
from app.utils.auth import verify_token, verify_refresh_token
from app.models.user import User
from app.utils.files import sanitize_filename
from app.constants import MAX_FILE_SIZE_BYTES, RATE_LIMIT_AUTH
from app.middleware.rate_limit import limiter
from app.schemas import (
    RegisterResponse, LoginResponse, TokenPairResponse, MessageResponse,
    ProfileResponse, ProfileUpdatedResponse, ProfilePictureResponse
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os
from app.utils.files import sniff_mime

router = APIRouter(prefix="/auth", tags=["Authentication"])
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

class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None
    target_job: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None

@router.post("/register", response_model=RegisterResponse, summary="Register a new account")
@limiter.limit(RATE_LIMIT_AUTH)
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    """Creates a new user with a bcrypt-hashed password. Email must be unique."""
    return register_user(payload.full_name, payload.email, payload.password, db)

@router.post("/login", response_model=LoginResponse, summary="Log in and obtain a token pair")
@limiter.limit(RATE_LIMIT_AUTH)
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    """Returns an access/refresh token pair. Locks the account for a cooldown
    period after repeated failed attempts."""
    return login_user(payload.email, payload.password, db)

@router.get("/profile", response_model=ProfileResponse, summary="Get the current user's profile")
def get_profile(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == int(current_user["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "bio": user.bio,
        "target_job": user.target_job,
        "location": user.location,
        "linkedin_url": user.linkedin_url,
        "github_url": user.github_url,
        "profile_picture": user.profile_picture,
        "created_at": user.created_at
    }

@router.put("/profile", response_model=ProfileUpdatedResponse, summary="Update the current user's profile")
def update_profile(
    request: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    user = db.query(User).filter(User.id == int(current_user["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if request.full_name: user.full_name = request.full_name
    if request.bio: user.bio = request.bio
    if request.target_job: user.target_job = request.target_job
    if request.location: user.location = request.location
    if request.linkedin_url: user.linkedin_url = request.linkedin_url
    if request.github_url: user.github_url = request.github_url

    db.commit()
    db.refresh(user)

    return {
    "message": "Profile updated successfully",
    "profile": {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "bio": user.bio,
        "target_job": user.target_job,
        "location": user.location,
        "linkedin_url": user.linkedin_url,
        "github_url": user.github_url,
        "profile_picture": user.profile_picture,
        "created_at": user.created_at,
        "updated_at": user.updated_at
    }
}

@router.post("/profile/picture", response_model=ProfilePictureResponse, summary="Upload a profile picture")
async def upload_profile_picture(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    # Look up the user before touching disk — a stale/invalid token shouldn't
    # be able to leave an orphaned file behind.
    user = db.query(User).filter(User.id == int(current_user["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    contents = await file.read()

    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds {MAX_FILE_SIZE_BYTES // (1024*1024)}MB limit"
        )

    # Validate actual file bytes, not the client-supplied (spoofable) Content-Type header
    mime_type = sniff_mime(contents)
    if mime_type not in ("image/jpeg", "image/png"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid image type: {mime_type}. Only JPEG and PNG allowed."
        )

    # Save picture
    upload_dir = "uploads/profiles"
    os.makedirs(upload_dir, exist_ok=True)
    safe_filename = sanitize_filename(file.filename)
    file_path = f"{upload_dir}/{current_user['sub']}_{safe_filename}"

    with open(file_path, "wb") as buffer:
        buffer.write(contents)

    # Update DB
    user.profile_picture = file_path
    db.commit()

    return {
        "message": "Profile picture uploaded successfully",
        "profile_picture": file_path
    }

class RefreshRequest(BaseModel):
    refresh_token: str

@router.post("/refresh", response_model=TokenPairResponse, summary="Rotate a refresh token for a new token pair")
def refresh_token(request: RefreshRequest, db: Session = Depends(get_db)):
    """The refresh token is single-use: this revokes it and issues a fresh pair."""
    return rotate_refresh_token(request.refresh_token, db)

@router.post("/logout", response_model=MessageResponse, summary="Revoke a refresh token")
def logout(request: RefreshRequest, db: Session = Depends(get_db)):
    payload = verify_refresh_token(request.refresh_token)
    revoke_refresh_token(request.refresh_token, db)
    if payload:
        record_event(db, "logout", user_id=int(payload["sub"]))
    return {"message": "Logged out successfully"}