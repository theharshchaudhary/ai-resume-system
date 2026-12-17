"""Writing help: stronger resume bullets, a summary, a cover letter, and
Word (.docx) files of both.

Every function asks the configured AI first and falls back to simple rules
or a template, so the feature still works with no AI set up at all.
"""
import io
import json
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Inches, RGBColor

from app.agents.ats import _has, compute_match, extract_requirements
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_agent

MAX_BULLET_CHARS = 400
MAX_LETTER_CHARS = 6000

# ─── Bullets ─────────────────────────────────────────────────────────────────

WEAK_OPENERS = [
    (r"i was responsible for", "Owned"),
    (r"was responsible for", "Owned"),
    (r"responsible for", "Owned"),
    (r"i worked on", "Built"),
    (r"worked on", "Built"),
    (r"was involved in", "Contributed to"),
    (r"involved in", "Contributed to"),
    (r"helped with", "Supported"),
    (r"helped to", "Helped"),
    (r"assisted in", "Supported"),
    (r"assisted with", "Supported"),
    (r"participated in", "Took part in"),
    (r"tasked with", "Delivered"),
    (r"handled", "Managed"),
    (r"did", "Completed"),
    (r"made", "Built"),
]

TIP_NUMBER = "Add a number if you can: how many users, how much faster, how much money or time saved."
TIP_LONG = "Long bullet: recruiters skim, so keep it to one line or two."


def split_bullets(text: str) -> list[str]:
    """A description as separate bullet lines: one per line or sentence."""
    text = (text or "").replace("\r", "")
    parts = []
    for line in text.split("\n"):
        line = line.strip().lstrip("•·-*▪●◦ ").strip()
        if not line:
            continue
        parts.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", line) if s.strip())
    return parts


def polish_bullet(bullet: str) -> str:
    """Rule-based clean-up: strong opening verb, capital letter, no final full stop."""
    b = re.sub(r"\s+", " ", bullet).strip().rstrip(".;,")
    b = re.sub(r"^i\s+", "", b, flags=re.I) if re.match(r"^i\s+\w+ed\b", b, re.I) else b
    low = b.lower()
    for weak, strong in WEAK_OPENERS:
        if re.match(weak + r"\b", low):
            b = strong + b[len(weak):]
            break
    return b[:1].upper() + b[1:]


def bullet_tips(bullets: list[str]) -> list[str]:
    tips = []
    if bullets and not any(re.search(r"\d", b) for b in bullets):
        tips.append(TIP_NUMBER)
    if any(len(b) > 220 for b in bullets):
        tips.append(TIP_LONG)
    return tips


def _entries(parsed: dict) -> list[dict]:
    """The parts of a resume worth rewriting, each with a stable id."""
    out = []
    for i, e in enumerate(parsed.get("experience") or []):
        text = e.get("raw_description") or e.get("description") or ""
        title = " — ".join(x for x in (e.get("title"), e.get("company")) if x)
        out.append({"id": f"exp-{i}", "section": "experience", "title": title or "Experience", "bullets": split_bullets(text)})
    for i, p in enumerate(parsed.get("projects") or []):
        text = p.get("raw_description") or p.get("description") or ""
        out.append({"id": f"proj-{i}", "section": "project", "title": p.get("name") or "Project", "bullets": split_bullets(text)})
    return [e for e in out if e["bullets"]]


def _skills_first(parsed: dict, jd: str) -> list[str]:
    skills = parsed.get("skills") or []
    if not jd:
        return skills
    jd_l = jd.lower()
    return sorted(skills, key=lambda s: not _has(s.lower(), jd_l))


def _lower_first(s: str) -> str:
    """'Good knowledge of Python' -> 'good knowledge of Python'; leaves 'REST APIs' alone."""
    return s if len(s) > 1 and s[1].isupper() else s[:1].lower() + s[1:]


def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def template_summary(parsed: dict, jd: str = "", first_person: bool = False) -> str:
    exp = parsed.get("experience") or []
    edu = parsed.get("education") or []
    projects = parsed.get("projects") or []
    skills = _skills_first(parsed, jd)[:5]
    if exp and exp[0].get("title"):
        head = exp[0]["title"]
    elif edu and edu[0].get("degree"):
        head = f"{edu[0]['degree']} student"
    else:
        head = "Candidate"
    s = f"I am {_article(head)} {head}" if first_person else head
    if skills:
        s += f" with hands-on experience in {', '.join(skills[:-1])}{' and ' if len(skills) > 1 else ''}{skills[-1]}"
    s += "."
    if projects:
        names = [p["name"] for p in projects[:2] if p.get("name")]
        if names:
            s += f" {'I built' if first_person else 'Built'} {' and '.join(names)}."
    return s


