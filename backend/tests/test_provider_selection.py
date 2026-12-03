from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider, PROVIDER_ID as APPROXIMATE_ID
from app.services.astronomy_time import JulianDateParts, utc_from_tdb_parts
from app.services.controlled_ephemeris_provider import ControlledEphemerisProvider, SHADOW_REPORT_LIMIT
from app.services.ephemeris_provider import EphemerisProvider, EphemerisUnavailableError
from app.services.ephemeris_shadow import compare_snapshots
from app.services.ephemeris_trajectory_service import EphemerisTrajectoryService
from app.services.local_de440_ephemeris_provider import PROVIDER_ID as DE440_ID
from app.services.provider_selection import DEFAULT_DE440S_KERNEL_PATH as KERNEL, DEFAULT_TARGETS, ProviderConfiguration, select_ephemeris_provider
from app.services.simulation_state_service import SimulationStateService
from app.services.validated_de440_ephemeris_provider import ValidatedDe440EphemerisProvider
from app.simulation_time import SimulationTimeError

UTC = timezone.utc
DATE = datetime(2025, 1, 1, tzinfo=UTC)
PHYSICAL = ("sun", "mercury", "venus", "earth", "moon")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    original_connect = socket.socket.connect
    def denied(*args, **kwargs):
        raise AssertionError("Provider selection must not use the network")
    def local_only(sock, address):
        # Windows asyncio creates its internal wake-up socketpair over loopback.
        if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
            return original_connect(sock, address)
        return denied()
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket.socket, "connect", local_only)
    for name in ("SSV_EPHEMERIS_MODE", "SSV_EPHEMERIS_TARGETS", "SSV_PUBLIC_MODE", "SSV_DEVELOPMENT"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def candidate():
    if not KERNEL.is_file():
        pytest.skip("Existing local DE440s kernel absent; never downloaded by tests")
    provider = ValidatedDe440EphemerisProvider(KERNEL)
    yield provider
    provider.close()


class Clock:
    now = 100.0
    def __call__(self):
        return self.now


def controlled(primary, *, mode="de440s", targets=PHYSICAL, clock=None):
    return ControlledEphemerisProvider(ApproximateEphemerisProvider(), primary, mode=mode,
                                       physical_targets=targets, **({"clock": clock} if clock else {}))


def api(provider, at=DATE):
    from app.main import app, get_ephemeris_provider
    from test_public_pilot import request
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_ephemeris_provider] = lambda: provider
    try:
        status, _, body = request(app, "/api/simulation/state", query=f"at_utc={at.isoformat().replace('+00:00', 'Z')}".encode())
        return status, json.loads(body)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_default_does_not_construct_or_open_de440(monkeypatch):
    import app.services.provider_selection as module
    monkeypatch.setattr(module, "ValidatedDe440EphemerisProvider", lambda *a: pytest.fail("Default opened DE440"))
    provider = select_ephemeris_provider(KERNEL)
    assert isinstance(provider, EphemerisProvider)
    assert provider.primary is None
    actual = provider.get_snapshot(DATE)
    assert actual.states == ApproximateEphemerisProvider().get_snapshot(DATE).states
    assert actual.selection.selected_provider_id == actual.selection.actual_provider_id == APPROXIMATE_ID
    assert actual.selection.fallback_code is None and actual.fallback_reason is None


@pytest.mark.parametrize("mode,development,public", [
    ("de440s", False, False), ("shadow", False, False),
    ("de440s", True, True), ("shadow", True, True), ("typo", True, False),
])
def test_configuration_gates(mode, development, public):
    with pytest.raises(ValueError):
        ProviderConfiguration(mode=mode, development=development, public_mode=public)


@pytest.mark.parametrize("targets", [(), ("earth", "earth"), ("emb",), ("",)])
def test_invalid_targets_rejected(targets):
    with pytest.raises(ValueError):
        ProviderConfiguration(physical_targets=targets)


