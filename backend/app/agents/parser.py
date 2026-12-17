from app.utils.resume_text import extract_text
import json
import re
import time
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_agent, log_error
from app.ner.ner_parser import enhance_parsed_data
from app.constants import LLM_MAX_RETRIES, LLM_RETRY_DELAY, OLLAMA_MODEL, OLLAMA_BASE_URL, MAX_RESUME_TEXT_LENGTH


# ─── Controlled Skill Dictionary ──────────────────────────────────────────────

KNOWN_SKILLS = {
    "python", "javascript", "typescript", "php", "java", "c", "c++", "c#",
    "go", "rust", "kotlin", "swift", "dart", "r", "scala", "html", "css",
    "sql", "bash", "shell", "perl", "ruby",
    "react", "react.js", "next.js", "vue", "vue.js", "angular", "svelte",
    "laravel", "django", "flask", "fastapi", "express", "node.js", "spring",
    "asp.net", ".net", "tailwind css", "bootstrap", "jquery",
    "mysql", "postgresql", "mongodb", "sqlite", "redis", "mariadb",
    "firebase", "supabase", "oracle", "mssql",
    "git", "github", "docker", "kubernetes", "nginx", "linux", "ubuntu",
    "aws", "azure", "gcp", "vercel", "netlify", "heroku", "ci/cd",
    "jenkins", "github actions", "terraform",
    "tensorflow", "pytorch", "scikit-learn", "numpy", "pandas", "opencv",
    "keras", "huggingface", "langchain", "ollama", "spacy", "nltk",
    "crewai", "llm", "rag",
    "figma", "canva", "photoshop", "illustrator", "postman", "jira",
    "trello", "notion", "vs code", "rest api", "graphql",
    "websocket", "jwt", "oauth",

    # Finance / Banking / Accounting — tools and hard skills, not the
    # generic "finance" or "banking" domain words themselves.
    "tally", "tally prime", "erp", "sap", "quickbooks", "vat",
    "mis", "audit", "auditing", "payroll", "bookkeeping",
    "accounts payable", "accounts receivable", "reconciliation",
    "taxation", "kyc", "aml", "loan recovery", "cash management",
    "financial reporting", "financial analysis", "budgeting",
    "forecasting", "credit analysis", "underwriting", "risk assessment",

    # Hospitality
    "pms", "opera", "front office operations", "guest relations",
    "reservation management", "ota platforms", "housekeeping",
    "food and beverage", "f&b", "banquet operations", "catering",

    # Sales / Marketing
    "crm", "lead generation", "digital marketing", "seo", "sem",
    "social media marketing", "market research", "client acquisition",
    "business development", "cold calling", "distribution strategy",

    # HR
    "recruitment", "talent acquisition", "onboarding", "hris",
    "employee relations", "performance management",

    # Networking / IT support
    "ccna", "ccnp", "lan", "wan", "tcp/ip", "routing", "switching",
    "firewall", "vpn", "active directory", "help desk",
    "technical support",

    # Admin / Office
    "ms office", "ms excel", "ms word", "ms powerpoint", "data entry",

    # Healthcare
    "patient care", "clinical", "first aid",

    # Supply chain / logistics
    "supply chain management", "inventory control", "logistics",
    "warehouse operations", "procurement",

    # Construction / Civil Engineering
    "autocad", "boq", "quantity surveying", "structural design",
    "site supervision", "etabs",
}

SKILL_NOISE_EXACT = {
    "lead", "ke_xa", "ke xa", "present", "built", "developed", "designed",
    "integrated", "engineered", "architected", "orchestrated", "javascript (es6+)",
    "n8n", "participant", "cloud",
}

SKILL_NOISE_CONTAINS = [
    "participant", "capture", "flag", "english", "nepali", "hindi", "maithili",
    "balkumari", "lalitpur", "morang", "biratnagar", "kathmandu",
    "intermediate", "bachelor", "engineering", "college", "university",
    "project link", "portfolio", "linkedin", "youtube",
    "profile", "summary", "education", "experience", "certifications",
    "june", "july", "august", "2024", "2025", "2026",
    "noskathon", "ctf", "hackfest", "aws academy",
    "native speaker", "present", "awards",
    # FIX: sentence fragments bleeding from achievements section
    "built an online", "subscribers", "community of", "subscriber",
    "content creator", "tutorial", "produced", "techy",
]

# ─── Certification Rules ──────────────────────────────────────────────────────

CERT_NOISE_EXACT = {
    "english", "nepali", "hindi", "maithili", "languages",
    "leadership", "awards", "achievements",
    # FIX: section headers leaking as certs
    "leadership & content creation", "leadership and content creation",
}

CERT_NOISE_CONTAINS = [
    "mailto:", "http://", "https://", "youtube", "youtu.be",
    "created ", "produced ", "built an ", "developed ", "managed ",
    "subscriber", "community", "tutorial", "content creator",
    "links found", "project link", "github.com", "linkedin.com","native speaker",
    "professional working proficiency",
    "technical & extracurricular",
    "extracurricular awards",
]

CERT_NOISE_STARTSWITH = (
    "http", "www.", "mailto:",
)

CERT_ISSUERS = {
    "coursera": "Coursera", "udemy": "Udemy", "google": "Google",
    "microsoft": "Microsoft", "aws": "AWS", "cisco": "Cisco",
    "oracle": "Oracle", "ibm": "IBM", "meta": "Meta",
    "linkedin": "LinkedIn", "nptel": "NPTEL", "infosys": "Infosys",
    "edx": "edX", "hackerrank": "HackerRank", "freecodecamp": "freeCodeCamp",
    "sololearn": "SoloLearn", "certiport": "Certiport",
    "ec-council": "EC-Council", "mongodb": "MongoDB", "nvidia": "NVIDIA",
    "databricks": "Databricks", "kaggle": "Kaggle",
}

