from states import BotState
from datetime import datetime
from fields import extract_fields
from translator import normalize_text
from summary import generate_complaint_summary
from summary_ai import enhance_summary
from category_rules import rule_based_category_inference
from category_ai import ai_category_inference
from complaint_schema import build_complaint_payload
from validators import parse_date, parse_time
from masking import masked_summary
import uuid

# Note:
# Sessions are in-memory only.
# No PII is persisted to disk.
# Encryption-at-rest will be added once persistence is introduced.

from dotenv import load_dotenv
load_dotenv()


def inference_already_attempted(session: dict) -> bool:
    return session["data"].get("category_inference_attempted", False)

CONFUSION_PHRASES = [
    "don't know",
    "do not know",
    "not sure",
    "no idea",
    "you decide",
    "help me",
    "confused",
    "i am confused"
]

def user_is_confused(text: str) -> bool:
    text = text.lower()
    return any(phrase in text for phrase in CONFUSION_PHRASES)



def is_valid_incident_date(date_str: str) -> bool:
    """
    Validates date in DD/MM/YYYY format.
    Ensures it's a real date and not in the future.
    """
    try:
        date = datetime.strptime(date_str, "%d/%m/%Y")
        today = datetime.today()
        return date <= today
    except ValueError:
        return False
    
def persist_complaint(payload: dict) -> None:
    """
    Persistence boundary.
    Phase 1: NO-OP (prototype).
    Phase 2: Encrypted DB / secure storage.
    """
    # Intentionally empty
    pass


