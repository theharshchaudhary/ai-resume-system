from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User
from app.models.token import RefreshToken
from app.utils.auth import create_access_token, create_refresh_token, verify_refresh_token

INVALID_REFRESH_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired refresh token"
)

def _issue(user: User, db: Session) -> tuple[dict, str]:
    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    refresh_token, jti, expires_at = create_refresh_token(data={"sub": str(user.id), "email": user.email})

    db.add(RefreshToken(jti=jti, user_id=user.id, expires_at=expires_at))
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }, jti

def issue_token_pair(user: User, db: Session) -> dict:
    pair, _jti = _issue(user, db)
    return pair

def rotate_refresh_token(refresh_token: str, db: Session) -> dict:
    payload = verify_refresh_token(refresh_token)
    if not payload:
        raise INVALID_REFRESH_ERROR

    record = db.query(RefreshToken).filter(RefreshToken.jti == payload.get("jti")).first()
    if not record or record.revoked_at is not None or record.expires_at < datetime.utcnow():
        raise INVALID_REFRESH_ERROR

    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user:
        raise INVALID_REFRESH_ERROR

    new_pair, new_jti = _issue(user, db)
    record.revoked_at = datetime.utcnow()
    record.replaced_by_jti = new_jti
    db.commit()

    return new_pair

def revoke_refresh_token(refresh_token: str, db: Session) -> bool:
    payload = verify_refresh_token(refresh_token)
    if not payload:
        return False

    record = db.query(RefreshToken).filter(RefreshToken.jti == payload.get("jti")).first()
    if not record or record.revoked_at is not None:
        return False

    record.revoked_at = datetime.utcnow()
    db.commit()
    return True