def _json_from(reply: str):
    m = re.search(r"\{.*\}", reply or "", re.S)
    if not m:
        raise ValueError("no JSON")
    return json.loads(m.group(0))


def _facts(parsed: dict) -> str:
    """A compact, prompt-friendly view of the resume (no contact details)."""
    keep = {k: parsed.get(k) for k in ("education", "skills", "certifications")}
    keep["experience"] = [
        {k: e.get(k) for k in ("title", "company", "duration")} | {"text": e.get("raw_description") or e.get("description")}
        for e in parsed.get("experience") or []
    ]
    keep["projects"] = [
        {"name": p.get("name"), "technologies": p.get("technologies"), "text": p.get("raw_description") or p.get("description")}
        for p in parsed.get("projects") or []
    ]
    return json.dumps(keep, ensure_ascii=False)[:8000]


BUZZ = (r"(?:results[- ]driven|results[- ]oriented|highly[- ]skilled|highly[- ]motivated|self[- ]motivated|"
        r"detail[- ]oriented|passionate|dynamic|hard[- ]?working|motivated)")


def strip_buzzwords(text: str) -> str:
    """Small models ignore "no buzzwords"; drop the empty adjectives they still write."""
    def with_article(m):  # "a highly skilled engineer" -> "an engineer"
        word = "an" if m.group(2)[0].lower() in "aeiou" else "a"
        return (word.capitalize() if m.group(1)[0].isupper() else word) + " " + m.group(2)
    out = re.sub(r"\b(an?)\s+" + BUZZ + r"\s+(\w)", with_article, text, flags=re.I)
    out = re.sub(r"\b" + BUZZ + r"\s+", "", out, flags=re.I)
    return out[:1].upper() + out[1:]


def _ai_improve(entries: list[dict], parsed: dict, jd: str) -> dict | None:
    payload = [{"id": e["id"], "title": e["title"], "bullets": e["bullets"]} for e in entries]
    prompt = f"""You are an expert resume editor. Rewrite each entry's bullets so they are stronger.

Rules:
- Keep every fact, number, tool and name. NEVER invent numbers, tools, results or experience.
- A number must keep its meaning: "a library of 4,000 books" must NOT become "processed 4,000 issues".
- Start each bullet with a strong past-tense action verb (Built, Cut, Led, Designed...). If a bullet starts
  with a noun, add the verb: "Stock tracking for a small shop" -> "Built stock tracking for a small shop".
- One idea per bullet, at most 30 words, no full stop at the end, no first person.
- Return the same number of bullets or fewer for each id.
- Also write "summary": 2-3 sentences for the top of the resume. Name the candidate's real title or degree
  and 3-5 of their real skills. No buzzwords ("results-driven", "passionate", "proven track record").
{"- Where the facts support it, use the wording of this job description: " + jd[:3000] if jd else ""}

Resume facts: {_facts(parsed)}

Entries: {json.dumps(payload, ensure_ascii=False)}

Reply with JSON only, exactly this shape:
{{"summary": "...", "entries": [{{"id": "exp-0", "bullets": ["...", "..."]}}]}}"""
    data = None
    for attempt in range(2):  # small local models sometimes break the JSON once
        try:
            data = _json_from(llm_chat([{"role": "user", "content": prompt}], tag="Writer", max_tokens=3000))
            break
        except LLMUnavailable:
            break
        except (ValueError, json.JSONDecodeError):
            log_agent("Writer", f"AI reply was not valid JSON (try {attempt + 1})")
    if not isinstance(data, dict):
        log_agent("Writer", "AI rewrite unavailable, using rules")
        return None
    result = {"summary": strip_buzzwords(str(data.get("summary") or "").strip())[:800], "entries": {}}
    for item in data.get("entries") or []:
        if not isinstance(item, dict):
            continue
        bullets = [str(b).strip().rstrip(".")[:MAX_BULLET_CHARS] for b in item.get("bullets") or [] if str(b).strip()]
        if bullets:
            result["entries"][str(item.get("id"))] = bullets
    return result


