from app.utils.logger import log_agent, log_error
from app.constants import (
    OLLAMA_BASE_URL, OLLAMA_MODEL, LLM_MAX_RETRIES, LLM_RETRY_DELAY,
    LEADERSHIP_WEIGHT_VERBS, LEADERSHIP_WEIGHT_TEAM, LEADERSHIP_WEIGHT_CROSS,
    PROBLEM_SOLVING_WEIGHT_VERBS, PROBLEM_SOLVING_WEIGHT_QUANTIFIED,
    COMMUNICATION_WEIGHT_VERBS, COMMUNICATION_WEIGHT_PUBLICATIONS,
    ADAPTABILITY_WEIGHT_TECH, ADAPTABILITY_WEIGHT_DOMAIN,
    TECHNICAL_DEPTH_WEIGHT_SKILLS, TECHNICAL_DEPTH_WEIGHT_PROJECTS,
    MAX_SIGNAL_COUNT, LEADERSHIP_SIGNAL_CAP, LEADERSHIP_FLOOR,
    MAX_TECH_COUNT, MAX_SKILLS_COUNT, MAX_PROJECTS_COUNT
)
import re
import time
from app.llm import LLMUnavailable, chat as llm_chat
import json


# ─── LLM (narrative only) ─────────────────────────────────────────────────────

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Profiler")

# ─── Signal Lexicons ──────────────────────────────────────────────────────────

LEADERSHIP_VERBS = [
    "led", "managed", "coordinated", "directed", "mentored",
    "supervised", "headed", "oversaw", "organized", "delegated",
    "spearheaded", "championed", "pioneered", "established",
    "founded", "initiated", "launched", "drove",
    # Noun/title/gerund forms of the verbs above — an evaluation (see
    # README's Evaluation Metrics) found real leadership language like
    # "Lead Coordinator", "IT Officer", "mentoring junior developers" was
    # scoring near-zero because the lexicon only recognized past-tense verbs,
    # not how people actually title themselves or describe ongoing work.
    "lead", "leading", "leader", "manager", "managing",
    "coordinator", "coordinating", "director", "directing",
    "mentor", "mentoring", "supervisor", "supervising",
    "head", "organizer", "organizing", "founder", "founding",
    "officer", "president", "captain"
]
TEAM_KEYWORDS = [
    "team of", "member team", "person team",
    "engineers", "developers", "colleagues", "members",
    # Growing/managing an audience is a real leadership signal too —
    # not every candidate's leadership shows up as formal team management.
    "community", "subscribers", "followers", "audience"
]
CROSS_KEYWORDS = [
    "stakeholder", "cross-functional", "cross functional",
    # A candidate who explicitly labels a resume section "Leadership" (or
    # calls themselves a content creator/founder) is self-reporting the
    # trait directly — worth a modest signal alongside the inferred ones.
    "leadership", "content creator"
]

PROBLEM_SOLVING_VERBS = [
    "optimized", "debugged", "resolved", "redesigned", "architected",
    "improved", "fixed", "diagnosed", "engineered", "automated",
    "streamlined", "refactored", "migrated", "implemented",
    "built", "developed", "created", "designed", "integrated", "deployed"
]
QUANTIFIED_PATTERNS = [
    "%", "percent", "increased", "decreased", "reduced",
    "users", "clients", "times faster", "performance", "efficiency"
]

COMMUNICATION_VERBS = [
    "presented", "documented", "reported", "collaborated", "communicated",
    "wrote", "drafted", "facilitated", "published", "authored",
    "contributed", "demonstrated", "explained", "guided", "trained",
    "reviewed", "team", "teamwork", "cross-functional", "stakeholder", "client",
    # Gerund/noun forms — same rationale as LEADERSHIP_VERBS above.
    "presenting", "presenter", "collaborating", "collaboration",
    "communicating", "writing", "writer", "drafting", "facilitating",
    "facilitator", "publishing", "authoring", "contributing",
    "explaining", "training", "trainer", "reviewing", "coordinating",
    "coordinator"
]
PUBLICATION_KEYWORDS = [
    "published", "article", "blog", "authored",
    "paper", "documentation", "medium", "hashnode", "youtube",
    # Teaching/explaining technical concepts publicly is communication
    # evidence even when it's not a formal "publication".
    "tutorial", "content creator", "channel"
]

ADAPTABILITY_KEYWORDS = [
    "cross-functional", "diverse", "multiple", "various",
    "adapt", "flexible", "versatile", "full stack",
    "fullstack", "full-stack", "multi", "variety"
]

