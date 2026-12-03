from dataclasses import FrozenInstanceError
from math import isfinite, pi

import pytest

from app.services.stellar_coordinates import (
    PARSEC_TO_LIGHT_YEARS,
    StellarCartesianPosition,
    gaia_dr3_to_icrs_cartesian,
    parallax_mas_for_distance_ly,
)


# Tolerances here check floating-point arithmetic, not Gaia measurement accuracy.
def test_one_parsec_on_positive_x():
    position = gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=0, parallax_mas=1000)
    assert isinstance(position, StellarCartesianPosition)
    assert (position.x_ly, position.y_ly, position.z_ly) == pytest.approx(
        (3.261563777167433, 0, 0), rel=1e-14, abs=1e-14
    )


def test_named_parsec_conversion_matches_unit_definitions():
    # IAU 2015 B2 parsec, IAU 2012 B2 au, Julian year and SI speed of light.
    parsec_m = (648000 / pi) * 149597870700
    light_year_m = 299792458 * (365.25 * 86400)
    assert PARSEC_TO_LIGHT_YEARS == pytest.approx(parsec_m / light_year_m, rel=1e-14)


@pytest.mark.parametrize(
    "ra_deg,dec_deg,unit_vector",
    [
        (90, 0, (0, 1, 0)),
        (0, 90, (0, 0, 1)),
        (180, 0, (-1, 0, 0)),
        (270, 0, (0, -1, 0)),
        (42, -90, (0, 0, -1)),
    ],
)
def test_axis_orientation(ra_deg, dec_deg, unit_vector):
    position = gaia_dr3_to_icrs_cartesian(
        ra_deg=ra_deg, dec_deg=dec_deg, parallax_mas=1000
    )
    expected = tuple(component * PARSEC_TO_LIGHT_YEARS for component in unit_vector)
    assert (position.x_ly, position.y_ly, position.z_ly) == pytest.approx(
        expected, rel=1e-14, abs=1e-14
    )


@pytest.mark.parametrize(
    "ra_deg,dec_deg,parallax_mas",
    [(37, -24, 75), (123.456, 54.321, 250), (359.999, -89.9, 40)],
)
def test_radius_preserves_inverse_parallax_distance(ra_deg, dec_deg, parallax_mas):
    position = gaia_dr3_to_icrs_cartesian(
        ra_deg=ra_deg, dec_deg=dec_deg, parallax_mas=parallax_mas
    )
    assert position.distance_ly == pytest.approx(
        (1000 / parallax_mas) * PARSEC_TO_LIGHT_YEARS, rel=1e-14
    )


def test_one_hundred_light_year_parallax_boundary():
    assert parallax_mas_for_distance_ly(100) == pytest.approx(
        32.61563777167433, rel=1e-14
    )


@pytest.mark.parametrize("ra_deg,dec_deg", [(0, 0), (79.3, -42.7), (300, 90)])
def test_exact_boundary_is_included(ra_deg, dec_deg):
    position = gaia_dr3_to_icrs_cartesian(
        ra_deg=ra_deg, dec_deg=dec_deg,
        parallax_mas=parallax_mas_for_distance_ly(100),
    )
    assert position.distance_ly == pytest.approx(100, abs=1e-12)
    assert position.is_within(100)


@pytest.mark.parametrize("distance_ly", [100.000001, 101, 120])
def test_more_distant_object_is_excluded(distance_ly):
    position = gaia_dr3_to_icrs_cartesian(
        ra_deg=120, dec_deg=35,
        parallax_mas=parallax_mas_for_distance_ly(distance_ly),
    )
    assert not position.is_within(100)


def test_boundary_tolerance_is_only_numerical_slack():
    assert StellarCartesianPosition(100 + 0.5e-9, 0, 0).is_within(100)
    assert not StellarCartesianPosition(100 + 2e-9, 0, 0).is_within(100)


@pytest.mark.parametrize("parallax_mas", [0, -1, float("nan"), float("inf"), -float("inf")])
def test_invalid_parallax_is_rejected(parallax_mas):
    with pytest.raises(ValueError, match="finite|parallax_mas"):
        gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=0, parallax_mas=parallax_mas)


@pytest.mark.parametrize("ra_deg", [-0.001, 360, 361, float("nan"), float("inf"), -float("inf")])
def test_invalid_ra_is_rejected(ra_deg):
    with pytest.raises(ValueError, match="finite|ra_deg"):
        gaia_dr3_to_icrs_cartesian(ra_deg=ra_deg, dec_deg=0, parallax_mas=1000)


@pytest.mark.parametrize("dec_deg", [-90.001, 90.001, float("nan"), float("inf"), -float("inf")])
def test_invalid_declination_is_rejected(dec_deg):
    with pytest.raises(ValueError, match="finite|dec_deg"):
        gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=dec_deg, parallax_mas=1000)


def test_metadata_and_immutable_position():
    position = gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=0, parallax_mas=1000)
    assert position.reference_frame == "ICRS"
    assert position.reference_epoch == "J2016.0"
    assert position.origin == "solar_system_barycenter"
    with pytest.raises(FrozenInstanceError):
        position.x_ly = 0


@pytest.mark.parametrize("radius_ly", [0, -1, float("nan"), float("inf"), -float("inf")])
def test_invalid_search_radius_is_rejected(radius_ly):
    with pytest.raises(ValueError, match="radius_ly"):
        StellarCartesianPosition(1, 0, 0).is_within(radius_ly)


@pytest.mark.parametrize("distance_ly", [0, -1, float("nan"), float("inf"), -float("inf")])
def test_invalid_distance_is_rejected(distance_ly):
    with pytest.raises(ValueError, match="distance_ly"):
        parallax_mas_for_distance_ly(distance_ly)


@pytest.mark.parametrize("parallax_mas", [5e-324, 1e-305])
def test_parallax_overflow_never_returns_an_infinite_position(parallax_mas):
    with pytest.raises(ValueError, match="finite distance"):
        gaia_dr3_to_icrs_cartesian(ra_deg=0, dec_deg=0, parallax_mas=parallax_mas)


@pytest.mark.parametrize("distance_ly", [5e-324, 1e-306])
def test_unrepresentable_inverse_distance_fails_clearly(distance_ly):
    with pytest.raises(ValueError, match="finite parallax"):
        parallax_mas_for_distance_ly(distance_ly)


@pytest.mark.parametrize("parallax_mas", [1e-200, 1e300])
def test_representable_extreme_radius_does_not_overflow_or_underflow(parallax_mas):
    position = gaia_dr3_to_icrs_cartesian(
        ra_deg=37, dec_deg=-24, parallax_mas=parallax_mas
    )
    assert isfinite(position.distance_ly)
    assert position.distance_ly > 0
    assert position.distance_ly == pytest.approx(
        (1000 / parallax_mas) * PARSEC_TO_LIGHT_YEARS, rel=1e-14, abs=0
    )