# ─── LLM Retry Logic ─────────────────────────────────────────────────────────

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Parser")

# ─── PDF Extraction ───────────────────────────────────────────────────────────

def extract_text_from_pdf(file_path: str) -> str:
    """Kept for older scripts: any resume file (PDF, scanned PDF, .docx)."""
    return extract_text(file_path)

# ─── Section Detection ────────────────────────────────────────────────────────

def extract_sections_text(text: str) -> dict:
    section_map = {}
    lines = text.split("\n")
    current_section = "general"
    section_map[current_section] = []

    section_keywords = {
        "education": ["education", "academic", "qualification"],
        "experience": ["experience", "work experience", "employment", "internship", "volunteer"],
        "skills": [
            "skills", "technical skills", "technologies", "tools",
            # Non-tech resumes label this section by its function rather than
            # the word "skills" — without these, e.g. a finance/banking CV's
            # "CORE COMPETENCIES" list never reaches the skills bucket at
            # all, regardless of what's in KNOWN_SKILLS.
            "core competencies", "competencies", "key skills",
            "areas of expertise", "expertise", "core skills",
            # Singular "SKILL" (common on merojob.com-exported CVs) and
            # "TECHNICAL PROFICIENCIES" don't contain "skills" as a
            # substring, so were silently missing the skills bucket
            # entirely regardless of KNOWN_SKILLS coverage.
            "skill", "technical proficiencies",
        ],
        "projects": ["projects", "project work", "personal projects"],
        "certifications": ["certifications", "certificates", "achievements", "awards"],
        "summary": ["summary", "objective", "profile", "about"],
        # Without its own bucket, a "Leadership & Content Creation" (or
        # "Extracurricular"/"Volunteering") header matches none of the
        # categories above, so every line under it silently merges into
        # whichever section came before it (usually certifications) and
        # gets stripped out later by the cert noise filters — the entire
        # section's signal was reaching neither certifications nor scoring.
        "leadership": ["leadership", "extracurricular", "volunteering"]
    }
    # Spoken languages get their own bucket so "Nepali (native), English
    # (fluent)" isn't read as one more certificate. Only a line that IS the
    # header counts: "Languages: Python, Java" inside Skills must stay there.
    language_headers = {"languages", "language", "language proficiency", "languages known", "spoken languages"}

    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        matched_section = None
        # Real section headers ("SKILLS", "Technical Skills") don't end in
        # sentence punctuation. A PDF line-wrap can strand a sentence's tail
        # on its own short line (e.g. "...emerging \ntechnologies." wraps
        # "technologies." onto its own line) — that fragment is short and
        # coincidentally contains a trigger keyword, so without this guard
        # it gets misread as a new section header, silently truncating
        # whatever section was actually being read.
        is_sentence_fragment = line_stripped.endswith((".", ",", ";"))
        if line_lower.rstrip(": ").strip() in language_headers:
            matched_section = "languages"
        elif not is_sentence_fragment:
            for section, keywords in section_keywords.items():
                if any(kw in line_lower for kw in keywords) and len(line_stripped) < 50:
                    matched_section = section
                    break

        if matched_section:
            current_section = matched_section
            section_map[current_section] = []
        else:
            if current_section not in section_map:
                section_map[current_section] = []
            section_map[current_section].append(line)

    return {k: "\n".join(v).strip() for k, v in section_map.items()}

# ─── Contact Info ─────────────────────────────────────────────────────────────

def normalize_linkedin(raw: str) -> str:
    """Return full https:// LinkedIn URL. Handles www. prefix and all URL formats."""
    # FIX: added (?:www\.)? to handle www.linkedin.com format
    match = re.search(r'(?:www\.)?linkedin\.com/in/([A-Za-z0-9_-]+)', raw, re.IGNORECASE)
    if match:
        return f"https://linkedin.com/in/{match.group(1).rstrip('/')}"
    match = re.search(r'(?:www\.)?linkedin\.com/(?:pub|profile)/([A-Za-z0-9_-]+)', raw, re.IGNORECASE)
    if match:
        return f"https://linkedin.com/in/{match.group(1).rstrip('/')}"
    if re.search(r'\blinkedin\b', raw, re.IGNORECASE):
        return "linkedin.com (profile available)"
    return ""

def normalize_github(raw: str) -> str:
    """Return full https:// GitHub profile URL. Handles www. prefix."""
    GITHUB_NOISE = {"login", "signup", "features", "about", "pricing", "marketplace", "explore"}
    # FIX: added (?:www\.)? to handle www.github.com format
    matches = re.findall(r'(?:www\.)?github\.com/([A-Za-z0-9_-]+)', raw, re.IGNORECASE)
    for match in matches:
        if match.lower() not in GITHUB_NOISE:
            return f"https://github.com/{match}"
    if re.search(r'\bgithub\b', raw, re.IGNORECASE):
        return "github.com (profile available)"
    return ""

