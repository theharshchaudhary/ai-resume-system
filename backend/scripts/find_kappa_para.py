# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)
for i, p in enumerate(doc.paragraphs):
    if "trait-band" in p.text or "Cohen" in p.text or "Kappa" in p.text:
        print(f"--- para {i} ---")
        print(repr(p.text))
        print()
