from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, Request
from pydantic import BaseModel
from twilio.twiml.messaging_response import MessagingResponse
from masking import masked_summary
from evidence_utils import download_and_validate_media


from engine import handle_message
from states import BotState
from translator import translate_reply


app = FastAPI(title="Cybercrime FSM Bot")

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import datetime
from collections import defaultdict
from engine import log_security_event
import hmac
import hashlib
import time


from twilio.request_validator import RequestValidator
import os
ENV = os.getenv("ENV", "prod")

#/chat requires HMAC

#/whatsapp uses Twilio signature instead
MAX_EVIDENCE_FILES_PER_SESSION = 5
REQUEST_LOG = defaultdict(list)

class IPRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        ip = request.client.host if request.client else "unknown"
        now = datetime.datetime.now(datetime.timezone.utc)

        path = request.url.path
        if path == "/chat":
            limit = 30
        elif path == "/whatsapp":
            limit = 10
        else:
            limit = 60

        window = datetime.timedelta(seconds=60)

        REQUEST_LOG[ip] = [t for t in REQUEST_LOG[ip] if now - t < window]

        if len(REQUEST_LOG[ip]) >= limit:
            log_security_event(
                "ip_rate_limited",
                {
                    "ip": ip,
                    "path": request.url.path
                }
            )

            return Response(
                content="Too many requests",
                status_code=429
            )


        REQUEST_LOG[ip].append(now)
        return await call_next(request)

app.add_middleware(IPRateLimitMiddleware)
twilio_validator = RequestValidator(os.getenv("TWILIO_AUTH_TOKEN"))

HMAC_SECRET = os.getenv("HMAC_SECRET")

def verify_hmac(request: Request, body: bytes):
    signature = request.headers.get("X-Signature")
    timestamp = request.headers.get("X-Timestamp")

    if not signature or not timestamp:
        return False

    # replay protection (±60s)
    if abs(time.time() - float(timestamp)) > 60:
        return False

    payload = timestamp.encode() + body
    expected = hmac.new(
        HMAC_SECRET.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected)


def public_session_view(session: dict) -> dict:
    data = session.get("data", {})
    state = session.get("state")

    response = {
        "reference_id": data.get("reference_id"),
        "status": data.get("status"),
    }

    # 🔐 Only expose masked summary at final confirmation
    if state == BotState.FINAL_CONFIRMATION:
        response["summary"] = masked_summary(data)

    return response

@app.get("/")
def root():
    return {
        "status": "ok",
        "service": "Cybercrime FSM Bot",
        "docs": "/docs"
    }

# mainly for web applications

'''class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        return response

app.add_middleware(SecurityHeadersMiddleware)'''


# -------------------------
# In-memory session store 
# -------------------------
# -------------------------
# In-memory stores
# -------------------------
sessions = {}
PROCESSED_MESSAGE_IDS = set()  # TODO: move to Redis later


@app.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    form = await request.form()

    # 1️⃣ Verify Twilio signature FIRST
    signature = request.headers.get("X-Twilio-Signature", "")
    url = str(request.url)

    if not twilio_validator.validate(url, dict(form), signature):
        log_security_event("invalid_webhook_signature")
        return Response(status_code=403, content="Invalid Twilio signature")

    # 2️⃣ Idempotency (Twilio retry protection)
    message_id = form.get("MessageSid")

    if message_id in PROCESSED_MESSAGE_IDS:
        log_security_event("replay_detected")
        return Response(status_code=200)

    PROCESSED_MESSAGE_IDS.add(message_id)

    # 3️⃣ Extract message + identity
    incoming_msg = form.get("Body", "").strip()
    from_number = form.get("From", "").replace("whatsapp:", "")

    # 4️⃣ Load or create session
    if from_number not in sessions:
        sessions[from_number] = {
            "state": BotState.START,
            "data": {},
            "meta": {}
        }

    session = sessions[from_number]

    # 5️⃣ Prepare Twilio auth (AFTER validation, AFTER session)
    twilio_auth = (
        os.getenv("TWILIO_ACCOUNT_SID"),
        os.getenv("TWILIO_AUTH_TOKEN")
    )

    # 6️⃣ Evidence handling (Phase 2A)
    # 6️⃣ Evidence handling (Phase 2A + 2B hardened)
    num_media = int(form.get("NumMedia", 0))

    if num_media > 0:
        session["data"].setdefault("evidence", {
            "status": "pending",
            "files": []
        })

        existing_files = len(session["data"]["evidence"]["files"])

        # 🔐 HARD DoS PROTECTION (authoritative)
        if existing_files + num_media > MAX_EVIDENCE_FILES_PER_SESSION:
            log_security_event(
                "evidence_upload_limit_exceeded",
                session=session,
                details={
                    "existing": existing_files,
                    "attempted": num_media,
                    "max_allowed": MAX_EVIDENCE_FILES_PER_SESSION
                }
            )
            return Response(
                content="Maximum evidence upload limit reached",
                status_code=400
            )

        for i in range(num_media):
            media_url = form.get(f"MediaUrl{i}")
            media_type = form.get(f"MediaContentType{i}")

            try:
                metadata = download_and_validate_media(
                    media_url,
                    media_type,
                    auth=twilio_auth
                )
                session["data"]["evidence"]["files"].append(metadata)

            except Exception as e:
                return Response(
                    content=f"Evidence upload failed: {str(e)}",
                    status_code=400
                )

    # 7️⃣ Run FSM engine
    try:
        reply_text = handle_message(session, incoming_msg)
    except Exception as e:
        log_security_event("engine_exception", details={"error": repr(e)})
        reply_text = "Internal error. Please try again."

    reply_text = reply_text or "Sorry, something went wrong. Please try again."

    # 8️⃣ Respond to Twilio
    twilio_response = MessagingResponse()
    twilio_response.message(reply_text)

    return Response(
        content=str(twilio_response),
        media_type="application/xml"
    )

# -------------------------
# Request schema
# -------------------------
class ChatRequest(BaseModel):
    user_id: str
    message: str


# -------------------------
# Response schema
# -------------------------
class ChatResponse(BaseModel):
    reply: str
    state: str
    data: dict


# -------------------------
# Chat endpoint
# -------------------------
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request):
    body = await request.body()

    # 🔐 Enforce HMAC ONLY outside dev
    if ENV != "dev":
        if not verify_hmac(request, body):
            log_security_event(
                "invalid_hmac_signature",
                details={"ip": request.client.host},
                session=None
            )
            return Response(status_code=403, content="Invalid signature")


 
    user_id = req.user_id
    message = req.message

    # Create new session if needed
    if user_id not in sessions:
        sessions[user_id] = {
            "state": BotState.START,
            "data": {},
            "meta": {}
        }


    session = sessions[user_id]

    # Run the core bot engine
    raw_reply = handle_message(session, message)

    lang = session.get("data", {}).get("detected_language", "en")
    reply = translate_reply(raw_reply, lang)


    return {
    "reply": reply,
    "state": session["state"],
    "data": public_session_view(session)
    }
