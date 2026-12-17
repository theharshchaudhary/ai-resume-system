import json
import re
import time
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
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

# ─── Cosine Similarity ────────────────────────────────────────────────────────

def compute_similarity(requirement: str, candidate_text: str) -> float:
    """Check if requirement keywords exist in candidate text."""
    req_words = set(re.findall(r'[a-zA-Z0-9\+#\.]+', requirement.lower()))
    candidate_lower = candidate_text.lower()
    if not req_words:
        return 0.0
    matches = sum(1 for word in req_words if word in candidate_lower)
    return round(matches / len(req_words), 4)

# ─── Gap Analysis ─────────────────────────────────────────────────────────────

def analyze_gaps(jd_requirements: list, parsed_data: dict) -> dict:
    candidate_skills = " ".join(parsed_data.get("skills", []))
    candidate_experience = " ".join([
        exp.get("description", "") + " " + exp.get("title", "")
        for exp in parsed_data.get("experience", [])
    ])
    candidate_projects = " ".join([
        proj.get("description", "") + " " + proj.get("name", "")
        for proj in parsed_data.get("projects", [])
    ])
    candidate_text = f"{candidate_skills} {candidate_experience} {candidate_projects}"

    gaps = {"high": [], "medium": [], "low": []}
    for i, requirement in enumerate(jd_requirements):
        sim = compute_similarity(requirement, candidate_text)
        if sim >= 0.7:
            # Already covered — not a gap, skip
            continue
        elif sim >= 0.3:
            gaps["medium"].append({"requirement": requirement, "similarity": sim})
        else:
            # Top 5 missing requirements are high priority
            if i < 5:
                gaps["high"].append({"requirement": requirement, "similarity": sim})
            else:
                gaps["medium"].append({"requirement": requirement, "similarity": sim})
    return gaps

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

def run_critique_agent(parsed_data: dict, job_description: str) -> dict:
    log_agent("Critique", "Extracting JD requirements...")
    jd_requirements = extract_jd_requirements(job_description)
    log_agent("Critique", f"Found {len(jd_requirements)} requirements")
    log_agent("Critique", "Analyzing gaps...")
    gaps = analyze_gaps(jd_requirements, parsed_data)
    log_agent("Critique", f"High: {len(gaps['high'])}, Medium: {len(gaps['medium'])}, Low: {len(gaps['low'])}")
    log_agent("Critique", "Generating suggestions...")
    suggestions = generate_suggestions(gaps, job_description, parsed_data)
    log_agent("Critique", "Done!")
    return {"jd_requirements": jd_requirements, "gaps": gaps, "suggestions": suggestions}