# ─── Scoring Helpers ──────────────────────────────────────────────────────────

def _count(text: str, keywords: list) -> int:
    """Count how many distinct keywords appear in text.

    Word-boundary matching for alphanumeric keywords — plain substring
    matching let short verbs like "led" match inside unrelated words
    ("handled", "scheduled", "traveled", "compiled"), inflating scores on
    almost any resume. Symbol keywords (e.g. "%") fall back to substring
    matching since \\b doesn't work around non-word characters.
    """
    t = text.lower()
    count = 0
    for kw in keywords:
        if kw and kw[0].isalnum() and kw[-1].isalnum():
            if re.search(r'\b' + re.escape(kw) + r'\b', t):
                count += 1
        elif kw in t:
            count += 1
    return count

def _norm(count: int, cap: int) -> float:
    """Normalize count to [0.0, 1.0]."""
    return min(count / cap, 1.0)

def _to_int(val: float) -> int:
    """Round float score to integer. All public scores are integers."""
    return int(round(val))

def _get_text(parsed: dict) -> str:
    # Scoring reads raw_description (the rule-extracted bullet/line text)
    # instead of description (the LLM-polished rewrite used for display)
    # whenever it's available. The LLM rewrite isn't word-for-word
    # reproducible between runs, so scoring from it meant the same resume
    # could score differently on repeat uploads — raw_description is stable.
    # Falls back to description only when nothing raw was captured (e.g. a
    # single-line, no-bullet entry the rule-based extractor couldn't split).
    parts = []
    for exp in parsed.get("experience", []):
        for f in ["title", "company"]:
            v = exp.get(f, "")
            if v:
                parts.append(v)
        desc = exp.get("raw_description") or exp.get("description", "")
        if desc:
            parts.append(desc)
    for proj in parsed.get("projects", []):
        v = proj.get("name", "")
        if v:
            parts.append(v)
        desc = proj.get("raw_description") or proj.get("description", "")
        if desc:
            parts.append(desc)
        techs = proj.get("technologies", [])
        if techs:
            parts.append(" ".join(str(t) for t in techs if t))
    skills = [s for s in parsed.get("skills", []) if s]
    if skills:
        parts.append(" ".join(skills))
    for cert in parsed.get("certifications", []):
        v = cert.get("name", "")
        if v:
            parts.append(v)
    for edu in parsed.get("education", []):
        for f in ["degree", "institution"]:
            v = edu.get(f, "")
            if v:
                parts.append(v)
    leadership_text = parsed.get("leadership_text", "")
    if leadership_text:
        parts.append(leadership_text)
    return " ".join(parts)

# ─── Candidate Level ──────────────────────────────────────────────────────────

_EXP_NOISE = {"project", "system", "platform", "app", "restaurant", "shop"}

def detect_candidate_level(parsed: dict) -> str:
    real_exp = [
        e for e in parsed.get("experience", [])
        if e.get("company") and
        not any(kw in e["company"].lower() for kw in _EXP_NOISE)
    ]
    is_student = any(
        "present" in str(edu.get("year", "")).lower() or
        "current" in str(edu.get("year", "")).lower()
        for edu in parsed.get("education", [])
    )
    n = len(real_exp)
    # FIX: real experience overrides student status
    if n >= 3:
        return "senior"
    if n >= 1:
        return "mid"
    if is_student:
        return "fresher"
    return "fresher"

_MULTIPLIERS = {"fresher": 1.5, "mid": 1.2, "senior": 1.0}

# ─── Deterministic Scoring ────────────────────────────────────────────────────
#
# Formula per dimension:
#   raw  = weighted_sum(normalized_signals) * 100     — float [0, 100]
#   adj  = clamp(raw * level_multiplier, 0, 100)      — float
#   score = round(adj) to int                          — int [0, 100]
#
# Composite = round(mean of 5 integer scores)
# Same input → identical output every run. No randomness.

