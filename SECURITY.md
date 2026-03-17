# Security Policy

This prototype demonstrates secure-by-design principles for a
cybercrime complaint intake system.

## Implemented Security Controls

- Webhook authentication (Twilio signature validation)
- Replay protection (idempotency via MessageSid)
- IP-based rate limiting
- OTP brute-force and request limiting
- Deterministic FSM state validation
- Input sanitization and rejection of invalid transitions
- Evidence upload hardening:
  - File size limits
  - MIME sniffing (libmagic)
  - Hash-based deduplication
  - Per-session upload limits
- Masked summaries to prevent PII leakage
- Structured security event logging (SIEM-ready)

## Prototype Disclaimer

This system uses in-memory storage and is not production-ready.
A production deployment would require persistent storage,
centralized logging, and secret rotation.

## Reporting Security Issues

This is a prototype and not intended for public use.
Security issues can be reported directly to the maintainer.
