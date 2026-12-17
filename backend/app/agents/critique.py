import json
import re
import time
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_agent, log_error
from app.constants import LLM_MAX_RETRIES, LLM_RETRY_DELAY, OLLAMA_MODEL, OLLAMA_BASE_URL


# ─── LLM Retry Logic ─────────────────────────────────────────────────────────

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Critique")

# ─── Extract Requirements from JD ─────────────────────────────────────────────

def extract_jd_requirements(job_description: str) -> list:
    if not job_description.strip():
        return []

    # If JD is very short, treat comma/space separated words as requirements directly
    if len(job_description.split()) <= 6:
        return [r.strip() for r in re.split(r'[,;]', job_description) if r.strip()]

    prompt = f"""
Extract the key requirements from this job description.
Return ONLY a JSON array of strings. No explanation, no markdown.
Example: ["Python", "REST APIs", "team leadership", "MySQL"]

Job Description:
{job_description[:2000]}

Return only JSON array:
"""
    try:
        raw = call_llm_with_retry([{"role": "user", "content": prompt}])
    except LLMUnavailable:
        return [r.strip() for r in re.split(r'[,;\n]', job_description) if r.strip()]
    raw = re.sub(r"```json|```", "", raw).strip()
    start = raw.find("[")
    end = raw.rfind("]") + 1
    if start != -1 and end > start:
        raw = raw[start:end]
    try:
        result = json.loads(raw)
        # If LLM returns empty, fall back to splitting the JD directly
        if not result:
            return [r.strip() for r in re.split(r'[,;\n]', job_description) if r.strip()]
        return result
    except json.JSONDecodeError:
        # Fallback — split JD by comma/newline
        return [r.strip() for r in re.split(r'[,;\n]', job_description) if r.strip()]

# Matching and gap priorities: see app/agents/ats.py and gaps_from_match below.

# ─── Generate Suggestions ─────────────────────────────────────────────────────

def generate_suggestions(gaps: dict, job_description: str, parsed_data: dict) -> dict:
    name = parsed_data.get("personal_info", {}).get("name", "The candidate")
    skills = ", ".join(parsed_data.get("skills", [])[:6])
    
    # Detect candidate level for context-aware suggestions
    education = parsed_data.get("education", [])
    is_student = any(
        "present" in str(edu.get("year", "")).lower() or
        "current" in str(edu.get("year", "")).lower()
        for edu in education
    )
    experience_count = len([
        e for e in parsed_data.get("experience", [])
        if e.get("company") and len(e.get("company", "")) > 2
    ])

    if is_student or experience_count == 0:
        level = "fresher/student"
        level_context = "They are a student or fresh graduate so suggestions should focus on projects, certifications, and learning paths rather than work experience."
    elif experience_count < 3:
        level = "mid-level"
        level_context = "They have some experience so suggestions should focus on deepening skills and leadership."
    else:
        level = "senior"
        level_context = "They are experienced so suggestions should focus on advanced skills and architecture."

    suggestions = {}

    for priority, items in gaps.items():
        if not items:
            suggestions[priority] = []
            continue

        requirements_list = "\n".join([
            f"- {item['requirement']} (similarity: {item['similarity']:.2f})"
            for item in items
        ])

        prompt = f"""
You are a professional career coach helping {name} improve their resume.

Candidate Level: {level}
Context: {level_context}
Current Skills: {skills}

They are missing these {priority} priority requirements:
{requirements_list}

Write specific, actionable, level-appropriate suggestions for each gap.
For a {level} candidate:
- Suggest online courses, certifications, or tutorials for skill gaps
- Suggest specific projects they can build to demonstrate the skill
- Be encouraging and realistic about timeline

Return ONLY a JSON array of strings. No markdown, no explanation.
Example: ["Complete the FastAPI official tutorial and build a REST API project to demonstrate backend skills"]

Return only JSON array:
"""
        try:
            raw = call_llm_with_retry([{"role": "user", "content": prompt}])
        except LLMUnavailable:
            suggestions[priority] = [
                f"Show evidence of \"{item['requirement']}\": take a short course or build a small project with it, "
                f"then add it to your resume with a measurable result."
                for item in items
            ]
            continue
        raw = re.sub(r"```json|```", "", raw).strip()
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start != -1 and end > start:
            raw = raw[start:end]
        try:
            suggestions[priority] = json.loads(raw)
        except json.JSONDecodeError:
            suggestions[priority] = [f"Work on improving your {priority} priority skills"]

    return suggestions

# ─── Main Agent Runner ────────────────────────────────────────────────────────

def gaps_from_match(match: dict) -> dict:
    """Priorities from the ATS match, so the gap list and the score never disagree:
    high = a required item that's missing, medium = a required item only partly
    shown (or a missing nice-to-have), low = a nice-to-have only partly shown."""
    gaps = {"high": [], "medium": [], "low": []}
    for item in match["missing"]:
        gaps["medium" if item["optional"] else "high"].append(item)
    for item in match["partial"]:
        gaps["low" if item["optional"] else "medium"].append(item)
    for bucket in gaps.values():
        for item in bucket:
            item["similarity"] = item["coverage"]  # the field the frontend reads
    return gaps


def run_critique_agent(parsed_data: dict, job_description: str) -> dict:
    from app.agents.ats import compute_match, extract_requirements

    log_agent("Critique", "Reading the job description's requirements...")
    requirements = extract_requirements(job_description)
    if not requirements:
        # No bullet list and no known skills in it: let the AI pick them out.
        requirements = [{"text": r, "optional": False} for r in extract_jd_requirements(job_description)]
    log_agent("Critique", f"Found {len(requirements)} requirements")

    match = compute_match(requirements, parsed_data)
    gaps = gaps_from_match(match)
    log_agent("Critique", f"ATS match {match['score']}% - high {len(gaps['high'])}, medium {len(gaps['medium'])}, low {len(gaps['low'])}")

    log_agent("Critique", "Generating suggestions...")
    suggestions = generate_suggestions(gaps, job_description, parsed_data)
    log_agent("Critique", "Done!")
    return {
        "jd_requirements": [r["text"] for r in requirements],
        "match": match,
        "gaps": gaps,
        "suggestions": suggestions,
    }
