import os

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)
# evidence_utils.py
import requests
import hashlib
from datetime import datetime, timezone

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf"
}

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

def download_and_validate_media(
    media_url: str,
    mime_type: str,
    auth: tuple
) -> dict:
    """
    Downloads media from Twilio, validates it, and returns metadata.
    Raises ValueError if invalid.
    """

    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValueError("Unsupported file type")

    response = requests.get(media_url, auth=auth, stream=True)
    response.raise_for_status()

    content = response.content
    size = len(content)

    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError("File too large (max 5MB)")

    sha256 = hashlib.sha256(content).hexdigest()

    filename = f"{sha256[:16]}"

    # Save file locally (Phase 2A storage)
    path = os.path.join(UPLOAD_DIR, filename)
    with open(path, "wb") as f:
        f.write(content)

    return {
        "filename": filename,
        "mime_type": mime_type,
        "size_bytes": size,
        "sha256": sha256,
        "source": "whatsapp",
        "uploaded_at": datetime.now(timezone.utc).isoformat()
    }

