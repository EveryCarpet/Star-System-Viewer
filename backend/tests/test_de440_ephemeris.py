from __future__ import annotations

import math
import unittest
from tempfile import TemporaryDirectory
from datetime import datetime, timezone
from pathlib import Path

from app.services.ephemeris_provider import (
    EphemerisOutOfRangeError,
    EphemerisProvider,
)
from app.services.local_de440_ephemeris_provider import (
    LocalDe440EphemerisProvider,
)
from app.services.provider_selection import ProviderConfiguration, select_ephemeris_provider
from app.services.simulation_state_service import SimulationStateService
from app.services.time_scales import utc_to_tdb_epoch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
KERNEL_PATH = PROJECT_ROOT / "backend" / "data" / "ephemeris" / "de440s.bsp"
REFERENCE_EPOCH = datetime(2025, 1, 1, tzinfo=timezone.utc)


class TdbConversionTests(unittest.TestCase):
    def test_known_utc_epoch_converts_to_tt_and_tdb(self) -> None:
        epoch = utc_to_tdb_epoch(REFERENCE_EPOCH)
        self.assertEqual(epoch.julian_date_utc, 2_460_676.5)
        self.assertAlmostEqual(epoch.julian_date_tt, 2_460_676.500800741, places=9)
        self.assertAlmostEqual(epoch.julian_date_tdb, 2_460_676.50080074, places=9)
        self.assertAlmostEqual(
            (epoch.julian_date_tdb - epoch.julian_date_utc) * 86_400.0,
            69.1839337,
            places=4,
        )

    def test_offset_input_is_normalized_before_conversion(self) -> None:
        offset_epoch = utc_to_tdb_epoch(
            datetime.fromisoformat("2024-12-31T19:00:00-05:00")
        )
        self.assertEqual(offset_epoch.requested_utc, REFERENCE_EPOCH)
        self.assertAlmostEqual(offset_epoch.julian_date_tdb, 2_460_676.50080074, places=9)


@unittest.skipUnless(KERNEL_PATH.is_file(), "local ignored DE440s kernel is not installed")
class LocalDe440EphemerisProviderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.provider = LocalDe440EphemerisProvider(KERNEL_PATH)
        self.snapshot = self.provider.get_snapshot(REFERENCE_EPOCH)

    def tearDown(self) -> None:
        self.provider.close()

    def test_provider_contract_and_metadata(self) -> None:
        self.assertIsInstance(self.provider, EphemerisProvider)
        self.assertEqual(self.snapshot.provider_id, "jpl-development-ephemeris-local")
        self.assertEqual(self.snapshot.model_id, "DE440s")
        self.assertEqual(self.snapshot.precision, "high")
        self.assertEqual(self.snapshot.computational_timescale, "TDB converted from requested UTC with Skyfield")
        self.assertEqual(self.snapshot.position_unit, "kilometer")
        self.assertEqual(self.snapshot.origin, "Sun center")
        self.assertEqual(
            self.snapshot.reference_frame,
            "Heliocentric ecliptic and equinox of J2000 (ECLIPJ2000)",
        )
        self.assertIsNone(self.snapshot.fallback_reason)

    def test_sun_planets_and_moon_are_distinct_states(self) -> None:
        self.assertEqual(
            set(self.snapshot.states),
            {
                "sun",
                "mercury",
                "venus",
                "earth",
                "moon",
                "mars",
                "jupiter",
                "saturn",
                "uranus",
                "neptune",
            },
        )
        earth = self.snapshot.states["earth"]
        moon = self.snapshot.states["moon"]
        self.assertEqual(earth.target_definition, "Earth geocenter (NAIF body 399)")
        self.assertEqual(moon.target_definition, "Moon center (NAIF body 301)")
        self.assertEqual(moon.object_type, "moon")
        self.assertIsNotNone(earth.velocity_km_s)
        self.assertIsNotNone(moon.velocity_km_s)
        self.assertAlmostEqual(
            math.dist(earth.position_km, moon.position_km),
            381_735.6608,
            places=3,
        )

    def test_reference_vectors_match_de440s_at_fixed_epoch(self) -> None:
        expected = {
            "earth": (-26_732_723.2340, 144_658_184.6275, -7_643.5887),
            "moon": (-26_580_606.3555, 144_309_411.8561, -38_305.0292),
        }
        for body_id, expected_position in expected.items():
            error_km = math.dist(
                self.snapshot.states[body_id].position_km,
                expected_position,
            )
            with self.subTest(body_id=body_id, error_km=error_km):
                self.assertLess(error_km, 0.1)

    def test_direct_provider_rejects_dates_outside_kernel_span(self) -> None:
        with self.assertRaises(EphemerisOutOfRangeError):
            self.provider.get_snapshot(datetime(1800, 1, 1, tzinfo=timezone.utc))


class ProviderFallbackTests(unittest.TestCase):
    def test_missing_kernel_falls_back_to_approximate_provider(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            missing_kernel = Path(temporary_directory) / "missing-test-kernel.bsp"
            provider = select_ephemeris_provider(missing_kernel, configuration=ProviderConfiguration(
                mode="de440s", development=True,
            ))
            snapshot = provider.get_snapshot(REFERENCE_EPOCH)
            response = SimulationStateService(provider).state_at(REFERENCE_EPOCH)

        self.assertEqual(snapshot.provider_id, "nasa-jpl-approximate-offline")
        self.assertEqual(snapshot.model_id, "jpl-table-1-mean-elements-1800-2050")
        self.assertIsNotNone(snapshot.fallback_reason)
        self.assertIn("not found", snapshot.fallback_reason or "")
        self.assertEqual(response.fallback_reason, snapshot.fallback_reason)
        self.assertTrue(
            any(
                "approximate provider was used" in item
                for item in snapshot.known_limitations
            )
        )


if __name__ == "__main__":
    unittest.main()
