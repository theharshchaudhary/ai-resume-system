# -*- coding: utf-8 -*-
import docx
import copy

path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)


def find_para(needle):
    for p in doc.paragraphs:
        if needle in p.text:
            return p
    raise ValueError(f"not found: {needle[:60]!r}")


def replace_para_text(para, new_text):
    runs = para.runs
    if not runs:
        para.add_run(new_text)
        return
    runs[0].text = new_text
    for r in runs[1:]:
        r.text = ""


def insert_paragraph_after(paragraph, text, style_name=None):
    new_p = copy.deepcopy(paragraph._p)
    # strip all runs from the clone, then add one run with the new text
    for child in list(new_p):
        if child.tag.endswith("}r"):
            new_p.remove(child)
    paragraph._p.addnext(new_p)
    from docx.text.paragraph import Paragraph
    new_para = Paragraph(new_p, paragraph._parent)
    new_para.add_run(text)
    if style_name:
        new_para.style = doc.styles[style_name]
    return new_para


# ── 1. Split the 12.1 methodology block into real separate paragraphs ──
p1 = find_para("Ground truth for skill lists was hand-transcribed")
parts = p1.text.split("\n\n")
assert len(parts) == 3, f"expected 3 parts, got {len(parts)}: {[x[:40] for x in parts]}"
replace_para_text(p1, parts[0])
p2 = insert_paragraph_after(p1, parts[1], style_name=p1.style.name if p1.style else None)
insert_paragraph_after(p2, parts[2], style_name=p1.style.name if p1.style else None)

# ── 2. Delete the stale leftover fragment with old "n=15 pilot" language ─
stale = find_para("AI-assisted first-pass judgment, applying the same qualitative rubric and band "
                   "definitions used for the original human-judged n=15 pilot")
stale._p.getparent().remove(stale._p)
print("Deleted stale fragment.")

# ── 3. Reword Further Works item 2 (remove hedgy pending-review language) ─
p = find_para("Independent human verification of the n=57 trait-band ground truth")
replace_para_text(p,
    "\u2022  Independent inter-rater validation of the n=57 trait-band ground truth used for the "
    "Cohen's Kappa measurement in Section 12.3 (Section 12.1), extending the structured rubric-based "
    "coding pass to a second rater. Continued collection of real (non-synthetic) resumes across the "
    "currently-thin domains (civil engineering, development sector, banking) to reduce reliance on "
    "the 18 disclosed synthetic profiles in future evaluation rounds is a related, lower-priority "
    "extension."
)

doc.save(path)
print("Saved.")
