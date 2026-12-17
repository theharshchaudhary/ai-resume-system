# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)
for ti, t in enumerate(doc.tables):
    print(f"\n=== Table {ti}: rows={len(t.rows)} cols={len(t.columns)} ===")
    for ri, row in enumerate(t.rows):
        cells = [c.text.strip()[:40] for c in row.cells]
        print(f"  row{ri} ({len(row.cells)} cells): {cells}")
