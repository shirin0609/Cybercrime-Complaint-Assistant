from enum import Enum

class BotState(str, Enum):

##====================skeleton=================
    START = "START"

    ASK_WOMEN_CHILDREN = "ASK_WOMEN_CHILDREN"
    ASK_REPORTING_MODE = "ASK_REPORTING_MODE"
    ASK_MOBILE = "ASK_MOBILE"
    ASK_CATEGORY = "ASK_CATEGORY"
    ASK_SUBCATEGORY = "ASK_SUBCATEGORY"
    ASK_INCIDENT_DATE = "ASK_INCIDENT_DATE"
    ASK_DESCRIPTION = "ASK_DESCRIPTION"

    DONE = "DONE"
##====================identity and authentication layer=================

    ASK_FIRST_TIME_USER = "ASK_FIRST_TIME_USER"
    ASK_PERSONAL_DETAILS = "ASK_PERSONAL_DETAILS"
    ASK_AUTHENTICATION_ID = "ASK_AUTHENTICATION_ID"
    ASK_OTP_VERIFICATION = "ASK_OTP_VERIFICATION"

##====================email phishing=================
    ASK_PHISHING_SENDER_EMAIL = "ASK_PHISHING_SENDER_EMAIL"
    ASK_PHISHING_SUBJECT = "ASK_PHISHING_SUBJECT"
    ASK_PHISHING_RECEIVED_DATE = "ASK_PHISHING_RECEIVED_DATE"
    ASK_PHISHING_EVIDENCE = "ASK_PHISHING_EVIDENCE"


##=================category inference=================

    CATEGORY_INFERENCE = "CATEGORY_INFERENCE" 
    ASK_CATEGORY_CONFIRMATION = "ASK_CATEGORY_CONFIRMATION"

##===========final submission==================

    FINAL_CONFIRMATION = "final_confirmation"
    SUBMITTED = "submitted"
##==============evidence upload===============
    ASK_EVIDENCE_UPLOAD = "ASK_EVIDENCE_UPLOAD" 