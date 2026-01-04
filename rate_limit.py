from datetime import datetime, timedelta
from collections import defaultdict
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from datetime import datetime, timezone

WINDOW = timedelta(minutes=1)

ip_store = defaultdict(list)

class IPRateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        ip = request.client.host
        path = request.url.path
        now = datetime.now(timezone.utc)

        # 🔑 ROUTE-SPECIFIC LIMITS (THIS IS WHERE IT GOES)
        if path == "/chat":
            limit = 30
        elif path == "/whatsapp":
            limit = 10
        else:
            limit = 60

        # 🧹 Clean old timestamps
        ip_store[ip] = [
            t for t in ip_store[ip]
            if now - t < WINDOW
        ]

        # 🚫 Enforce rate limit
        if len(ip_store[ip]) >= limit:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Too many requests. Please slow down."
                }
            )

        # ✅ Allow request
        ip_store[ip].append(now)

        return await call_next(request)
    

