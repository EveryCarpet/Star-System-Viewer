from dataclasses import dataclass
from math import cos, hypot, isfinite, radians, sin


PARSEC_TO_LIGHT_YEARS = 3.261563777167433
GAIA_DR3_REFERENCE_EPOCH = "J2016.0"
GAIA_REFERENCE_FRAME = "ICRS"
GAIA_ASTROMETRIC_ORIGIN = "solar_system_barycenter"


@dataclass(frozen=True)
class StellarCartesianPosition:
    """Barycentric ICRS Cartesian position measured in light-years."""

    x_ly: float
    y_ly: float
    z_ly: float
    reference_frame: str = GAIA_REFERENCE_FRAME
    reference_epoch: str = GAIA_DR3_REFERENCE_EPOCH
    origin: str = GAIA_ASTROMETRIC_ORIGIN

    @property
    def distance_ly(self) -> float:
        # Same Euclidean norm without squaring overflow/underflow.
        return hypot(self.x_ly, self.y_ly, self.z_ly)

    def is_within(self, radius_ly: float) -> bool:
        if not isfinite(radius_ly) or radius_ly <= 0:
            raise ValueError("radius_ly must be finite and greater than zero")

        # The tiny tolerance prevents floating-point rounding from excluding
        # an object mathematically located exactly on the requested boundary.
        return self.distance_ly <= radius_ly + 1e-9


def parallax_mas_for_distance_ly(distance_ly: float) -> float:
    """Return the ideal parallax corresponding to a distance in light-years."""

    if not isfinite(distance_ly) or distance_ly <= 0:
        raise ValueError("distance_ly must be finite and greater than zero")

    distance_parsec = distance_ly / PARSEC_TO_LIGHT_YEARS
    if distance_parsec == 0:
        raise ValueError("distance_ly is too small for a finite parallax")
    parallax_mas = 1000.0 / distance_parsec
    if not isfinite(parallax_mas):
        raise ValueError("distance_ly is too small for a finite parallax")
    return parallax_mas


def gaia_dr3_to_icrs_cartesian(
    *,
    ra_deg: float,
    dec_deg: float,
    parallax_mas: float,
) -> StellarCartesianPosition:
    """
    Convert Gaia DR3 angular coordinates and positive parallax into a
    barycentric ICRS Cartesian position.

    Axis convention:
    +X = RA 0 degrees, declination 0 degrees
    +Y = RA 90 degrees, declination 0 degrees
    +Z = north celestial pole

    This performs a simple inverse-parallax distance calculation. Catalog
    ingestion must separately reject measurements whose uncertainty makes
    inverse parallax scientifically inappropriate.
    """

    values = (ra_deg, dec_deg, parallax_mas)
    if not all(isfinite(value) for value in values):
        raise ValueError("RA, declination, and parallax must all be finite")

    if not 0.0 <= ra_deg < 360.0:
        raise ValueError("ra_deg must be in the range [0, 360)")

    if not -90.0 <= dec_deg <= 90.0:
        raise ValueError("dec_deg must be in the range [-90, 90]")

    if parallax_mas <= 0.0:
        raise ValueError("parallax_mas must be greater than zero")

    distance_parsec = 1000.0 / parallax_mas
    distance_ly = distance_parsec * PARSEC_TO_LIGHT_YEARS
    if not isfinite(distance_ly):
        raise ValueError("parallax_mas is too small for a finite distance")

    ra_rad = radians(ra_deg)
    dec_rad = radians(dec_deg)
    cos_dec = cos(dec_rad)

    return StellarCartesianPosition(
        x_ly=distance_ly * cos_dec * cos(ra_rad),
        y_ly=distance_ly * cos_dec * sin(ra_rad),
        z_ly=distance_ly * sin(dec_rad),
    )
