from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User
from app.utils.auth import hash_password, verify_password
from app.services.token_service import issue_token_pair
from app.services.audit_service import record_event
from app.constants import MAX_LOGIN_ATTEMPTS, LOGIN_LOCKOUT_MINUTES

# Fixed decoy hash so a lookup for a nonexistent email still pays the same
# bcrypt cost as a real one — otherwise the missing-user branch returns near
# instantly and an attacker can use response time to enumerate registered emails.
_DUMMY_HASH = hash_password("dummy-password-for-timing-safety")

INVALID_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid email or password"
)

def register_user(full_name: str, email: str, password: str, db: Session) -> dict:
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Validate password length
    if len(password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters"
        )

    # Create user
    new_user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    record_event(db, "register", user_id=new_user.id)

    return {
        "message": "User registered successfully",
        "user_id": new_user.id
    }

def login_user(email: str, password: str, db: Session) -> dict:
    user = db.query(User).filter(User.email == email).first()

    if not user:
        # Pay the same bcrypt cost a real user lookup would, so response
        # timing can't be used to enumerate which emails are registered.
        verify_password(password, _DUMMY_HASH)
        raise INVALID_CREDENTIALS_ERROR

    if user.locked_until and user.locked_until > datetime.utcnow():
        # Deliberately the same generic message as a wrong password — don't
        # reveal that this specific account is the one being locked out.
        raise INVALID_CREDENTIALS_ERROR

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
        db.commit()
        record_event(db, "login_failed", user_id=user.id, description=f"Failed login for {email}")
        raise INVALID_CREDENTIALS_ERROR

    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
    record_event(db, "login_success", user_id=user.id)

    tokens = issue_token_pair(user, db)

    return {
        **tokens,
        "user_id": user.id,
        "full_name": user.full_name
    }