def extract_contact_info(text: str) -> dict:
    emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', text)
    email = emails[0] if emails else ""

    phones = re.findall(r'(?:\+977[-\s]?)?(?:9[678]\d{8}|\d{10}|\d{3}[-\s]\d{3}[-\s]\d{4})', text)
    phone = phones[0] if phones else ""

    linkedin = normalize_linkedin(text)
    github = normalize_github(text)

    # FIX: https:// pattern first so harshchaudhary.com.np is picked up from hyperlinks
    portfolio = ""
    portfolio_patterns = [
        r'https?://([A-Za-z0-9-]+\.(?:com\.np|dev|io|me|netlify\.app|vercel\.app)[/A-Za-z0-9_.-]*)',
        r'(?:portfolio|website)[:\s]+([A-Za-z0-9._/-]+\.[a-z]{2,})',
        r'((?:www\.)?[A-Za-z0-9-]+\.(?:com\.np|dev|io|me|netlify\.app|vercel\.app)[/A-Za-z0-9_-]*)',
    ]
    PORTFOLIO_BLACKLIST = {
        "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
        "linkedin.com", "github.com", "facebook.com", "twitter.com",
        "instagram.com", "youtube.com", "youtu.be"
    }
    for pattern in portfolio_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for m in matches:
            if not any(bl in m.lower() for bl in PORTFOLIO_BLACKLIST):
                portfolio = m if m.startswith("http") else f"https://{m}"
                break
        if portfolio:
            break

    name = ""
    for line in text.split("\n")[:5]:
        line = line.strip()
        if (line and len(line.split()) <= 4 and len(line) > 3 and
                not any(char.isdigit() for char in line) and
                not any(sym in line for sym in ["@", "http", "www", "|", "/", "•", "●"])):
            name = line.title()
            break

    return {
        "name": name, "email": email, "phone": phone,
        "linkedin": linkedin, "github": github, "portfolio": portfolio
    }

# ─── Education ────────────────────────────────────────────────────────────────

def extract_education_rules(education_text: str) -> list:
    education = []
    pending_institution = ""

    degree_patterns = [
        r'(Bachelor[s]? of (?:Engineering|Science|Arts|Technology|Computer)[^\n]*)',
        r'(Master[s]? of (?:Engineering|Science|Arts|Technology|Computer)[^\n]*)',
        r'(B\.?E\.?|B\.?Tech\.?|B\.?Sc\.?|M\.?Sc\.?|M\.?Tech\.?)[^\n]{0,50}',
        r'(\+2 Science|\+2 Management|NEB \+2|Intermediate in [A-Z]+)',
        r'(SEE|SLC)\s*Grade',
    ]

    institution_keywords = [
        "college", "university", "institute", "school",
        "ncit", "tu", "ku", "pu", "ioe", "academy"
    ]
    institution_blacklist = [
        "lead", "coordinator", "managed", "workshop",
        "participant", "initiated", "digital", "marketing"
    ]

    year_pattern = r'(20\d{2}\s*[–\-]\s*(?:20\d{2}|[Pp]resent|[Cc]urrent)|20\d{2})'
    lines = education_text.split("\n")
    current_degree = {}

    for line in lines:
        line = line.strip()
        if not line or line.startswith("●") or line.startswith("•"):
            continue

        for pattern in degree_patterns:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                if current_degree and current_degree.get("degree"):
                    education.append(current_degree)
                current_degree = {
                    "degree": match.group(1).strip(),
                    "institution": pending_institution,  # apply pending if exists
                    "year": "",
                    "gpa": ""
                }
                pending_institution = ""  # reset after use
                year_match = re.search(year_pattern, line, re.IGNORECASE)
                if year_match:
                    current_degree["year"] = year_match.group(1)
                break

        # Institution line — attach to current degree or hold as pending
        if (any(kw in line.lower() for kw in institution_keywords) and
                not any(bl in line.lower() for bl in institution_blacklist) and
                len(line) < 100):
            # "College, University | CGPA 3.45 / 4.0 | 2021 - 2025": keep the
            # name only; the GPA and year are picked up separately below.
            inst = re.split(r'\s+\|\s+|\s+[–-]\s+(?=(?:c?gpa|grade|percentage|\d))', line, flags=re.IGNORECASE)[0]
            inst = re.sub(year_pattern, '', inst).strip(" ,|–-")
            if current_degree and not current_degree.get("institution"):
                current_degree["institution"] = inst
            elif not current_degree:
                pending_institution = inst  # comes before degree in CV

        if current_degree and not current_degree.get("year"):
            year_match = re.search(year_pattern, line, re.IGNORECASE)
            if year_match:
                current_degree["year"] = year_match.group(1)

        gpa_match = re.search(r'(?:gpa|cgpa|grade)[:\s]+(\d+\.\d+)', line, re.IGNORECASE)
        if gpa_match and current_degree:
            current_degree["gpa"] = gpa_match.group(1)

    if current_degree and current_degree.get("degree"):
        education.append(current_degree)

    for edu in education:
        if edu.get("degree"):
            edu["degree"] = re.sub(r'\s+20\d{2}.*$', '', edu["degree"]).strip()
            edu["degree"] = re.sub(r'\s*[|\-–]\s*\d{4}.*$', '', edu["degree"]).strip()
            edu["degree"] = edu["degree"].rstrip("|– ").strip()

    return education

# ─── Skills ───────────────────────────────────────────────────────────────────

def extract_skills_rules(skills_text: str) -> list:
    raw_skills = []
    for line in skills_text.split("\n"):
        line = line.strip().lstrip("•●-").strip()
        if not line:
            continue
        parts = re.split(r'[,;|]', line)
        for part in parts:
            part = part.strip()
            if part:
                raw_skills.append(part)
    return raw_skills

