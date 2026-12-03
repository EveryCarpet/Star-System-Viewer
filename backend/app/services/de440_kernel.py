"""Inspect an SPK's center/target graph without assuming physical-center segments."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

from .astronomy_time import JulianDateParts
from .ephemeris_provider import EphemerisUnavailableError, EphemerisOutOfRangeError

# This is display policy and official NAIF identity, NOT a claim of kernel coverage.
# The graph must supply every selected chain. Missing outer centers use their
# actual system barycenters, with that distinction retained in all metadata.
BODY_CANDIDATES = (
    ("sun", "Sun", "star", 10, None),
    ("mercury", "Mercury", "planet", 199, 1),
    ("venus", "Venus", "planet", 299, 2),
    ("earth", "Earth", "planet", 399, None),
    ("moon", "Moon", "moon", 301, None),
    ("mars", "Mars", "planet", 499, 4),
    ("jupiter", "Jupiter", "planet", 599, 5),
    ("saturn", "Saturn", "planet", 699, 6),
    ("uranus", "Uranus", "planet", 799, 7),
    ("neptune", "Neptune", "planet", 899, 8),
)


@dataclass(frozen=True)
class ResolvedTarget:
    body_id: str
    name: str
    object_type: str
    naif_id: int
    kind: str
    chain: tuple[Any, ...]


class KernelGraph:
    def __init__(self, segments) -> None:
        self.segments = tuple(segments)
        self._by_target = {}
        for segment in self.segments:
            if segment.frame != 1 or segment.data_type != 2:
                raise EphemerisUnavailableError("Unsupported DE440s segment frame or data type.")
            if not all(isfinite(value) for value in (segment.start_jd, segment.end_jd)):
                raise EphemerisUnavailableError("Invalid kernel coverage.")
            if segment.start_jd >= segment.end_jd:
                raise EphemerisUnavailableError("Invalid kernel coverage interval.")
            if segment.target in self._by_target:
                raise EphemerisUnavailableError("Ambiguous kernel target segments are unsupported.")
            self._by_target[segment.target] = segment
        # Refuse disconnected/cyclic topology rather than inventing a missing link.
        for target in self._by_target:
            self.chain(target)
        self.targets = tuple(self._resolve(*candidate) for candidate in BODY_CANDIDATES)
        used = {id(segment): segment for target in self.targets for segment in target.chain}.values()
        used = tuple(used)
        self.start_jd = max(segment.start_jd for segment in used)
        self.end_jd = min(segment.end_jd for segment in used)
        if self.start_jd >= self.end_jd:
            raise EphemerisUnavailableError("Selected targets have no common kernel coverage.")

    @property
    def available_ids(self) -> tuple[int, ...]:
        return tuple(sorted({0, *self._by_target}))

    def chain(self, target: int) -> tuple[Any, ...]:
        result, visited = [], set()
        while target != 0:
            if target in visited:
                raise EphemerisUnavailableError("Kernel center/target graph contains a cycle.")
            visited.add(target)
            segment = self._by_target.get(target)
            if segment is None:
                raise EphemerisUnavailableError("Kernel lacks a required center/target connection.")
            result.append(segment)
            target = segment.center
        return tuple(reversed(result))

    def _resolve(self, body_id, name, object_type, center_id, barycenter_id) -> ResolvedTarget:
        if center_id in self._by_target:
            target, kind = center_id, "physical_center"
        elif barycenter_id is not None and barycenter_id in self._by_target:
            target, kind = barycenter_id, "system_barycenter"
            name += " system barycenter"
        else:
            raise EphemerisUnavailableError(f"Kernel does not support the required {name} target.")
        return ResolvedTarget(body_id, name, object_type, target, kind, self.chain(target))

    def check_epoch(self, epoch: JulianDateParts) -> None:
        if epoch.scale != "tdb":
            raise EphemerisUnavailableError("SPK evaluation requires explicitly labeled TDB.")
        # Subtract before adding the small fraction: never round a boundary test
        # through a single contemporary JD float (~40 microsecond granularity).
        if (epoch.part1 - self.start_jd) + epoch.part2 < 0 or (
            epoch.part1 - self.end_jd
        ) + epoch.part2 > 0:
            raise EphemerisOutOfRangeError(
                f"DE440s selected-target coverage is JD(TDB) [{self.start_jd}, {self.end_jd}], inclusive."
            )

