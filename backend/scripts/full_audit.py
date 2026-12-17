# -*- coding: utf-8 -*-
import docx
import re
import zipfile

path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

print("=== 1. NON-STANDARD PARAGRAPH STYLES (body) ===")
standard = {"Normal", "Heading 1", "Heading 2", "Heading 3", "List Paragraph",
            "Caption", "Title", "Subtitle", "table of figures", "Header", "Footer"}
for i, p in enumerate(doc.paragraphs):
    style = p.style.name if p.style else "?"
    if style not in standard and p.text.strip():
        print(f"  para {i} [{style}]: {p.text[:80]}")

print("\n=== 2. NON-STANDARD STYLES INSIDE TABLE CELLS ===")
for ti, table in enumerate(doc.tables):
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            for p in cell.paragraphs:
                style = p.style.name if p.style else "?"
                if style not in standard and p.text.strip():
                    print(f"  table {ti} row {ri} col {ci} [{style}]: {p.text[:60]}")

print("\n=== 3. RUNS WITH UNUSUAL FONT NAMES (differing from doc default) ===")
font_counts = {}
for p in doc.paragraphs:
    for r in p.runs:
        fname = r.font.name
        if fname:
            font_counts[fname] = font_counts.get(fname, 0) + 1
for f, c in sorted(font_counts.items(), key=lambda x: -x[1]):
    print(f"  '{f}': {c} runs")

print("\n=== 4. RAW XML CHECKS (tracked changes, comments) ===")
with zipfile.ZipFile(path) as z:
    names = z.namelist()
    print("  Parts present:", [n for n in names if "comment" in n.lower() or "people" in n.lower()])
    doc_xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    ins_count = len(re.findall(r"<w:ins ", doc_xml))
    del_count = len(re.findall(r"<w:del ", doc_xml))
    comment_ref = len(re.findall(r"<w:commentReference", doc_xml))
    print(f"  <w:ins> (tracked insertions): {ins_count}")
    print(f"  <w:del> (tracked deletions): {del_count}")
    print(f"  comment references in body: {comment_ref}")
    rsid_count = len(set(re.findall(r'w:rsid="([0-9A-Fa-f]+)"', doc_xml)))
    print(f"  distinct w:rsid values (revision session IDs): {rsid_count}")

print("\n=== 5. CORE PROPERTIES (for reference only, not modifying per user instruction) ===")
cp = doc.core_properties
for attr in ["author", "last_modified_by", "created", "modified", "revision"]:
    print(f"  {attr}: {getattr(cp, attr)}")

print(f"\nTotal paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")
