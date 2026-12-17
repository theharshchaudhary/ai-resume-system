import docx

path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)

cp = doc.core_properties
print("=== CORE PROPERTIES ===")
for attr in ["author", "last_modified_by", "created", "modified", "revision",
             "title", "subject", "comments", "category", "keywords", "version"]:
    try:
        print(f"{attr}: {getattr(cp, attr)}")
    except Exception as e:
        print(f"{attr}: ERROR {e}")

print("\n=== NON-STANDARD PARAGRAPH STYLES USED ===")
standard = {"Normal", "Heading 1", "Heading 2", "Heading 3", "List Paragraph",
            "Caption", "Title", "Subtitle", "table of figures", "Header", "Footer"}
seen = {}
for i, p in enumerate(doc.paragraphs):
    style = p.style.name if p.style else "?"
    if style not in standard:
        seen.setdefault(style, []).append((i, p.text[:60]))

for style, items in seen.items():
    print(f"\nStyle '{style}' used in {len(items)} paragraph(s):")
    for i, txt in items[:10]:
        print(f"  para {i}: {txt}")

print("\n=== ALL STYLES DEFINED IN DOCUMENT ===")
for s in doc.styles:
    print(f"  {s.name}  (type={s.type})")
