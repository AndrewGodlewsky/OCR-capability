"""Local browser boundary. Network egress is enforced separately by Docker's kernel."""

import base64
import hashlib
import os
import re
import secrets
from pathlib import Path

from starlette.responses import JSONResponse

HTML = (Path(__file__).parent / "static/index.html").read_text(encoding="utf-8")


def content_hash(tag):
    source = re.search(rf"<{tag}>([\s\S]*?)</{tag}>", HTML)[1]
    return base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()


HEADERS = {
    "cache-control": "no-store",
    "pragma": "no-cache",
    "referrer-policy": "no-referrer",
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "permissions-policy": "camera=(), microphone=(), geolocation=(), browsing-topics=()",
    "content-security-policy": (
        "default-src 'none'; "
        f"script-src 'sha256-{content_hash('script')}'; "
        f"style-src 'sha256-{content_hash('style')}'; "
        "connect-src 'self'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'; object-src 'none'"
    ),
}
LOCAL_HOST = re.compile(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?\Z")


def is_authorized(authorization):
    expected = os.environ.get("DOCJSON_API_TOKEN")
    return not expected or secrets.compare_digest(
        (authorization or "").encode(), ("Bearer " + expected).encode()
    )


class LocalBoundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        response_started = False

        async def protected_send(message):
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                existing = [
                    (k, v)
                    for k, v in message.get("headers", [])
                    if k.decode().lower() not in HEADERS
                ]
                message = {
                    **message,
                    "headers": existing + [(k.encode(), v.encode()) for k, v in HEADERS.items()],
                }
            await send(message)

        headers = scope["headers"]
        hosts = [v.decode("latin-1").lower() for k, v in headers if k.lower() == b"host"]
        origins = [v.decode("latin-1") for k, v in headers if k.lower() == b"origin"]
        cross_site = any(k.lower() == b"sec-fetch-site" and v == b"cross-site" for k, v in headers)
        if (
            len(hosts) != 1
            or not LOCAL_HOST.fullmatch(hosts[0])
            or len(origins) > 1
            or (origins and origins[0] != f"{scope['scheme']}://{hosts[0]}")
            or cross_site
        ):
            return await JSONResponse(
                {"detail": "Only local, same-origin requests are allowed"}, status_code=403
            )(scope, receive, protected_send)
        if scope["path"].startswith("/v1/"):
            auth = [v.decode("latin-1") for k, v in headers if k.lower() == b"authorization"]
            if len(auth) > 1 or not is_authorized(auth[0] if auth else None):
                return await JSONResponse(
                    {"detail": "Valid bearer token required"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )(scope, receive, protected_send)
        try:
            return await self.app(scope, receive, protected_send)
        except Exception:
            # Third-party exception messages may contain private values. Do not log them.
            if response_started:
                raise RuntimeError("Response failed after headers were sent") from None
            return await JSONResponse({"detail": "Internal processing error"}, status_code=500)(
                scope, receive, protected_send
            )
