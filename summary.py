import re

def detect_phishing_intent(description: str) -> list[str]:
    desc = description.lower()
    intents = []

    if any(word in desc for word in ["pii", "personal information", "personal data"]):
        intents.append("requested personal information")

    if any(word in desc for word in ["otp", "one time password"]):
        intents.append("requested OTP")

    if any(word in desc for word in ["credit card", "debit card", "cvv"]):
        intents.append("requested card details")

    if any(word in desc for word in ["bank", "account", "login"]):
        intents.append("attempted account access")

    return intents

def generate_complaint_summary(data: dict) -> str:

    date = (
        data.get("incident_date")
        or data.get("date")
        or "an unknown date"
    )

    time = data.get("time")
    if time in ["00:00", "12:00 AM"]:
        time = "an unknown time"



    sender = (
        data.get("phishing_sender_email")
        or data.get("sender_email")
        or "an unknown sender"
    )

    subject = data.get("phishing_subject")
    description = data.get("description", "").strip()
    evidence = data.get("evidence_provided", False)

    summary = (
        f"On {date} at around {time}, the complainant received a phishing email "
        f"from {sender}. "
    )

    if subject:
        summary += f"The subject of the email was '{subject}'. "

    intents = detect_phishing_intent(description)
    if intents:
        summary += (
            "The email attempted to "
            + ", ".join(intents[:-1])
            + (" and " if len(intents) > 1 else "")
            + intents[-1]
            + ". "
        )


    if evidence:
        summary += "Supporting evidence has been provided."
    else:
        summary += "No supporting evidence was provided."

    return summary
