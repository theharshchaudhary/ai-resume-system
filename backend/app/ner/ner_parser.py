import re
from app.utils.logger import log_agent

SKILL_DEFINITIONS = [
    # ── Programming Languages
    ("Python",          ["python"]),
    ("JavaScript",      ["javascript", "js"]),
    ("TypeScript",      ["typescript", "ts"]),
    ("PHP",             ["php"]),
    ("Java",            ["java"]),
    ("C++",             ["c++"]),
    ("C#",              ["c#"]),
    ("Go",              ["golang", "go"]),
    ("Rust",            ["rust"]),
    ("Kotlin",          ["kotlin"]),
    ("Swift",           ["swift"]),
    ("Dart",            ["dart"]),
    ("Scala",           ["scala"]),
    ("Ruby",            ["ruby"]),
    ("Perl",            ["perl"]),
    ("HTML",            ["html"]),
    ("CSS",             ["css"]),
    ("SQL",             ["sql"]),
    ("Bash",            ["bash", "shell script", "shell"]),
    # ── Frontend
    ("React.js",        ["react.js", "reactjs", "react js", "react"]),
    ("Next.js",         ["next.js", "nextjs", "next js"]),
    ("Vue.js",          ["vue.js", "vuejs", "vue js", "vue"]),
    ("Angular",         ["angular"]),
    ("Svelte",          ["svelte"]),
    ("jQuery",          ["jquery"]),
    ("Redux",           ["redux"]),
    ("Tailwind CSS",    ["tailwind css", "tailwindcss", "tailwind"]),
    ("Bootstrap",       ["bootstrap"]),
    # ── Backend
    ("Laravel",         ["laravel"]),
    ("Django",          ["django"]),
    ("Flask",           ["flask"]),
    ("FastAPI",         ["fastapi", "fast api"]),
    ("Express.js",      ["express.js", "expressjs", "express"]),
    ("Node.js",         ["node.js", "nodejs", "node js"]),
    ("Spring Boot",     ["spring boot", "springboot"]),
    ("ASP.NET",         ["asp.net", "aspnet"]),
    (".NET",            [".net"]),
    # ── Databases
    ("MySQL",           ["mysql"]),
    ("PostgreSQL",      ["postgresql", "postgres"]),
    ("MongoDB",         ["mongodb", "mongo"]),
    ("SQLite",          ["sqlite"]),
    ("Redis",           ["redis"]),
    ("MariaDB",         ["mariadb"]),
    ("Firebase",        ["firebase"]),
    ("Supabase",        ["supabase"]),
    ("DynamoDB",        ["dynamodb"]),
    ("MSSQL",           ["mssql", "sql server"]),
    # ── DevOps / Cloud
    ("Git",             ["git"]),
    ("GitHub",          ["github"]),
    ("GitLab",          ["gitlab"]),
    ("Docker",          ["docker"]),
    ("Kubernetes",      ["kubernetes", "k8s"]),
    ("AWS",             ["aws", "amazon web services"]),
    ("Azure",           ["azure", "microsoft azure"]),
    ("GCP",             ["gcp", "google cloud"]),
    ("Vercel",          ["vercel"]),
    ("Netlify",         ["netlify"]),
    ("Heroku",          ["heroku"]),
    ("Nginx",           ["nginx"]),
    ("Linux",           ["linux"]),
    ("Ubuntu",          ["ubuntu"]),
    ("CI/CD",           ["ci/cd", "cicd"]),
    ("GitHub Actions",  ["github actions"]),
    ("Jenkins",         ["jenkins"]),
    ("Terraform",       ["terraform"]),
    ("Ansible",         ["ansible"]),
    # ── ML / AI
    ("TensorFlow",      ["tensorflow"]),
    ("PyTorch",         ["pytorch"]),
    ("scikit-learn",    ["scikit-learn", "sklearn", "scikit learn"]),
    ("NumPy",           ["numpy"]),
    ("Pandas",          ["pandas"]),
    ("OpenCV",          ["opencv"]),
    ("Keras",           ["keras"]),
    ("HuggingFace",     ["huggingface", "hugging face"]),
    ("LangChain",       ["langchain", "lang chain"]),
    ("Ollama",          ["ollama"]),
    ("spaCy",           ["spacy"]),
    ("NLTK",            ["nltk"]),
    ("CrewAI",          ["crewai", "crew ai"]),
    ("OpenAI",          ["openai"]),
    # ── Design / Productivity
    ("Figma",           ["figma"]),
    ("Canva",           ["canva"]),
    ("Postman",         ["postman"]),
    ("Jira",            ["jira"]),
    ("Notion",          ["notion"]),
    ("VS Code",         ["vs code", "vscode"]),
    # ── API / Auth
    ("REST API",        ["rest api", "restful api", "restful"]),
    ("GraphQL",         ["graphql"]),
    ("JWT",             ["jwt"]),
    ("OAuth",           ["oauth"]),
    ("WebSocket",       ["websocket", "web socket"]),
    # ── Finance / Banking / Accounting
    ("Tally",           ["tally prime", "tally 9", "tally"]),
    ("SAP",             ["sap software", "sap"]),
    ("QuickBooks",      ["quickbooks"]),
    ("VAT/TDS",         ["vat/tds", "vat", "tds"]),
    ("MIS Reporting",   ["mis reporting", "mis"]),
    ("Payroll",         ["payroll"]),
    ("Bookkeeping",     ["bookkeeping"]),
    ("Bank Reconciliation", ["bank reconciliation", "reconciliation"]),
    ("KYC/AML",         ["kyc/aml", "kyc", "aml"]),
    ("Credit Analysis", ["credit analysis", "credit appraisal"]),
    ("Financial Reporting", ["financial reporting"]),
    ("Financial Analysis", ["financial analysis"]),
    ("Budgeting",       ["budgeting"]),
    ("Forecasting",     ["forecasting"]),
    ("Treasury",        ["treasury"]),
    # ── Hospitality
    ("PMS",             ["property management system", "pms"]),
    ("Opera PMS",       ["opera pms", "opera-style pms", "opera"]),
    ("Front Office Operations", ["front office operations", "front office management"]),
    ("Guest Relations", ["guest relations"]),
    ("F&B Operations",  ["f&b operations", "food and beverage"]),
    ("Housekeeping",    ["housekeeping operations", "housekeeping"]),
    ("OTA Platforms",   ["ota platforms", "ota reservations"]),
    # ── Sales / Marketing
    ("CRM",             ["crm", "customer relationship management"]),
    ("Lead Generation", ["lead generation"]),
    ("Digital Marketing", ["digital marketing"]),
    ("SEO",             ["seo", "search engine optimization"]),
    ("SEM",             ["sem", "search engine marketing"]),
    ("Market Research", ["market research"]),
    ("Google Analytics",["google analytics"]),
    # ── HR
    ("HRIS",            ["hris", "hrmis"]),
    ("Recruitment",     ["recruitment", "talent acquisition"]),
    ("Onboarding",      ["onboarding"]),
    ("Employee Relations", ["employee relations"]),
    ("Performance Management", ["performance management"]),
    # ── Networking / IT Support
    ("CCNA",            ["ccna", "ccnp"]),
    ("Networking",      ["lan", "wan", "tcp/ip", "routing and switching"]),
    ("Active Directory",["active directory"]),
    # ── Supply Chain / Logistics
    ("Supply Chain Management", ["supply chain management", "supply chain"]),
    ("Inventory Control",["inventory control", "inventory management"]),
    ("Procurement",     ["procurement"]),
    ("Logistics",       ["logistics"]),
    # ── Construction / Civil Engineering
    ("AutoCAD",         ["autocad"]),
    ("ETABS",           ["etabs"]),
    ("BOQ",             ["boq", "bill of quantities"]),
    ("Quantity Surveying", ["quantity surveying", "quantity take-off", "quantity estimation"]),
    ("Site Supervision",["site supervision"]),
    # ── Development Sector
    ("M&E",             ["monitoring and evaluation", "m&e", "mel"]),
    ("KoboToolbox",     ["kobotoolbox", "kobo toolbox"]),
    ("Community Mobilization", ["community mobilization"]),
    ("Report Writing",  ["report writing"]),
]

