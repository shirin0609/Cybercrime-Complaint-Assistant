from datetime import datetime
from typing import List, Dict, Optional
import uuid

def build_complaint_payload(session: dict) -> dict:
    data = session.get("data", {})
    fields = session.get("fields", {})

    return {
        # -----------------------------
        # 1. SYSTEM METADATA
        # -----------------------------
        "complaint_id": str(uuid.uuid4()),
        "created_at": datetime.utcnow().isoformat(),
        "status": "draft",  # draft → submitted → acknowledged

        # -----------------------------
        # 2. CATEGORY CLASSIFICATION
        # -----------------------------
        "category": data.get("category"),
        "subcategory": data.get("subcategory"),
        "classification_method": (
            "ai"
            if data.get("category_inference_attempted")
            else "manual"
        ),

        # -----------------------------
        # 3. INCIDENT DETAILS
        # -----------------------------
        "incident": {
            "date": data.get("date"),
            "time": data.get("time"),
            "description": data.get("description"),
            "language": data.get("detected_language"),
        },

        # -----------------------------
        # 4. EMAIL PHISHING (conditional)
        # -----------------------------
        "phishing_details": (
            {
                "sender_email": data.get("phishing_sender_email"),
                "received_date": data.get("phishing_received_date"),
            }
            if data.get("subcategory") == "e-mail phishing"
            else None
        ),

        # -----------------------------
        # 5. VICTIM DETAILS
        # -----------------------------
        "victim": {
            "name": data.get("name"),
            "contact": data.get("auth_id"),
            "reporting_mode": data.get("reporting_mode"),
        },

        # -----------------------------
        # 6. EVIDENCE
        # -----------------------------
        "evidence": data.get(
            "evidence",
            {
                "status": "none",
                "files": []
            }
        ),

        # -----------------------------
        # 7. COMPLAINT SUMMARY
        # -----------------------------
        "summary": {
            "raw": data.get("raw_summary"),
            "enhanced": data.get("complaint_summary"),
        },

        # -----------------------------
        # 8. AUDIT / TRACEABILITY
        # -----------------------------
        "audit": {
            "fsm_state": session.get("state"),
            "completed_fields": list(session.get("completed_fields", [])),
        },
        # -----------------------------
        # 9.reference id
        # -----------------------------

        "reference_id": session["data"].get("reference_id"),
    }
