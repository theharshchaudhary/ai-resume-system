import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.agents.parser import extract_text_from_pdf

UPLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
files = sorted(f for f in os.listdir(UPLOADS_DIR) if f.lower().endswith(".pdf"))
import re
synth = [f for f in files if re.match(r"^\d{2}_(hospitality|banking|civil|construction|finance|development|ngo)_", f)]

out = []
for f in synth:
    text = extract_text_from_pdf(os.path.join(UPLOADS_DIR, f))
    out.append(f"\n{'='*100}\nFILE: {f}\n{'='*100}\n{text}")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "synthetic_dump.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print(f"Wrote {len(synth)} synthetic files")