# FIX: removed "R" from SKILL_DEFINITIONS entirely — single-letter too noisy.
# "R" language is too short to word-boundary match reliably in resume text.

PROG_LANGUAGE_NAMES = {
    "Python", "JavaScript", "TypeScript", "PHP", "Java", "C", "C++", "C#",
    "Go", "Rust", "Kotlin", "Swift", "Dart", "Scala", "Ruby", "Perl",
    "HTML", "CSS", "SQL", "Bash",
}

def _build_skill_index() -> list:
    index = []
    for display_name, tokens in SKILL_DEFINITIONS:
        patterns = []
        for token in tokens:
            escaped = re.escape(token)
            pat = re.compile(
                r'(?<![a-zA-Z0-9\+#])' + escaped + r'(?![a-zA-Z0-9\+#])',
                re.IGNORECASE
            )
            patterns.append(pat)
        index.append((display_name, patterns))
    return index

_SKILL_INDEX = _build_skill_index()

def scan_skills(text: str) -> list:
    found = []
    seen = set()
    for display_name, patterns in _SKILL_INDEX:
        for pat in patterns:
            if pat.search(text):
                if display_name not in seen:
                    seen.add(display_name)
                    found.append(display_name)
                break
    return found

# ─── Degree Patterns ──────────────────────────────────────────────────────────