def test_explicit_environment_and_restart_scope(monkeypatch):
    original = select_ephemeris_provider()
    monkeypatch.setenv("SSV_EPHEMERIS_MODE", "de440s")
    monkeypatch.setenv("SSV_DEVELOPMENT", "1")
    monkeypatch.setenv("SSV_EPHEMERIS_TARGETS", ",".join(PHYSICAL))
    replacement = select_ephemeris_provider(KERNEL)
    try:
        assert original.mode == "approximate" and replacement.mode == "de440s"
        assert replacement.physical_targets == PHYSICAL
        monkeypatch.setenv("SSV_EPHEMERIS_MODE", "shadow")
        assert replacement.mode == "de440s"  # An in-flight clock cannot change providers from env edits.
    finally:
        original.close()
        replacement.close()


@pytest.mark.parametrize("mode", ["approximate", "de440s", "shadow"])
def test_fresh_application_process_reads_configuration(mode):
    root = Path(__file__).resolve().parents[2]
    environment = dict(os.environ, PYTHONPATH=str(root / "backend"), SSV_EPHEMERIS_MODE=mode,
                       SSV_DEVELOPMENT="1", SSV_PUBLIC_MODE="0", SSV_EPHEMERIS_TARGETS="sun,earth,moon")
    command = "from app.main import get_ephemeris_provider; p=get_ephemeris_provider(); print(p.mode, ','.join(p.physical_targets), len(p.shadow_reports())); p.close()"
    result = subprocess.run([sys.executable, "-c", command], cwd=root, env=environment,
                            capture_output=True, text=True, timeout=30, check=True)
    assert result.stdout.strip() == f"{mode} sun,earth,moon 0"


def test_selected_supported_centers_and_api_provenance(candidate):
    provider = controlled(candidate)
    status, payload = api(provider)
    assert status == 200 and payload["provider_id"] == DE440_ID
    assert payload["selection"]["selected_provider_id"] == payload["selection"]["actual_provider_id"] == DE440_ID
    assert not payload["fallback_used"]
    assert payload["kernel"]["name"] == "de440s.bsp"
    assert payload["kernel"]["evaluation_tdb"] == payload["time_scales"]["julian_dates"]["tdb"]
    assert {body["object_id"] for body in payload["objects"]} == set(PHYSICAL)
    assert {body["state_vector"]["kernel_target"]["target_naif_id"] for body in payload["objects"]} == {10, 199, 299, 399, 301}
    assert all(body["state_vector"]["kernel_target"]["target_kind"] == "physical_center" for body in payload["objects"])


@pytest.mark.parametrize("unsupported", ["mars", "jupiter", "saturn", "uranus", "neptune"])
def test_mixed_targets_fall_back_atomically(candidate, unsupported):
    provider = controlled(candidate, targets=("sun", "earth", unsupported))
    actual = provider.get_snapshot(DATE)
    assert actual.states == ApproximateEphemerisProvider().get_snapshot(DATE).states
    assert actual.selection.fallback_code == "unsupported_physical_target"
    assert actual.selection.attempted_kernel is not None and actual.kernel is None
    assert actual.selection.selected_provider_id == DE440_ID
    assert actual.selection.actual_provider_id == APPROXIMATE_ID
    assert "barycenter" in actual.states["earth"].target_definition


@pytest.mark.parametrize("reason", ["missing_kernel", "integrity_failure", "time_conversion_failure", "kernel_evaluation_failure"])
def test_failure_cooldown_and_recovery(candidate, reason):
    class Flaky:
        calls = 0
        closed = 0
        def get_snapshot(self, at):
            self.calls += 1
            if self.calls == 1:
                raise EphemerisUnavailableError("PRIVATE PATH OR SECRET", code=reason)
            return candidate.get_snapshot(at)
        def close(self):
            self.closed += 1
    primary, clock = Flaky(), Clock()
    provider = controlled(primary, clock=clock)
    status, first = api(provider)
    assert status == 200 and first["fallback_used"]
    assert first["selection"]["fallback_code"] == reason
    assert "PRIVATE" not in json.dumps(first)
    assert api(provider)[1]["provider_id"] == APPROXIMATE_ID and primary.calls == 1
    clock.now += 31
    recovered = provider.get_snapshot(DATE)
    assert recovered.provider_id == DE440_ID and recovered.selection.fallback_code is None
    assert recovered.selection.retry_after_seconds == 0 and primary.closed == 1