def _is_known_skill(skill: str) -> bool:
    s = skill.lower().strip()
    if s in KNOWN_SKILLS:
        return True
    # Word-boundary, not plain substring: KNOWN_SKILLS includes single-letter
    # language names ("c", "r"), and a naive `known in s` check means those
    # match almost any candidate phrase at all (e.g. "UI/UX Design
    # Principles" contains "c", "RESTful API Integration" contains "r") —
    # silently accepting near-arbitrary text as a "known skill".
    for known in KNOWN_SKILLS:
        if re.search(r'\b' + re.escape(known) + r'\b', s) or re.search(r'\b' + re.escape(s) + r'\b', known):
            return True
    return False

def clean_skills(skills: list) -> list:
    PREFIXES_TO_STRIP = [
        "languages & frameworks:", "languages:", "frameworks:",
        "databases:", "tools & technologies:", "tools:",
        "technologies:", "skills:", "soft skills:",
        "frontend:", "backend:", "devops:", "cloud:",
        "mobile:", "design:", "testing:", "other:",
        "languages & frameworks", "tools & technologies",
        "frontend", "backend", "devops", "database:",
        "languages & tools:", "technical skills:"
    ]

    cleaned = []
    seen = set()

    for skill in skills:
        if not skill or not isinstance(skill, str):
            continue

        skill = skill.replace("\n", " ").replace("•", "").replace("●", "").strip()

        if ":" in skill:
            parts = skill.split(":", 1)
            if len(parts[0].strip()) < 20:
                skill = parts[1].strip()

        skill_lower = skill.lower().strip()
        for prefix in PREFIXES_TO_STRIP:
            if skill_lower.startswith(prefix):
                skill = skill[len(prefix):].strip()
                skill_lower = skill.lower().strip()
                break

        for s in re.split(r'[,;]', skill):
            s = s.strip().replace("•", "").replace("●", "").strip()
            s_lower = s.lower().strip()

            if not s or len(s) < 2 or len(s) > 40:
                continue
            # FIX: reject tokens starting with digit (e.g. "000 subscribers")
            if s[0].isdigit():
                continue
            if "@" in s or "http" in s_lower or s_lower.replace(" ", "").isdigit():
                continue
            if s.startswith(("•", "●", "-")) or "\n" in s:
                continue
            if s_lower in SKILL_NOISE_EXACT:
                continue
            if any(noise in s_lower for noise in SKILL_NOISE_CONTAINS):
                continue
            if not _is_known_skill(s):
                continue

            # "React" and "React.js" are one skill: keep whichever came first
            key = re.sub(r'\.?js$', '', s_lower.replace(" ", "")) or s_lower
            if key not in seen:
                seen.add(key)
                cleaned.append(s)

    return cleaned

# ─── Projects ─────────────────────────────────────────────────────────────────

PROJECT_NAME_BLACKLIST = {
    "project link", "github", "demo", "youtube", "live link",
    "source code", "live demo", "view project", "click here"
        "link: portfolio", "link:", "portfolio link"
}

DATE_PATTERN = re.compile(
    r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]*\d{0,4}'
    r'|\b20\d{2}\b'
    r'|\bPresent\b|\bCurrent\b|\bOngoing\b',
    re.IGNORECASE
)

def _clean_tech_token(token: str) -> str:
    token = DATE_PATTERN.sub('', token).strip()
    token = re.sub(r'[–\-]\s*$', '', token).strip()
    return token

# ─── Known role titles — used to skip role lines in non-pipe projects ─────────
PROJECT_ROLE_KEYWORDS = [
    "frontend developer", "backend developer", "full stack", "fullstack",
    "lead developer", "lead frontend", "lead backend", "devops", "coordinator",
    "api integrator", "developer", "engineer", "designer", "architect",
    "intern", "contributor", "team lead", "project lead"
]

def _is_role_line(line: str) -> bool:
    """Detect role/title lines that appear under project names."""
    line_lower = line.lower().strip()
    return any(role in line_lower for role in PROJECT_ROLE_KEYWORDS) and len(line.split()) <= 6

_DATE_WORDS = re.compile(
    r'\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|'
    r'sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|present|current|now|'
    r'ongoing|till|to|since|date)\b',
    re.IGNORECASE,
)


def _is_date_only(line: str) -> bool:
    """A line that is only a date or date range ("2025", "2024 – 2025",
    "06/2025 - Present", "Jan 2025 – Mar 2025") is never a project name."""
    if not re.search(r'\d{4}', line):
        return False
    rest = _DATE_WORDS.sub(' ', line)
    rest = re.sub(r'[\d\s/.,()\-–—:]+', '', rest)
    return rest == ''