def _numbers(text: str) -> set[str]:
    """Numbers in a text, "4,000" and "4000" alike."""
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def improve_resume(parsed: dict, jd: str = "") -> dict:
    """Before/after for every experience and project entry, plus a summary."""
    jd = (jd or "").strip()
    entries = _entries(parsed)
    ai = _ai_improve(entries, parsed, jd) if entries or parsed.get("skills") else None

    items = []
    for e in entries:
        ai_after = (ai or {}).get("entries", {}).get(e["id"])
        if ai_after:
            # a rewritten bullet may not bring in a number the CV never had (e.g. a made-up "87%")
            known = _numbers(" ".join(e["bullets"]))
            ai_after = [b if _numbers(b) <= known or i >= len(e["bullets"]) else e["bullets"][i]
                        for i, b in enumerate(ai_after)]
        # never more bullets than the CV had: extra ones are things the AI made up
        after = [polish_bullet(b) for b in ai_after[:len(e["bullets"]) or None]] if ai_after else [polish_bullet(b) for b in e["bullets"]]
        items.append({
            "id": e["id"],
            "section": e["section"],
            "title": e["title"],
            "before": e["bullets"],
            "after": after,
            "tips": bullet_tips(after),
        })

    missing = []
    if jd:
        reqs = extract_requirements(jd)
        if reqs:
            match = compute_match(reqs, parsed)
            missing = [m["requirement"] for m in match["missing"]]

    return {
        "ai": ai is not None,
        "summary": (ai or {}).get("summary") or template_summary(parsed, jd),
        "items": items,
        "missing": missing,
    }


# ─── Cover letter ────────────────────────────────────────────────────────────

TONES = {
    "professional": "formal and polite",
    "friendly": "warm and conversational, still professional",
    "confident": "direct and confident, without arrogance",
}


def template_cover_letter(parsed: dict, jd: str, company: str, role: str) -> str:
    info = parsed.get("personal_info") or {}
    name = info.get("name") or "Your Name"
    company = company or "your company"
    position = f"the {role} position" if role else "this position"
    exp = parsed.get("experience") or []
    projects = parsed.get("projects") or []

    paras = [f"I am writing to apply for {position} at {company}. {template_summary(parsed, jd, first_person=True)}"]

    middle = []
    if exp:
        e = exp[0]
        bullets = split_bullets(e.get("raw_description") or e.get("description") or "")
        where = f"As {e.get('title') or 'a team member'}{' at ' + e['company'] if e.get('company') else ''}"
        if bullets:
            first = polish_bullet(bullets[0])
            middle.append(f"{where}, I {_lower_first(first)}.")
        else:
            middle.append(f"{where}, I worked on real projects with a team.")
    if projects:
        p = projects[0]
        desc = split_bullets(p.get("raw_description") or p.get("description") or "")
        line = f"I also built {p.get('name') or 'a project'}"
        if p.get("technologies"):
            line += f" with {', '.join(p['technologies'][:3])}"
        middle.append(line + (f": {_lower_first(desc[0]).rstrip('.')}." if desc else "."))
    if middle:
        paras.append(" ".join(middle))

    reqs = extract_requirements(jd) if jd else []
    if reqs:
        found = [m["requirement"].rstrip(".") for m in compute_match(reqs, parsed)["matched"]
                 if not re.search(r"\b(degree|bachelor|master|graduate)", m["requirement"], re.I)][:3]
        if found:
            paras.append("Your posting asks for " + "; ".join(_lower_first(r) for r in found)
                         + ". These are things I have already done in practice.")

    paras.append(f"I would welcome the chance to discuss how I can contribute to {company}. Thank you for your time.")
    contact = " | ".join(x for x in (info.get("email"), info.get("phone")) if x)
    sign = f"Sincerely,\n{name}" + (f"\n{contact}" if contact else "")
    return "Dear Hiring Manager,\n\n" + "\n\n".join(paras) + "\n\n" + sign


def cover_letter(parsed: dict, jd: str, company: str = "", role: str = "", tone: str = "professional") -> dict:
    jd, company, role = (jd or "").strip(), (company or "").strip()[:120], (role or "").strip()[:120]
    tone = tone if tone in TONES else "professional"
    info = parsed.get("personal_info") or {}
    lacks = []
    reqs = extract_requirements(jd) if jd else []
    if reqs:
        m = compute_match(reqs, parsed)
        lacks = [i["requirement"] for i in m["missing"] + m["partial"]]
    prompt = f"""Write a cover letter for this candidate.

Role: {role or "(take it from the job description)"}
Company: {company or "(take it from the job description, else write 'your company')"}
Tone: {TONES[tone]}
Job description: {jd[:4000] or "(none given: write a general letter for the candidate's field)"}
Candidate facts: {_facts(parsed)}
Candidate name: {info.get("name") or "the candidate"}

Rules:
- 250-350 words, 3-4 short paragraphs, start with "Dear Hiring Manager,".
- Use only facts given above. NEVER invent employers, numbers, degrees or skills.
{"- The candidate does NOT have these, so never claim them (you may say they are keen to learn one): " + "; ".join(lacks) if lacks else ""}
- Link 2-3 real achievements to what the job asks for.
- End with "Sincerely," and the candidate's name on the next line.
- Plain text only: no markdown, no placeholders in brackets, no subject line.

Reply with the letter only."""
    try:
        text = llm_chat([{"role": "user", "content": prompt}], tag="Writer", max_tokens=1500).strip()
        text = re.sub(r"^```\w*\n?|```$", "", text).strip()
        if len(text) < 200:
            raise ValueError("too short")
        return {"ai": True, "text": text[:MAX_LETTER_CHARS]}
    except (LLMUnavailable, ValueError) as e:
        log_agent("Writer", f"AI cover letter unavailable, using template ({type(e).__name__})")
        return {"ai": False, "text": template_cover_letter(parsed, jd, company, role)}


