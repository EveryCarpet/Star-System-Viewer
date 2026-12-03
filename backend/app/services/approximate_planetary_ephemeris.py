from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from math import cos, pi, sin, sqrt

from ..simulation_time import julian_date_utc, validate_model_time

J2000_JULIAN_DATE = 2_451_545.0
DAYS_PER_JULIAN_CENTURY = 36_525.0
REFERENCE_FRAME = "Heliocentric mean ecliptic and equinox of J2000"
SOURCE_URL = "https://ssd.jpl.nasa.gov/planets/approx_pos.html"


@dataclass(frozen=True)
class OrbitalElements:
    semi_major_axis_au: float
    eccentricity: float
    inclination_deg: float
    mean_longitude_deg: float
    longitude_perihelion_deg: float
    longitude_ascending_node_deg: float


@dataclass(frozen=True)
class PlanetDefinition:
    solution_id: str
    name: str
    base: OrbitalElements
    rate_per_century: OrbitalElements


@dataclass(frozen=True)
class ApproximateOrbitalPosition:
    solution_id: str
    display_name: str
    position_au: tuple[float, float, float]


@dataclass(frozen=True)
class ApproximateModelResult:
    requested_utc: datetime
    julian_date_utc: float
    positions: tuple[ApproximateOrbitalPosition, ...]


# JPL Table 1, valid 1800-2050. Its Earth row is the Earth-Moon barycenter.
PLANETS: tuple[PlanetDefinition, ...] = (
    PlanetDefinition(
        "mercury",
        "Mercury",
        OrbitalElements(0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593),
        OrbitalElements(0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081),
    ),
    PlanetDefinition(
        "venus",
        "Venus",
        OrbitalElements(0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255),
        OrbitalElements(0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418),
    ),
    PlanetDefinition(
        "earth_moon_barycenter",
        "Earth-Moon barycenter",
        OrbitalElements(1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0),
        OrbitalElements(0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0),
    ),
    PlanetDefinition(
        "mars",
        "Mars",
        OrbitalElements(1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891),
        OrbitalElements(0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343),
    ),
    PlanetDefinition(
        "jupiter",
        "Jupiter",
        OrbitalElements(5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909),
        OrbitalElements(-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106),
    ),
    PlanetDefinition(
        "saturn",
        "Saturn",
        OrbitalElements(9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448),
        OrbitalElements(-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794),
    ),
    PlanetDefinition(
        "uranus",
        "Uranus",
        OrbitalElements(19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503),
        OrbitalElements(-0.00196176, -0.00004397, -0.00242939, 428.48202785, 0.40805281, 0.04240589),
    ),
    PlanetDefinition(
        "neptune",
        "Neptune",
        OrbitalElements(30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574),
        OrbitalElements(0.00026291, 0.00005105, 0.00035372, 218.45945325, -0.32241464, -0.00508664),
    ),
)


class ApproximatePlanetaryEphemeris:
    """Evaluate JPL's published Table 1 orbital approximation in AU."""

    def calculate(self, requested_at_utc: datetime) -> ApproximateModelResult:
        epoch_utc = validate_model_time(requested_at_utc).replace(microsecond=0)
        return ApproximateModelResult(
            requested_utc=epoch_utc,
            julian_date_utc=julian_date_utc(epoch_utc),
            positions=tuple(
                ApproximateOrbitalPosition(
                    solution_id=planet.solution_id,
                    display_name=planet.name,
                    position_au=self._position_au(planet, epoch_utc),
                )
                for planet in PLANETS
            ),
        )

    def _position_au(
        self,
        planet: PlanetDefinition,
        epoch_utc: datetime,
    ) -> tuple[float, float, float]:
        centuries = (julian_date_utc(epoch_utc) - J2000_JULIAN_DATE) / DAYS_PER_JULIAN_CENTURY
        elements = _elements_at(planet, centuries)

        mean_anomaly = _normalize_degrees(
            elements.mean_longitude_deg - elements.longitude_perihelion_deg
        )
        eccentric_anomaly = _solve_kepler(
            mean_anomaly_deg=mean_anomaly,
            eccentricity=elements.eccentricity,
        )

        orbital_x_au = elements.semi_major_axis_au * (
            cos(eccentric_anomaly) - elements.eccentricity
        )
        orbital_y_au = elements.semi_major_axis_au * sqrt(
            1.0 - elements.eccentricity**2
        ) * sin(eccentric_anomaly)

        argument_perihelion = _radians(
            elements.longitude_perihelion_deg - elements.longitude_ascending_node_deg
        )
        ascending_node = _radians(elements.longitude_ascending_node_deg)
        inclination = _radians(elements.inclination_deg)

        x_au = (
            cos(argument_perihelion) * cos(ascending_node)
            - sin(argument_perihelion) * sin(ascending_node) * cos(inclination)
        ) * orbital_x_au + (
            -sin(argument_perihelion) * cos(ascending_node)
            - cos(argument_perihelion) * sin(ascending_node) * cos(inclination)
        ) * orbital_y_au
        y_au = (
            cos(argument_perihelion) * sin(ascending_node)
            + sin(argument_perihelion) * cos(ascending_node) * cos(inclination)
        ) * orbital_x_au + (
            -sin(argument_perihelion) * sin(ascending_node)
            + cos(argument_perihelion) * cos(ascending_node) * cos(inclination)
        ) * orbital_y_au
        z_au = (
            sin(argument_perihelion) * sin(inclination) * orbital_x_au
            + cos(argument_perihelion) * sin(inclination) * orbital_y_au
        )

        return (x_au, y_au, z_au)


def _elements_at(planet: PlanetDefinition, centuries: float) -> OrbitalElements:
    base = planet.base
    rate = planet.rate_per_century
    return OrbitalElements(
        semi_major_axis_au=base.semi_major_axis_au + rate.semi_major_axis_au * centuries,
        eccentricity=base.eccentricity + rate.eccentricity * centuries,
        inclination_deg=base.inclination_deg + rate.inclination_deg * centuries,
        mean_longitude_deg=base.mean_longitude_deg + rate.mean_longitude_deg * centuries,
        longitude_perihelion_deg=(
            base.longitude_perihelion_deg + rate.longitude_perihelion_deg * centuries
        ),
        longitude_ascending_node_deg=(
            base.longitude_ascending_node_deg
            + rate.longitude_ascending_node_deg * centuries
        ),
    )


def _solve_kepler(*, mean_anomaly_deg: float, eccentricity: float) -> float:
    mean_anomaly = _radians(mean_anomaly_deg)
    eccentric_anomaly = mean_anomaly + eccentricity * sin(mean_anomaly)
    for _ in range(12):
        residual = (
            eccentric_anomaly
            - eccentricity * sin(eccentric_anomaly)
            - mean_anomaly
        )
        derivative = 1.0 - eccentricity * cos(eccentric_anomaly)
        correction = residual / derivative
        eccentric_anomaly -= correction
        if abs(correction) < 1e-13:
            break
    return eccentric_anomaly


def _normalize_degrees(value: float) -> float:
    normalized = value % 360.0
    return normalized - 360.0 if normalized > 180.0 else normalized


def _radians(value: float) -> float:
    return value * pi / 180.0