def handle_message(session: dict, user_input: str) -> str:

    
    session.setdefault("meta", {})
    session.setdefault("data", {})

    # 🔐 Generate Reference ID ONCE per complaint session
    if "reference_id" not in session["data"]:
        session["data"]["reference_id"] = f"CR-{uuid.uuid4().hex[:10].upper()}"

    previous_completed_fields = set(session.get("completed_fields", set()))

    if session["state"] == BotState.SUBMITTED:
        return (
            "This complaint has already been submitted.\n"
            "For a new complaint, please start a new session."
        )


    if "fields" not in session:
        session["fields"] = {}
    if "completed_fields" not in session:
        session["completed_fields"] = set()
    if "data" not in session:
        session["data"] = {}

    normalized_text, detected_lang = normalize_text(user_input)

    # optional: store for analytics/debugging
    session["data"]["detected_language"] = detected_lang

    extracted = extract_fields(normalized_text)
    turn_extracted_fields = set(extracted.keys())

    for field, value in extracted.items():

        # ❌ Never let AI override an already confirmed time
        if field == "time" and "time" in session["data"]:
            continue

        # ❌ Never extract time from short confirmations
        if field == "time" and len(normalized_text.split()) <= 2:
            continue

        # ❌ Do NOT auto-fill incident date
        if field == "date":
            session["data"]["ai_suggested_date"] = value
            continue

        session["fields"][field] = value
        session["completed_fields"].add(field)

    # GLOBAL NORMALIZATION (single source of truth)

    # Normalize sender email
    if "sender_email" in session["fields"]:
        session["data"]["sender_email"] = session["fields"]["sender_email"]
        session["data"]["phishing_sender_email"] = session["fields"]["sender_email"]

    # Normalize incident date (already user-confirmed elsewhere)
    if "date" in session["data"]:
        session["data"]["incident_date"] = session["data"]["date"]

    # Normalize time (single source of truth)
    if "time" in session["fields"]:
        session["data"]["time"] = session["fields"]["time"]


    state = session["state"]
    user_input = normalized_text.strip().lower()
    if state == BotState.FINAL_CONFIRMATION and user_input not in ["yes", "no", "y", "n"]:
        return "Please reply with Yes or No to confirm submission."

    
    if state == BotState.START:
        session["state"] = BotState.ASK_WOMEN_CHILDREN
        return "Is this complaint related to Women or Children? (Yes / No)"

    # 1. Women & Children
    if state == BotState.ASK_WOMEN_CHILDREN:
        if user_input in ["yes", "y"]:
            session["state"] = BotState.ASK_REPORTING_MODE
            return "How would you like to report? (Anonymous / Track)"
        elif user_input in ["no", "n"]:
            session["state"] = BotState.ASK_FIRST_TIME_USER
            return "Is this your first time reporting on the cybercrime portal? (Yes / No)"
        else:
            return "Please reply with Yes or No"

    if state == BotState.ASK_REPORTING_MODE:
        if user_input == "anonymous":
            session["data"]["reporting_mode"] = "anonymous"
            session["state"] = BotState.ASK_CATEGORY  # Phase 1 starts
            return "Please select the category of the complaint"
        elif user_input == "track":
            session["data"]["reporting_mode"] = "track"
            session["state"] = BotState.ASK_FIRST_TIME_USER
            return "Is this your first time reporting on the cybercrime portal? (Yes / No)"
        else:
            return "Reply with 'Anonymous' or 'Track'"

    # 2. Reporting mode
    if state == BotState.ASK_FIRST_TIME_USER:
        if user_input in ["yes", "y"]:
            session["state"] = BotState.ASK_PERSONAL_DETAILS
            return "Please enter your full name"
        elif user_input in ["no", "n"]:
            session["state"] = BotState.ASK_AUTHENTICATION_ID
            return "Please enter your registered mobile number or email ID"
        else:
            return "Please reply with Yes or No"

    if state == BotState.ASK_PERSONAL_DETAILS:
        #for prototype we're only putting the name
        if len(user_input.strip()) < 2:
            return "Name seems too short. Please enter your full name"
        session["data"]["name"] = user_input.strip()
        session["state"] = BotState.ASK_AUTHENTICATION_ID
        return "Please enter your registered mobile number or email ID"

    if state == BotState.ASK_AUTHENTICATION_ID:
        if len(user_input.strip()) < 5:
            return "Please enter a valid mobile number or email ID"
        session["data"]["auth_id"] = user_input.strip()
        session["state"] = BotState.ASK_OTP_VERIFICATION
        return "Enter the OTP sent to your mobile/email (use 123456 for demo)"

    if state == BotState.ASK_OTP_VERIFICATION:
        if user_input == "123456":
            session["state"] = BotState.ASK_CATEGORY  # Phase 1 starts
            return "OTP verified. Please select the category of the complaint"
        else:
            return "Invalid OTP. Please try again"
    # 4. Category
    if state == BotState.ASK_CATEGORY:

    # 1️ Trigger inference ONLY if user is confused
        if user_is_confused(user_input) and not inference_already_attempted(session):
            session["data"]["category_inference_attempted"] = True
            session["state"] = BotState.CATEGORY_INFERENCE
            return "Please briefly describe what happened so I can help choose the category."

        # 2️ Normal category flow continues
        session["data"]["category"] = user_input


        if user_input.lower() in [
            "online and social media",
            "online and social media related crime"
        ]:
            session["state"] = BotState.ASK_SUBCATEGORY
            return (
                "Select the sub-category of complaint:\n"
                "1. Cheating by Impersonation\n"
                "2. Cyber Bullying / Stalking / Sexting\n"
                "3. E-mail Phishing\n"
                "4. Fake / Impersonating Profile\n"
                "5. Impersonating Email\n"
                "6. Intimidating Email\n"
                "7. Online Job Fraud\n"
                "8. Online Matrimonial Fraud\n"
                "9. Profile Hacking / Identity Theft\n"
                "10. Provocative Speech for unlawful acts"
            )

        # Other categories can be handled later
        return "This category is not yet supported in the prototype."
    
   
    # --------------------------------------------------
    # CATEGORY INFERENCE (HYBRID: Rules → AI → Manual)
    # --------------------------------------------------
    if state == BotState.CATEGORY_INFERENCE:
        text = normalized_text  # already translated to English

        # 1️ Try rule-based inference first
        rule_result = rule_based_category_inference(text)

        if rule_result and rule_result.get("confidence", 0) >= 0.8:
            session["data"]["inferred_category"] = rule_result["category"]
            session["data"]["inferred_subcategory"] = rule_result["subcategory"]
            session["state"] = BotState.ASK_CATEGORY_CONFIRMATION

            return (
                f"Based on what you described, this seems like "
                f"{rule_result['subcategory']}. Is this correct? (Yes / No)"
            )

        # 2️ Rule was unsure → try AI inference (optional, safe)
        ai_result = ai_category_inference(text)

        if ai_result and ai_result.get("confidence", 0) >= 0.7:
            session["data"]["inferred_category"] = ai_result["category"]
            session["data"]["inferred_subcategory"] = ai_result["subcategory"]
            session["state"] = BotState.ASK_CATEGORY_CONFIRMATION

            return (
                f"I might be mistaken, but this looks like "
                f"{ai_result['subcategory']}. Is this correct? (Yes / No)"
            )

        # 3️ Still unsure → fall back to manual selection
        session["state"] = BotState.ASK_CATEGORY
        return (
            "I couldn't confidently determine the category. "
            "Please select the category manually."
        )


    if state == BotState.ASK_CATEGORY_CONFIRMATION:
        if user_input in ["yes", "y"]:
            session["data"]["category"] = session["data"].pop("inferred_category")
            session["data"]["subcategory"] = session["data"].pop("inferred_subcategory")
            session["data"].pop("category_inference_attempted", None)
            session["state"] = BotState.ASK_INCIDENT_DATE
            return "When did the incident occur? (DD/MM/YYYY)"

        elif user_input in ["no", "n"]:
            session["data"].pop("inferred_category", None)
            session["data"].pop("inferred_subcategory", None)
            session["state"] = BotState.ASK_CATEGORY
            return "Okay, please select the category manually."

        else:
            return "Please reply with Yes or No."
        
    # 5. Incident date
    if state == BotState.ASK_INCIDENT_DATE:

    # Explicit "I don't know"
        if user_input in ["i dont know", "don't know", "not sure", "unknown"]:
            session["data"]["date"] = None
            session["completed_fields"].add("date")
            session["state"] = BotState.ASK_DESCRIPTION
            return "No problem. Please describe the incident in detail."

        # Try parsing date ONLY here
        parsed_date = parse_date(normalized_text)

        if parsed_date:
            session["data"]["date"] = parsed_date
            session["meta"].pop("date_attempts", None)
            session["completed_fields"].add("date")
            session["state"] = BotState.ASK_DESCRIPTION
            return "Please describe the incident in detail."

        # Retry logic
        attempts = session["meta"].get("date_attempts", 0) + 1
        session["meta"]["date_attempts"] = attempts

        if attempts >= 2:
            session["data"]["date"] = None
            session["completed_fields"].add("date")
            session["state"] = BotState.ASK_DESCRIPTION
            return (
                "That's okay. We'll proceed without the exact date.\n"
                "Please describe the incident in detail."
            )

        suggested = session["data"].get("ai_suggested_date")

        if suggested:
            return (
                f"When did the incident occur? (DD/MM/YYYY)\n"
                f"Suggested (you can change this): {suggested}"
            )

        return "When did the incident occur? (DD/MM/YYYY)"

    # 6. Description
    if "description" not in session["completed_fields"]:

    # Ignore short confirmation replies
        if user_input in ["yes", "ok", "done", "uploaded"]:
            return "Please describe what happened in detail."

        if len(user_input) < 50:
            return "Please describe the incident in more detail (minimum 50 characters)."

        session["data"]["description"] = user_input
        session["fields"]["description"] = user_input
        session["completed_fields"].add("description")

        # Extract date from description if not already set
        if "date" not in session["data"]:
            extracted_date = parse_date(user_input)
            if extracted_date:
                session["data"]["date"] = extracted_date
                session["data"]["incident_date"] = extracted_date


        # Extract time ONLY from description and ONLY ONCE
        if "time" not in session["data"]:
            extracted_time = parse_time(user_input)
            if extracted_time:
                session["data"]["time"] = extracted_time
                session["meta"]["time_locked"] = True

        # OPTIONAL 1: skip sender email if already known
        if session["data"].get("phishing_sender_email"):
            session["state"] = BotState.ASK_PHISHING_SUBJECT
            return "Enter the subject line of the phishing email"

        # move forward once description exists
        session["state"] = BotState.ASK_PHISHING_SENDER_EMAIL
        return "Please enter the sender's email address used for phishing"

    
    # 7. Sub-category
    if state == BotState.ASK_SUBCATEGORY:

        # Normalize input
        choice = user_input.lower().strip()

        # --- EMAIL PHISHING (FULLY IMPLEMENTED) ---
        if choice in ["3", "e-mail phishing", "email phishing"]:
            session["data"]["subcategory"] = "e-mail phishing"
            session["state"] = BotState.ASK_INCIDENT_DATE
            return "When did the incident occur? (DD/MM/YYYY)"


        # --- OTHER SUBCATEGORIES ---
        elif choice in [
            "1", "cheating by impersonation",
            "2", "cyber bullying", "stalking", "sexting",
            "4", "fake profile", "impersonating profile",
            "5", "impersonating email",
            "6", "intimidating email",
            "7", "online job fraud",
            "8", "online matrimonial fraud",
            "9", "profile hacking", "identity theft",
            "10", "provocative speech"
        ]:
            session["data"]["subcategory"] = choice
            return (
                "This sub-category will be supported soon. "
                "Please restart and choose 'E-mail Phishing' to continue in this prototype."
            )

        else:
            return "Please select a valid sub-category option (1-10)."

    if state == BotState.ASK_PHISHING_SENDER_EMAIL:
        # Ensure sender email is actually extracted
        if "sender_email" not in session["fields"]:
            return "Please enter a valid sender email address used for phishing"

        # Store sender email in data (single source of truth)
        session["data"]["sender_email"] = session["fields"]["sender_email"]
        session["data"]["phishing_sender_email"] = session["fields"]["sender_email"]

        # Move to subject collection
        if not session["data"].get("phishing_subject"):
            session["state"] = BotState.ASK_PHISHING_SUBJECT
            return "Enter the subject line of the phishing email"

        # subject already known → skip
        session["state"] = BotState.ASK_PHISHING_EVIDENCE
        return "Do you have the phishing email or screenshots as evidence? (Yes / No)"


    
    if state == BotState.ASK_PHISHING_SUBJECT:
        if len(user_input.strip()) < 3:
            return "Subject seems too short. Please re-enter."

        session["data"]["phishing_subject"] = user_input.strip()
        session["state"] = BotState.ASK_PHISHING_EVIDENCE
        return "Do you have the phishing email or screenshots as evidence? (Yes / No)"

    
    if state == BotState.ASK_PHISHING_EVIDENCE:
        if user_input in ["uploaded", "done", "yes"]:
            session["data"]["evidence_provided"] = True

            # 📎 Evidence metadata placeholder (for WhatsApp later)
            if "evidence" not in session["data"]:
                session["data"]["evidence"] = {
                    "type": "chat_upload",
                    "files": [],
                    "status": "received"
                }

            # Generate summary ONLY ONCE
            if "complaint_summary" not in session["data"]:
                #  Normalize all summary-relevant fields
                if "sender_email" in session["fields"]:
                    session["data"]["sender_email"] = session["fields"]["sender_email"]

                if "date" in session["data"]:
                    session["data"]["incident_date"] = session["data"]["date"]
                raw_summary = generate_complaint_summary(session["data"])

                try:
                    enhanced_summary = enhance_summary(raw_summary)
                except Exception:
                    enhanced_summary = raw_summary

                session["data"]["raw_summary"] = raw_summary
                session["data"]["complaint_summary"] = enhanced_summary

            session["state"] = BotState.FINAL_CONFIRMATION

            return (
                "Here is a summary of your complaint:\n\n"
                f"{session['data']['complaint_summary']}\n\n"
                "Do you confirm that all the information is correct and "
                "wish to submit this complaint? (Yes / No)"
            )

        else:
            return (
                "Supporting evidence is mandatory for email phishing complaints. "
                "Please upload the phishing email or screenshots and reply 'done' once ready."
            )

    if state == BotState.FINAL_CONFIRMATION:

        # User CONFIRMS submission
        if user_input in ["yes", "y"]:
            if "final_complaint" not in session["data"]:
                final_payload = build_complaint_payload(session)
                session["data"]["final_complaint"] = final_payload

                # 🔐 Persistence boundary (currently NO-OP)
                persist_complaint(final_payload)

            session["data"]["status"] = "submitted"
            session["state"] = BotState.SUBMITTED

            return (
                "Your complaint has been successfully submitted.\n"
                f"Reference ID: {session['data']['reference_id']}"
            )

        # User wants to EDIT
        if user_input in ["no", "n"]:
            session["state"] = BotState.ASK_CATEGORY
            return (
                "No problem. Please select the category again to make corrections."
            )

        # Default: just SHOW masked summary
        return (
            "Here is a summary of your complaint (sensitive details masked):\n\n"
            f"{masked_summary(session['data'])}\n\n"
            f"Reference ID: {session['data']['reference_id']}\n\n"
            "Reply YES to submit or NO to make changes."
        )

   

    