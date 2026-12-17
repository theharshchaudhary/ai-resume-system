from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from fastapi.responses import JSONResponse
from app.constants import RATE_LIMIT_GUEST, RATE_LIMIT_AUTH, RATE_LIMIT_UPLOAD, RATE_LIMIT_AGENT

limiter = Limiter(key_func=get_remote_address)

async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "message": f"Too many requests. Please slow down.",
            "retry_after": "60 seconds"
        }
    )