from typing import Optional
from sqlalchemy.orm import Session
from app.models.audit import AuditLog
from app.utils.logger import log_error

def record_event(db: Session, event_type: str, user_id: Optional[int] = None, description: Optional[str] = None) -> None:
    """Best-effort audit write — a logging failure must never break the request
    it's recording, so any error here is swallowed (after being logged)."""
    try:
        db.add(AuditLog(user_id=user_id, event_type=event_type, description=description))
        db.commit()
    except Exception as e:
        db.rollback()
        log_error(f"Audit log write failed for event '{event_type}'", e)
