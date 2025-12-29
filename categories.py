# categories.py

# Fields required specifically for EMAIL PHISHING
CATEGORY_FIELDS = {
    "email_phishing": [
        "date",
        "time",
        "sender_email",
        "description"
    ]
}

# Fields that are reusable across categories (future-proofing)
COMMON_FIELDS = {
    "date",
    "time",
    "description"
}

def detect_category(message: str):
    msg = message.lower()

    phishing_keywords = [
        "email",
        "mail",
        "phishing",
        "scam mail",
        "fake email"
    ]

    if any(word in msg for word in phishing_keywords):
        return "email_phishing"

    return None