def extract_projects_rules(projects_text: str) -> list:
    projects = []
    lines = projects_text.split("\n")
    current_project = None

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # ── Format 1: Pipe-separated "Name | Tech1, Tech2 | Date" ──────────────
        if "|" in line and not line.startswith(("•", "-", "●")):
            parts = [p.strip() for p in line.split("|")]
            project_name = parts[0].strip()

            if any(bl in project_name.lower() for bl in PROJECT_NAME_BLACKLIST):
                continue

            raw_techs = re.split(r'[,;]', parts[1]) if len(parts) > 1 else []
            technologies = []
            for t in raw_techs:
                cleaned = _clean_tech_token(t)
                if cleaned and len(cleaned) > 1:
                    technologies.append(cleaned)

            if current_project:
                projects.append(current_project)

            current_project = {
                "name": project_name,
                "description": "",
                "technologies": technologies,
                "_bullet_lines": []
            }
            continue

        # ── Bullet lines — always attach to current project ─────────────────────
        if line.startswith(("•", "-", "●")):
            if current_project is not None:
                desc_line = line.lstrip("•-●").strip()
                current_project["_bullet_lines"].append(desc_line)
            continue

        # ── Tech stack line ──────────────────────────────────────────────────────
        tech_match = re.search(
            r'(?:technologies?|tech stack|built with|tools?)[:\s]+(.+)', line, re.IGNORECASE
        )
        if tech_match and current_project:
            for t in re.split(r'[,;|]', tech_match.group(1)):
                cleaned = _clean_tech_token(t)
                if cleaned and len(cleaned) > 1:
                    current_project["technologies"].append(cleaned)
            continue

        # ── Role line — skip, don't treat as new project ─────────────────────────
        if _is_role_line(line):
            continue

        # ── Format 2: Standalone project title (non-pipe) ────────────────────────
        if _is_date_only(line):
            continue

        is_blacklisted = any(bl in line.lower() for bl in PROJECT_NAME_BLACKLIST)
        is_reasonable_length = 3 < len(line) <= 80
        has_no_url = "http" not in line.lower()

        if (is_reasonable_length and
                has_no_url and
                not is_blacklisted and
                not line.startswith(("•", "-", "●"))):

            word_count = len(line.split())
            looks_like_title = (
                not line.endswith(".") and          # sentences end with period, titles don't
                not line[0].islower() and           # titles don't start lowercase
                not line.lower().startswith(("and ", "or ", "a ", "an ", "by ", "to ", "in ", "of ", "for ")) and
                (
                    word_count <= 10 or
                    "(" in line or
                    "–" in line or
                    "-" in line
                )
            )

            if looks_like_title:
                if current_project:
                    projects.append(current_project)
                current_project = {
                    "name": line,
                    "description": "",
                    "technologies": [],
                    "_bullet_lines": []
                }
                continue

        # Anything else under a project is its description: many PDFs draw
        # list bullets as graphics, so the text has no "•" and these sentences
        # (often longer than a title) were silently dropped.
        if current_project is not None and not is_blacklisted and len(line.split()) >= 3:
            current_project["_bullet_lines"].append(line)

    if current_project:
        projects.append(current_project)

    for proj in projects:
        bullet_lines = proj.pop("_bullet_lines", [])
        if bullet_lines:
            proj["_raw_desc"] = " ".join(bullet_lines)

    return [p for p in projects if p.get("name") and
            not any(bl in p["name"].lower() for bl in PROJECT_NAME_BLACKLIST) and "link:" not in p["name"].lower()] 

# ─── Experience ───────────────────────────────────────────────────────────────

JOB_TITLE_KEYWORDS = [
    "engineer", "developer", "intern", "internship", "designer", "analyst",
    "manager", "lead", "architect", "consultant", "officer", "associate",
    "coordinator", "specialist", "assistant", "trainee", "executive",
    "head", "director", "founder", "co-founder", "researcher", "scientist",
    "administrator", "technician", "supervisor", "volunteer"
]

COMPANY_KEYWORDS = [
    "pvt", "ltd", "private", "limited", "inc", "llc", "solutions",
    "technologies", "tech", "systems", "services", "consulting", "group",
    "company", "enterprises", "labs", "studio", "agency", "nepal", "india",
    "global", "digital", "innovation", "ventures", "foundation", "ngo"
]

def _is_title_line(line: str) -> bool:
    # FIX: reject sentences — titles are short
    if len(line.split()) > 8:
        return False
    return any(kw in line.lower() for kw in JOB_TITLE_KEYWORDS)

def _is_company_line(line: str) -> bool:
    # FIX: reject sentences — company names are short
    if len(line.split()) > 8:
        return False
    return any(kw in line.lower() for kw in COMPANY_KEYWORDS)

def _extract_duration(line: str) -> str:
    match = re.search(
        r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+20\d{2}'
        r'\s*[–\-]\s*'
        r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+20\d{2}'
        r'|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+20\d{2}'
        # FIX: "Till Date"/"Ongoing"/"onward" alongside Present/Current, and
        # year-BEFORE-month ("2025 Sept –") alongside the usual month-year
        # order — both are common on resumes that don't follow a US-style
        # template, and previously fell through to no match at all.
        r'\s*[–\-]\s*(?:[Pp]resent|[Cc]urrent|[Oo]ngoing|[Tt]ill\s*[Dd]ate|onwards?)'
        r'|20\d{2}\s*[–\-]\s*(?:20\d{2}|[Pp]resent|[Cc]urrent|[Tt]ill\s*[Dd]ate|onwards?)'
        r'|20\d{2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
        r'\s*[–\-]\s*(?:[Pp]resent|[Cc]urrent|[Tt]ill\s*[Dd]ate|onwards?|20\d{2}))',
        line, re.IGNORECASE
    )
    return match.group(1).strip() if match else ""

