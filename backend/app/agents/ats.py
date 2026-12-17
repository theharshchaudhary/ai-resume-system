"""ATS match: how much of a job description a resume covers, as one number
you can explain ("11 of 14 requirements found").

Deterministic on purpose: the same resume and job description always give the
same score (no AI call), so a candidate can edit their resume and see the
number move for a reason. Used by the Critique tab and by Recruiter mode.
"""
import re

from app.agents.parser import KNOWN_SKILLS

# Words that say nothing about a skill. Without this list "Experience with
# REST APIs" would count "experience" and "with" as matched requirements.
STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "in", "on", "at", "to", "for", "with", "by", "as", "is", "are",
    "be", "we", "you", "your", "our", "will", "can", "should", "must", "have", "has", "having", "who",
    "that", "this", "these", "those", "it", "its", "from", "into", "via", "per", "etc", "e.g", "eg", "i.e",
    "ie", "plus", "one", "two", "three", "more", "least", "any", "all", "other", "such", "like", "including",
    "experience", "experienced", "knowledge", "understanding", "familiarity", "familiar", "ability", "able",
    "strong", "good", "solid", "basic", "excellent", "proven", "hands", "hands-on", "working", "work",
    "years", "year", "yrs", "skills", "skill", "proficiency", "proficient", "using", "use", "related",
    "relevant", "field", "similar", "preferred", "required", "requirement", "requirements", "nice",
    "bonus", "minimum", "degree", "comfortable", "exposure", "concepts", "concept", "practices", "tools",
    "technologies", "technology", "candidate", "role", "team", "teams", "environment", "based", "least",
    "plus", "well", "new", "up", "out", "about", "what", "do", "need", "needs", "looking", "join",
}
# Short tokens that ARE skills (everything else under 3 letters is dropped).
KEEP_SHORT = {"c", "r", "go", "ai", "ml", "ui", "ux", "qa", "ci", "cd", "js", "ts", "db", "os", "hr", "it", "ca", "bi", "3d", "ar", "vr"}
ALIASES = {
    "js": "javascript", "ts": "typescript", "nodejs": "node.js", "node": "node.js", "reactjs": "react",
    "react.js": "react", "vuejs": "vue", "vue.js": "vue", "postgres": "postgresql", "k8s": "kubernetes",
    "golang": "go", "py": "python", "ml": "machine learning", "ai": "artificial intelligence",
    "amazon web services": "aws", "gcp": "google cloud", "mongo": "mongodb", "nextjs": "next.js",
    "expressjs": "express", "express.js": "express", "dotnet": ".net",
}
OPTIONAL_HEADERS = re.compile(r"^(nice[\s-]to[\s-]have|preferred|bonus|good to have|plus|desirable|optional)", re.I)
REQUIRED_HEADERS = re.compile(r"^(requirements?|required|qualifications?|must[\s-]have|what you( will)? need|skills|you have|who you are)", re.I)
OTHER_HEADERS = re.compile(r"^(about|what you will do|responsibilities|duties|benefits|we offer|perks|how to apply|salary|location)", re.I)
BULLET = re.compile(r"^\s*(?:[-•●▪*·–]|\d+[.)])\s+")


# ─── Requirements from a job description ────────────────────────────────────

def extract_requirements(job_description: str) -> list[dict]:
    """[{"text": ..., "optional": bool}] from the JD's own lines.

    Bullet lines under a requirements-like header (or any bullets if there are
    no headers); items under "Nice to have" are optional. A JD written as one
    paragraph falls back to the known skills it mentions."""
    reqs: list[dict] = []
    section = "required"
    saw_header = False
    for raw in job_description.splitlines():
        line = raw.strip()
        if not line:
            continue
        plain = BULLET.sub("", line).strip().rstrip(":").strip()
        is_bullet = bool(BULLET.match(line))
        if not is_bullet and len(plain.split()) <= 6:
            if OPTIONAL_HEADERS.match(plain):
                section, saw_header = "optional", True
                continue
            if REQUIRED_HEADERS.match(plain):
                section, saw_header = "required", True
                continue
            if OTHER_HEADERS.match(plain):
                section, saw_header = "skip", True
                continue
        if section == "skip" or not is_bullet:
            continue
        if 1 <= len(plain.split()) <= 25 and keywords(plain):
            reqs.append({"text": plain.rstrip("."), "optional": section == "optional"})

    if len(reqs) < 3 and not saw_header:
        # Comma lists ("Python, Django, MySQL") and paragraph JDs.
        found = []
        text = " " + _norm(job_description) + " "
        for skill in sorted(KNOWN_SKILLS, key=len, reverse=True):
            if _has(skill, text) and not any(skill in f for f in found):
                found.append(skill)
        if found:
            reqs = [{"text": s, "optional": False} for s in found]
    return reqs


# ─── Matching ────────────────────────────────────────────────────────────────

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower())


def _has(term: str, text: str) -> bool:
    return re.search(r"(?<![a-z0-9+#])" + re.escape(term) + r"(?![a-z0-9+#])", text) is not None


