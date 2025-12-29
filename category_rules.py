def rule_based_category_inference(text: str):
    text = text.lower()

    if "email" in text or "mail" in text or "phishing" in text:
        return {
            "category": "online and social media",
            "subcategory": "e-mail phishing",
            "confidence": 0.9
        }

    if "instagram" in text or "facebook" in text:
        return {
            "category": "online and social media",
            "subcategory": "fake / impersonating profile",
            "confidence": 0.85
        }

    return {
        "category": None,
        "subcategory": None,
        "confidence": 0.0
    }