def extract_experience_rules(experience_text: str) -> list:
    experiences = []
    lines = [l.strip() for l in experience_text.split("\n") if l.strip()]
    current_exp = None
    i = 0

    while i < len(lines):
        line = lines[i]

        if line.startswith(("•", "-", "●")):
            # Previously discarded outright — experience descriptions came
            # from the LLM rewrite alone, with nothing raw to fall back to,
            # unlike projects' _raw_desc. That's the direct cause of scoring
            # non-determinism: the same resume's experience bullets get
            # reworded slightly differently by the LLM on every upload.
            if current_exp is not None:
                desc_line = line.lstrip("•-●").strip()
                current_exp.setdefault("_raw_desc", []).append(desc_line)
            i += 1
            continue

        duration = _extract_duration(line)

        # Format -1: em-dash combined "Company — Title (detail) Date" line
        # — dense, multi-role senior resumes often pack company/title/detail/
        # date onto one long line, which the length guard in _is_title_line/
        # _is_company_line (and Format 0's comma-split, which mis-fires on
        # internal commas like "(Infra, Iron, Khadya)") both reject outright,
        # silently losing the whole entry — including its bullet text —
        # rather than just failing to find a date.
        # The hyphen inside a date range ("Jun 2024 - Sep 2024") is not a
        # Company/Title separator, so look for one outside the date only.
        line_wo_date = line.replace(duration, " ") if duration else line
        if "—" in line_wo_date or " - " in line_wo_date:
            sep = "—" if "—" in line_wo_date else " - "
            em_parts = [p.strip() for p in line_wo_date.split(sep, 1)]
            if len(em_parts) == 2:
                def _clean_side(side: str) -> str:
                    side = re.sub(r'\(.*?\)', '', side).strip()
                    d = _extract_duration(side)
                    if d:
                        side = side.replace(d, '').strip()
                    return side.rstrip('–- ').strip()

                dur_here = _extract_duration(line) or duration
                found = None
                # Try both "Company — Title" and "Title — Company" orderings.
                # A bare title-keyword match is required UNLESS the other
                # side is unambiguously a company AND a real date was found
                # on the line — that combination is strong enough structural
                # evidence on its own (e.g. "Maths Teacher — Diana English
                # Boarding School, Kathmandu 2013 – 2015", where "Maths
                # Teacher" matches no JOB_TITLE_KEYWORDS entry).
                for company_side, title_side in ((em_parts[0], em_parts[1]), (em_parts[1], em_parts[0])):
                    company_clean = _clean_side(company_side)
                    title_clean = _clean_side(title_side)
                    is_company = any(kw in company_clean.lower() for kw in COMPANY_KEYWORDS)
                    has_title_kw = any(kw in title_clean.lower() for kw in JOB_TITLE_KEYWORDS)
                    if is_company and 0 < len(title_clean.split()) <= 10 and (has_title_kw or dur_here):
                        found = (title_clean, company_clean)
                        break
                if found:
                    title_clean, company_clean = found
                    if current_exp:
                        experiences.append(current_exp)
                    current_exp = {"title": title_clean, "company": company_clean, "duration": dur_here, "description": ""}
                    i += 1
                    continue

        # Format 0: "Title, Company Date" — comma single line
        # e.g. "Senior PHP Developer, Wanted It Soft Pvt. Ltd. 2023 – 2024"
        if "," in line and "|" not in line and not line.startswith(("•", "-", "●")):
            comma_idx = line.index(",")
            potential_title = line[:comma_idx].strip()
            rest = line[comma_idx+1:].strip()
            dur = _extract_duration(rest)
            # Drop the whole matched date first ("Jun 2024 – Sep 2024"), then
            # any stray years; stripping only the years left "Jun – Sep" behind.
            rest_wo_date = rest.replace(dur, " ") if dur else rest
            potential_company = re.sub(
                r'(20\d{2}\s*[–\-]\s*(?:20\d{2}|[Pp]resent|[Cc]urrent)|20\d{2})',
                '', rest_wo_date
            ).strip().rstrip(",–- ").strip()

            if _is_title_line(potential_title) and len(potential_title.split()) <= 6:
                if current_exp:
                    experiences.append(current_exp)
                current_exp = {
                    "title": potential_title,
                    "company": potential_company,
                    "duration": dur,
                    "description": ""
                }
                i += 1
                continue

        # Format 1: pipe-separated "Title | Company | Date"
        if "|" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 2:
                if current_exp:
                    experiences.append(current_exp)
                title = parts[0] if _is_title_line(parts[0]) else parts[1]
                company = parts[1] if _is_title_line(parts[0]) else parts[0]
                dur = ""
                for part in parts:
                    dur = _extract_duration(part)
                    if dur:
                        break
                current_exp = {"title": title, "company": company, "duration": dur, "description": ""}
                i += 1
                continue

        # Format 2: Title first, Company next line
        if _is_title_line(line) and not _is_company_line(line):
            company, dur = "", duration
            j = i + 1
            while j < min(i + 3, len(lines)):
                if _is_company_line(lines[j]) and not lines[j].startswith(("•", "-")):
                    company = lines[j]
                    j += 1
                    break
                j += 1
            if not dur:
                for k in range(i + 1, min(i + 4, len(lines))):
                    dur = _extract_duration(lines[k])
                    if dur:
                        break
            if current_exp:
                experiences.append(current_exp)
            current_exp = {"title": line, "company": company, "duration": dur, "description": ""}
            i = j
            continue

        # Format 3: Company first, Title next line
        if _is_company_line(line) and not _is_title_line(line):
            title, dur = "", duration
            j = i + 1
            if j < len(lines) and _is_title_line(lines[j]):
                title = lines[j]
                j += 1
            if not dur:
                for k in range(i + 1, min(i + 4, len(lines))):
                    dur = _extract_duration(lines[k])
                    if dur:
                        break
            if current_exp:
                experiences.append(current_exp)
            current_exp = {"title": title, "company": line, "duration": dur, "description": ""}
            i = j
            continue

        if duration and current_exp and not current_exp.get("duration"):
            current_exp["duration"] = duration

        # Plain (non-bulleted) line that didn't match any title/company/
        # duration format — a description sentence, not a date-only line.
        elif current_exp is not None and line.strip():
            current_exp.setdefault("_raw_desc", []).append(line.strip())

        i += 1

    if current_exp:
        experiences.append(current_exp)

    for exp in experiences:
        raw_lines = exp.pop("_raw_desc", [])
        if raw_lines:
            exp["_raw_desc"] = " ".join(raw_lines)

    return [e for e in experiences if e.get("title") or e.get("company")]

