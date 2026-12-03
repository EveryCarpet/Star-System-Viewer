"""Bounded compatibility cache sharing SATCAT/OMM's persistent CelesTrak guard."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from threading import Lock
import time

from .public_catalog_provider import (
    LegacySatelliteProvider, MAX_TLE_GROUP_BYTES, refresh_failure, tle_group_url,
)
from .public_catalog_repository import PublicCatalogRepository

TLE_CACHE_TTL = timedelta(hours=2)


def parse_tle_sets(content: str) -> list[tuple[str, str, str]]:
    from sgp4.earth_gravity import wgs72
    from sgp4.io import twoline2rv, verify_checksum

    if not content.isascii():
        raise ValueError("Legacy TLE data must be ASCII.")
    lines = [line.rstrip() for line in content.splitlines() if line.strip()]
    if not lines or len(lines) % 3 or len(lines) > 60000:
        raise ValueError("Expected a bounded nonempty named TLE group.")
    result, identifiers = [], set()
    for index in range(0, len(lines), 3):
        name, first, second = lines[index:index + 3]
        if (len(name) > 256 or any(ord(c) < 32 for c in name)
                or len(first) != 69 or len(second) != 69
                or not first.startswith("1 ") or not second.startswith("2 ")
                or first[2:7] != second[2:7] or not first[2:7].strip()
                or not first[-1].isdigit() or not second[-1].isdigit()
                or first[2:7] in identifiers):
            raise ValueError("Malformed or duplicate legacy TLE record.")
        verify_checksum(first, second)
        # The library's strict Python reader validates fields before persistence.
        # Rendering still uses the same compiled Satrec/SGP4 calculation as before.
        sat = twoline2rv(first, second, wgs72)
        values = (sat.ecco, sat.inclo, sat.nodeo, sat.argpo, sat.mo, sat.no_kozai, sat.bstar, sat.jdsatepoch)
        if not all(math.isfinite(value) for value in values) or not 0 <= sat.ecco < 1 or sat.no_kozai <= 0:
            raise ValueError("Invalid legacy orbital elements.")
        identifiers.add(first[2:7])
        result.append((name.strip(), first, second))
    return result


class LegacySatelliteCache:
    def __init__(self, repository: PublicCatalogRepository, provider: LegacySatelliteProvider, now=None, sleep=None):
        self.repository = repository
        self.provider = provider
        self.now = now or (lambda: datetime.now(timezone.utc))
        self.sleep = sleep or time.sleep
        self._lock = Lock()
        self._parsed: dict[str, tuple[bytes, list[tuple[str, str, str]]]] = {}

    def _parse(self, group: str, content: bytes) -> list[tuple[str, str, str]]:
        if len(content) > MAX_TLE_GROUP_BYTES:
            raise ValueError("Legacy TLE response exceeds its safety limit.")
        previous = self._parsed.get(group)
        if previous and previous[0] == content:
            return previous[1]
        result = parse_tle_sets(content.decode("ascii"))
        # At most the six allowlisted payloads; not an unbounded response history.
        self._parsed[group] = (content, result)
        return result

    def _fresh(self, group: str):
        try:
            return self._read_fresh(group)
        except Exception:
            raise RuntimeError("Local satellite cache failed validation; inspect the cache before refreshing.") from None

    def _read_fresh(self, group: str):
        cached = self.repository.get_tle_group(group)
        if not cached or not cached["ingested_at_utc"] or cached["source_url"] != tle_group_url(group):
            return None
        age = self.now() - datetime.fromisoformat(cached["ingested_at_utc"])
        if timedelta(0) <= age < TLE_CACHE_TTL:
            return self._parse(group, cached["content"])
        return None

    def get_group(self, group: str) -> list[tuple[str, str, str]]:
        tle_group_url(group)
        with self._lock:
            fresh = self._fresh(group)
            if fresh is not None:
                return fresh

            resource = f"gp:group:{group}"
            # Wait at most once for the shared two-second GP pacing budget.
            # This is not a network retry and never clears a stopped/busy guard.
            pacing = self.repository.download_status("gp-pacing").get("next_attempt_at_utc")
            if self.repository.refresh_status()["state"] == "ready" and pacing:
                delay = (datetime.fromisoformat(pacing) - self.now()).total_seconds()
                if 0 < delay <= 2:
                    self.sleep(delay)
            attempt = self.repository.claim_download(resource, self.now(), TLE_CACHE_TTL)
            if not attempt:
                # Another worker may have completed while this one was waiting.
                fresh = self._fresh(group)
                if fresh is not None:
                    return fresh
                raise RuntimeError(
                    "Satellite refresh is stopped, busy or cooling down; no fresh group cache is available. "
                    "Inspect catalog-refresh-status; recovery does not erase cooldowns."
                )
            try:
                download = self.provider.fetch_tle_group(group)
                if download.source_url != tle_group_url(group):
                    raise ValueError("Unexpected legacy group source.")
                result = self._parse(group, download.content)
                self.repository.put_tle_group(group, download, self.now(), attempt)
                return result
            except Exception as exc:
                code, detail, status = refresh_failure(exc)
                message = f"Satellite group refresh failed; last good cache retained: {detail} Operator review required."
                self.repository.record_failure(resource, attempt, self.now(), message, code, status)
                raise RuntimeError(message) from None
