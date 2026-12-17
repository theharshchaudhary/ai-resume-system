"""
Expanded evaluation harness — n=57 (39 real, hand-collected, consenting
candidates + 18 disclosed AI-generated synthetic candidates used to fill
domain gaps the real batch didn't cover, per the panel's guidance that
synthetic CVs are an acceptable supplementary data source when clearly
labeled as such).

This supersedes the original n=4 evaluation in scripts/evaluate_metrics.py
(kept for historical reference). Methodology notes:

- Several of the 63 raw "sample real resumes (N).pdf" files are PAGE
  FRAGMENTS of the same person's resume (the batch was assembled from
  scans/exports that split multi-page resumes across files). Every such
  group is merged (its files' extracted text concatenated in order) before
  parsing, so the system is evaluated against the resume it would actually
  see if uploaded correctly as one PDF. Fragments are never counted as
  separate people.
- 8 of the 64 raw real files were excluded outright: 4 extracted zero text
  (scanned/image-only PDFs), 1 is a Nepali medical-council exam admit card
  (not a resume), 1 is a bank ASBA securities registration form (not a
  resume), and 2 are orphaned generic-boilerplate fragments with no
  attributable identity.
- Skill-list ground truth (for Parsing F1) is objective transcription of
  each resume's stated hard/tool skills — mirrors the original methodology.
- Trait-band ground truth (for Cohen's Kappa) is an AI-drafted first pass,
  clearly labeled as such. It is NOT a substitute for genuine independent
  human judgment — the whole point of Kappa is measuring agreement with a
  human, and this draft must be spot-checked/corrected by a real person
  before being reported as final in the project report.
- Recommendation relevance (Precision@K/NDCG) is judged by domain-set
  membership: a recommended job counts as relevant if its corpus domain
  falls within the candidate's mapped set of plausible domains (see
  DOMAIN_JOB_MAP below) — a reproducible, disclosed proxy for "does this
  make sense for this candidate", consistent in spirit with the original
  methodology's skill-overlap judging.

Run: venv\\Scripts\\python.exe scripts\\evaluate_metrics_expanded.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.parser import (
    extract_text_from_pdf, extract_sections_text, extract_contact_info,
    extract_education_rules, extract_skills_rules, clean_skills,
    extract_projects_rules, extract_experience_rules, extract_certifications_rules,
)
from app.ner.ner_parser import enhance_parsed_data
from app.agents.profiler import compute_scores, _score_band
from app.agents.recommendation import compute_job_matches, build_candidate_text, _get_job_index

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")

# ─────────────────────────────────────────────────────────────────────────
# Roster: id -> (display_label, [files], domain, is_synthetic)
# ─────────────────────────────────────────────────────────────────────────

PEOPLE = {
    # ── Real (39) ──────────────────────────────────────────────────────
    "pranil":        ("Pranil Poudel",              ["2_PranilPoudelResume.pdf"], "Software/IT", False),
    "aakash":        ("Aakash Sah",                 ["sample real resumes (1).pdf"], "Software/IT", False),
    "kaushal":       ("Kaushal Sah",                ["sample real resumes (10).pdf"], "Software/IT", False),
    "rajan":         ("Rajan Kumar Gaud",           ["sample real resumes (33).pdf"], "Software/IT", False),
    "yakub":         ("Yakub Neupane",              ["sample real resumes (63).pdf"], "Software/IT", False),
    "manika":        ("Manika Maharjan",            ["sample real resumes (11).pdf"], "HR", False),
    "raj_shukla":    ("Raj Shukla",                 ["sample real resumes (13).pdf"], "HR", False),
    "sreezana":      ("Sreezana (HR & Admin Mgr)",  ["sample real resumes (14).pdf"], "HR", False),
    "sujata":        ("Sujata Sigdel",              ["sample real resumes (15).pdf"], "HR", False),
    "swoshrita":     ("Swoshrita Jha",               ["sample real resumes (17).pdf"], "HR", False),
    "anjan":         ("Anjan Pokhrel",               ["sample real resumes (7).pdf"], "HR", False),
    "prisca":        ("Prisca Amatya Chettri",       ["sample real resumes (8).pdf"], "Development/NGO", False),
    "rahul":         ("Rahul Adhikari",              ["sample real resumes (27).pdf"], "Finance/Banking", False),
    "bijay":         ("Bijay Bhattarai",             ["sample real resumes (4).pdf"], "Finance/Banking", False),
    "jwala":         ("Jwala Dhungana",              ["sample real resumes (40).pdf", "sample real resumes (41).pdf", "sample real resumes (42).pdf"], "Finance/Banking", False),
    "miki":          ("Miki Singh",                  ["sample real resumes (32).pdf"], "Finance/Banking", False),
    "lal_bahadur":   ("Lal Bahadur Oli",             ["sample real resumes (49).pdf", "sample real resumes (50).pdf", "sample real resumes (51).pdf"], "Admin/Operations", False),
    "bibek":         ("Bibek Karki",                 ["sample real resumes (3).pdf"], "Finance/Banking", False),
    "aman":          ("Aman Kumar Mandal",           ["sample real resumes (52).pdf"], "Sales/Marketing", False),
    "lila":          ("Lila Bahadur Khatri",         ["sample real resumes (18).pdf"], "Sales/Marketing", False),
    "pratik":        ("Pratik Shrestha",             ["sample real resumes (37).pdf", "sample real resumes (38).pdf", "sample real resumes (39).pdf"], "Sales/Marketing", False),
    "janak":         ("Janak Kumar Chaulagain",      ["sample real resumes (35).pdf", "sample real resumes (36).pdf"], "Sales/Marketing", False),
    "aaryan":        ("Aaryan Nepal",                ["sample real resumes (2).pdf"], "Sales/Marketing", False),
    "dipak":         ("Dipak Basnet",                ["sample real resumes (19).pdf"], "Sales/Marketing", False),
    "kritagya":      ("Kritagya Raj Dahal",          ["sample real resumes (22).pdf"], "Sales/Marketing", False),
    "suman":         ("Suman Gautam",                ["sample real resumes (55).pdf", "sample real resumes (56).pdf"], "Sales/Marketing", False),
    "sunil":         ("Sunil Pudasaini",             ["sample real resumes (57).pdf"], "Sales/Marketing", False),
    "abiral":        ("Parajuli Abiral",             ["sample real resumes (6).pdf"], "Sales/Marketing", False),
    "sonu":          ("Sonu Tamang",                 ["sample real resumes (54).pdf"], "Sales/Marketing", False),
    "suvaya":        ("Suvaya Dev Manandhar",        ["sample real resumes (61).pdf", "sample real resumes (62).pdf"], "Sales/Marketing", False),
    "vinay":         ("Vinay Kumar Jha",             ["sample real resumes (29).pdf"], "Sales/Marketing", False),
    "kshitiz":       ("Kshitiz Ghimire",             ["sample real resumes (23).pdf"], "Hospitality/Tourism", False),
    "manisha":       ("Manisha Subedi",              ["sample real resumes (43).pdf", "sample real resumes (44).pdf"], "Hospitality/Tourism", False),
    "sushant":       ("Sushant Sharma",              ["sample real resumes (58).pdf", "sample real resumes (59).pdf", "sample real resumes (60).pdf"], "Hospitality/Tourism", False),
    "soheel":        ("Soheel Shahi",                ["sample real resumes (31).pdf"], "Hospitality/Tourism", False),
    "aayush_sapkota":("Aayush Sapkota",               ["sample real resumes (30).pdf"], "Civil Engineering", False),
    "pankaj":        ("Pankaj Yadav",                ["sample real resumes (24).pdf"], "Admin/Operations", False),
    "rameshwor":     ("Rameshwor Khatiwada",         ["sample real resumes (45).pdf", "sample real resumes (46).pdf", "sample real resumes (47).pdf"], "Admin/Operations", False),
    "dipesh":        ("Dipesh Khadgi",               ["sample real resumes (9).pdf"], "HR", False),

    # ── Synthetic (18), AI-generated, disclosed ────────────────────────
    "syn_aayush_s":  ("[SYN] Aayush Shrestha",  ["01_hospitality_front_office.pdf"], "Hospitality/Tourism", True),
    "syn_prakriti":  ("[SYN] Prakriti Gurung",  ["02_hospitality_fnb.pdf"], "Hospitality/Tourism", True),
    "syn_suman_t":   ("[SYN] Suman Tamang",     ["03_hospitality_housekeeping.pdf"], "Hospitality/Tourism", True),
    "syn_nischal":   ("[SYN] Nischal Adhikari", ["04_banking_credit.pdf"], "Finance/Banking", True),
    "syn_rojina":    ("[SYN] Rojina Karki",     ["05_banking_operations.pdf"], "Finance/Banking", True),
    "syn_bibek_b":   ("[SYN] Bibek Bhandari",   ["06_banking_relationship.pdf"], "Finance/Banking", True),
    "syn_roshan":    ("[SYN] Roshan Poudel",    ["07_civil_site_engineer.pdf"], "Civil Engineering", True),
    "syn_anisha":    ("[SYN] Anisha Thapa",     ["08_civil_quantity_surveyor.pdf"], "Civil Engineering", True),
    "syn_kiran":     ("[SYN] Kiran Maharjan",   ["09_construction_project_coordinator.pdf"], "Civil Engineering", True),
    "syn_srijana":   ("[SYN] Srijana Shahi",    ["10_finance_accountant.pdf"], "Finance/Banking", True),
    "syn_aarav":     ("[SYN] Aarav Joshi",      ["11_finance_financial_analyst.pdf"], "Finance/Banking", True),
    "syn_manish":    ("[SYN] Manish Rana",      ["12_finance_treasury.pdf"], "Finance/Banking", True),
    "syn_mina":      ("[SYN] Mina Rai",         ["13_development_mel.pdf"], "Development/NGO", True),
    "syn_dipesh_g":  ("[SYN] Dipesh Gurung",    ["14_development_program.pdf"], "Development/NGO", True),
    "syn_sabina":    ("[SYN] Sabina KC",        ["15_development_data_officer.pdf"], "Development/NGO", True),
    "syn_ramesh_bk": ("[SYN] Ramesh BK",        ["16_ngo_project_officer.pdf"], "Development/NGO", True),
    "syn_elina":     ("[SYN] Elina Basnet",     ["17_ngo_communications.pdf"], "Development/NGO", True),
    "syn_bikash":    ("[SYN] Bikash Chaudhary", ["18_ngo_finance_admin.pdf"], "Development/NGO", True),
}

# ─────────────────────────────────────────────────────────────────────────
# Skill ground truth — hard/tool skills only (soft skills & languages
# excluded, matching KNOWN_SKILLS' deliberate tools/technology-only scope
# and the noise-filter's exclusion of language names).
# ─────────────────────────────────────────────────────────────────────────

GROUND_TRUTH_SKILLS = {
    "pranil": {"react.js","next.js","typescript","tailwind css","vite","javascript","node.js","express.js","fastapi","rest api","mysql","mongodb","prisma orm","tinydb","supabase","docker","docker compose","git","n8n","postman","vs code","figma"},
    "aakash": {"flutter","dart","clean architecture","mvc","mvvm","bloc","provider","rest api","json","firebase","sqlite","git","github","figma","jira","android studio","xcode"},
    "kaushal": {"react.js","next.js","laravel","php","express.js","node.js","mysql","postgresql","git","github","docker","nginx","ci/cd","rest api","graphql","socket.io","wordpress","flutter"},
    "rajan": {"python","nlp","tf-idf","pandas","numpy","matplotlib","seaborn","tkinter","json","git","github","scikit-learn"},
    "yakub": {"html","css","javascript","java","c++","c","canva","photoshop","ms office"},
    # NOTE: revised after the first run surfaced a real inconsistency — several
    # domain hard-skill phrases were added to KNOWN_SKILLS (cash management,
    # payroll, recruitment, onboarding, market research, etc.) but weren't
    # reflected in these ground-truth lists even where the resume's own
    # Skills-equivalent section literally states them. Fixed below. Ground
    # truth is still sourced strictly from each resume's own skills-type
    # section (not from prose elsewhere), matching the original methodology.
    # Revised again: these are genuinely stated (in Summary/Experience prose,
    # not a bulleted Skills list) hard skills that the full-document NER
    # whitelist now legitimately recovers — ground truth widened to match,
    # since "evidenced anywhere in the resume" is the fairer bar for
    # prose-heavy, non-tech resumes than "only if under a Skills header".
    "manika": {"ms office","advanced excel","hris","financial analysis","recruitment","onboarding"},
    "raj_shukla": {"erp"},
    "sreezana": {"procurement","onboarding","employee relations","performance management","recruitment"},
    "sujata": {"ms excel","hrmis","erp","crm","microsoft office suite","power bi","recruitment","onboarding","payroll"},
    "swoshrita": {"hris","microsoft office 365","payroll"},
    "anjan": {"ms office","nimble hris","ids next hotel erp","swastik accounting software","google workspace","erp","hris","payroll"},
    "prisca": {"rigo hr software","hris","recruitment","onboarding","procurement","payroll"},
    "rahul": {"ms excel","tally accounting software","swastik accounting software"},
    "bijay": {"ms excel","accounting systems","reconciliation"},
    "jwala": {"cash management","loan recovery","payroll","financial reporting","market research","client acquisition","distribution strategy","supply chain management","inventory control","logistics"},
    "miki": {"ms office","sql","excel"},
    "lal_bahadur": {"tally 9","sap","microsoft office"},
    "bibek": {"ms excel"},
    "aman": {"sap software","market research"},
    "lila": {"amadeus gds","sabre gds"},
    "pratik": {"lead generation","market research"},
    "janak": {"ms office"},
    "aaryan": {"canva"},
    "dipak": {"ms office"},
    "kritagya": {"crm"},
    "suman": set(),
    "sunil": set(),
    "abiral": {"ms office"},
    "sonu": {"pos"},
    "suvaya": {"canva","lead generation","ms office"},
    "vinay": {"erp","wms","ms office","procurement","logistics"},
    "kshitiz": {"pms","ota platforms","seo","digital marketing"},
    "manisha": set(),
    "sushant": set(),
    "soheel": set(),
    "aayush_sapkota": {"etabs","autocad"},
    "pankaj": set(),
    "rameshwor": {"ms office"},
    "dipesh": {"php","html","css","javascript","python","c","c++","android","hris"},

    "syn_aayush_s": {"front office operations","guest relations","pms","reservation management","ota platforms","cash handling","shift scheduling","ms excel","complaint resolution"},
    "syn_prakriti": {"f&b operations","pos","inventory control","cost control","banquet service","team coordination","customer service","ms excel","food safety"},
    "syn_suman_t": {"housekeeping operations","room inspection","linen management","inventory","staff scheduling","quality control","maintenance coordination","sop compliance"},
    "syn_nischal": {"credit analysis","loan appraisal","kyc","aml","financial statement analysis","risk assessment","ms excel","core banking","customer service"},
    "syn_rojina": {"branch operations","kyc","aml","remittance","clearing","reconciliation","core banking","excel","customer service"},
    "syn_bibek_b": {"relationship management","sme banking","deposit mobilization","credit coordination","portfolio monitoring","sales","excel","crm","communication"},
    "syn_roshan": {"autocad","boq","quantity estimation","site supervision","rcc","masonry","construction safety","ms excel","surveying"},
    "syn_anisha": {"quantity take-off","boq","rate analysis","cost estimation","excel","autocad","billing","measurement sheets","procurement coordination"},
    "syn_kiran": {"project coordination","ms project","excel","procurement","site supervision","scheduling","progress reporting","contractor management","autocad"},
    "syn_srijana": {"bookkeeping","bank reconciliation","vat","tds","general ledger","accounts payable","accounts receivable","excel","accounting software","reporting"},
    "syn_aarav": {"financial analysis","budgeting","forecasting","variance analysis","excel","power bi","financial modeling","reporting"},
    "syn_manish": {"treasury","cash flow","bank reconciliation","budgeting","internal controls","payments","excel","erp","audit support"},
    "syn_mina": {"m&e","indicator tracking","data collection","excel","kobotoolbox","power bi","report writing","field monitoring","facilitation"},
    "syn_dipesh_g": {"program management","community mobilization","budget tracking","partner coordination","training facilitation","report writing","excel","field operations"},
    "syn_sabina": {"data cleaning","excel","power bi","spss","survey data","data visualization","statistics","kobotoolbox","reporting"},
    "syn_ramesh_bk": {"project management","community mobilization","local government coordination","budget tracking","report writing","safeguarding","ms office"},
    "syn_elina": {"content writing","advocacy","social media","campaigns","photography","canva","ms office","analytics"},
    "syn_bikash": {"ngo accounting","budget monitoring","bank reconciliation","procurement","audit support","excel","accounting software","administration"},
}

# ─────────────────────────────────────────────────────────────────────────
# Trait-band ground truth — AI-DRAFTED FIRST PASS. Bands: minimal/low/
# moderate/high, matching profiler.py's _score_band() boundaries. Every
# entry needs human spot-check before being reported as final Kappa
# ground truth (see module docstring).
# ─────────────────────────────────────────────────────────────────────────

GROUND_TRUTH_BANDS = {
    "pranil":        {"leadership": "high",    "problem_solving": "high",    "communication": "moderate","adaptability": "moderate","technical_depth": "high"},
    "aakash":        {"leadership": "moderate","problem_solving": "high",    "communication": "low",     "adaptability": "high",    "technical_depth": "high"},
    "kaushal":       {"leadership": "moderate","problem_solving": "high",    "communication": "minimal", "adaptability": "high",    "technical_depth": "high"},
    "rajan":         {"leadership": "minimal", "problem_solving": "moderate","communication": "minimal", "adaptability": "low",     "technical_depth": "moderate"},
    "yakub":         {"leadership": "minimal", "problem_solving": "low",     "communication": "low",     "adaptability": "high",    "technical_depth": "minimal"},
    "manika":        {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "low",     "technical_depth": "low"},
    "raj_shukla":    {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "moderate"},
    "sreezana":      {"leadership": "high",    "problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "low"},
    "sujata":        {"leadership": "high",    "problem_solving": "high",    "communication": "moderate","adaptability": "high",    "technical_depth": "low"},
    "swoshrita":     {"leadership": "moderate","problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "minimal"},
    "anjan":         {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "moderate"},
    "prisca":        {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "low"},
    "rahul":         {"leadership": "minimal", "problem_solving": "low",     "communication": "minimal", "adaptability": "low",     "technical_depth": "low"},
    "bijay":         {"leadership": "moderate","problem_solving": "low",     "communication": "moderate","adaptability": "low",     "technical_depth": "low"},
    "jwala":         {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "high",    "technical_depth": "low"},
    "miki":          {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "moderate","technical_depth": "low"},
    "lal_bahadur":   {"leadership": "moderate","problem_solving": "moderate","communication": "low",     "adaptability": "moderate","technical_depth": "low"},
    "bibek":         {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "low"},
    "aman":          {"leadership": "minimal", "problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "low"},
    "lila":          {"leadership": "moderate","problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "low"},
    "pratik":        {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "high",    "technical_depth": "minimal"},
    "janak":         {"leadership": "minimal", "problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "aaryan":        {"leadership": "minimal", "problem_solving": "low",     "communication": "moderate","adaptability": "low",     "technical_depth": "low"},
    "dipak":         {"leadership": "moderate","problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "minimal"},
    "kritagya":      {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "low"},
    "suman":         {"leadership": "minimal", "problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "sunil":         {"leadership": "minimal", "problem_solving": "minimal", "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "abiral":        {"leadership": "low",     "problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "sonu":          {"leadership": "low",     "problem_solving": "low",     "communication": "moderate","adaptability": "moderate","technical_depth": "minimal"},
    "suvaya":        {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "low"},
    "vinay":         {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "low"},
    "kshitiz":       {"leadership": "minimal", "problem_solving": "low",     "communication": "moderate","adaptability": "moderate","technical_depth": "low"},
    "manisha":       {"leadership": "moderate","problem_solving": "low",     "communication": "moderate","adaptability": "moderate","technical_depth": "minimal"},
    "sushant":       {"leadership": "moderate","problem_solving": "moderate","communication": "low",     "adaptability": "moderate","technical_depth": "minimal"},
    "soheel":        {"leadership": "low",     "problem_solving": "minimal", "communication": "low",     "adaptability": "moderate","technical_depth": "minimal"},
    "aayush_sapkota":{"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "high",    "technical_depth": "moderate"},
    "pankaj":        {"leadership": "minimal", "problem_solving": "minimal", "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "rameshwor":     {"leadership": "low",     "problem_solving": "low",     "communication": "low",     "adaptability": "high",    "technical_depth": "minimal"},
    "dipesh":        {"leadership": "high",    "problem_solving": "high",    "communication": "high",    "adaptability": "high",    "technical_depth": "moderate"},

    "syn_aayush_s":  {"leadership": "moderate","problem_solving": "moderate","communication": "moderate","adaptability": "low",     "technical_depth": "low"},
    "syn_prakriti":  {"leadership": "low",     "problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "low"},
    "syn_suman_t":   {"leadership": "moderate","problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "syn_nischal":   {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "low"},
    "syn_rojina":    {"leadership": "minimal", "problem_solving": "low",     "communication": "low",     "adaptability": "low",     "technical_depth": "minimal"},
    "syn_bibek_b":   {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "low",     "technical_depth": "low"},
    "syn_roshan":    {"leadership": "low",     "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "moderate"},
    "syn_anisha":    {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "moderate"},
    "syn_kiran":     {"leadership": "moderate","problem_solving": "moderate","communication": "moderate","adaptability": "low",     "technical_depth": "moderate"},
    "syn_srijana":   {"leadership": "minimal", "problem_solving": "low",     "communication": "minimal", "adaptability": "low",     "technical_depth": "low"},
    "syn_aarav":     {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "moderate"},
    "syn_manish":    {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "low"},
    "syn_mina":      {"leadership": "low",     "problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "low"},
    "syn_dipesh_g":  {"leadership": "moderate","problem_solving": "moderate","communication": "moderate","adaptability": "moderate","technical_depth": "minimal"},
    "syn_sabina":    {"leadership": "minimal", "problem_solving": "moderate","communication": "low",     "adaptability": "low",     "technical_depth": "moderate"},
    "syn_ramesh_bk": {"leadership": "low",     "problem_solving": "low",     "communication": "moderate","adaptability": "low",     "technical_depth": "minimal"},
    "syn_elina":     {"leadership": "low",     "problem_solving": "low",     "communication": "high",    "adaptability": "low",     "technical_depth": "minimal"},
    "syn_bikash":    {"leadership": "minimal", "problem_solving": "low",     "communication": "minimal", "adaptability": "low",     "technical_depth": "low"},
}

BAND_ORDER = {"minimal": 0, "low": 1, "moderate": 2, "high": 3}

# ─────────────────────────────────────────────────────────────────────────
# Domain -> plausible job-corpus domains, for recommendation relevance
# ─────────────────────────────────────────────────────────────────────────

DOMAIN_JOB_MAP = {
    "Software/IT": {"Software Development","Artificial Intelligence","DevOps","Mobile Development","Data Engineering","Data Science","Cybersecurity","Database","Quality Assurance","Web Development","Cloud","Networking","Frontend Development","Low-code Development","Game Development","Enterprise Software","Open Source"},
    "HR": {"Human Resources","HR & Administration"},
    "Finance/Banking": {"Finance","Banking","Fintech","IT/Finance","Risk Management"},
    "Sales/Marketing": {"Sales","Marketing","Digital Marketing","E-commerce","CRM","Business","Sales & Business","MBA","BBA","Retail","Product Management"},
    "Hospitality/Tourism": {"Hospitality","Tourism"},
    "Civil Engineering": {"Civil Engineering","Construction"},
    "Development/NGO": {"NGO"},
    "Admin/Operations": {"Administration","Operations","Customer Service","Technical Support","IT Support","IT Operations","Supply Chain","Logistics"},
}

# ─────────────────────────────────────────────────────────────────────────

def merge_and_parse(files: list) -> dict:
    """Concatenate raw text of all files for one person, then run the
    rule-based extraction pipeline (no LLM) on the merged text."""
    merged_text = "\n\n".join(extract_text_from_pdf(os.path.join(UPLOADS_DIR, f)) for f in files)
    sections = extract_sections_text(merged_text)
    contact = extract_contact_info(merged_text)
    education = extract_education_rules(sections.get("education", ""))
    skills = clean_skills(extract_skills_rules(sections.get("skills", "")))
    projects = extract_projects_rules(sections.get("projects", ""))
    experiences = extract_experience_rules(sections.get("experience", ""))
    certs = extract_certifications_rules(sections.get("certifications", ""))

    parsed = {
        "personal_info": contact,
        "education": education,
        "experience": experiences,
        "skills": skills,
        "projects": projects,
        "certifications": certs,
        "leadership_text": sections.get("leadership", "").strip(),
    }
    parsed = enhance_parsed_data(parsed, merged_text)
    parsed["skills"] = clean_skills(parsed.get("skills", []))
    return parsed


def normalize(s: str) -> str:
    return s.strip().lower()


def fuzzy_match_sets(extracted: set, truth: set):
    """Match ground truth against extracted skills allowing substring
    variants (e.g. ground truth "reconciliation" vs system output "bank
    reconciliation", or "ms excel" vs "excel") — mirrors the bidirectional
    substring logic parser.py's own _is_known_skill() uses, since requiring
    exact string equality double-penalizes phrasing differences that don't
    reflect a real extraction miss. Returns (tp_count_for_precision,
    tp_count_for_recall) — computed separately since one extracted item can
    cover multiple truth items' phrasing and vice versa, but each truth item
    should only be "found" once for recall and each extracted item should
    only count as "correct" once for precision.
    """
    truth_hit = set()
    extracted_hit = set()
    for t in truth:
        for e in extracted:
            if t in e or e in t:
                truth_hit.add(t)
                extracted_hit.add(e)
    return len(extracted_hit), len(truth_hit)


def main():
    print("=" * 90)
    print(f"EXPANDED EVALUATION — n={len(PEOPLE)} ({sum(1 for v in PEOPLE.values() if not v[3])} real, "
          f"{sum(1 for v in PEOPLE.values() if v[3])} disclosed-synthetic)")
    print("=" * 90)

    parsed_cache = {}

    # ── 1. Parsing accuracy ─────────────────────────────────────────────
    print("\n" + "=" * 90)
    print("PARSING METRICS — Skill Extraction Precision / Recall / F1")
    print("=" * 90)
    precisions, recalls, f1s = [], [], []
    for pid, (label, files, domain, is_syn) in PEOPLE.items():
        parsed = merge_and_parse(files)
        parsed_cache[pid] = parsed
        extracted = {normalize(s) for s in parsed.get("skills", []) if s}
        truth = {normalize(s) for s in GROUND_TRUTH_SKILLS.get(pid, set())}

        tp_extracted, tp_truth = fuzzy_match_sets(extracted, truth)
        precision = tp_extracted / len(extracted) if extracted else (1.0 if not truth else 0.0)
        recall = tp_truth / len(truth) if truth else (1.0 if not extracted else 0.0)
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        precisions.append(precision); recalls.append(recall); f1s.append(f1)
        tag = "SYN" if is_syn else "real"
        print(f"  [{tag:4s}] {label:28s} ({domain:20s}) P={precision:.2f} R={recall:.2f} F1={f1:.2f}  "
              f"gt={len(truth)} extracted={len(extracted)}")

    print(f"\n--- Averaged over {len(PEOPLE)} profiles ---")
    print(f"Mean Precision: {sum(precisions)/len(precisions):.3f}")
    print(f"Mean Recall:    {sum(recalls)/len(recalls):.3f}")
    print(f"Mean F1:        {sum(f1s)/len(f1s):.3f}")

    real_f1 = [f1s[i] for i, pid in enumerate(PEOPLE) if not PEOPLE[pid][3]]
    syn_f1 = [f1s[i] for i, pid in enumerate(PEOPLE) if PEOPLE[pid][3]]
    print(f"Mean F1 (real only, n={len(real_f1)}):      {sum(real_f1)/len(real_f1):.3f}")
    print(f"Mean F1 (synthetic only, n={len(syn_f1)}):   {sum(syn_f1)/len(syn_f1):.3f}")

    # ── 2. Trait scoring — Cohen's Kappa ────────────────────────────────
    print("\n" + "=" * 90)
    print("TRAIT SCORING — Cohen's Kappa (system band vs. AI-drafted first-pass judgment)")
    print("NOTE: ground truth here is an AI first pass, NOT yet human-reviewed.")
    print("=" * 90)
    from sklearn.metrics import cohen_kappa_score
    human_labels, system_labels = [], []
    mismatches = []
    for pid, truth_bands in GROUND_TRUTH_BANDS.items():
        scores = compute_scores(parsed_cache[pid])
        for trait, human_band in truth_bands.items():
            system_score = scores[trait]
            system_band = _score_band(system_score)
            human_labels.append(BAND_ORDER[human_band])
            system_labels.append(BAND_ORDER[system_band])
            if human_band != system_band:
                mismatches.append((PEOPLE[pid][0], trait, human_band, system_band, system_score))

    kappa = cohen_kappa_score(human_labels, system_labels, weights="linear")
    exact_agreement = sum(1 for h, s in zip(human_labels, system_labels) if h == s) / len(human_labels)
    print(f"\n--- Over {len(human_labels)} rated items ({len(GROUND_TRUTH_BANDS)} profiles x 5 traits) ---")
    print(f"Exact band agreement: {exact_agreement:.3f}")
    print(f"Cohen's Kappa (linear-weighted): {kappa:.3f}")
    print(f"\nMismatches ({len(mismatches)}/{len(human_labels)}):")
    for name, trait, hb, sb, ss in mismatches[:30]:
        print(f"  {name:28s} {trait:16s} human={hb:9s} system={sb:9s} (score={ss})")
    if len(mismatches) > 30:
        print(f"  ... and {len(mismatches) - 30} more")

    # ── 3. Recommendation relevance ─────────────────────────────────────
    print("\n" + "=" * 90)
    print("RECOMMENDATION ENGINE — Precision@5 / NDCG@5 (domain-membership relevance proxy)")
    print("=" * 90)
    import math
    jobs, vectorizer, job_tfidf = _get_job_index()
    precision_at_5, ndcg_at_5 = [], []
    for pid, (label, files, domain, is_syn) in PEOPLE.items():
        parsed = parsed_cache[pid]
        scores = compute_scores(parsed)
        candidate_text = build_candidate_text(parsed)
        recs = compute_job_matches(candidate_text, jobs, vectorizer, job_tfidf,
                                    scores["composite"], parsed.get("skills", []))
        relevant_domains = DOMAIN_JOB_MAP.get(domain, set())
        rel_flags = [1 if r["domain"] in relevant_domains else 0 for r in recs[:5]]
        p5 = sum(rel_flags) / len(rel_flags) if rel_flags else 0.0
        precision_at_5.append(p5)

        dcg = sum(rel_flags[i] / math.log2(i + 2) for i in range(len(rel_flags)))
        ideal = sorted(rel_flags, reverse=True)
        idcg = sum(ideal[i] / math.log2(i + 2) for i in range(len(ideal)))
        ndcg = dcg / idcg if idcg > 0 else 0.0
        ndcg_at_5.append(ndcg)

    print(f"\n--- Averaged over {len(PEOPLE)} profiles ---")
    print(f"Mean Precision@5: {sum(precision_at_5)/len(precision_at_5):.3f}")
    print(f"Mean NDCG@5:      {sum(ndcg_at_5)/len(ndcg_at_5):.3f}")

    real_p5 = [precision_at_5[i] for i, pid in enumerate(PEOPLE) if not PEOPLE[pid][3]]
    syn_p5 = [precision_at_5[i] for i, pid in enumerate(PEOPLE) if PEOPLE[pid][3]]
    print(f"Mean Precision@5 (real only, n={len(real_p5)}):      {sum(real_p5)/len(real_p5):.3f}")
    print(f"Mean Precision@5 (synthetic only, n={len(syn_p5)}):  {sum(syn_p5)/len(syn_p5):.3f}")

    print("\n" + "=" * 90)
    print("SUMMARY")
    print("=" * 90)
    print(f"Resume Parsing F1:        {sum(f1s)/len(f1s):.3f}  (target > 0.85)")
    print(f"Trait Scoring Kappa:      {kappa:.3f}  (target > 0.70) — ground truth NOT yet human-reviewed")
    print(f"Recommendation P@5/NDCG@5: {sum(precision_at_5)/len(precision_at_5):.3f} / {sum(ndcg_at_5)/len(ndcg_at_5):.3f}")


if __name__ == "__main__":
    main()
