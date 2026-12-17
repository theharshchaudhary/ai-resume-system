import docx

path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

TARGET_PARAS = [43, 45, 498, 500, 502, 504, 505, 507, 509, 512, 522, 526, 527, 528, 531, 532, 536]
print("=" * 100 + "\nFULL PARAGRAPH TEXT\n" + "=" * 100)
for i in TARGET_PARAS:
    p = doc.paragraphs[i]
    print(f"\n--- para {i} [{p.style.name}] ---")
    print(p.text)

print("\n\n" + "=" * 100 + "\nTABLES\n" + "=" * 100)
for ti, table in enumerate(doc.tables):
    first_cell = table.rows[0].cells[0].text.strip()
    print(f"\n--- Table index {ti}, rows={len(table.rows)}, cols={len(table.columns)}, first_cell='{first_cell[:60]}' ---")
    for ri, row in enumerate(table.rows):
        cells = [c.text.strip() for c in row.cells]
        print(f"  row{ri}: {cells}")
