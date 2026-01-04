from deep_translator import GoogleTranslator


def translate_response(text: str, target_lang: str) -> str:
    if target_lang in ("en", "unknown"):
        return text
    try:
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except Exception:
        return text # graceful fallback