# ─── Word files ──────────────────────────────────────────────────────────────

ACCENT = RGBColor(0x0C, 0x4A, 0x6E)


def _base_document() -> Document:
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Inches(0.7)
        s.left_margin = s.right_margin = Inches(0.8)
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.paragraph_format.space_after = Pt(2)
    return doc


def _heading(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text.upper())
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = ACCENT


def _entry_line(doc, left: str, right: str = ""):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    r = p.add_run(left)
    r.bold = True
    if right:
        p.add_run("   " + right).italic = True


def _bullets(doc, bullets: list[str]):
    for b in bullets:
        doc.add_paragraph(b, style="List Bullet")


def _to_bytes(doc) -> bytes:
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _clean_lines(text: str, limit: int = MAX_BULLET_CHARS) -> list[str]:
    return [l.strip().lstrip("•·-* ").strip()[:limit] for l in (text or "").split("\n") if l.strip()][:12]


def resume_docx(parsed: dict, summary: str, edited: dict[str, str]) -> bytes:
    """The resume as a clean one-column Word file. `edited` maps entry ids
    (exp-0, proj-1...) to the user's final bullet text, one bullet per line."""
    info = parsed.get("personal_info") or {}
    doc = _base_document()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(info.get("name") or "Your Name")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = ACCENT
    contact = " | ".join(x for x in (info.get(k) for k in ("email", "phone", "linkedin", "github", "portfolio")) if x)
    if contact:
        c = doc.add_paragraph(contact)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if summary.strip():
        _heading(doc, "Summary")
        doc.add_paragraph(summary.strip()[:1200])

    exp = parsed.get("experience") or []
    if exp:
        _heading(doc, "Experience")
        for i, e in enumerate(exp):
            _entry_line(doc, " — ".join(x for x in (e.get("title"), e.get("company")) if x), e.get("duration") or "")
            key = f"exp-{i}"
            _bullets(doc, _clean_lines(edited[key]) if key in edited else split_bullets(e.get("raw_description") or e.get("description") or ""))

    projects = parsed.get("projects") or []
    if projects:
        _heading(doc, "Projects")
        for i, pr in enumerate(projects):
            _entry_line(doc, pr.get("name") or "Project", ", ".join(pr.get("technologies") or []))
            key = f"proj-{i}"
            _bullets(doc, _clean_lines(edited[key]) if key in edited else split_bullets(pr.get("raw_description") or pr.get("description") or ""))

    edu = parsed.get("education") or []
    if edu:
        _heading(doc, "Education")
        for e in edu:
            _entry_line(doc, e.get("degree") or "", e.get("year") or "")
            extra = ", ".join(x for x in (e.get("institution"), f"GPA {e['gpa']}" if e.get("gpa") else "") if x)
            if extra:
                doc.add_paragraph(extra)

    skills = parsed.get("skills") or []
    if skills:
        _heading(doc, "Skills")
        doc.add_paragraph(", ".join(skills))

    certs = parsed.get("certifications") or []
    if certs:
        _heading(doc, "Certifications")
        _bullets(doc, [" — ".join(x for x in (c.get("name"), c.get("issuer"), c.get("year")) if x) for c in certs if c.get("name")])

    return _to_bytes(doc)


def letter_docx(text: str) -> bytes:
    doc = _base_document()
    doc.styles["Normal"].font.size = Pt(11)
    for para in re.split(r"\n\s*\n", (text or "").strip()[:MAX_LETTER_CHARS]):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(10)
        lines = para.split("\n")
        for i, line in enumerate(lines):
            p.add_run(line.strip())
            if i < len(lines) - 1:
                p.add_run().add_break()
    return _to_bytes(doc)
