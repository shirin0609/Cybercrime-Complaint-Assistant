from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, Request
from pydantic import BaseModel
from twilio.twiml.messaging_response import MessagingResponse

from engine import handle_message
from states import BotState
from translator import translate_reply


app = FastAPI(title="Cybercrime FSM Bot")

from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response: Response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        return response

app.add_middleware(SecurityHeadersMiddleware)


# -------------------------
# In-memory session store 
# -------------------------
sessions = {}



@app.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    form = await request.form()

    incoming_msg = form.get("Body", "").strip()
    from_number = form.get("From")

    print("WEBHOOK HIT")
    print("FROM:", from_number)
    print("MSG:", incoming_msg)

    if from_number not in sessions:
        sessions[from_number] = {
            "state": BotState.START,
            "data": {}
        }

    session = sessions[from_number]

    try:
        reply_text = handle_message(session, incoming_msg)
    except Exception as e:
        print("ENGINE ERROR:", repr(e))
        reply_text = "Internal error. Please try again."

    reply_text = reply_text or "Sorry, something went wrong. Please try again."

    twilio_response = MessagingResponse()
    twilio_response.message("TEST MESSAGE FROM SERVER")

    print("TWILIO RESPONSE XML:")
    print(str(twilio_response))

    from fastapi.responses import Response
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
def chat(req: ChatRequest):
    user_id = req.user_id
    message = req.message

    # Create new session if needed
    if user_id not in sessions:
        sessions[user_id] = {
            "state": BotState.START,
            "data": {}
        }

    session = sessions[user_id]

    # Run the core bot engine
    raw_reply = handle_message(session, message)

    lang = session.get("data", {}).get("detected_language", "en")
    reply = translate_reply(raw_reply, lang)


    return {
        "reply": reply,
        "state": session["state"],
        "data": session["data"]
    }
