import os
import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"
DATA_DIR = BACKEND_DIR / "data"
DEFAULT_SQLITE_URL = f"sqlite:///{(DATA_DIR / 'resume.db').as_posix()}"


def _bootstrap_env_file() -> None:
    """First run: create backend/.env with a random secret key and SQLite, so the
    app starts with zero manual configuration. Everything else is chosen later on
    the /setup page, which edits this same file."""
    if ENV_FILE.exists():
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ENV_FILE.write_text(
        "# Created automatically on first run. Change settings on the /setup page.\n"
        f"SECRET_KEY={secrets.token_hex(32)}\n"
        f"DATABASE_URL={DEFAULT_SQLITE_URL}\n"
        "AI_PROVIDER=ollama\n"
        "SETUP_DONE=false\n",
        encoding="utf-8",
    )


_bootstrap_env_file()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ENV_FILE), extra="ignore")

    DATABASE_URL: str = DEFAULT_SQLITE_URL
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # AI provider: "ollama" (local, private) or a cloud API; see app/llm.py
    AI_PROVIDER: str = "ollama"
    AI_MODEL: str = ""          # empty = the provider's default model
    AI_API_KEY: str = ""
    AI_BASE_URL: str = ""       # only for the "custom" OpenAI-compatible provider
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"  # not "localhost": on Windows that tries IPv6 first, adding ~2 s per call

    SETUP_DONE: bool = False
    DEMO_MODE: bool = False     # public demo: /setup is closed and keys are never shown

    CORS_ORIGINS: list[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()
if not settings.SECRET_KEY:
    # An older .env without a key: never run with an empty JWT secret.
    settings.SECRET_KEY = secrets.token_hex(32)
if not settings.DATABASE_URL.strip():
    settings.DATABASE_URL = DEFAULT_SQLITE_URL


def update_env(values: dict[str, str]) -> None:
    """Set keys in backend/.env (keeping every other line), then reload settings
    in place so the change takes effect without a restart. DATABASE_URL is the
    exception: the database engine is created at startup, so it needs a restart."""
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    pending = {k: str(v).replace("\n", "").replace("\r", "") for k, v in values.items()}
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if key in pending:
            out.append(f"{key}={pending.pop(key)}")
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in pending.items()]
    ENV_FILE.write_text("\n".join(out) + "\n", encoding="utf-8")
    # Some libraries (litellm, pulled in by CrewAI) copy .env into the process
    # environment at import, and environment variables win over the file, so
    # update them too or the old values would stick until a restart.
    for k, v in values.items():
        if k not in ("DATABASE_URL", "SECRET_KEY"):
            os.environ[k] = str(v).replace("\n", "").replace("\r", "")
    reload_settings()


def reload_settings() -> None:
    fresh = Settings()
    for name in Settings.model_fields:
        if name in ("DATABASE_URL", "SECRET_KEY"):
            continue  # fixed for the life of the process
        setattr(settings, name, getattr(fresh, name))
