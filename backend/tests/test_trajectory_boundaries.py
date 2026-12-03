"""Offline regressions for exact, bounded trajectory sampling timestamps."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import socket
from urllib.parse import urlencode

import pytest

from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from app.services.ephemeris_provider import EphemerisOutOfRangeError, EphemerisUnavailableError
from app.services.ephemeris_trajectory_service import EphemerisTrajectoryService
from app.services.provider_selection import (
    DEFAULT_DE440S_KERNEL_PATH, ProviderConfiguration, select_ephemeris_provider,
)
from app.services.validated_de440_ephemeris_provider import ValidatedDe440EphemerisProvider
from app.simulation_time import MODEL_VALID_FROM_UTC, MODEL_VALID_UNTIL_UTC, SimulationTimeError
from test_ephemeris_trajectories import DeterministicTrajectoryProvider, REFERENCE_EPOCH
from test_public_pilot import request

UTC = timezone.utc
REGRESSION_EPOCH = datetime(2026, 9, 1, 12, tzinfo=UTC)
PHYSICAL = ("sun", "mercury", "venus", "earth", "moon")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    original = socket.socket.connect
    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return original(sock, address)
        raise AssertionError("Trajectory regression must not access the network")
    monkeypatch.setattr(socket.socket, "connect", local_only)


def assert_window(trail, count):
    times = [point.epoch_utc for point in trail.points]
    assert len(times) == count
    assert times[0] == trail.window_start_utc
    assert times[-1] == trail.window_end_utc
    assert times == sorted(times)
    assert all(trail.window_start_utc <= time <= trail.window_end_utc for time in times)


@pytest.mark.parametrize("microseconds", [1, 7, 129, 1_234_567, 1_000_000_000_017])
@pytest.mark.parametrize("count", [5, 129, 257])
def test_sampling_never_accumulates_interval_rounding(microseconds, count):
    start = REFERENCE_EPOCH
    stop = start + timedelta(microseconds=microseconds)
    class BoundedProvider(DeterministicTrajectoryProvider):
        def get_snapshot(self, epoch):
            assert start <= epoch <= stop, "Sampler requested an out-of-window state"
            return replace(super().get_snapshot(epoch), valid_from_utc=start, valid_until_utc=stop)
    provider = BoundedProvider()
    result = EphemerisTrajectoryService(provider, count).build_trails(
        start + (stop - start) / 2, {"earth"},
    )
    trail, = result.trails
    assert_window(trail, count)
    assert not result.warnings
    # Integer-rational floor/ceiling is an independent bound on sub-microsecond rounding.
    for index, point in enumerate(trail.points):
        actual_us = (point.epoch_utc - start) // timedelta(microseconds=1)
        floor, remainder = divmod(microseconds * index, count - 1)
        assert floor <= actual_us <= floor + bool(remainder)


@pytest.mark.parametrize("epoch", [
    MODEL_VALID_FROM_UTC, MODEL_VALID_FROM_UTC + timedelta(microseconds=1),
    REGRESSION_EPOCH, MODEL_VALID_UNTIL_UTC - timedelta(microseconds=1),
    MODEL_VALID_UNTIL_UTC,
])
@pytest.mark.parametrize("count", [129, 257])
def test_approximate_trails_include_exact_clipped_endpoints(epoch, count):
    provider = ApproximateEphemerisProvider()
    before = provider.get_snapshot(epoch)
    result = EphemerisTrajectoryService(provider, count).build_trails(epoch)
    assert len(result.trails) == 8
    assert result.warnings == (
        "Moon is unavailable from jpl-table-1-mean-elements-1800-2050; no trajectory was generated.",
    )
    for trail in result.trails:
        assert_window(trail, count)
        assert MODEL_VALID_FROM_UTC <= trail.window_start_utc < trail.window_end_utc <= MODEL_VALID_UNTIL_UTC
        assert trail.provider_id == before.provider_id and trail.fallback_reason is None
    assert provider.get_snapshot(epoch) == before


@pytest.mark.parametrize("epoch", [
    MODEL_VALID_FROM_UTC - timedelta(microseconds=1),
    MODEL_VALID_UNTIL_UTC + timedelta(microseconds=1),
])
def test_outside_approximate_coverage_still_rejected(epoch):
    with pytest.raises(SimulationTimeError):
        EphemerisTrajectoryService(ApproximateEphemerisProvider()).build_trails(epoch)


def test_regression_epoch_returns_valid_trails_through_real_api(monkeypatch):
    from app.main import app, get_ephemeris_provider
    provider = select_ephemeris_provider(configuration=ProviderConfiguration())
    monkeypatch.setitem(app.dependency_overrides, get_ephemeris_provider, lambda: provider)
    try:
        query = urlencode({"objects": "earth,moon,neptune", "at_utc": REGRESSION_EPOCH.isoformat()}).encode()
        status, _, body = request(app, "/api/orbits", query=query)
        assert status == 200, body
        payload = json.loads(body)
        assert [trail["object_id"] for trail in payload["trails"]] == ["earth", "neptune"]
        assert len(payload["warnings"]) == 1 and "Moon is unavailable" in payload["warnings"][0]
        for trail in payload["trails"]:
            assert len(trail["points"]) == 129
            assert trail["points"][0]["epoch_utc"] == trail["window_start_utc"]
            assert trail["points"][-1]["epoch_utc"] == trail["window_end_utc"]
            assert trail["provider_id"] == "nasa-jpl-approximate-offline"
    finally:
        provider.close()


@pytest.fixture(scope="module")
def de440():
    if not DEFAULT_DE440S_KERNEL_PATH.is_file():
        pytest.skip("Existing local DE440s absent; no download attempted")
    provider = ValidatedDe440EphemerisProvider(DEFAULT_DE440S_KERNEL_PATH)
    yield provider
    provider.close()


@pytest.mark.parametrize("edge", ["lower", "upper"])
def test_de440_advertises_evaluable_utc_bounds_without_relaxing_tdb(de440, edge):
    snapshot = de440.get_snapshot(REFERENCE_EPOCH)
    epoch = snapshot.valid_from_utc if edge == "lower" else snapshot.valid_until_utc
    actual = de440.get_snapshot(epoch)
    assert actual.provider_id == snapshot.provider_id and actual.fallback_reason is None
    assert actual.kernel.coverage_start_jd_tdb == 2396752.5
    assert actual.kernel.coverage_end_jd_tdb == 2506352.5
    outside = epoch + timedelta(microseconds=-1 if edge == "lower" else 1)
    with pytest.raises(EphemerisOutOfRangeError):
        de440.get_snapshot(outside)


@pytest.mark.parametrize("edge", ["lower", "upper"])
@pytest.mark.parametrize("inside_days", [0, 1])
def test_opt_in_physical_trails_stay_de440_near_both_boundaries(de440, edge, inside_days):
    from app.services.controlled_ephemeris_provider import ControlledEphemerisProvider
    snapshot = de440.get_snapshot(REFERENCE_EPOCH)
    epoch = (snapshot.valid_from_utc + timedelta(days=inside_days) if edge == "lower"
             else snapshot.valid_until_utc - timedelta(days=inside_days))
    provider = ControlledEphemerisProvider(
        ApproximateEphemerisProvider(), de440, mode="de440s", physical_targets=PHYSICAL,
    )
    result = EphemerisTrajectoryService(provider).build_trails(epoch, set(PHYSICAL) - {"sun"})
    assert not result.warnings
    assert {trail.object_id for trail in result.trails} == set(PHYSICAL) - {"sun"}
    for trail in result.trails:
        assert_window(trail, 129)
        assert trail.model_id == "DE440s" and trail.fallback_reason is None
        assert snapshot.valid_from_utc <= trail.window_start_utc < trail.window_end_utc <= snapshot.valid_until_utc
        if trail.object_id == "moon":
            assert trail.origin_object_id == "earth" and trail.origin_body == "Earth geocenter"
            point = trail.points[64]
            sample = de440.get_snapshot(point.epoch_utc)
            expected = tuple(m - e for m, e in zip(sample.states["moon"].position_km, sample.states["earth"].position_km))
            assert tuple(point.position_km.model_dump().values()) == expected


def test_shadow_and_missing_kernel_trails_preserve_approximate_results(tmp_path):
    baseline = EphemerisTrajectoryService(ApproximateEphemerisProvider()).build_trails(REGRESSION_EPOCH)
    for mode in ("shadow", "de440s"):
        provider = select_ephemeris_provider(
            tmp_path / "missing.bsp",
            configuration=ProviderConfiguration(mode=mode, development=True, physical_targets=PHYSICAL),
        )
        try:
            result = EphemerisTrajectoryService(provider).build_trails(REGRESSION_EPOCH)
            for actual, expected in zip(result.trails, baseline.trails, strict=True):
                assert actual.points == expected.points
                assert actual.provider_id == expected.provider_id
                assert bool(actual.fallback_reason) == (mode == "de440s")
        finally:
            provider.close()


def test_civil_boundary_correction_is_bounded_and_fails_explicitly():
    from app.services.validated_de440_ephemeris_provider import _coverage_utc_bounds
    class RejectingGraph:
        start_jd, end_jd = 2451544.5, 2451545.5
        calls = 0
        def check_epoch(self, epoch):
            self.calls += 1
            raise EphemerisOutOfRangeError("Synthetic inverse-conversion failure")
    graph = RejectingGraph()
    with pytest.raises(EphemerisUnavailableError) as error:
        _coverage_utc_bounds(graph)
    assert error.value.code == "time_conversion_failure"
    assert graph.calls == 3


def test_civil_bounds_are_cached_until_kernel_close(de440, monkeypatch):
    from app.services import validated_de440_ephemeris_provider as module
    original = module._coverage_utc_bounds
    calls = []
    def count(graph):
        calls.append(graph)
        return original(graph)
    de440.close()
    monkeypatch.setattr(module, "_coverage_utc_bounds", count)
    first = de440.get_snapshot(REFERENCE_EPOCH)
    assert de440.get_snapshot(REFERENCE_EPOCH) == first
    assert len(calls) == 1
    de440.close()
    assert de440._coverage_utc is None
    assert de440.get_snapshot(REFERENCE_EPOCH) == first
    assert len(calls) == 2
