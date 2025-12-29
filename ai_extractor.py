import os
import json
from openai import OpenAI, RateLimitError, OpenAIError

_client = None


def get_openai_client():
    """
    Lazily initializes the OpenAI client.
    Returns None if API key is missing.
    """
    global _client

    if _client is not None:
        return _client

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    _client = OpenAI(api_key=api_key)
    return _client


def extract_fields_ai(text: str) -> dict:
    """
    Attempts AI-based field extraction.
    Returns {} if AI is unavailable or fails.
    """

    client = get_openai_client()
    if client is None:
        return {}

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Extract structured fields from the text.\n"
                        "Return ONLY valid JSON.\n"
                        "If a field is missing, omit it.\n"
                        "Possible fields: date, time, sender_email, description."
                    )
                },
                {"role": "user", "content": text}
            ],
            temperature=0,
        )

        content = response.choices[0].message.content.strip()
        data = json.loads(content)

        if "time" in data:
            t = str(data["time"]).strip().lower()

            bad_times = {
                "00:00",
                "0:00",
                "12:00 am",
                "12 am",
                "midnight",
                "00",
                ""
            }

            # Kill AI hallucinated times
            if t in bad_times or "am" not in t and "pm" not in t:
                del data["time"]

        return data

    except (RateLimitError, OpenAIError, json.JSONDecodeError):
        return {}

