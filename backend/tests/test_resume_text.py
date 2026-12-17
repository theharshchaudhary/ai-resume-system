"""Resume files in every accepted form: text PDF, scanned PDF (OCR), Word .docx."""
from pathlib import Path

import docx
import pytest

from app.utils.files import resume_extension
from app.utils.resume_text import UnreadableResume, extract_text

SAMPLE_PDF = Path(__file__).resolve().parents[2] / "samples" / "sample-resume.pdf"


def test_text_pdf():
    text = extract_text(str(SAMPLE_PDF))
    assert "Aarav Shrestha" in text
    assert "Bus Ticket Booking" in text


def test_scanned_pdf_is_read_with_ocr(tmp_path):
    from PIL import Image
    import pypdfium2 as pdfium

    Image.init()
    page = pdfium.PdfDocument(str(SAMPLE_PDF))[0].render(scale=150 / 72).to_pil().convert("RGB")
    scanned = tmp_path / "scanned.pdf"
    page.save(scanned, resolution=150)  # an image only: no text layer at all

    text = extract_text(str(scanned))
    assert "Aarav Shrestha" in text
    # runs on the same row are joined back into one line, title and date together
    assert any("Backend Intern" in line and "2024" in line for line in text.splitlines())


def test_docx(tmp_path):
    d = docx.Document()
    d.add_paragraph("Sita Rai")
    d.add_paragraph("Experience")
    d.add_paragraph("Built a payroll system", style="List Bullet")
    table = d.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Languages"
    table.rows[0].cells[1].text = "Python, SQL"
    path = tmp_path / "cv.docx"
    d.save(path)

    text = extract_text(str(path))
    assert "Sita Rai" in text
    assert "• Built a payroll system" in text
    assert "Languages | Python, SQL" in text


def test_blank_file_is_reported(tmp_path):
    d = docx.Document()
    path = tmp_path / "empty.docx"
    d.save(path)
    with pytest.raises(UnreadableResume):
        extract_text(str(path))


def test_upload_type_checks(tmp_path):
    pdf = SAMPLE_PDF.read_bytes()
    assert resume_extension("cv.pdf", pdf) == ".pdf"

    d = docx.Document()
    d.add_paragraph("x")
    d.save(tmp_path / "a.docx")
    assert resume_extension("cv.docx", (tmp_path / "a.docx").read_bytes()) == ".docx"

    with pytest.raises(ValueError):
        resume_extension("cv.docx", pdf)                 # name and bytes disagree
    with pytest.raises(ValueError):
        resume_extension("cv.pdf", b"PK\x03\x04 not a pdf")
    with pytest.raises(ValueError):
        resume_extension("cv.doc", b"\xd0\xcf\x11\xe0")  # old Word format
    with pytest.raises(ValueError):
        resume_extension("cv.txt", b"hello")
