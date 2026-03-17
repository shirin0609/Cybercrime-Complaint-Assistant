import hmac
import hashlib
import os
from typing import Optional

# ----------------------------
# Load & validate keys
# ----------------------------

PRIMARY_KEY = os.getenv("LOG_HMAC_KEY")
NEXT_KEY = os.getenv("LOG_HMAC_KEY_NEXT")

if not PRIMARY_KEY:
    raise RuntimeError("LOG_HMAC_KEY is not set")

LOG_KEYS = [PRIMARY_KEY, NEXT_KEY]

# ----------------------------
# Identity hashing
# ----------------------------

def hash_identity(
    value: str,
    *,
    namespace: str = "identity",
    key_index: int = 0
) -> str:
    """
    Deterministic, keyed, non-reversible identity hash.
    
    - namespace prevents cross-domain correlation
    - key_index allows future key rotation
    """

    if not value:
        raise ValueError("Cannot hash empty identity")

    key = LOG_KEYS[key_index]
    if not key:
        raise RuntimeError("Requested HMAC key is not available")

    # Normalize
    normalized = value.strip().lower()

    # Namespace separation
    message = f"{namespace}:{normalized}".encode()

    return hmac.new(
        key.encode(),
        message,
        hashlib.sha256
    ).hexdigest()