def keywords(requirement: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9+#][a-z0-9+#.\-/]*", requirement.lower())
    out = []
    for t in tokens:
        t = t.strip(".-/")
        for part in t.split("/"):  # "CI/CD", "Django/FastAPI"
            if not part or part in STOPWORDS:
                continue
            if len(part) < 3 and part not in KEEP_SHORT:
                continue
            out.append(part)
    return list(dict.fromkeys(out))


# Tech terms the parser's vocabulary doesn't list but job ads often do.
EXTRA_TECH = {
    "rest", "api", "apis", "restful", "celery", "pytest", "jest", "selenium", "cypress", "esewa", "khalti",
    "fonepay", "stripe", "paypal", "excel", "tableau", "power", "sap", "quickbooks", "microservices",
    "oop", "dsa", "agile", "scrum", "devops", "terraform", "ansible", "kafka", "rabbitmq", "elasticsearch",
    "firebase", "supabase", "tailwind", "next.js", "nestjs", "spring", "hibernate", "android", "ios",
    "flutter", "unity", "photoshop", "illustrator", "premiere", "autocad", "revit", "sketchup", "matlab",
}
DEGREE = re.compile(r"\b(bachelor|master|ph\.?d|degree|b\.?\s?e\b|b\.?\s?sc|b\.?\s?tech|bca|bit|bbs|bba|mba|m\.?\s?sc)", re.I)


def _is_tech(term: str) -> bool:
    return term in KNOWN_SKILLS or term in EXTRA_TECH or term in ALIASES or bool(re.search(r"[.+#]|\d", term))


def _term_present(term: str, text: str) -> bool:
    forms = {term, ALIASES.get(term, term)}
    if len(term) > 3:  # payments ~ payment, servers ~ server
        forms |= {term[:-1] if term.endswith("s") else term + "s"}
    forms |= {short for short, full in ALIASES.items() if full == term}
    return any(_has(f, text) for f in forms)


def coverage(requirement: str, resume_text: str) -> float:
    """Share of a requirement the resume covers (0-1).

    - Tech terms decide when there are any: in "Comfortable with Git and code
      reviews" it's Git that matters, not "code".
    - A bracketed list is examples, any one is enough: "(eSewa, Khalti)".
    - "A or B" counts when either side is covered.
    - A degree requirement is met by a degree of that level in Education."""
    if DEGREE.search(requirement):
        return _degree_coverage(requirement, resume_text)

    groups = []
    for inner in re.findall(r"\(([^)]*)\)", requirement):
        alts = keywords(inner)
        if alts:
            groups.append(alts)
    outside = re.sub(r"\([^)]*\)", " ", requirement)

    best = 0.0
    sides = [p for p in re.split(r"\s+or\s+", outside, flags=re.I) if p.strip()] or [outside]
    for side in sides:
        kws = keywords(side)
        core = [k for k in kws if _is_tech(k)]
        units = [any(_term_present(k, resume_text) for k in g) for g in groups]
        if core:
            units += [_term_present(k, resume_text) for k in core]
        elif not groups:
            units += [_term_present(k, resume_text) for k in kws]
        if units:
            best = max(best, sum(units) / len(units))
    return best


def _degree_coverage(requirement: str, resume_text: str) -> float:
    req = requirement.lower()
    wants_master = bool(re.search(r"master|m\.?\s?sc|mba|ph\.?d", req))
    has_master = bool(re.search(r"\bmaster|\bm\.?\s?sc\b|\bmba\b|ph\.?d", resume_text))
    has_bachelor = bool(re.search(r"\bbachelor|\bb\.?\s?e\b|\bb\.?\s?sc\b|\bb\.?\s?tech\b|\bbca\b|\bbit\b|\bbbs\b|\bbba\b", resume_text))
    level_ok = has_master if wants_master else (has_bachelor or has_master)
    if not level_ok:
        return 0.0
    # field named in the JD ("Computer Science, Software Engineering or related")
    fields = [k for k in keywords(DEGREE.sub(" ", requirement)) if k not in {"related", "field", "equivalent"}]
    if not fields or "related" in req or "equivalent" in req:
        return 1.0
    return 1.0 if any(_term_present(f, resume_text) for f in fields) else 0.5


def resume_text_for_matching(parsed: dict) -> str:
    """Everything the resume says, except contact details."""
    chunks: list[str] = []

    def walk(value):
        if isinstance(value, str):
            chunks.append(value)
        elif isinstance(value, dict):
            for k, v in value.items():
                if k != "personal_info":
                    walk(v)
        elif isinstance(value, (list, tuple)):
            for v in value:
                walk(v)

    walk(parsed)
    return " " + _norm(" ".join(chunks)) + " "


def compute_match(requirements: list[dict], parsed: dict) -> dict:
    """{"score": 0-100, "matched"/"partial"/"missing": [...], counts, verdict}.
    A requirement is found at >= 70% keyword coverage, partly found at >= 34%.
    Optional ("nice to have") items weigh half."""
    text = resume_text_for_matching(parsed)
    matched, partial, missing = [], [], []
    earned = possible = 0.0
    for req in requirements:
        weight = 0.5 if req.get("optional") else 1.0
        cov = coverage(req["text"], text)
        item = {"requirement": req["text"], "optional": bool(req.get("optional")), "coverage": round(cov, 2)}
        possible += weight
        if cov >= 0.7:
            matched.append(item)
            earned += weight
        elif cov >= 0.34:
            partial.append(item)
            earned += weight * 0.5
        else:
            missing.append(item)
    score = round(100 * earned / possible) if possible else 0
    return {
        "score": score,
        "verdict": verdict(score),
        "total": len(requirements),
        "matched": matched,
        "partial": partial,
        "missing": missing,
    }


def verdict(score: int) -> str:
    if score >= 80:
        return "Strong match"
    if score >= 60:
        return "Good match"
    if score >= 40:
        return "Partial match"
    return "Low match"
