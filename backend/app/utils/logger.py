import logging
import os
from datetime import datetime

# Create logs directory
os.makedirs("logs", exist_ok=True)

# Configure logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        # Log to file
        logging.FileHandler(f"logs/app_{datetime.now().strftime('%Y%m%d')}.log"),
        # Log to console
        logging.StreamHandler()
    ]
)

# Libraries that log every HTTP request (the health check polls Ollama) would
# flood the START window; keep their warnings and errors only.
for noisy in ("httpx", "httpcore", "LiteLLM", "crewai_core.settings", "chromadb", "watchfiles.main"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

logger = logging.getLogger("ai_resume_system")

def log_info(message: str):
    logger.info(message)

def log_error(message: str, error: Exception = None):
    if error:
        logger.error(f"{message} — Error: {str(error)}")
    else:
        logger.error(message)

def log_warning(message: str):
    logger.warning(message)

def log_agent(agent_name: str, message: str):
    logger.info(f"[{agent_name}] {message}")