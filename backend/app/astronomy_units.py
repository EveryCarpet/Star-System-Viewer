from __future__ import annotations

from typing import Iterable

# IAU 2012 Resolution B2 defines the astronomical unit as exactly 149,597,870,700 m.
IAU_2012_ASTRONOMICAL_UNIT_KM = 149_597_870.7


def position_au_to_km(position_au: Iterable[float]) -> tuple[float, float, float]:
    """Convert one three-component astronomical position from AU to kilometers."""

    components = tuple(position_au)
    if len(components) != 3:
        raise ValueError("An astronomical position must contain exactly three components.")
    return tuple(component * IAU_2012_ASTRONOMICAL_UNIT_KM for component in components)