def compute_scores(parsed: dict) -> dict:
    text = _get_text(parsed)
    level = detect_candidate_level(parsed)
    mult = _MULTIPLIERS[level]

    skills_count = len(parsed.get("skills", []))
    projects_count = len(parsed.get("projects", []))

    all_techs: set = set()
    for proj in parsed.get("projects", []):
        for t in proj.get("technologies", []):
            if t:
                all_techs.add(t.lower())
    for s in parsed.get("skills", []):
        if s:
            all_techs.add(s.lower())
    unique_techs = len(all_techs)

    pi = parsed.get("personal_info", {})
    has_linkedin = bool(pi.get("linkedin", ""))
    has_github = bool(pi.get("github", ""))

    # ── Leadership ────────────────────────────────────────────────────────────
    wv, wt, wc = LEADERSHIP_WEIGHT_VERBS, LEADERSHIP_WEIGHT_TEAM, LEADERSHIP_WEIGHT_CROSS
    raw_lead = (
        _norm(_count(text, LEADERSHIP_VERBS), LEADERSHIP_SIGNAL_CAP) * wv +
        _norm(_count(text, TEAM_KEYWORDS),    LEADERSHIP_SIGNAL_CAP) * wt +
        _norm(_count(text, CROSS_KEYWORDS),   LEADERSHIP_SIGNAL_CAP) * wc
    ) / (wv + wt + wc) * 100
    leadership = _to_int(min(raw_lead * mult, 100))
    has_any_work = bool(parsed.get("projects")) or bool(parsed.get("experience"))
    if has_any_work and leadership < LEADERSHIP_FLOOR:
        leadership = LEADERSHIP_FLOOR

    # ── Problem Solving ───────────────────────────────────────────────────────
    wv, wq = PROBLEM_SOLVING_WEIGHT_VERBS, PROBLEM_SOLVING_WEIGHT_QUANTIFIED
    raw_ps = (
        _norm(_count(text, PROBLEM_SOLVING_VERBS), MAX_SIGNAL_COUNT) * wv +
        _norm(_count(text, QUANTIFIED_PATTERNS),   MAX_SIGNAL_COUNT) * wq
    ) / (wv + wq) * 100
    problem_solving = _to_int(min(raw_ps * mult, 100))

    # ── Communication ─────────────────────────────────────────────────────────
    wv, wp = COMMUNICATION_WEIGHT_VERBS, COMMUNICATION_WEIGHT_PUBLICATIONS
    profile_bonus = (15 if has_linkedin else 0) + (15 if has_github else 0)  # integer points
    raw_comm = (
        _norm(_count(text, COMMUNICATION_VERBS),    MAX_SIGNAL_COUNT) * wv +
        _norm(_count(text, PUBLICATION_KEYWORDS),   MAX_SIGNAL_COUNT) * wp
    ) / (wv + wp) * 100
    communication = _to_int(min(raw_comm * mult + profile_bonus, 100))

    # ── Adaptability ──────────────────────────────────────────────────────────
    wt, wd = ADAPTABILITY_WEIGHT_TECH, ADAPTABILITY_WEIGHT_DOMAIN
    raw_adapt = (
        _norm(unique_techs,                           MAX_TECH_COUNT)    * wt +
        _norm(_count(text, ADAPTABILITY_KEYWORDS),    MAX_SIGNAL_COUNT)  * wd
    ) / (wt + wd) * 100
    adaptability = _to_int(min(raw_adapt * mult, 100))

    # ── Technical Depth ───────────────────────────────────────────────────────
    # No level multiplier here, unlike the other four traits: skill/project
    # *breadth* isn't something freshers are structurally disadvantaged at
    # (a self-taught student can list as many skills/projects as a senior
    # with a couple of work entries) — applying the 1.5x fresher boost on
    # top of an already-generous normalization cap meant almost any
    # reasonably filled-out fresher resume saturated to a flat, not-credible
    # 100.
    ws, wp2 = TECHNICAL_DEPTH_WEIGHT_SKILLS, TECHNICAL_DEPTH_WEIGHT_PROJECTS
    raw_tech = (
        _norm(skills_count,   MAX_SKILLS_COUNT)   * ws +
        _norm(projects_count, MAX_PROJECTS_COUNT) * wp2
    ) / (ws + wp2) * 100
    technical_depth = _to_int(min(raw_tech, 100))

    # ── Composite ─────────────────────────────────────────────────────────────
    composite = _to_int(
        (leadership + problem_solving + communication + adaptability + technical_depth) / 5
    )

    return {
        "leadership":      leadership,
        "problem_solving": problem_solving,
        "communication":   communication,
        "adaptability":    adaptability,
        "technical_depth": technical_depth,
        "composite":       composite,
        "candidate_level": level,
        # Internal breakdown — stripped before API response
        "_breakdown": {
            "skills_count":   skills_count,
            "projects_count": projects_count,
            "unique_techs":   unique_techs,
            "has_linkedin":   has_linkedin,
            "has_github":     has_github,
            "level_multiplier": mult,
        }
    }

