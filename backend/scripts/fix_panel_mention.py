# -*- coding: utf-8 -*-
import docx
path = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"
doc = docx.Document(path)


def find_para(needle):
    for p in doc.paragraphs:
        if needle in p.text:
            return p
    raise ValueError(f"not found: {needle[:60]!r}")


def replace_para_text(para, new_text):
    runs = para.runs
    if not runs:
        para.add_run(new_text)
        return
    runs[0].text = new_text
    for r in runs[1:]:
        r.text = ""


p = find_para("Ground truth for skill lists was hand-transcribed")
replace_para_text(p,
    "Ground truth for skill lists was hand-transcribed by directly reading each resume's raw text, "
    "decided before running the system where practical, to avoid the labeler's judgment being "
    "anchored by the system's own output. The evaluation sample comprises 57 resumes spanning eight "
    "professional domains (software/IT, HR, finance/banking, sales/marketing, hospitality/tourism, "
    "civil engineering, development sector/NGO, and general administration/operations): 39 real, "
    "hand-collected resumes gathered from consenting personal contacts, plus 18 disclosed, AI-"
    "generated synthetic resumes used strictly to supplement coverage in domains where real samples "
    "remained thin (hospitality, banking, civil engineering, development sector) - clearly disclosed "
    "as synthetic throughout this report and in the underlying evaluation script, and never presented "
    "as real, so that the domain-coverage claims in Section 12.4 remain honest even where real-data "
    "collection was not feasible within the project timeline."
)

doc.save(path)
print("Saved.")
print(find_para("Ground truth for skill lists was hand-transcribed").text)
