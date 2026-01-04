import hmac
import hashlib
import os

LOG_KEYS = [
    os.getenv("LOG_HMAC_KEY"),
    os.getenv("LOG_HMAC_KEY_NEXT")
]

def hash_identity(value: str) -> str:
    return hmac.new(
        LOG_KEYS[0].encode(),
        value.encode(),
        hashlib.sha256
    ).hexdigest()
