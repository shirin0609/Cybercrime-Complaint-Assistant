# translator.py
from langdetect import detect
from libretranslatepy import LibreTranslateAPI

# Public LibreTranslate instance
lt = LibreTranslateAPI("https://libretranslate.de")

def normalize_text(text: str):
    """
    Detect language and translate input to English if needed.
    Returns: (english_text, detected_language)
    """
    try:
        lang = detect(text)
    except:
        lang = "en"

    if lang != "en":
        try:
            translated = lt.translate(text, source=lang, target="en")
            return translated, lang
        except Exception:
            # Fail safe: continue in English
            return text, lang

    return text, "en"


def translate_reply(reply: str, target_lang: str):
    """
    Translate bot reply back to user's language
    """
    if target_lang == "en":
        return reply

    try:
        return lt.translate(reply, source="en", target=target_lang)
    except Exception:
        # If translation fails, fallback to English
        return reply
