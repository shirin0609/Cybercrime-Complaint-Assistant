import os
import requests
import hashlib
from datetime import datetime, timezone
import magic  # python-magic
from pydantic import BaseModel, Field

"""
SECURITY NOTE:
PDFs and images are treated as opaque evidence.
They are NEVER parsed, rendered, or executed.
This prevents embedded JS, malware triggers, and RCE.
"""

UPLOAD_DIR = "uploads/evidence"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# -----------------------
# Constants
# -----------------------

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_MIME_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "application/pdf": ".pdf",
}

# -----------------------
# Evidence schema
# -----------------------

class EvidenceMetadata(BaseModel):
    filename: str
    content_type: str
    size_bytes: int = Field(gt=0, le=MAX_FILE_SIZE_BYTES)
    sha256: str = Field(min_length=64, max_length=64)
    source: str
    uploaded_at: datetime

# -----------------------
# Core function
# -----------------------

def download_and_validate_media(
    media_url: str,
    mime_type: str,   # header (NOT trusted)
    auth: tuple
) -> dict:
    """
    Securely downloads and validates evidence media.
    """

    response = requests.get(media_url, auth=auth, timeout=10)
    response.raise_for_status()

    content = response.content
    size = len(content)

    # 1️⃣ Size enforcement
    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError("File exceeds 5MB limit")

    # 2️⃣ MIME sniffing (DO NOT trust headers)
    sniffed_mime = magic.from_buffer(content, mime=True)

    if sniffed_mime not in ALLOWED_MIME_TYPES:
        raise ValueError(f"Unsupported file type: {sniffed_mime}")
    
    ARCHIVE_MIME_TYPES = {
                "application/zip",
                "application/x-zip-compressed",
                "application/x-tar",
                "application/gzip",
                "application/x-7z-compressed",
            }

    if sniffed_mime in ARCHIVE_MIME_TYPES:
        raise ValueError("Archive uploads are not allowed")


    # 3️⃣ Hashing
    sha256 = hashlib.sha256(content).hexdigest()

    # 4️⃣ Filename with extension
    ext = ALLOWED_MIME_TYPES[sniffed_mime]
    filename = f"{sha256[:16]}{ext}"
    path = os.path.join(UPLOAD_DIR, filename)

    # 5️⃣ Deduplication (hash-based)
    if os.path.exists(path):
        raise ValueError("Evidence upload rejected")


    # 6️⃣ Save file
    with open(path, "wb") as f:
        f.write(content)

    # 7️⃣ Metadata + schema validation
    metadata = EvidenceMetadata(
        filename=filename,
        content_type=sniffed_mime,
        size_bytes=size,
        sha256=sha256,
        source="whatsapp",
        uploaded_at=datetime.now(timezone.utc)
    )

    return metadata.dict()
