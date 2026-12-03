from __future__ import annotations

import unittest
from datetime import datetime, timezone
from types import MappingProxyType

from fastapi import HTTPException

from app.main import (
    app,
    get_ephemeris_provider,
    get_orbit_trails,
    get_simulation_state,
)
from app.services.ephemeris_provider import BodyState, EphemerisSnapshot


class FakeEphemerisProvider:
    def __init__(self) -> None:
        self.requested_utc: datetime | None = None

    def get_snapshot(self, requested_utc: datetime) -> EphemerisSnapshot:
        self.requested_utc = requested_utc
        state = BodyState(
            body_id="earth",
            display_name="Injected Earth",
            object_type="planet",
            position_km=(1.0, 2.0, 3.0),
            velocity_km_s=None,
            origin="Fake origin",
            reference_frame="Fake test frame",
            evaluation_epoch_utc=requested_utc,
            computational_timescale="UTC test scale",
            provider_id="fake-provider",
            model_id="fake-model",
            target_definition="Synthetic test target",
        )
        return EphemerisSnapshot(
            requested_utc=requested_utc,
            provider_id="fake-provider",
            provider_label="Fake provider",
            model_id="fake-model",
            model_label="Fake model",
            precision="test-only",
            computational_timescale="UTC test scale",
            states=MappingProxyType({"earth": state}),
            origin="Fake origin",
            reference_frame="Fake test frame",
            position_unit="kilometer",
            source_url="https://example.invalid/fake-provider",
            source_license="Test data only",
            source_tier="mock",
            badge_label="Injected test provider",
            quality_summary="Synthetic state used to verify provider injection.",
            offline=True,
            valid_from_utc=datetime(2000, 1, 1, tzinfo=timezone.utc),
            valid_until_utc=datetime(2100, 1, 1, tzinfo=timezone.utc),
            julian_date_utc=2_460_676.5,
        )


class SimulationStateEndpointTests(unittest.TestCase):
    def test_health_alias_and_api_health_routes_are_both_registered(self) -> None:
        paths = {getattr(route, "path", None) for route in app.routes}
        self.assertIn("/health", paths)
        self.assertIn("/api/health", paths)

    def test_endpoint_uses_the_selected_provider(self) -> None:
        provider = get_ephemeris_provider()
        epoch = datetime(2025, 1, 1, tzinfo=timezone.utc)
        selected_snapshot = provider.get_snapshot(epoch)
        response = get_simulation_state("2025-01-01T00:00:00Z", provider)
        self.assertEqual(response.provider_id, selected_snapshot.provider_id)
        self.assertEqual(response.model_id, selected_snapshot.model_id)
        self.assertEqual(response.position_unit, "kilometer")
        self.assertEqual(
            {body.object_id for body in response.objects},
            set(selected_snapshot.states),
        )
        self.assertEqual(response.julian_date_tdb, selected_snapshot.julian_date_tdb)
        self.assertEqual(response.fallback_reason, selected_snapshot.fallback_reason)
        close_provider = getattr(provider, "close", None)
        if callable(close_provider):
            close_provider()

    def test_fake_provider_replaces_selection_without_changing_the_route(self) -> None:
        fake_provider = FakeEphemerisProvider()
        response = get_simulation_state("2025-01-01T00:00:00Z", fake_provider)
        self.assertEqual(fake_provider.requested_utc, datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(response.provider_id, "fake-provider")
        self.assertEqual(response.objects[0].name, "Injected Earth")
        self.assertEqual(response.objects[0].data_quality.label, "Injected test provider")
        self.assertEqual(response.objects[0].state_vector.position_km.x_km, 1.0)

        simulation_route = next(route for route in app.routes if getattr(route, "path", None) == "/api/simulation/state")
        dependency_calls = [dependency.call for dependency in simulation_route.dependant.dependencies]
        self.assertIn(get_ephemeris_provider, dependency_calls)

    def test_orbit_endpoint_uses_injected_provider_and_requested_utc(self) -> None:
        fake_provider = FakeEphemerisProvider()
        response = get_orbit_trails(
            "earth",
            "2025-01-01T00:00:00Z",
            fake_provider,
        )

        self.assertEqual(response.requested_at_utc, datetime(2025, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(len(response.trails), 1)
        trail = response.trails[0]
        self.assertEqual(trail.object_id, "earth")
        self.assertEqual(trail.provider_id, "fake-provider")
        self.assertEqual(trail.model_id, "fake-model")
        self.assertEqual(trail.position_unit, "kilometer")
        self.assertEqual(trail.points[64].position_km.x_km, 1.0)

        orbit_route = next(
            route for route in app.routes
            if getattr(route, "path", None) == "/api/orbits"
        )
        dependency_calls = [
            dependency.call for dependency in orbit_route.dependant.dependencies
        ]
        self.assertIn(get_ephemeris_provider, dependency_calls)
    def test_endpoint_rejects_ambiguous_local_time(self) -> None:
        with self.assertRaises(HTTPException) as context:
            get_simulation_state("2025-01-01T00:00:00", get_ephemeris_provider())
        self.assertEqual(context.exception.status_code, 422)
        self.assertIn("explicit UTC offset", str(context.exception.detail))


if __name__ == "__main__":
    unittest.main()