@pytest.mark.parametrize("kind", ["missing", "corrupt", "integrity", "converter", "evaluation"])
def test_real_adapter_failures(tmp_path, monkeypatch, kind):
    import app.services.validated_de440_ephemeris_provider as module
    path = KERNEL
    if kind in ("missing", "corrupt"):
        path = tmp_path / "test.bsp"
        if kind == "corrupt":
            path.write_bytes(b"not an SPK file")
    elif not KERNEL.is_file():
        pytest.skip("Local kernel absent")
    if kind == "integrity":
        monkeypatch.setattr(module, "DE440S_SHA256", "0" * 64)
    candidate = ValidatedDe440EphemerisProvider(path)
    if kind == "converter":
        monkeypatch.setattr(module, "select_astronomy_time_converter", lambda: (_ for _ in ()).throw(RuntimeError("secret")))
    if kind == "evaluation":
        monkeypatch.setattr(candidate, "_barycentric_icrf", lambda *a: (_ for _ in ()).throw(RuntimeError("secret")))
    provider = controlled(candidate)
    try:
        actual = provider.get_snapshot(DATE)
        expected = {"missing": "missing_kernel", "corrupt": "integrity_failure", "integrity": "integrity_failure",
                    "converter": "time_conversion_failure", "evaluation": "kernel_evaluation_failure"}[kind]
        assert actual.selection.fallback_code == expected
        assert actual.states == ApproximateEphemerisProvider().get_snapshot(DATE).states
    finally:
        provider.close()


@pytest.mark.parametrize("boundary,offset_days,expected", [
    (2396752.5, 0.00001, DE440_ID), (2396752.5, -0.00001, APPROXIMATE_ID),
    (2506352.5, -0.00001, DE440_ID), (2506352.5, 0.00001, "unavailable"),
])
def test_coverage_boundary_routes_and_immediate_epoch_recovery(candidate, boundary, offset_days, expected):
    provider = controlled(candidate)
    epoch = utc_from_tdb_parts(JulianDateParts(boundary, offset_days, "tdb"))
    status, payload = api(provider, epoch)
    if expected == "unavailable":
        assert status == 422 and "out_of_coverage" in payload["detail"] and "1800" in payload["detail"]
    else:
        assert status == 200 and payload["provider_id"] == expected
        assert payload["fallback_used"] == (expected == APPROXIMATE_ID)
    assert provider.get_snapshot(DATE).provider_id == DE440_ID


@pytest.mark.parametrize("date", [datetime(1900, 1, 1, tzinfo=UTC), DATE, datetime(2026, 9, 22, tzinfo=UTC)])
def test_shadow_positions_and_source_unchanged(candidate, date):
    provider = controlled(candidate, mode="shadow", targets=DEFAULT_TARGETS)
    actual = SimulationStateService(provider).state_at(date)
    baseline = SimulationStateService(ApproximateEphemerisProvider()).state_at(date)
    assert actual.model_dump(exclude={"selection", "generated_at_utc"}) == baseline.model_dump(exclude={"selection", "generated_at_utc"})
    report, = provider.shadow_reports()
    assert report.requested_utc == date and not report.display_fallback_used
    by_id = {item.body_id: item for item in report.comparisons}
    assert {item.body_id for item in report.comparisons if item.status == "compared"} == {"sun", "mercury", "venus"}
    assert by_id["sun"].position_delta_norm_km == 0
    assert by_id["mercury"].position_delta_norm_km > 0
    assert all(item.delta_velocity_km_s is None for item in report.comparisons)
    assert by_id["earth"].reason == "approximate_earth_is_emb_not_geocenter"
    assert by_id["moon"].reason == "target_missing_from_one_provider"
    assert by_id["jupiter"].reason == "unsupported_physical_target"


def test_shadow_failure_not_display_fallback():
    provider = controlled(ValidatedDe440EphemerisProvider(KERNEL.parent / "absent.bsp"), mode="shadow")
    status, payload = api(provider)
    assert status == 200 and not payload["fallback_used"] and payload["fallback_reason"] is None
    assert payload["selection"]["shadow_status"] == "candidate_unavailable"
    assert provider.shadow_reports()[0].fallback_code == "missing_kernel"


def test_shadow_diagnostic_failure_cannot_change_display(candidate, monkeypatch):
    import app.services.controlled_ephemeris_provider as module
    monkeypatch.setattr(module, "compare_snapshots", lambda *a: (_ for _ in ()).throw(RuntimeError("test")))
    provider = controlled(candidate, mode="shadow")
    actual = provider.get_snapshot(DATE)
    assert actual.states == ApproximateEphemerisProvider().get_snapshot(DATE).states
    assert actual.selection.shadow_status == "comparison_failed"


