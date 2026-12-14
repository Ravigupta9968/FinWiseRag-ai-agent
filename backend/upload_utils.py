import os
import re

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB


def validate_pdf(filename: str, data: bytes) -> str:
    """Return a safe file name, or raise ValueError if the upload is not acceptable."""
    name = os.path.basename((filename or "").replace("\\", "/"))
    name = re.sub(r"[^\w.\- ]", "_", name).strip(" .")
    if not name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are allowed.")
    if len(data) > MAX_FILE_SIZE:
        raise ValueError(f"{name} is larger than 15 MB.")
    if not data.startswith(b"%PDF-"):
        raise ValueError(f"{name} is not a valid PDF.")
    return name