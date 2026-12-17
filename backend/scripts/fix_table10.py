# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)


def set_cell(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold


t = doc.tables[10]
header = [c.text.strip() for c in t.rows[0].cells]
assert header == ["Metric", "Achieved", "Proposed Target"], f"unexpected header: {header}"

rows = list(t.rows)
set_cell(rows[1].cells[0], "Exact band agreement")
set_cell(rows[1].cells[1], "0.277")
set_cell(rows[1].cells[2], "-")

set_cell(rows[2].cells[0], "Cohen's Kappa (linear-weighted)")
set_cell(rows[2].cells[1], "0.123")
set_cell(rows[2].cells[2], "> 0.70")

# remove the two now-redundant rows (indices 3, 4)
for row in rows[3:5]:
    row._tr.getparent().remove(row._tr)

doc.save(path)
print("Table 10 fixed. Final shape:")
doc2 = docx.Document(path)
t2 = doc2.tables[10]
for r in t2.rows:
    print([c.text.strip() for c in r.cells])
