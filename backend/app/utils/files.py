import os
import re

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9_.\-]")
_MAX_FILENAME_LENGTH = 150

def sanitize_filename(filename: str) -> str:
    """Strips any directory component and disallowed characters so a client-supplied
    filename can never be used for path traversal (e.g. '../../app/main.py')."""
    name = os.path.basename(filename or "")
    name = _UNSAFE_CHARS.sub("_", name)
    name = name.lstrip(".") or "file"
    return name[:_MAX_FILENAME_LENGTH]


# Uploads the app accepts: resumes as PDF or Word (.docx), profile and team
# pictures as JPEG/PNG. Each is recognised by its first bytes, so this needs no
# system library (python-magic needs libmagic, which a fresh Mac/Linux box lacks).
import io
import zipfile

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
RESUME_TYPES = {".pdf": PDF_MIME, ".docx": DOCX_MIME}

_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


def sniff_mime(contents: bytes) -> str:
    """Real file type from the bytes, not the spoofable Content-Type header."""
    head = contents[:1024]
    # Some PDF writers put a few junk bytes before the header; readers accept
    # it anywhere in the first 1 KB, so do the same.
    if b"%PDF-" in head:
        return PDF_MIME
    if head.startswith(b"PK\x03\x04"):
        # .docx is a zip with word/document.xml inside (any other zip is not)
        try:
            with zipfile.ZipFile(io.BytesIO(contents)) as z:
                if "word/document.xml" in z.namelist():
                    return DOCX_MIME
        except zipfile.BadZipFile:
            pass
        return "application/zip"
    for sig, mime in _SIGNATURES:
        if head.startswith(sig):
            return mime
    return "application/octet-stream"


def resume_extension(filename: str, contents: bytes) -> str:
    """'.pdf' or '.docx' when the name AND the bytes agree, otherwise ValueError
    with a message that can be shown to the user."""
    ext = os.path.splitext((filename or "").lower())[1]
    if ext == ".doc":
        raise ValueError("Old Word .doc files aren't supported. In Word use File > Save As > .docx (or PDF).")
    if ext not in RESUME_TYPES:
        raise ValueError("Upload your resume as a PDF or a Word (.docx) file.")
    if sniff_mime(contents) != RESUME_TYPES[ext]:
        raise ValueError(f"That file isn't a real {ext[1:].upper()} file. Try saving it again from your editor.")
    return ext
