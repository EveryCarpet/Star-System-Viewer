from __future__ import annotations

import unittest
from datetime import datetime, timezone
from types import MappingProxyType

from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from app.services.ephemeris_provider import BodyState, EphemerisSnapshot
from app.services.ephemeris_trajectory_service import EphemerisTrajectoryService
from app.services.orbit_trail_service import OrbitTrailService

REFERENCE_EPOCH = datetime(2025, 1, 1, tzinfo=timezone.utc)

class DeterministicTrajectoryProvider:
    def __init__(self, change_source_away_from_center: bool = False) -> None:
        self.change_source_away_from_center = change_source_away_from_center
        self.requests: list[datetime] = []

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        self.requests.append(requested_utc)
        elapsed_days = (requested_utc - REFERENCE_EPOCH).total_seconds() / 86_400.0
        earth_position = (100_000_000.0 + elapsed_days, 2_000.0, 3_000.0)
        moon_position = (
            earth_position[0] + 384_400.0,
            earth_position[1] + 20.0,
            earth_position[2] - 30.0,
        )
        model_id = (
            "changed-model"
            if self.change_source_away_from_center and requested_utc != REFERENCE_EPOCH
            else "deterministic-model"
        )

        states = {
            "earth": BodyState(
                body_id="earth",
                display_name="Earth",
                object_type="planet",
                position_km=earth_position,
                velocity_km_s=(0.0, 1.0, 0.0),
                origin="Sun center",
                reference_frame="Deterministic J2000 ecliptic test frame",
                evaluation_epoch_utc=requested_utc,
                computational_timescale="TDB test scale",
                provider_id="deterministic-provider",
                model_id=model_id,
                target_definition="Synthetic Earth geocenter",
            ),
            "moon": BodyState(
                body_id="moon",
                display_name="Moon",
                object_type="moon",
                position_km=moon_position,
                velocity_km_s=(0.0, 2.0, 0.0),
                origin="Sun center",
                reference_frame="Deterministic J2000 ecliptic test frame",
                evaluation_epoch_utc=requested_utc,
                computational_timescale="TDB test scale",
                provider_id="deterministic-provider",
                model_id=model_id,
                target_definition="Synthetic Moon center",
            ),
        }
        return EphemerisSnapshot(
            requested_utc=requested_utc,
            provider_id="deterministic-provider",
            provider_label="Deterministic test provider",
            model_id=model_id,
            model_label="Deterministic test model",
            precision="test-only",
            computational_timescale="TDB test scale",
            states=MappingProxyType(states),
            origin="Sun center",
            reference_frame="Deterministic J2000 ecliptic test frame",
            position_unit="kilometer",
            source_url="https://example.invalid/trajectory-test",
            source_license="Test data only",
            source_tier="mock",
            badge_label="Deterministic test",
            quality_summary="Synthetic deterministic test state.",
            offline=True,
            valid_from_utc=datetime(2000, 1, 1, tzinfo=timezone.utc),
            valid_until_utc=datetime(2050, 1, 1, tzinfo=timezone.utc),
            julian_date_utc=2_460_676.5 + elapsed_days,
            julian_date_tdb=2_460_676.5008 + elapsed_days,
        )

class FailingHorizonsProvider:
    def fetch_orbit_trails(self, object_ids=None, center_utc=None):
        raise OSError("simulated remote outage")

