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


# The app only accepts PDFs (resumes) and JPEG/PNG (profile pictures), and each
# has a fixed signature in its first bytes, so this needs no system library
# (python-magic needs libmagic, which a fresh Mac or Linux box often lacks).
_SIGNATURES = (
    (b"%PDF-", "application/pdf"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


def sniff_mime(contents: bytes) -> str:
    """Real file type from the bytes, not the spoofable Content-Type header."""
    head = contents[:1024]
    # Some PDF writers put a few junk bytes before the header; readers accept
    # it anywhere in the first 1 KB, so do the same.
    if b"%PDF-" in head:
        return "application/pdf"
    for sig, mime in _SIGNATURES:
        if head.startswith(sig):
            return mime
    return "application/octet-stream"
