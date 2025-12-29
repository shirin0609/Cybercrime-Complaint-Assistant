# validators.py
import re
from datetime import datetime, timedelta

def parse_email(text):
    match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    return match.group(0) if match else None


RELATIVE_TIME_MAP = {
    "around midnight": "00:00",
    "midnight": "00:00",

    "early morning": "07:00",
    "morning": "09:00",

    "noon": "12:00",
    "afternoon": "15:00",

    "evening": "19:00",
    "night": "21:00",
    "late night": "23:00",
}

def parse_time(text: str):
    text = text.lower()

    # 1️⃣ HH:MM am/pm (e.g. 05:00 am, 7:30 pm)
    match = re.search(r'(\d{1,2}):(\d{2})\s?(am|pm)', text)
    if match:
        hour = int(match.group(1))
        minute = match.group(2)
        meridiem = match.group(3)

        if meridiem == "pm" and hour != 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0

        suffix = "AM" if hour < 12 else "PM"
        display_hour = hour if hour <= 12 else hour - 12
        display_hour = 12 if display_hour == 0 else display_hour

        return f"{display_hour}:{minute} {suffix}"

    # 2️⃣ H am/pm (e.g. 8 am)
    match = re.search(r'(\d{1,2})\s?(am|pm)', text)
    if match:
        hour = int(match.group(1))
        meridiem = match.group(2)

        if meridiem == "pm" and hour != 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0

        suffix = "AM" if hour < 12 else "PM"
        display_hour = hour if hour <= 12 else hour - 12
        display_hour = 12 if display_hour == 0 else display_hour

        return f"{display_hour}:00 {suffix}"

    # 3️⃣ Relative phrases
    for phrase, canonical_time in RELATIVE_TIME_MAP.items():
        if phrase in text:
            return canonical_time

    return None



def parse_date(text: str):
    text = text.strip().lower()
    today = datetime.now().date()

    # --------------------
    # 1️⃣ Relative dates
    # --------------------
    if "day before yesterday" in text:
        return (today - timedelta(days=2)).strftime("%d/%m/%Y")

    if "yesterday" in text:
        return (today - timedelta(days=1)).strftime("%d/%m/%Y")

    if "last night" in text or "last evening" in text:
        return (today - timedelta(days=1)).strftime("%d/%m/%Y")

    if "today" in text or "tonight" in text:
        return today.strftime("%d/%m/%Y")

    # --------------------
    # 2️⃣ Explicit DD/MM/YYYY
    # --------------------
    match = re.search(r'\b(\d{2})/(\d{2})/(\d{4})\b', text)
    if match:
        try:
            parsed = datetime.strptime(match.group(0), "%d/%m/%Y").date()
            if parsed > today:
                return None
            return parsed.strftime("%d/%m/%Y")
        except ValueError:
            return None

    return None