# ─── Certifications ───────────────────────────────────────────────────────────

def _is_cert_noise(line: str) -> bool:
    line_lower = line.lower().strip()

    # FIX: check exact set with normalized lowercase
    if line_lower in CERT_NOISE_EXACT:
        return True
    if line.startswith(CERT_NOISE_STARTSWITH):
        return True
    if any(noise in line_lower for noise in CERT_NOISE_CONTAINS):
        return True
    if len(line.split()) > 12:
        return True
    if re.fullmatch(r'[A-Za-z]+', line) and line_lower in {
        "english", "nepali", "hindi", "maithili", "urdu", "bengali",
        "french", "german", "spanish", "chinese", "japanese"
    }:
        return True
    return False

def extract_certifications_rules(cert_text: str) -> list:
    certs = []
    year_pattern = r'(20\d{2})'
    seen = set()

    for line in cert_text.split("\n"):
        line = line.strip().lstrip("•●-").strip()
        if not line or len(line) < 5:
            continue
        if _is_cert_noise(line):
            continue

        year_match = re.search(year_pattern, line)
        year = year_match.group(1) if year_match else ""

        issuer = ""
        line_lower = line.lower()
        for kw, label in CERT_ISSUERS.items():
            if kw in line_lower:
                issuer = label
                break

        name = re.sub(year_pattern, '', line).strip()
        # FIX: strip both dash and pipe "Participant" suffixes and prefixes
        name = re.sub(r'\s*[|\-–]\s*(Participant|Attendee|Completed|Winner)\s*$', '', name, flags=re.IGNORECASE).strip()
        name = re.sub(r'^(Participant|Attendee)\s*[|\-–]\s*', '', name, flags=re.IGNORECASE).strip()
        name = re.sub(r'\(\s*\)', '', name).strip()  # "(2024)" leaves "()" behind
        name = name.rstrip("-–|,").strip()

        if not name or name.lower() in seen:
            continue

        seen.add(name.lower())
        certs.append({"name": name, "issuer": issuer, "year": year})

    return certs

# ─── Validation Schema ────────────────────────────────────────────────────────

class ParsedResumeValidationError(Exception):
    pass

def validate_parsed_resume(parsed: dict) -> tuple[bool, list[str]]:
    warnings = []

    pi = parsed.get("personal_info", {})
    if not isinstance(pi, dict):
        warnings.append("personal_info: must be a dict")
    else:
        if not pi.get("name"):
            warnings.append("personal_info.name: missing")
        elif len(pi["name"].split()) > 5:
            warnings.append(f"personal_info.name: suspiciously long — '{pi['name']}'")
        if pi.get("email") and not re.match(r'^[^@]+@[^@]+\.[^@]+$', pi["email"]):
            warnings.append(f"personal_info.email: invalid format — '{pi['email']}'")
        if pi.get("phone") and not re.match(r'^[\d\s\+\-]{7,15}$', pi["phone"]):
            warnings.append(f"personal_info.phone: suspicious value — '{pi['phone']}'")
        if pi.get("linkedin") and "linkedin" not in pi["linkedin"].lower():
            warnings.append(f"personal_info.linkedin: doesn't look like LinkedIn — '{pi['linkedin']}'")
        if pi.get("github") and "github" not in pi["github"].lower():
            warnings.append(f"personal_info.github: doesn't look like GitHub — '{pi['github']}'")

    for i, edu in enumerate(parsed.get("education", [])):
        if not edu.get("degree"):
            warnings.append(f"education[{i}]: missing degree")
        if edu.get("degree") and re.search(r'20\d{2}', edu["degree"]):
            warnings.append(f"education[{i}].degree: contains year — '{edu['degree']}'")
        if not edu.get("institution"):
            warnings.append(f"education[{i}]: missing institution")

    skills = parsed.get("skills", [])
    if not isinstance(skills, list):
        warnings.append("skills: must be a list")
    elif len(skills) == 0:
        warnings.append("skills: empty list")
    for s in skills:
        if not isinstance(s, str):
            warnings.append(f"skills: non-string item — {s}")
        elif len(s) > 50:
            warnings.append(f"skills: item too long — '{s[:40]}...'")

    for i, proj in enumerate(parsed.get("projects", [])):
        if not proj.get("name"):
            warnings.append(f"projects[{i}]: missing name")
        for t in proj.get("technologies", []):
            if re.search(r'\b20\d{2}\b', str(t)):
                warnings.append(f"projects[{i}].technologies: date in tech — '{t}'")

    for i, exp in enumerate(parsed.get("experience", [])):
        if not exp.get("title") and not exp.get("company"):
            warnings.append(f"experience[{i}]: both title and company missing")

    for i, cert in enumerate(parsed.get("certifications", [])):
        if not cert.get("name"):
            warnings.append(f"certifications[{i}]: missing name")
        elif len(cert["name"]) > 150:
            warnings.append(f"certifications[{i}].name: too long")
        if cert.get("name", "").startswith("http"):
            warnings.append(f"certifications[{i}].name: is a URL")

    return len(warnings) == 0, warnings

# ─── LLM: Descriptions Only ───────────────────────────────────────────────────