DEGREE_PATTERNS = [
    re.compile(r'Bachelor[s]? of (?:Engineering|Science|Arts|Technology|Computer)[^\n]{0,50}', re.IGNORECASE),
    re.compile(r'Master[s]? of (?:Engineering|Science|Arts|Technology|Computer)[^\n]{0,50}', re.IGNORECASE),
    # FIX: require at least one space after abbreviation to avoid "be" matching mid-word
    re.compile(r'\b(?:B\.E\.|B\.Tech\.|B\.Sc\.|M\.Sc\.|M\.Tech\.)\s', re.IGNORECASE),
    re.compile(r'\+2 (?:Science|Management)|NEB \+2|Intermediate in [A-Z]+', re.IGNORECASE),
    re.compile(r'(?:SEE|SLC)\s*Grade', re.IGNORECASE),
]

INSTITUTION_KWS = [
    "college", "university", "institute", "school",
    "ncit", "ioe", "academy", "polytechnic"
]

INSTITUTION_BLACKLIST = [
    "participant", "winner", "coordinator", "workshop", "initiated",
    "digital", "marketing", "hackfest", "noskathon", "capture", "flag"
]

def _is_valid_institution(line: str) -> bool:
    line = line.strip()
    if not any(kw in line.lower() for kw in INSTITUTION_KWS):
        return False
    if any(bl in line.lower() for bl in INSTITUTION_BLACKLIST):
        return False
    if len(line) < 6:
        return False
    if len(line.split()) > 12:
        return False
    if line.startswith(("http", "www.", "•", "●", "-")):
        return False
    ACTION_VERBS = {"built", "developed", "designed", "created", "implemented", "managed", "passionate"}
    if set(line.lower().split()) & ACTION_VERBS:
        return False
    if re.search(r'\b20\d{2}\b', line):
        return False
    return True

def extract_entities(resume_text: str) -> dict:
    all_skills = scan_skills(resume_text)
    languages = [s for s in all_skills if s in PROG_LANGUAGE_NAMES]
    tools = [s for s in all_skills if s not in PROG_LANGUAGE_NAMES]

    degrees = []
    for pat in DEGREE_PATTERNS:
        for m in pat.findall(resume_text):
            m = m.strip()
            m = re.sub(r'\s+20\d{2}.*$', '', m).strip()
            m = m.rstrip("|–- ").strip()
            if m and len(m) > 4 and m not in degrees:
                degrees.append(m)

    institutions = []
    for line in resume_text.split("\n"):
        line = line.strip()
        if _is_valid_institution(line) and line not in institutions:
            institutions.append(line)

    log_agent("NER", f"Skills: {len(all_skills)}, Degrees: {len(degrees)}, Institutions: {len(institutions)}")

    return {
        "skills": [],
        "job_titles": [],
        "institutions": institutions,
        "degrees": degrees,
        "tools": tools,
        "languages": languages,
    }

def enhance_parsed_data(parsed_data: dict, resume_text: str) -> dict:
    log_agent("NER", "Running whitelist skill scan...")

    entities = extract_entities(resume_text)
    existing_lower = {s.lower() for s in parsed_data.get("skills", []) if s}

    for skill in entities["tools"] + entities["languages"]:
        if skill.lower() not in existing_lower:
            parsed_data["skills"].append(skill)
            existing_lower.add(skill.lower())

    parsed_data["ner_entities"] = entities
    log_agent("NER", f"Total skills after merge: {len(parsed_data['skills'])}")
    return parsed_data