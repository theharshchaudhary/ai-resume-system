import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)
print(f"Total paragraphs: {len(doc.paragraphs)}")
for i in range(135, 170):
    p = doc.paragraphs[i]
    style = p.style.name if p.style else "?"
    print(f"{i:4d} [{style:25s}] {p.text[:70]}")
