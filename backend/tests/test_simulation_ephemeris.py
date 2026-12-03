from __future__ import annotations

import math
import unittest
from datetime import datetime, timezone

from app.astronomy_units import position_au_to_km
from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from app.services.approximate_planetary_ephemeris import ApproximatePlanetaryEphemeris
from app.services.ephemeris_provider import EphemerisProvider
from app.simulation_time import (
    SimulationTimeError,
    julian_date_utc,
    parse_utc_timestamp,
    validate_model_time,
)


class SimulationTimeTests(unittest.TestCase):
    def test_known_julian_dates(self) -> None:
        self.assertEqual(
            julian_date_utc(datetime(2000, 1, 1, 12, tzinfo=timezone.utc)),
            2_451_545.0,
        )
        self.assertEqual(
            julian_date_utc(datetime(1970, 1, 1, tzinfo=timezone.utc)),
            2_440_587.5,
        )

    def test_offset_timestamp_is_normalized_to_utc(self) -> None:
        parsed = parse_utc_timestamp("2026-08-28T12:00:00-04:00")
        self.assertEqual(parsed, datetime(2026, 8, 28, 16, tzinfo=timezone.utc))

    def test_naive_and_out_of_range_timestamps_are_rejected(self) -> None:
        with self.assertRaises(SimulationTimeError):
            parse_utc_timestamp("2026-08-28T16:00:00")
        with self.assertRaises(SimulationTimeError):
            validate_model_time(datetime(2051, 1, 1, tzinfo=timezone.utc))


class ApproximateEphemerisProviderTests(unittest.TestCase):
    # NASA/JPL Horizons vectors for 2025-01-01 UTC, center 500@10,
    # ecliptic J2000. Tolerances describe the Table 1 model, not Horizons.
    HORIZONS_REFERENCE_KM = {
        "mercury": (-57_939_103.44580401, -24_196_559.1197941, 3_336_890.789033395),
        "earth": (-26_732_723.23412047, 144_658_184.6274478, -7_643.588734008372),
        "mars": (-78_044_617.54870717, 228_171_445.0463503, 6_695_371.130615175),
        "neptune": (4_469_973_784.901036, -94_872_962.5529449, -101_053_341.5490829),
    }
    POSITION_TOLERANCE_KM = {
        "mercury": 30_000.0,
        # This compatibility state is the Earth-Moon barycenter, not geocenter.
        "earth": 15_000.0,
        "mars": 80_000.0,
        "neptune": 2_000_000.0,
    }

    def setUp(self) -> None:
        self.epoch = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.provider = ApproximateEphemerisProvider()
        self.snapshot = self.provider.get_snapshot(self.epoch)

    def test_adapter_satisfies_provider_contract(self) -> None:
        self.assertIsInstance(self.provider, EphemerisProvider)
        self.assertEqual(
            set(self.snapshot.states),
            {"sun", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune"},
        )

    def test_adapter_is_the_single_au_to_km_boundary(self) -> None:
        raw = ApproximatePlanetaryEphemeris().calculate(self.epoch)
        earth_moon_barycenter = next(
            position
            for position in raw.positions
            if position.solution_id == "earth_moon_barycenter"
        )
        self.assertEqual(
            self.snapshot.states["earth"].position_km,
            position_au_to_km(earth_moon_barycenter.position_au),
        )
        self.assertGreater(math.dist((0.0, 0.0, 0.0), self.snapshot.states["earth"].position_km), 100_000_000.0)
        self.assertEqual(self.snapshot.position_unit, "kilometer")

    def test_metadata_is_explicit_and_does_not_claim_tdb(self) -> None:
        earth = self.snapshot.states["earth"]
        self.assertEqual(self.snapshot.provider_id, "nasa-jpl-approximate-offline")
        self.assertEqual(self.snapshot.model_id, "jpl-table-1-mean-elements-1800-2050")
        self.assertEqual(self.snapshot.precision, "approximate")
        self.assertTrue(self.snapshot.offline)
        self.assertEqual(earth.origin, "Sun center")
        self.assertEqual(earth.reference_frame, "Heliocentric mean ecliptic and equinox of J2000")
        self.assertEqual(earth.evaluation_epoch_utc, self.epoch)
        self.assertEqual(earth.computational_timescale, "JD(UTC) used directly; no UTC-to-TDB conversion")
        self.assertNotIn("JDTDB", earth.computational_timescale)
        self.assertIsNone(earth.velocity_km_s)
        self.assertIn("Earth-Moon barycenter", earth.target_definition)
        self.assertTrue(any("compatibility alias" in item for item in earth.known_limitations))

    def test_positions_track_horizons_within_documented_model_accuracy(self) -> None:
        for object_id, expected in self.HORIZONS_REFERENCE_KM.items():
            actual = self.snapshot.states[object_id].position_km
            error_km = math.dist(actual, expected)
            with self.subTest(object_id=object_id, error_km=error_km):
                self.assertLess(error_km, self.POSITION_TOLERANCE_KM[object_id])

    def test_out_of_range_dates_remain_rejected(self) -> None:
        with self.assertRaises(SimulationTimeError):
            self.provider.get_snapshot(datetime(2051, 1, 1, tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
