"""Plain text from a resume file, whatever form it came in:

- PDF with a text layer: pdfplumber (fast, exact).
- Scanned / photographed PDF (no text layer): OCR with RapidOCR, which ships
  its models inside the pip package, so nothing extra to install.
- Word .docx: paragraphs (list items keep a bullet), tables and links.

Every parser downstream only ever sees text, so this is the single place that
knows about file formats.
"""
import os
import zipfile

import pdfplumber

from app.utils.logger import log_agent

# Below this many characters per page a PDF is treated as scanned. Real text
# resumes have 1,500+ per page; a scan has 0 or a stray page number.
MIN_CHARS_PER_PAGE = 80
MAX_OCR_PAGES = 5          # resumes are short; caps the time a huge scan can take
OCR_SCALE = 200 / 72       # render at 200 dpi: sharp enough for small fonts


class UnreadableResume(Exception):
    """Shown to the user as is."""


def extract_text(file_path: str) -> str:
    ext = os.path.splitext(file_path.lower())[1]
    if ext == ".docx" or (ext != ".pdf" and zipfile.is_zipfile(file_path)):
        text = _docx_text(file_path)
    else:
        text = _pdf_text(file_path)
    if len(text.strip()) < 40:
        raise UnreadableResume(
            "No readable text was found in this resume. If it's a photo, scan it again more "
            "clearly, or export it from Word/Google Docs as a PDF."
        )
    return text


# ─── PDF ─────────────────────────────────────────────────────────────────────

def _pdf_text(file_path: str) -> str:
    text = ""
    hyperlinks = []
    with pdfplumber.open(file_path) as pdf:
        pages = len(pdf.pages)
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
            for annot in page.annots or []:
                uri = annot.get("uri") or annot.get("URI")
                if uri and isinstance(uri, str):
                    hyperlinks.append(uri)

    if len(text.strip()) < MIN_CHARS_PER_PAGE * max(pages, 1):
        log_agent("Parser", f"Little or no text layer ({len(text.strip())} chars, {pages} pages): using OCR")
        ocr = _ocr_pdf(file_path)
        if len(ocr.strip()) > len(text.strip()):
            text = ocr

    if hyperlinks:
        text += "\nLINKS FOUND IN DOCUMENT:\n" + "\n".join(hyperlinks) + "\n"
    return text


_ocr_engine = None


def _get_ocr():
    global _ocr_engine
    if _ocr_engine is None:
        try:
            import logging
            from rapidocr import RapidOCR
            logging.getLogger("RapidOCR").setLevel(logging.WARNING)
        except ImportError as e:
            raise UnreadableResume(
                "This PDF is a scanned image and the OCR package isn't installed. "
                "Run START.bat again (it installs it), or upload a text PDF or .docx."
            ) from e
        _ocr_engine = RapidOCR()
    return _ocr_engine


def _ocr_pdf(file_path: str) -> str:
    import pypdfium2 as pdfium

    engine = _get_ocr()
    doc = pdfium.PdfDocument(file_path)
    try:
        lines = []
        for i in range(min(len(doc), MAX_OCR_PAGES)):
            image = doc[i].render(scale=OCR_SCALE).to_pil().convert("RGB")
            result = engine(image)
            lines += _rows(result.boxes, result.txts) if result.txts else []
        log_agent("Parser", f"OCR read {len(lines)} lines")
        return "\n".join(lines) + "\n"
    finally:
        doc.close()


def _rows(boxes, texts) -> list[str]:
    """OCR returns one box per text run. Put runs that sit on the same row back
    on one line, left to right ("Backend Intern ... Jun 2024 - Sep 2024"), the
    way a text PDF reads, so the section and date rules work the same."""
    items = []
    for box, txt in zip(boxes, texts):
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        items.append((min(ys), max(ys), min(xs), txt.strip()))
    items.sort(key=lambda it: ((it[0] + it[1]) / 2, it[2]))

    rows: list[list] = []
    for top, bottom, left, txt in items:
        if not txt:
            continue
        mid = (top + bottom) / 2
        if rows:
            r_top, r_bottom = rows[-1][0], rows[-1][1]
            # same row when this run's middle falls inside the row's height
            if r_top <= mid <= r_bottom:
                rows[-1][2].append((left, txt))
                rows[-1][0], rows[-1][1] = min(r_top, top), max(r_bottom, bottom)
                continue
        rows.append([top, bottom, [(left, txt)]])
    return ["  ".join(t for _, t in sorted(parts)) for _, _, parts in rows]


# ─── Word ────────────────────────────────────────────────────────────────────

def _docx_text(file_path: str) -> str:
    import docx
    from docx.oxml.ns import qn

    try:
        document = docx.Document(file_path)
    except Exception as e:
        raise UnreadableResume("This Word file couldn't be opened. Save it again as .docx or PDF.") from e

    lines = []
    body = document.element.body
    # Walk the body in order so tables stay where they are in the document.
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            para = docx.text.paragraph.Paragraph(child, document)
            text = para.text.strip()
            if not text:
                continue
            is_list = child.find(qn("w:pPr")) is not None and child.find(qn("w:pPr")).find(qn("w:numPr")) is not None
            style = (para.style.name or "").lower() if para.style is not None else ""
            lines.append(f"• {text}" if is_list or "list" in style else text)
        elif child.tag == qn("w:tbl"):
            table = docx.table.Table(child, document)
            for row in table.rows:
                cells = []
                for cell in row.cells:
                    t = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
                    if t and (not cells or cells[-1] != t):  # merged cells repeat
                        cells.append(t)
                if cells:
                    lines.append(" | ".join(cells))

    # Headers often hold the name and contact line.
    header_lines = []
    for section in document.sections:
        for para in section.header.paragraphs:
            if para.text.strip() and para.text.strip() not in header_lines:
                header_lines.append(para.text.strip())

    links = [
        rel.target_ref for rel in document.part.rels.values()
        if "hyperlink" in rel.reltype and rel.is_external
    ]
    text = "\n".join(header_lines + lines) + "\n"
    if links:
        text += "\nLINKS FOUND IN DOCUMENT:\n" + "\n".join(dict.fromkeys(links)) + "\n"
    return text