# ─── Narrative (LLM, fact-constrained) ───────────────────────────────────────
#
# LLM is kept ONLY for narrative prose.
# The prompt supplies all facts as a structured block.
# The LLM is explicitly forbidden from inferring anything not in the block.

def _score_band(score: int) -> str:
    if score >= 75:
        return "high"
    if score >= 45:
        return "moderate"
    if score >= 20:
        return "low"
    return "minimal"

def generate_narrative(parsed: dict, scores: dict) -> str:
    name        = parsed.get("personal_info", {}).get("name") or "The candidate"
    level       = scores.get("candidate_level", "fresher")
    skills      = parsed.get("skills", [])
    projects    = parsed.get("projects", [])
    experience  = parsed.get("experience", [])
    certs       = parsed.get("certifications", [])
    breakdown   = scores.get("_breakdown", {})

    # Build structured fact block — LLM reads ONLY this
    facts = f"""CANDIDATE FACTS (use only these — do not infer anything else):
Name: {name}
Level: {level}
Skills ({breakdown.get('skills_count', 0)} total): {', '.join(skills[:8]) or 'none'}
Projects ({breakdown.get('projects_count', 0)} total): {', '.join(p['name'] for p in projects[:3] if p.get('name')) or 'none'}
Experience entries: {len(experience)} ({', '.join(e.get('company','') for e in experience[:2] if e.get('company')) or 'none'})
Certifications: {len(certs)}
LinkedIn present: {'yes' if breakdown.get('has_linkedin') else 'no'}
GitHub present: {'yes' if breakdown.get('has_github') else 'no'}

SCORES (out of 100):
Leadership:      {scores['leadership']}  ({_score_band(scores['leadership'])})
Problem Solving: {scores['problem_solving']} ({_score_band(scores['problem_solving'])})
Communication:   {scores['communication']}  ({_score_band(scores['communication'])})
Adaptability:    {scores['adaptability']}  ({_score_band(scores['adaptability'])})
Technical Depth: {scores['technical_depth']} ({_score_band(scores['technical_depth'])})
Composite:       {scores['composite']}"""

    prompt = f"""{facts}

Write a 3-sentence professional summary for {name} using ONLY the facts above.

Rules:
- Do not mention skills, traits, or achievements not listed above
- Do not use: strong, notable, impressive, excellent, outstanding, passionate, solid, brings to the table
- Do not infer personality or soft skills beyond what the scores state
- Mention the candidate level, top skills, and project count factually
- Only describe what is listed in CANDIDATE FACTS — no interpretation
- If a score band is "minimal" or "low", state that honestly — do not soften it
- Output plain prose only, no bullet points, no headers"""

    try:
        return call_llm_with_retry([{"role": "user", "content": prompt}])
    except Exception as e:
        log_error("[Profiler] Narrative LLM failed — using fallback", e)
        return _fallback_narrative(name, level, scores, breakdown, skills, projects)

def _fallback_narrative(name, level, scores, breakdown, skills, projects) -> str:
    """Pure template fallback if LLM is down."""
    top = ", ".join(skills[:5]) if skills else "none identified"
    proj_count = breakdown.get("projects_count", 0)
    return (
        f"{name} is a {level}-level candidate with {breakdown.get('skills_count', 0)} "
        f"identified skills including {top}. "
        f"They have completed {proj_count} project(s). "
        f"Composite score: {scores['composite']}/100 "
        f"(Technical Depth: {scores['technical_depth']}, "
        f"Communication: {scores['communication']}, "
        f"Problem Solving: {scores['problem_solving']})."
    )

# ─── Main Agent Runner ────────────────────────────────────────────────────────

def run_profiler_agent(parsed_data: dict) -> dict:
    log_agent("Profiler", "Computing scores (deterministic, integer output)...")
    scores = compute_scores(parsed_data)
    log_agent("Profiler", (
        f"leadership={scores['leadership']} ps={scores['problem_solving']} "
        f"comm={scores['communication']} adapt={scores['adaptability']} "
        f"tech={scores['technical_depth']} composite={scores['composite']} "
        f"level={scores['candidate_level']}"
    ))

    narrative = generate_narrative(parsed_data, scores)
    log_agent("Profiler", "Narrative complete")

    # Strip internal breakdown — not exposed in API
    public_scores = {k: v for k, v in scores.items() if k != "_breakdown"}
    return {"scores": public_scores, "narrative": narrative}