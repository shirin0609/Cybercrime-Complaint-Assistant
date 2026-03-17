# Cybercrime FSM Bot (Prototype)

This project is a prototype conversational backend for assisting citizens in filing structured cybercrime complaints.

## Features

- Finite State Machine–based conversation flow
- WhatsApp webhook integration (Twilio)
- Secure request validation (Twilio signature + HMAC)
- Idempotent webhook handling
- Rate limiting & replay protection
- Evidence upload validation (images/PDFs, size & type checks)
- Masked complaint summaries

## Tech Stack

- Python
- FastAPI
- Twilio WhatsApp API

## Security Notes

- Secrets are loaded via environment variables
- `.env` is intentionally excluded
- In-memory stores are used for prototyping

## How to Run (Dev)

```bash
python -m uvicorn api:app --reload
```

This is a prototype. Not intended for production use without persistence, Redis, and key management.

## Architecture Overview

The system follows a secure webhook-based architecture:

1. Users interact with the bot via WhatsApp.
2. Messages are delivered to the backend through Twilio webhooks.
3. Incoming requests pass through:
   - IP-based rate limiting
   - Twilio signature verification
   - Idempotency checks using MessageSid
4. A session manager maintains conversational state.
5. A deterministic FSM engine processes user input.
6. Optional evidence is validated and stored per session.
7. Responses are formatted and returned via Twilio.

All security-critical checks occur before any state mutation.