def generate_descriptions_with_llm(projects: list, experiences: list, resume_text: str) -> dict:
    proj_items = []
    for p in projects:
        raw = p.get("_raw_desc", "")
        hint = f' (bullet hints: "{raw}")' if raw else ""
        proj_items.append(f'- {p["name"]}{hint}')

    exp_items = [
        f'- {e.get("title", "Unknown Role")} at {e.get("company", "Unknown Company")} ({e.get("duration", "")})'
        for e in experiences
    ]

    if not proj_items and not exp_items:
        return {"project_descriptions": {}, "experience_descriptions": []}

    prompt = f"""You are a resume parser. Based on the resume text below, write concise factual 1-2 sentence descriptions.

PROJECTS:
{chr(10).join(proj_items) if proj_items else "None"}

EXPERIENCE:
{chr(10).join(exp_items) if exp_items else "None"}

Resume text (for context):
{resume_text[:MAX_RESUME_TEXT_LENGTH]}

Return ONLY this JSON, nothing else, no markdown:
{{
  "project_descriptions": {{
    "exact project name": "1-2 sentence factual description"
  }},
  "experience_descriptions": [
    "description for first experience entry",
    "description for second experience entry"
  ]
}}

Rules:
- project_descriptions keys must match project names exactly
- experience_descriptions in same order as EXPERIENCE list
- Empty string "" if no info found
- Never invent technologies or companies not in resume
- Factual and neutral — no hype words
- Max 2 sentences per item"""

    try:
        raw = call_llm_with_retry([{"role": "user", "content": prompt}])
    except LLMUnavailable:
        log_agent("Parser", "AI unavailable: keeping the resume's own bullet text, no AI descriptions")
        return {"project_descriptions": {}, "experience_descriptions": []}
    raw = re.sub(r"```json|```", "", raw).strip()
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start != -1 and end > start:
        raw = raw[start:end]

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        log_agent("Parser", "Description LLM returned invalid JSON — descriptions empty")
        return {"project_descriptions": {}, "experience_descriptions": []}

# ─── Apply Descriptions ───────────────────────────────────────────────────────

def apply_descriptions(projects: list, experiences: list, descriptions: dict) -> tuple:
    proj_descs = descriptions.get("project_descriptions", {})
    exp_descs = descriptions.get("experience_descriptions", [])

    # "description" becomes the LLM-polished version for display; the raw
    # rule-extracted text is kept under raw_description so scoring can read
    # something stable instead of a description that gets reworded slightly
    # differently by the LLM on every re-upload of the same resume.
    for proj in projects:
        raw = proj.pop("_raw_desc", "")
        if raw:
            proj["raw_description"] = raw
        name = proj.get("name", "")
        if name in proj_descs:
            proj["description"] = proj_descs[name]
        else:
            for key, desc in proj_descs.items():
                if key.lower() in name.lower() or name.lower() in key.lower():
                    proj["description"] = desc
                    break

    for i, exp in enumerate(experiences):
        raw = exp.pop("_raw_desc", "")
        if raw:
            exp["raw_description"] = raw
        if i < len(exp_descs):
            exp["description"] = exp_descs[i]

    return projects, experiences

# ─── Main Agent Runner ────────────────────────────────────────────────────────

def run_parser_agent(file_path: str, use_llm: bool = True) -> dict:
    """Rule-based parse; use_llm=False skips the AI-polished descriptions
    (recruiter mode ranks many CVs and needs speed, not prose)."""
    log_agent("Parser", f"Processing: {file_path}")

    text = extract_text(file_path)
    log_agent("Parser", f"Extracted {len(text)} characters")

    sections = extract_sections_text(text)
    log_agent("Parser", f"Detected sections: {list(sections.keys())}")

    contact_info = extract_contact_info(text)
    log_agent("Parser", f"Contact: name={contact_info['name']}, email={contact_info['email']}")

    education = extract_education_rules(sections.get("education", ""))
    log_agent("Parser", f"Education entries: {len(education)}")

    raw_skills = extract_skills_rules(sections.get("skills", ""))
    skills = clean_skills(raw_skills)
    log_agent("Parser", f"Skills extracted: {len(skills)}")

    projects = extract_projects_rules(sections.get("projects", ""))
    log_agent("Parser", f"Projects extracted: {len(projects)}")

    experiences = extract_experience_rules(sections.get("experience", ""))
    log_agent("Parser", f"Experience entries: {len(experiences)}")

    certifications = extract_certifications_rules(sections.get("certifications", ""))
    log_agent("Parser", f"Certifications extracted: {len(certifications)}")

    # Raw text, not structured entries — this section's phrasing varies too
    # much ("built a community", "mentored", "organized a hackathon") to be
    # worth a rules-based extractor. It's consumed as free text by the
    # profiler's leadership/communication scoring instead.
    leadership_text = sections.get("leadership", "").strip()
    log_agent("Parser", f"Leadership/extracurricular text: {len(leadership_text)} chars")

    descriptions = generate_descriptions_with_llm(projects, experiences, text) if use_llm else {}
    log_agent("Parser", "LLM description generation complete" if use_llm else "Descriptions skipped (fast mode)")

    projects, experiences = apply_descriptions(projects, experiences, descriptions)

    parsed = {
        "personal_info": {
            "name": contact_info["name"],
            "email": contact_info["email"],
            "phone": contact_info["phone"],
            "linkedin": contact_info["linkedin"],
            "github": contact_info["github"],
            "portfolio": contact_info["portfolio"]
        },
        "education": education,
        "experience": experiences,
        "skills": skills,
        "projects": projects,
        "certifications": certifications,
        "leadership_text": leadership_text
    }

    parsed = enhance_parsed_data(parsed, text)
    parsed["skills"] = clean_skills(parsed.get("skills", []))
    log_agent("Parser", f"Final skill count: {len(parsed['skills'])}")

    is_valid, warnings = validate_parsed_resume(parsed)
    if warnings:
        for w in warnings:
            log_agent("Parser", f"[VALIDATION] {w}")
    if is_valid:
        log_agent("Parser", "Validation passed")

    return parsed