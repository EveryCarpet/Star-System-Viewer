"""The only application provider-construction point; configuration is restart-scoped."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Literal

from .approximate_ephemeris_provider import ApproximateEphemerisProvider
from .controlled_ephemeris_provider import ControlledEphemerisProvider
from .validated_de440_ephemeris_provider import ValidatedDe440EphemerisProvider

DEFAULT_DE440S_KERNEL_PATH = Path(__file__).resolve().parents[2] / "data" / "ephemeris" / "de440s.bsp"
DEFAULT_TARGETS = ("sun", "mercury", "venus", "earth", "moon", "mars", "jupiter", "saturn", "uranus", "neptune")


@dataclass(frozen=True)
class ProviderConfiguration:
    mode: Literal["approximate", "de440s", "shadow"] = "approximate"
    development: bool = False
    public_mode: bool = False
    physical_targets: tuple[str, ...] = DEFAULT_TARGETS

    def __post_init__(self):
        if self.mode not in ("approximate", "de440s", "shadow"):
            raise ValueError("SSV_EPHEMERIS_MODE must be approximate, de440s, or shadow.")
        if self.mode != "approximate" and (not self.development or self.public_mode):
            raise ValueError("DE440s/shadow require SSV_DEVELOPMENT=1 and SSV_PUBLIC_MODE=0; bind only to loopback.")
        if (not self.physical_targets or len(set(self.physical_targets)) != len(self.physical_targets)
                or not set(self.physical_targets) <= set(DEFAULT_TARGETS)):
            raise ValueError("SSV_EPHEMERIS_TARGETS must be a nonempty, unique list of supported catalog IDs.")

    @classmethod
    def from_environment(cls):
        return cls(
            mode=os.getenv("SSV_EPHEMERIS_MODE", "approximate"),
            development=os.getenv("SSV_DEVELOPMENT", "0") == "1",
            public_mode=os.getenv("SSV_PUBLIC_MODE", "0") == "1",
            physical_targets=tuple(item.strip() for item in os.getenv(
                "SSV_EPHEMERIS_TARGETS", ",".join(DEFAULT_TARGETS),
            ).split(",")),
        )


def select_ephemeris_provider(
    kernel_path: Path | None = None, *, configuration: ProviderConfiguration | None = None,
) -> ControlledEphemerisProvider:
    configuration = configuration or ProviderConfiguration.from_environment()
    primary = None
    if configuration.mode != "approximate":
        path = kernel_path if kernel_path is not None else Path(os.getenv(
            "SOL_SYSTEM_VIEWER_DE440S_PATH", str(DEFAULT_DE440S_KERNEL_PATH),
        ))
        primary = ValidatedDe440EphemerisProvider(path)
    return ControlledEphemerisProvider(
        ApproximateEphemerisProvider(), primary, mode=configuration.mode,
        physical_targets=configuration.physical_targets,
    )
