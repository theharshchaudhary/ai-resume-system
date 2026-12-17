# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

# Print a window of paragraphs around the methodology section to see all fragments
for i, p in enumerate(doc.paragraphs):
    if "Skill ground truth" in p.text or "n=15 pilot" in p.text or "AI-assisted first-pass" in p.text \
       or "raw source files" in p.text or "63 raw" in p.text:
        print(f"--- para {i} ---")
        print(repr(p.text))
        print()
