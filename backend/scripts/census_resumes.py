"""
Fast, LLM-free census of every real resume in uploads/ — reuses the Parser
Agent's rule-based extraction functions directly (skips generate_descriptions_with_llm,
the only step that needs Ollama running) to quickly summarize name/education/
skills/experience/domain-signal across all files, for selecting a diverse
evaluation subset without hand-reading every PDF as an image.

Run: venv\\Scripts\\python.exe scripts\\census_resumes.py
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

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")

EXCLUDE = {
    "1_cv.pdf", "1_1_cv.pdf", "6_cv.pdf",  # known synthetic stub fixtures
}
SYNTHETIC_PREFIX_RE = None  # the 18 NN_domain_role.pdf files are handled separately below


def is_synthetic_domain_filler(filename: str) -> bool:
    import re
    return bool(re.match(r"^\d{2}_(hospitality|banking|civil|construction|finance|development|ngo)_", filename))


def census_one(path: str):
    text = extract_text_from_pdf(path)
    sections = extract_sections_text(text)
    contact = extract_contact_info(text)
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
    parsed = enhance_parsed_data(parsed, text)
    parsed["skills"] = clean_skills(parsed.get("skills", []))
    return parsed, text, list(sections.keys())


def main():
    dump_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw_text_dump.txt")
    files = sorted(f for f in os.listdir(UPLOADS_DIR) if f.lower().endswith((".pdf",)))
    real_files = [f for f in files if f not in EXCLUDE and not is_synthetic_domain_filler(f)]
    synthetic_files = [f for f in files if is_synthetic_domain_filler(f)]

    print(f"Total PDF files: {len(files)}")
    print(f"Excluded (known stub fixtures): {sorted(EXCLUDE & set(files))}")
    print(f"Synthetic domain-filler files (excluded from census): {len(synthetic_files)}")
    print(f"Real files to census: {len(real_files)}")
    print("=" * 100)

    dump_lines = []
    for fname in real_files:
        path = os.path.join(UPLOADS_DIR, fname)
        try:
            p, raw_text, section_keys = census_one(path)
        except Exception as e:
            print(f"\n[ERROR] {fname}: {e}")
            continue

        name = p["personal_info"].get("name") or "?"
        edu = p["education"][0] if p["education"] else {}
        degree = edu.get("degree", "?")
        top_exp = p["experience"][0] if p["experience"] else {}
        exp_title = top_exp.get("title", "")
        exp_company = top_exp.get("company", "")
        n_exp = len(p["experience"])
        n_proj = len(p["projects"])
        skills_preview = ", ".join(p["skills"][:15])

        print(f"\n{fname}")
        print(f"  name: {name}")
        print(f"  degree: {degree}")
        print(f"  experience ({n_exp}): {exp_title} @ {exp_company}" + (" ..." if n_exp > 1 else ""))
        print(f"  projects: {n_proj}")
        print(f"  sections detected: {section_keys}")
        print(f"  skills ({len(p['skills'])}): {skills_preview}")

        dump_lines.append(f"\n{'=' * 100}\nFILE: {fname}\n{'=' * 100}\n{raw_text}")

    with open(dump_path, "w", encoding="utf-8") as f:
        f.write("\n".join(dump_lines))
    print(f"\n\nRaw text dump written to: {dump_path}")


if __name__ == "__main__":
    main()
