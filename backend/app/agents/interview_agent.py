import json
import re
import time
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_agent, log_error
from app.constants import LLM_MAX_RETRIES, LLM_RETRY_DELAY, OLLAMA_MODEL, OLLAMA_BASE_URL
from app.agents.profiler import detect_candidate_level


# ─── LLM Retry Logic ─────────────────────────────────────────────────────────

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Interview")

def _extract_json_array(raw: str) -> list:
    raw = re.sub(r"```json|```", "", raw).strip()
    start = raw.find("[")
    end = raw.rfind("]") + 1
    if start != -1 and end > start:
        raw = raw[start:end]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return []

def _normalize_questions(items: list) -> list:
    """The LLM doesn't always keep "key_points" as a plain string (sometimes a list
    of bullet fragments) — flatten it so every item has a consistent shape."""
    normalized = []
    for item in items:
        if not isinstance(item, dict) or not item.get("question"):
            continue
        key_points = item.get("key_points", "")
        if isinstance(key_points, list):
            key_points = ", ".join(str(p) for p in key_points)
        normalized.append({"question": str(item["question"]), "key_points": str(key_points)})
    return normalized

def _generate_with_retry(prompt: str, fallback: list) -> list:
    """The LLM occasionally wraps its JSON in stray prose that fails to parse. One
    retry with a stricter nudge recovers most of those; a deterministic fallback
    guarantees this never surfaces as an empty list during a live demo."""
    try:
        raw = call_llm_with_retry([{"role": "user", "content": prompt}])
    except LLMUnavailable:
        return fallback
    parsed = _normalize_questions(_extract_json_array(raw))
    if parsed:
        return parsed

    try:
        raw = call_llm_with_retry([{"role": "user", "content": prompt + "\n\nReturn ONLY the JSON array. No other text."}])
    except LLMUnavailable:
        return fallback
    parsed = _normalize_questions(_extract_json_array(raw))
    return parsed if parsed else fallback

def _fallback_technical_questions(parsed_data: dict) -> list:
    fallback = []
    for skill in parsed_data.get("skills", [])[:4]:
        fallback.append({
            "question": f"Describe a real problem you solved using {skill}.",
            "key_points": f"Look for concrete usage of {skill}, not just a definition — what was built and what tradeoffs were made."
        })
    for project in [p.get("name") for p in parsed_data.get("projects", []) if p.get("name")][:2]:
        fallback.append({
            "question": f"Walk me through the architecture and the biggest challenge in {project}.",
            "key_points": "Look for design reasoning and tradeoffs, not just a feature list."
        })
    return fallback or [{
        "question": "Walk me through your most technically challenging project.",
        "key_points": "Look for depth on design decisions and tradeoffs, not just what was built."
    }]

_FALLBACK_BEHAVIORAL_QUESTIONS = [
    {"question": "Tell me about a time you had to learn something new quickly to finish a project.", "key_points": "Look for a clear situation, the action taken, and a measurable result."},
    {"question": "Describe a conflict you had with a teammate and how you resolved it.", "key_points": "Look for ownership, communication, and a concrete resolution."},
    {"question": "Tell me about a time you missed a deadline or made a mistake. What did you do next?", "key_points": "Look for accountability and what changed afterward."},
    {"question": "Describe a situation where you had to convince others to adopt your idea.", "key_points": "Look for the persuasion approach and the outcome."},
    {"question": "Tell me about a time you took initiative without being asked.", "key_points": "Look for proactivity and real impact."},
]

# ─── Technical Questions ──────────────────────────────────────────────────────

def generate_technical_questions(parsed_data: dict, job_description: str, level: str) -> list:
    skills = ", ".join(parsed_data.get("skills", [])[:10])
    projects = "; ".join([p.get("name", "") for p in parsed_data.get("projects", []) if p.get("name")][:5])
    jd_context = f"\nTarget role/JD excerpt: {job_description[:500]}" if job_description.strip() else ""

    prompt = f"""
You are a technical interviewer preparing questions for a {level}-level candidate.

Candidate skills: {skills}
Candidate projects: {projects}{jd_context}

Generate 6 technical interview questions specific to this candidate's actual skills and projects
(not generic textbook questions). For each question include a short "key_points" hint (1-2 sentences)
on what a strong answer should cover.

Return ONLY a JSON array of objects with keys "question" and "key_points". No markdown, no explanation.
Example: [{{"question": "Walk me through how you designed the database schema for your project", "key_points": "Look for normalization reasoning, indexing choices, and tradeoffs discussed."}}]

Return only JSON array:
"""
    return _generate_with_retry(prompt, _fallback_technical_questions(parsed_data))

# ─── Behavioral Questions ─────────────────────────────────────────────────────

def generate_behavioral_questions(parsed_data: dict, profile: dict, level: str) -> list:
    name = parsed_data.get("personal_info", {}).get("name", "the candidate")
    scores = profile.get("scores", {})
    trait_scores = {k: v for k, v in scores.items() if k not in ("composite", "candidate_level")}
    weakest_trait = min(trait_scores, key=trait_scores.get) if trait_scores else None

    prompt = f"""
You are a behavioral interviewer preparing questions for {name}, a {level}-level candidate.
Their weakest trait signal from resume analysis is: {weakest_trait or "not available"}.

Generate 5 behavioral interview questions (STAR-format friendly) that let this candidate
demonstrate strengths and gently probe on {weakest_trait or "general soft skills"}.
For each, include a short "key_points" hint on what a strong STAR-format answer should include.

Return ONLY a JSON array of objects with keys "question" and "key_points". No markdown, no explanation.

Return only JSON array:
"""
    return _generate_with_retry(prompt, _FALLBACK_BEHAVIORAL_QUESTIONS)

# ─── Main Agent Runner ────────────────────────────────────────────────────────

def run_interview_prep_agent(parsed_data: dict, profile: dict, job_description: str = "") -> dict:
    level = detect_candidate_level(parsed_data)
    log_agent("InterviewPrep", f"Generating questions for level={level}")
    technical = generate_technical_questions(parsed_data, job_description, level)
    behavioral = generate_behavioral_questions(parsed_data, profile, level)
    log_agent("InterviewPrep", f"Generated {len(technical)} technical, {len(behavioral)} behavioral questions")
    return {
        "candidate_level": level,
        "technical": technical,
        "behavioral": behavioral
    }
