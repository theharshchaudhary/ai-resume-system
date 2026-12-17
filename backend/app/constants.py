# ─── Application Constants ────────────────────────────────────────────────────

APP_NAME = "AI Resume Analysis System"
APP_VERSION = "1.0.0"
API_V1_PREFIX = "/api/v1"

# ─── File Upload Constants ────────────────────────────────────────────────────

MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = [".pdf", ".docx"]  # checked in app/utils/files.py
ALLOWED_MIME_TYPES = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
UPLOAD_DIR = "uploads"
PROFILE_PICTURE_DIR = "uploads/profiles"

# ─── Auth Constants ───────────────────────────────────────────────────────────

MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_LENGTH = 72
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7
MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_MINUTES = 15

# ─── Agent Constants ──────────────────────────────────────────────────────────

OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "llama3.2"
LLM_MAX_RETRIES = 3
LLM_RETRY_DELAY = 2
AGENT_TIMEOUT_SECONDS = 120
MAX_RESUME_TEXT_LENGTH = 3000

# ─── Profiler Constants ───────────────────────────────────────────────────────

LEADERSHIP_WEIGHT_VERBS = 0.40
LEADERSHIP_WEIGHT_TEAM = 0.35
LEADERSHIP_WEIGHT_CROSS = 0.25

PROBLEM_SOLVING_WEIGHT_VERBS = 0.45
PROBLEM_SOLVING_WEIGHT_QUANTIFIED = 0.55

COMMUNICATION_WEIGHT_VERBS = 0.40
COMMUNICATION_WEIGHT_PUBLICATIONS = 0.60

ADAPTABILITY_WEIGHT_TECH = 0.50
ADAPTABILITY_WEIGHT_DOMAIN = 0.50

TECHNICAL_DEPTH_WEIGHT_SKILLS = 0.45
TECHNICAL_DEPTH_WEIGHT_PROJECTS = 0.55

# Normalization caps — how many keyword/count hits earn a *full* sub-score.
# Originally 10 across the board, which assumed far denser keyword usage than a
# real 1-2 page resume typically has. Recalibrated against realistic resume
# density (fewer, more natural mentions rather than heavy keyword-stuffing).
MAX_SIGNAL_COUNT = 6
# Leadership language ("spearheaded", "delegated", "cross-functional") is
# inherently rarer in a resume than general action verbs, so it gets its own,
# lower cap rather than riding the shared one — otherwise it's structurally
# impossible for most candidates to score above "low" on Leadership.
LEADERSHIP_SIGNAL_CAP = 4
# Applied only if the candidate has at least one project or experience entry —
# a resume with genuinely nothing to show still scores a true 0. Otherwise, a
# literal 0/100 overstates the confidence of a keyword heuristic: it reads as
# "zero leadership ability" when it really means "no explicit leadership
# language detected," which is common and not a fair thing to zero out.
LEADERSHIP_FLOOR = 10
MAX_TECH_COUNT = 10
MAX_SKILLS_COUNT = 16
MAX_PROJECTS_COUNT = 6

# ─── Recommendation Constants ─────────────────────────────────────────────────

RECOMMENDATION_ALPHA = 0.70
RECOMMENDATION_BETA = 0.30
TOP_K_RECOMMENDATIONS = 5

# ─── Rate Limiting Constants ──────────────────────────────────────────────────

RATE_LIMIT_GUEST = "5/minute"
RATE_LIMIT_AUTH = "30/minute"
RATE_LIMIT_UPLOAD = "10/minute"
RATE_LIMIT_AGENT = "5/minute"

# ─── Pagination Constants ─────────────────────────────────────────────────────

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50

# ─── Cache Constants ──────────────────────────────────────────────────────────

CACHE_TTL_SECONDS = 300