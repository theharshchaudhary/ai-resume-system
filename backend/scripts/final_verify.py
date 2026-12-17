# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

print(f"Total paragraphs: {len(doc.paragraphs)}, tables: {len(doc.tables)}")

print("\n=== Check for remaining staging/panel language ===")
banned = ["panel feedback", "n=4 pilot", "n=15 pilot", "pilot sample", "expanded to",
          "supervisory panel", "original n=4", "at either sample size", "originally"]
hits = 0
for i, p in enumerate(doc.paragraphs):
    for b in banned:
        if b.lower() in p.text.lower():
            print(f"  FOUND '{b}' in para {i}: {p.text[:100]}")
            hits += 1
print(f"Total hits: {hits}")

print("\n=== Check style artifact gone ===")
remaining = [i for i, p in enumerate(doc.paragraphs) if p.style and p.style.name == "font-claude-response-body"]
print(f"Paragraphs still using font-claude-response-body: {remaining}")

print("\n=== Key paragraphs (final text) ===")
for needle in ["Critically, every component", "Ground truth for skill lists",
               "This evaluation directly found", "Together, these fixes moved",
               "trait-band judgment (minimal", "This is the one proposed target",
               "Relevance was judged", "Evaluated against the exact metrics proposed in Section 7 across"]:
    found = False
    for p in doc.paragraphs:
        if needle in p.text:
            print(f"\n--- '{needle}' ---\n{p.text}")
            found = True
            break
    if not found:
        print(f"\n--- '{needle}' --- NOT FOUND")

print("\n\n=== TABLES (final shape) ===")
for ti, t in enumerate(doc.tables):
    header = [c.text.strip() for c in t.rows[0].cells]
    if header and header[0] in ("Metric", "Evaluation Area"):
        print(f"\nTable {ti}: {header}")
        for row in t.rows[1:]:
            print(f"  {[c.text.strip() for c in row.cells]}")
