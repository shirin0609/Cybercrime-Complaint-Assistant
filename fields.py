# fields.py
from validators import (
    parse_date,
    parse_time,
    parse_email
)

FIELD_DEFS = {
    "date": {
        "required": True,
        "parser": parse_date
    },
    "time": {
        "required": True,
        "parser": parse_time
    },
    "sender_email": {
        "required": True,
        "parser": parse_email
    },
    "description": {
        "required": True,
        "parser": lambda x: None  # free text
    }
}

from ai_extractor import extract_fields_ai
from validators import parse_date, parse_time, parse_email

def extract_fields(message: str) -> dict:
    """
    AI-first extraction with regex fallback.
    """

    # 1️⃣ Try AI extraction
    ai_fields = extract_fields_ai(message)

    if not isinstance(ai_fields, dict):
        ai_fields = {}

    # 2️⃣ Fallback to deterministic parsers if AI misses things
    fallback_fields = {}


    if "time" not in ai_fields:
        val = parse_time(message)
        if val:
            fallback_fields["time"] = val

    if "sender_email" not in ai_fields:
        val = parse_email(message)
        if val:
            fallback_fields["sender_email"] = val

    # 3️⃣ Merge (AI wins)
    return {**fallback_fields, **ai_fields}