class EphemerisTrajectoryServiceTests(unittest.TestCase):
    def test_major_trail_uses_provider_kilometers_and_center_epoch(self) -> None:
        provider = DeterministicTrajectoryProvider()
        result = EphemerisTrajectoryService(provider, sample_count=5).build_trails(
            REFERENCE_EPOCH,
            {"earth"},
        )

        self.assertEqual(len(result.trails), 1)
        trail = result.trails[0]
        self.assertEqual(trail.object_id, "earth")
        self.assertEqual(trail.provider_id, "deterministic-provider")
        self.assertEqual(trail.model_id, "deterministic-model")
        self.assertEqual(trail.position_unit, "kilometer")
        self.assertEqual(trail.origin_body, "Sun center")
        self.assertEqual(trail.reference_frame, "Deterministic J2000 ecliptic test frame")
        self.assertEqual(trail.computational_timescale, "TDB test scale")
        self.assertEqual(trail.requested_at_utc, REFERENCE_EPOCH)
        self.assertEqual(len(trail.points), 5)
        self.assertEqual(trail.points[2].epoch_utc, REFERENCE_EPOCH)
        self.assertEqual(trail.points[2].position_km.x_km, 100_000_000.0)
        self.assertEqual(
            (trail.window_end_utc - trail.window_start_utc).total_seconds(),
            365.25 * 86_400.0,
        )

    def test_moon_trail_is_explicitly_earth_relative(self) -> None:
        provider = DeterministicTrajectoryProvider()
        result = EphemerisTrajectoryService(provider, sample_count=5).build_trails(
            REFERENCE_EPOCH,
            {"moon"},
        )

        trail = result.trails[0]
        self.assertEqual(trail.origin_object_id, "earth")
        self.assertEqual(trail.origin_body, "Earth geocenter")
        for point in trail.points:
            self.assertEqual(point.position_km.x_km, 384_400.0)
            self.assertEqual(point.position_km.y_km, 20.0)
            self.assertEqual(point.position_km.z_km, -30.0)
        self.assertIn("relative to Synthetic Earth geocenter", trail.target_definition)
        self.assertTrue(
            any("Moon-center minus Earth-geocenter" in item for item in trail.known_limitations)
        )

    def test_approximate_provider_remains_deterministic_offline_fallback(self) -> None:
        result = EphemerisTrajectoryService(
            ApproximateEphemerisProvider(),
            sample_count=5,
        ).build_trails(REFERENCE_EPOCH)

        self.assertEqual(len(result.trails), 8)
        self.assertNotIn("moon", {trail.object_id for trail in result.trails})
        self.assertTrue(
            all(
                trail.provider_id == "nasa-jpl-approximate-offline"
                and trail.position_unit == "kilometer"
                and trail.offline
                for trail in result.trails
            )
        )
        self.assertEqual(len(result.warnings), 1)
        self.assertIn("Moon is unavailable", result.warnings[0])
    def test_source_change_inside_window_omits_incoherent_trail(self) -> None:
        provider = DeterministicTrajectoryProvider(change_source_away_from_center=True)
        result = EphemerisTrajectoryService(provider, sample_count=5).build_trails(
            REFERENCE_EPOCH,
            {"earth"},
        )

        self.assertEqual(result.trails, ())
        self.assertEqual(len(result.warnings), 1)
        self.assertIn("model", result.warnings[0])
        self.assertIn("changed", result.warnings[0])


class OrbitTrailServiceTests(unittest.TestCase):
    def test_horizons_failure_keeps_major_trails_usable(self) -> None:
        response = OrbitTrailService(
            DeterministicTrajectoryProvider(),
            FailingHorizonsProvider(),
            major_sample_count=5,
        ).trails_at(
            REFERENCE_EPOCH,
            {"earth", "ceres"},
        )

        self.assertEqual([trail.object_id for trail in response.trails], ["earth"])
        self.assertEqual(response.requested_at_utc, REFERENCE_EPOCH)
        self.assertEqual(len(response.warnings), 1)
        self.assertIn("major-body trajectories remain usable", response.warnings[0])
        self.assertIn("simulated remote outage", response.warnings[0])

    def test_unknown_ids_are_reported_without_network_access(self) -> None:
        response = OrbitTrailService(
            DeterministicTrajectoryProvider(),
            FailingHorizonsProvider(),
            major_sample_count=5,
        ).trails_at(
            REFERENCE_EPOCH,
            {"earth", "not_a_body"},
        )

        self.assertEqual([trail.object_id for trail in response.trails], ["earth"])
        self.assertEqual(
            response.warnings,
            ["Unknown trajectory object ID ignored: not_a_body"],
        )

if __name__ == "__main__":
    unittest.main()

