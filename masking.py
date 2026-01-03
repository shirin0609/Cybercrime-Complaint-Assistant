import re

def mask_email(email: str) -> str:
    if "@" not in email:
        return email
    name, domain = email.split("@", 1)
    if len(name) <= 2:
        masked = "*" * len(name)
    else:
        masked = name[:2] + "*" * (len(name) - 2)
    return f"{masked}@{domain}"


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if len(digits) <= 4:
        return "*" * len(digits)
    return "*" * (len(digits) - 4) + digits[-4:]


def mask_name(name: str) -> str:
    parts = name.split()
    masked_parts = []
    for p in parts:
        if len(p) <= 1:
            masked_parts.append("*")
        else:
            masked_parts.append(p[0] + "*" * (len(p) - 1))
    return " ".join(masked_parts)


def masked_summary(data: dict) -> str:
    auth_id = data.get("auth_id")
    auth_type = data.get("auth_type")

    if auth_type == "email" and auth_id:
        masked_auth = mask_email(auth_id)
    elif auth_type == "phone" and auth_id:
        masked_auth = mask_phone(auth_id)
    else:
        masked_auth = None
        
    sender = data.get("phishing_sender_email") or data.get("sender_email")
    masked_sender = mask_email(sender) if sender else "an unknown sender"

    name = data.get("name")
    masked_name = mask_name(name) if name else "the complainant"

    date = data.get("incident_date") or "an unknown date"
    time = data.get("time") or "an unknown time"
    subject = data.get("phishing_subject")

    summary = (
        f"On {date} at around {time}, {masked_name} received a phishing email "
        f"from {masked_sender}. "
    )

    if subject:
        summary += f"The subject of the email was '{subject}'. "

    summary += "Sensitive details have been masked for security."

    return summary