def test_shadow_rate_cap_ring_bound_concurrency_and_clear(candidate):
    clock = Clock()
    provider = controlled(candidate, mode="shadow", clock=clock)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(provider.get_snapshot, [DATE] * 20))
    assert len(provider.shadow_reports()) == 1
    for index in range(SHADOW_REPORT_LIMIT + 5):
        clock.now += 2
        provider.get_snapshot(DATE + timedelta(days=index))
    assert len(provider.shadow_reports()) == SHADOW_REPORT_LIMIT
    assert provider.shadow_reports()[-1].requested_utc == DATE + timedelta(days=SHADOW_REPORT_LIMIT + 4)
    provider.close()
    assert provider.shadow_reports() == ()


def test_shadow_trajectory_samples_identical(candidate):
    provider = controlled(candidate, mode="shadow", clock=Clock())
    actual = EphemerisTrajectoryService(provider, sample_count=5).build_trails(DATE, {"earth", "mars"})
    baseline = EphemerisTrajectoryService(ApproximateEphemerisProvider(), sample_count=5).build_trails(DATE, {"earth", "mars"})
    assert actual == baseline and len(provider.shadow_reports()) == 1


def test_comparison_sign_optional_velocity_and_epoch_guard(candidate):
    baseline = ApproximateEphemerisProvider().get_snapshot(DATE)
    actual = candidate.get_snapshot(DATE)
    state = baseline.states["mercury"]
    with_velocity = replace(baseline, states={"mercury": replace(state, velocity_km_s=(1, 2, 3))})
    report = compare_snapshots(with_velocity, actual, ("mercury",), None, None)
    compared = report.comparisons[0]
    assert compared.delta_position_km == tuple(b - a for a, b in zip(state.position_km, actual.states["mercury"].position_km))
    assert compared.delta_velocity_km_s == tuple(b - a for a, b in zip((1, 2, 3), actual.states["mercury"].velocity_km_s))
    mismatched = replace(actual, requested_utc=DATE + timedelta(seconds=1))
    assert compare_snapshots(baseline, mismatched, ("mercury",), None, None).comparisons[0].reason == "epoch_mismatch"


def test_diagnostics_hidden_by_default_and_public_mode(candidate, monkeypatch):
    import app.main as main
    from test_public_pilot import request
    previous = main.app.dependency_overrides.copy()
    provider = controlled(candidate, mode="shadow")
    provider.get_snapshot(DATE)
    try:
        assert request(main.app, "/api/dev/ephemeris/shadow")[0] == 404
        main.app.dependency_overrides[main.get_ephemeris_provider] = lambda: provider
        status, headers, body = request(main.app, "/api/dev/ephemeris/shadow")
        assert status == 200 and len(json.loads(body)["reports"]) == 1
        assert headers[b"cache-control"] == b"no-store"
        assert len(provider.shadow_reports()) == 1  # Reading cannot evaluate another epoch.
        monkeypatch.setattr(main, "settings", replace(main.settings, public_mode=True))
        assert request(main.app, "/api/dev/ephemeris/shadow")[0] == 404
    finally:
        main.app.dependency_overrides.clear()
        main.app.dependency_overrides.update(previous)


def test_missing_physical_state_is_not_fabricated(candidate):
    complete = candidate.get_snapshot(DATE)
    class WithoutMoon:
        def get_snapshot(self, requested):
            return replace(complete, states={key: value for key, value in complete.states.items() if key != "moon"})
    actual = controlled(WithoutMoon()).get_snapshot(DATE)
    assert actual.selection.fallback_code == "unsupported_physical_target"
    assert actual.states == ApproximateEphemerisProvider().get_snapshot(DATE).states


def test_shadow_diagnostics_reject_nonloopback_clients(candidate):
    from fastapi import HTTPException
    from starlette.requests import Request
    from starlette.responses import Response
    from app.main import get_shadow_comparisons
    request = Request({"type": "http", "client": ("192.0.2.1", 12345)})
    with pytest.raises(HTTPException) as error:
        get_shadow_comparisons(request, Response(), controlled(candidate, mode="shadow"))
    assert error.value.status_code == 404
