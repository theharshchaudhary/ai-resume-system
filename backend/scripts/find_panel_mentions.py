# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)
for i, p in enumerate(doc.paragraphs):
    if "panel" in p.text.lower():
        print(f"--- para {i} ---")
        print(p.text)
        print()
