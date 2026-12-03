from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from .ephemeris_provider import (
    EphemerisProvider,
    EphemerisProviderError,
    EphemerisSnapshot,
)


class FallbackEphemerisProvider:
    """Use a secondary provider only when the preferred local provider cannot answer."""

    def __init__(
        self,
        primary: EphemerisProvider,
        fallback: EphemerisProvider,
    ) -> None:
        self.primary = primary
        self.fallback = fallback

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        try:
            return self.primary.get_snapshot(requested_utc)
        except EphemerisProviderError as exc:
            reason = str(exc)
            fallback_snapshot = self.fallback.get_snapshot(requested_utc)
            disclosure = (
                "High-precision local ephemeris was unavailable; the approximate provider "
                f"was used instead. Reason: {reason}"
            )
            return replace(
                fallback_snapshot,
                known_limitations=(disclosure, *fallback_snapshot.known_limitations),
                fallback_reason=reason,
            )

    def close(self) -> None:
        """Close providers that own local resources without extending the protocol."""

        for provider in (self.primary, self.fallback):
            close = getattr(provider, "close", None)
            if callable(close):
                close()
