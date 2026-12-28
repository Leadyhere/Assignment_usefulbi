"""HTTP safeguards for the local API; no request bodies or secrets are logged."""

import asyncio
from starlette.responses import JSONResponse

MAX_BODY_BYTES = 32 * 1024
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class SecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def secure_send(message):
            if message["type"] == "http.response.start":
                names = {k.lower().encode() for k in SECURITY_HEADERS}
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() not in names]
                message = {**message, "headers": headers + [
                    (k.lower().encode(), v.encode()) for k, v in SECURITY_HEADERS.items()
                ]}
            await send(message)

        async def reject(status, detail):
            request_id = scope.get("state", {}).get("request_id")
            response = JSONResponse(
                {"error": {"message": detail, "request_id": request_id}},
                status_code=status,
            )
            await response(scope, receive, secure_send)

        lengths = [v for k, v in scope.get("headers", []) if k.lower() == b"content-length"]
        if lengths:
            try:
                if len(lengths) != 1 or not lengths[0].isdigit():
                    raise ValueError
                length = int(lengths[0])
            except ValueError:
                return await reject(400, "Invalid Content-Length")
            if length > MAX_BODY_BYTES:
                return await reject(413, "Request body exceeds 32 KiB")

        # Count actual bytes as well: do not trust a missing or understated length.
        body = bytearray()
        try:
            async with asyncio.timeout(15):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    body.extend(message.get("body", b""))
                    if len(body) > MAX_BODY_BYTES:
                        return await reject(413, "Request body exceeds 32 KiB")
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            return await reject(408, "Request body timed out")

        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, secure_send)
