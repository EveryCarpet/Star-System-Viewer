"""Shared owner-side SSD transport; no retries, redirects or renderer dependencies."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import re
import time
from typing import Callable, Protocol, TypeVar
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .. import __version__
from .jpl_request_store import JplRequestError, JplRequestStore

T = TypeVar("T")
# Expected interface versions from official SSD docs, checked 2026-10-02.
# These are API format versions, NOT a planetary kernel or orbit-solution version.
APIS = {
    "horizons": ("https://ssd.jpl.nasa.gov/api/horizons.api", "NASA/JPL Horizons API", "1.3"),
    "sbdb": ("https://ssd-api.jpl.nasa.gov/sbdb.api", "NASA/JPL Small-Body Database (SBDB) API", "1.3"),
}
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


class JplJsonClient(Protocol):
    def evaluate(self, api: str, params: dict[str, str], parse: Callable[[dict], T]) -> T: ...


def user_agent(contact: str) -> str:
    contact = contact.strip()
    domain = contact.rpartition("@")[2].lower()
    if (len(contact) > 254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", contact)
            or domain in {"example.com", "example.org", "example.net"}
            or domain.endswith((".invalid", ".test", ".example", ".localhost"))):
        raise JplRequestError("configuration", "Remote JPL access requires a real operator email in SSV_JPL_CONTACT. Cached/local positions remain available.")
    return f"Star-System-Viewer/{__version__} (+mailto:{contact})"


def retry_after(value: str | None, now: datetime) -> datetime | None:
    if not value or len(value) > 128:
        return None
    try:
        if value.strip().isascii() and value.strip().isdecimal():
            try:
                return now + timedelta(seconds=int(value))
            except OverflowError:
                return datetime.max.replace(tzinfo=timezone.utc)
        parsed = parsedate_to_datetime(value)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (TypeError, ValueError, OverflowError):
        return None


class RefuseJplRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_response(raw: bytes, api: str, parse: Callable[[dict], T]) -> T:
    def reject_constant(value):
        raise ValueError("Non-finite JSON number")
    payload = json.loads(raw, parse_constant=reject_constant)
    if not isinstance(payload, dict):
        raise JplRequestError("payload", "JPL response is not a JSON object.")
    signature = payload.get("signature")
    _, source, expected = APIS[api]
    if not isinstance(signature, dict) or signature.get("source") != source or signature.get("version") != expected:
        raise JplRequestError("signature", f"JPL {api} signature/version is unsupported; expected API {expected}. Review official documentation.")
    if "error" in payload or ("code" in payload and str(payload["code"]) != "200"):
        raise JplRequestError("source_error", "JPL returned an error or ambiguous result; no alternate query was attempted.")
    return parse(payload)


class JplApiClient:
    def __init__(self, store: JplRequestStore, contact: str = "", *, now=None, opener=None, sleep=None):
        self.store = store
        self._contact = contact
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.opener = opener or build_opener(RefuseJplRedirects())
        self.sleep = sleep or time.sleep

    def evaluate(self, api: str, params: dict[str, str], parse: Callable[[dict], T]) -> T:
        endpoint, _, api_version = APIS[api]  # No arbitrary external URL can be supplied.
        query = urlencode(sorted(params.items()))
        key = sha256(f"{endpoint}?{query}|{api_version}".encode()).hexdigest()
        cached = self.store.cached(key, self.now())
        if cached is not None:
            try:
                return parse_response(cached, api, parse)
            except Exception:
                raise JplRequestError("invalid_cache", "Cached JPL response failed validation; no network fallback was attempted.") from None
        # Validate identity only for outbound I/O; reading a good cache needs no contact.
        header = user_agent(self._contact)
        attempt, delay = self.store.claim(api, self.now())
        try:
            if delay:
                self.sleep(delay)  # At most one second of local pacing, never a retry loop.
            self.store.assert_active(attempt)
            request = Request(f"{endpoint}?{query}", headers={"User-Agent": header, "Accept": "application/json"})
            try:
                response = self.opener.open(request, timeout=45)
            except HTTPError as exc:
                status, retry = exc.code, retry_after(exc.headers.get("Retry-After") if exc.headers else None, self.now())
                exc.close()
                raise JplRequestError("http_status", f"JPL returned HTTP {status}; redirects and non-200 responses are refused.", status, retry) from None
            with response:
                if response.status != 200:
                    raise JplRequestError("http_status", f"JPL returned HTTP {response.status}; expected HTTP 200.",
                                          response.status, retry_after(response.headers.get("Retry-After"), self.now()))
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                if len(raw) > MAX_RESPONSE_BYTES:
                    raise JplRequestError("response_size", "JPL response exceeds the 2 MiB safety limit.")
            result = parse_response(raw, api, parse)
            self.store.succeed(attempt, key, api, api_version, raw, self.now())
            return result
        except Exception as exc:
            if isinstance(exc, JplRequestError):
                error = exc
            elif isinstance(exc, OSError):
                error = JplRequestError("network", "JPL network request failed; last successful data is retained.")
            elif isinstance(exc, (ValueError, TypeError, KeyError)):
                error = JplRequestError("validation", "JPL response failed validation; last successful data is retained.")
            else:
                error = JplRequestError("ingestion", "JPL ingestion failed; operator investigation is required.")
            self.store.fail(attempt, error, self.now())
            raise error from None
