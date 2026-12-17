import docx
import sys

path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

for i, p in enumerate(doc.paragraphs):
    style = p.style.name if p.style else "?"
    text = p.text.strip()
    if text:
        print(f"{i:4d} [{style:20s}] {text[:100]}")

print(f"\nTotal paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")
