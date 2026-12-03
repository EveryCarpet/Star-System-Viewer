"""Single-process public-pilot safeguards, not a substitute for edge DDoS protection."""
from __future__ import annotations

import base64
import hashlib
import logging
import posixpath
import re
import time
from collections import deque

from starlette.responses import JSONResponse

logger = logging.getLogger("ssv.operations")
USAGE_EVENTS = frozenset({"viewer_open", "catalog_open", "object_selected", "share_copied", "client_error"})


def viewer_csp(viewer_html: str) -> str:
    # Hash the existing inline module rather than permitting arbitrary inline JS.
    scripts = re.findall(r'<script[^>]*>([\s\S]*?)</script>', viewer_html)
    hashes = ["'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'" for script in scripts]
    return ("default-src 'self'; script-src 'self' " + " ".join(hashes)
            + "; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self';"
              " object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")


class RollingBudget:
    def __init__(self, maximum: int, clock=time.monotonic):
        self.maximum = maximum
        self.clock = clock
        self.arrivals = deque()

    def allow(self) -> bool:
        now = self.clock()
        while self.arrivals and self.arrivals[0] <= now - 60:
            self.arrivals.popleft()
        if len(self.arrivals) >= self.maximum:
            return False
        self.arrivals.append(now)
        return True


class PublicPilotMiddleware:
    def __init__(self, app, enabled: bool, requests_per_minute: int, csp: str):
        self.app = app
        self.enabled = enabled
        self.budget = RollingBudget(requests_per_minute)
        self.usage_budget = RollingBudget(120)
        self.trajectory_budget = RollingBudget(12)
        self.inflight = 0
        self.csp = csp

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self.enabled:
            return await self.app(scope, receive, send)
        # StaticFiles normalizes dot segments, and Windows accepts backslashes/case variants.
        path = posixpath.normpath(scope.get("path", "").replace("\\", "/")).lower().rstrip("/")
        method = scope["method"]
        headers = dict(scope.get("headers", []))
        is_api = path.startswith("/api/")
        started = False
        hide_error = False

        async def guarded_send(message):
            nonlocal started, hide_error
            if message["type"] == "http.response.start":
                started = True
                message = dict(message)
                response_headers = list(message.get("headers", []))
                response_headers.extend([
                    (b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"),
                    (b"x-frame-options", b"DENY"), (b"content-security-policy", self.csp.encode()),
                    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                ])
                # Unversioned code must revalidate after a release; heavy source assets may be cached.
                asset_cache = b"public, max-age=3600" if path.endswith((".webp", ".geojson")) else b"no-cache"
                response_headers.append((b"cache-control", asset_cache if path.startswith("/assets/") else b"no-store"))
                if message["status"] >= 500:
                    hide_error = True
                    response_headers = [(k,v) for k,v in response_headers if k.lower() not in {b"content-length", b"content-type", b"content-encoding"}]
                    response_headers.append((b"content-type", b"application/json"))
                    logger.error('event=http_error category=%s status=%s', "api" if is_api else "page", message["status"])
                message["headers"] = response_headers
                await send(message)
            elif message["type"] == "http.response.body" and hide_error:
                if not message.get("more_body", False):
                    await send({"type":"http.response.body", "body":b'{"detail":"Temporarily unavailable. Retry shortly; previously displayed data may be stale."}'})
            else:
                await send(message)

        async def reject(status, message, retry=False):
            return await JSONResponse({"detail":message}, status_code=status,
                headers={"Retry-After":"60"} if retry else None)(scope, receive, guarded_send)

        if len(scope.get("query_string", b"")) > 2048 or len(path) > 240:
            return await reject(414, "Request URL is too long.")
        if path.startswith("/assets/moon/source"):
            return await reject(404, "Not found.")
        is_usage = path.startswith("/api/usage/") and path.rsplit("/", 1)[-1] in USAGE_EVENTS
        if method not in {"GET", "HEAD", "OPTIONS"}:
            if not (method == "POST" and is_usage):
                return await reject(403, "Public pilot is read-only. Data refresh is performed by the host.")
            if headers.get(b"content-length", b"0") != b"0" or b"transfer-encoding" in headers:
                return await reject(413, "Usage counters accept an event name only, not a request body.")
            if not self.usage_budget.allow():
                return await reject(429, "Usage-event budget reached.", True)
        if path in {"/api/satellites", "/api/satellites/orbit-tracks", "/api/small-bodies"}:
            return await reject(403, "Legacy remote-data endpoint disabled in the public pilot. Use the cached public catalog.")
        if is_api and (not self.budget.allow() or self.inflight >= 4):
            return await reject(429, "Public pilot is busy. Please retry in one minute.", True)
        if path == "/api/orbits" and not self.trajectory_budget.allow():
            return await reject(429, "Trajectory sampling is busy. Positions remain available; retry in one minute.", True)
        if is_api:
            self.inflight += 1
        try:
            await self.app(scope, receive, guarded_send)
        except Exception as exc:
            # Never log URLs, query strings, IPs, headers or user-supplied exception text.
            logger.error("event=unhandled_error error_type=%s", type(exc).__name__)
            if not started:
                await reject(500, "Internal error.")
            else:
                raise
        finally:
            if is_api:
                self.inflight -= 1
