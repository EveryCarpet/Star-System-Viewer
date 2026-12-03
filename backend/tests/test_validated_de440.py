"""Offline DE440s integration and independent, captured Horizons regression checks."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import math
from pathlib import Path
import socket

import pytest

from app.services.astronomy_time import (
    JulianDateParts, select_astronomy_time_converter, utc_from_tdb_parts,
)
from app.services.de440_kernel import KernelGraph
from app.services.ephemeris_provider import (
    EphemerisOutOfRangeError, EphemerisUnavailableError,
)
from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from app.services.fallback_ephemeris_provider import FallbackEphemerisProvider
from app.services.local_de440_ephemeris_provider import LocalDe440EphemerisProvider
from app.services.validated_de440_ephemeris_provider import (
    DE440S_SHA256, ValidatedDe440EphemerisProvider,
)
from app.services.provider_selection import select_ephemeris_provider
from app.services.simulation_state_service import SimulationStateService
from app.simulation_time import SimulationTimeError

ROOT = Path(__file__).resolve().parents[2]
KERNEL = ROOT / "backend/data/ephemeris/de440s.bsp"
UTC = timezone.utc
DATE = datetime(2025, 1, 1, tzinfo=UTC)
REFERENCE = json.loads((Path(__file__).parent / "fixtures/de440s_horizons_reference.json").read_text())
REFERENCE_CASES = [(record, row) for record in REFERENCE["records"] for row in record["rows"]]


@dataclass
class Segment:
    center: int
    target: int
    start_jd: float = 2451544.0
    end_jd: float = 2451546.0
    frame: int = 1
    data_type: int = 2


def segments():
    return [Segment(0, n) for n in range(1, 11)] + [
        Segment(3, 399), Segment(3, 301), Segment(1, 199), Segment(2, 299),
    ]


def test_targets_are_selected_from_actual_graph():
    graph = KernelGraph(segments())
    targets = {target.body_id: target for target in graph.targets}
    assert targets["earth"].naif_id == 399 and targets["moon"].naif_id == 301
    assert [(s.center, s.target) for s in targets["earth"].chain] == [(0, 3), (3, 399)]
    assert [(s.center, s.target) for s in targets["moon"].chain] == [(0, 3), (3, 301)]
    assert targets["mars"].naif_id == 4
    assert targets["mars"].kind == "system_barycenter"
    assert targets["mars"].name == "Mars system barycenter"
    changed = KernelGraph(segments() + [Segment(4, 499)])
    mars = next(target for target in changed.targets if target.body_id == "mars")
    assert mars.naif_id == 499 and mars.kind == "physical_center"


def test_missing_inner_center_is_not_fabricated():
    graph = KernelGraph([s for s in segments() if s.target != 199])
    mercury = next(t for t in graph.targets if t.body_id == "mercury")
    assert mercury.naif_id == 1 and mercury.name == "Mercury system barycenter"
    with pytest.raises(EphemerisUnavailableError, match="Earth"):
        KernelGraph([s for s in segments() if s.target != 399])


@pytest.mark.parametrize("damage", ["frame", "type", "duplicate", "cycle", "disconnected", "coverage", "nan"])
def test_unsupported_kernel_graphs_fail_explicitly(damage):
    items = segments()
    if damage == "frame":
        items[0].frame = 17
    elif damage == "type":
        items[0].data_type = 3
    elif damage == "duplicate":
        items.append(Segment(3, 399))
    elif damage == "cycle":
        items[0].center = 199
    elif damage == "disconnected":
        items[0].center = 123456
    elif damage == "coverage":
        items[0].end_jd = items[0].start_jd
    else:
        items[0].start_jd = float("nan")
    with pytest.raises(EphemerisUnavailableError):
        KernelGraph(items)


def test_coverage_is_intersection_of_used_chains_not_a_hardcoded_span():
    items = segments()
    items[-3].start_jd = 2451544.25  # Moon has narrower coverage.
    items[-3].end_jd = 2451545.75
    graph = KernelGraph(items)
    assert graph.start_jd == 2451544.25 and graph.end_jd == 2451545.75


def test_two_part_boundaries_do_not_collapse_to_one_float():
    graph = KernelGraph(segments())
    for boundary in (graph.start_jd, graph.end_jd):
        graph.check_epoch(JulianDateParts(boundary, 0.0, "tdb"))
    for boundary, epsilon in [(graph.start_jd, -1e-12), (graph.end_jd, 1e-12)]:
        epoch = JulianDateParts(boundary, epsilon, "tdb")
        assert epoch.value == boundary  # A single-float check would miss this.
        with pytest.raises(EphemerisOutOfRangeError):
            graph.check_epoch(epoch)
    with pytest.raises(EphemerisUnavailableError, match="TDB"):
        graph.check_epoch(JulianDateParts(2451545, 0, "utc"))


@pytest.fixture(scope="module")
def provider():
    if not KERNEL.is_file():
        pytest.skip("Local DE440s not installed; no download is attempted")
    candidate = ValidatedDe440EphemerisProvider(KERNEL)
    yield candidate
    candidate.close()


def parts(text):
    decimal = Decimal(text)
    whole = int(decimal)
    return JulianDateParts(float(whole), float(decimal - whole), "tdb")


@pytest.mark.parametrize("record,row", REFERENCE_CASES, ids=[
    f"naif-{r['target_naif_id']}-tdb-{v['jd_tdb']}" for r, v in REFERENCE_CASES
])
def test_against_independent_horizons_reference(provider, record, row):
    target = record["target_naif_id"]
    epoch = parts(row["jd_tdb"])
    requested = utc_from_tdb_parts(epoch)
    snapshot = provider.get_snapshot(requested)
    actual_epoch = snapshot.kernel.evaluation_tdb
    assert abs(((actual_epoch.part1 - epoch.part1) + (actual_epoch.part2 - epoch.part2))*86400) < 2e-6
    if target in (10, 3):
        # Sun reference is barycentric (nonzero); EMB is an intermediate chain node.
        a, av = provider._barycentric_icrf(target, actual_epoch, {})
        b, bv = provider._barycentric_icrf(record["center_naif_id"], actual_epoch, {})
        xyz, velocity = provider._rotation @ (a-b), provider._rotation @ (av-bv)
        if target == 10:
            assert snapshot.states["sun"].position_km == (0.0, 0.0, 0.0)
    else:
        state = next(state for state in snapshot.states.values() if state.kernel_target.target_naif_id == target)
        xyz, velocity = state.position_km, state.velocity_km_s
    # Cross-model comparison: DE441 differs from DE440 most noticeably in the Moon.
    position_tolerance_km = 0.05 if target == 301 else 0.001
    velocity_tolerance_km_s = 1e-7 if target == 301 else 2e-9
    assert math.dist(xyz, row["position_km"]) < position_tolerance_km
    assert math.dist(velocity, row["velocity_km_s"]) < velocity_tolerance_km_s


def test_reference_provenance_is_explicit_and_fixed():
    assert REFERENCE["timescale"] == "TDB" and REFERENCE["reference_frame"] == "ECLIPJ2000"
    assert len(REFERENCE_CASES) == 44
    for record in REFERENCE["records"]:
        assert record["request_url"].startswith("https://ssd.jpl.nasa.gov/api/horizons.api?")
        assert record["parameters"]["VEC_CORR"] == "'NONE'"
        assert any("DE441" in line for line in record["source_headers"])
        assert len(record["raw_sha256"]) == 64


def test_earth_moon_composition_and_barycenter_distinction(provider):
    import numpy as np
    snapshot = provider.get_snapshot(DATE)
    jd = snapshot.kernel.evaluation_tdb
    kernel = provider._kernel
    emb, _ = kernel[0, 3].compute_and_differentiate(jd.part1, jd.part2)
    earth_offset, _ = kernel[3, 399].compute_and_differentiate(jd.part1, jd.part2)
    moon_offset, _ = kernel[3, 301].compute_and_differentiate(jd.part1, jd.part2)
    earth, _ = provider._barycentric_icrf(399, jd, {})
    moon, _ = provider._barycentric_icrf(301, jd, {})
    np.testing.assert_array_equal(earth, emb + earth_offset)
    np.testing.assert_array_equal(moon, emb + moon_offset)
    assert math.dist(earth, emb) > 4000  # Earth must not silently become the EMB.
    np.testing.assert_allclose(moon-earth, moon_offset-earth_offset, rtol=0, atol=3e-8)
    for body in ("mars", "jupiter", "saturn", "uranus", "neptune"):
        state = snapshot.states[body]
        assert state.kernel_target.target_kind == "system_barycenter"
        assert "system barycenter" in state.display_name and "system barycenter" in state.target_definition
        assert "not the physical planet center" in " ".join(state.known_limitations)


def test_evaluator_receives_tdb_parts_and_retains_sub_float_jd_changes(provider, monkeypatch):
    original = provider.get_snapshot(DATE)
    segment = provider._kernel[0, 3]
    evaluate = segment.compute_and_differentiate
    calls = []
    def record(part1, part2):
        calls.append((part1, part2))
        return evaluate(part1, part2)
    monkeypatch.setattr(segment, "compute_and_differentiate", record)
    later = provider.get_snapshot(DATE + timedelta(microseconds=1))
    expected = later.kernel.evaluation_tdb
    assert calls == [(expected.part1, expected.part2)]
    assert original.kernel.evaluation_tdb.value == later.kernel.evaluation_tdb.value
    assert original.states["earth"].position_km != later.states["earth"].position_km
    assert later.julian_date_utc != expected.value


@pytest.mark.parametrize("edge", ["start", "end"])
def test_exact_kernel_edges_and_no_extrapolation(provider, edge):
    provider.get_snapshot(DATE)
    boundary = provider._graph.start_jd if edge == "start" else provider._graph.end_jd
    converted = select_astronomy_time_converter().from_utc(DATE)
    class FixedConverter:
        fraction = 0.0
        def from_utc(self, requested):
            return replace(converted, requested_utc=requested,
                           tdb=JulianDateParts(boundary, self.fraction, "tdb"))
    clock = FixedConverter()
    candidate = ValidatedDe440EphemerisProvider(KERNEL, clock)
    try:
        assert candidate.get_snapshot(DATE).kernel.evaluation_tdb.value == boundary
        clock.fraction = 1e-12 if edge == "end" else -1e-12
        with pytest.raises(EphemerisOutOfRangeError):
            candidate.get_snapshot(DATE)
    finally:
        candidate.close()


@pytest.mark.parametrize("failure", ["missing", "corrupt", "unsupported", "time", "range"])
def test_explicit_fallback_is_exactly_the_original_approximate_calculation(tmp_path, monkeypatch, failure):
    date = datetime(1800, 1, 1, tzinfo=UTC) if failure == "range" else DATE
    path = tmp_path / "invalid.bsp"
    if failure == "corrupt":
        path.write_bytes(b"not an SPK")
    if failure in ("unsupported", "time", "range"):
        if not KERNEL.is_file():
            pytest.skip("Local DE440s not installed")
        path = KERNEL
    candidate = ValidatedDe440EphemerisProvider(path)
    if failure == "unsupported":
        monkeypatch.setattr(candidate, "_load", lambda: (_ for _ in ()).throw(
            EphemerisUnavailableError("Kernel lacks a required center/target connection.")))
    if failure == "time":
        class BrokenTime:
            def from_utc(self, requested):
                raise RuntimeError("private host path must not leak")
        candidate._converter = BrokenTime()
    chain = FallbackEphemerisProvider(candidate, ApproximateEphemerisProvider())
    try:
        original = ApproximateEphemerisProvider().get_snapshot(date)
        actual = chain.get_snapshot(date)
        assert actual.states == original.states
        assert actual.julian_date_utc == original.julian_date_utc
        assert actual.computational_timescale == original.computational_timescale
        assert actual.provider_id == original.provider_id
        assert actual.kernel is None and actual.evaluation_time is None
        assert actual.julian_date_tdb is None and actual.julian_date_tt is None
        assert actual.fallback_reason and "private host path" not in actual.fallback_reason
        response = SimulationStateService(chain).state_at(date)
        assert response.fallback_used and response.kernel is None
        assert [body.model_dump() for body in response.objects] == [
            body.model_dump() for body in SimulationStateService(ApproximateEphemerisProvider()).state_at(date).objects
        ]
    finally:
        chain.close()


def test_wrong_integrity_fails_and_closes_kernel(monkeypatch):
    if not KERNEL.is_file():
        pytest.skip("Local kernel absent")
    import app.services.validated_de440_ephemeris_provider as module
    monkeypatch.setattr(module, "DE440S_SHA256", "0" * 64)
    candidate = ValidatedDe440EphemerisProvider(KERNEL)
    with pytest.raises(EphemerisUnavailableError, match="integrity"):
        candidate.get_snapshot(DATE)
    assert candidate._kernel is None


def test_both_providers_outside_coverage_fail_without_inventing_positions(provider):
    chain = FallbackEphemerisProvider(provider, ApproximateEphemerisProvider())
    with pytest.raises(SimulationTimeError, match="1800"):
        chain.get_snapshot(datetime(2200, 1, 1, tzinfo=UTC))


def test_new_evaluator_is_opt_in_not_viewer_activation():
    from app.services.provider_selection import ProviderConfiguration
    legacy = select_ephemeris_provider(KERNEL)
    candidate = select_ephemeris_provider(KERNEL, configuration=ProviderConfiguration(
        mode="de440s", development=True,
    ))
    try:
        assert legacy.primary is None and legacy.mode == "approximate"
        assert type(candidate.primary) is ValidatedDe440EphemerisProvider
        from app.main import get_ephemeris_provider
        assert get_ephemeris_provider().mode == "approximate"
    finally:
        legacy.close()
        candidate.close()


def test_conversion_and_kernel_evaluation_are_offline(monkeypatch):
    if not KERNEL.is_file():
        pytest.skip("Local kernel absent")
    def denied(*args, **kwargs):
        raise AssertionError("Unexpected network call")
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)
    candidate = ValidatedDe440EphemerisProvider(KERNEL)
    try:
        assert candidate.get_snapshot(DATE).offline
    finally:
        candidate.close()


def test_api_provenance_and_exact_converter_metadata(provider, monkeypatch):
    snapshot = provider.get_snapshot(DATE)
    # A metadata-only conversion must not overwrite the time actually evaluated.
    import app.services.simulation_state_service as module
    monkeypatch.setattr(module, "select_astronomy_time_converter", lambda: (_ for _ in ()).throw(
        AssertionError("Time already supplied by provider")))
    response = SimulationStateService(provider).state_at(DATE)
    payload = json.loads(response.model_dump_json())
    assert payload["kernel"]["sha256"] == DE440S_SHA256
    assert payload["kernel"]["evaluation_tdb"] == payload["time_scales"]["julian_dates"]["tdb"]
    assert payload["time_scales"]["provisional"] == payload["kernel"]["time_provisional"]
    assert payload["fallback_used"] is False and payload["fallback_reason"] is None
    assert len(payload["kernel"]["segments"]) == 14
    mars = next(body for body in payload["objects"] if body["object_id"] == "mars")
    assert mars["state_vector"]["kernel_target"]["target_naif_id"] == 4
    assert "system barycenter" in mars["data_quality"]["summary"]
    assert "system_barycenter" in mars["source"]["notes"]


def test_opt_in_provider_through_http_route_without_switching_the_app(provider):
    from app.main import app, get_ephemeris_provider
    from test_public_pilot import request
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_ephemeris_provider] = lambda: provider
    try:
        status, _, body = request(app, "/api/simulation/state", query=b"at_utc=2025-01-01T00:00:00Z")
        payload = json.loads(body)
        assert status == 200 and payload["kernel"]["name"] == "de440s.bsp"
        assert payload["kernel"]["evaluation_tdb"]["scale"] == "tdb"
        assert payload["objects"][0]["state_vector"]["origin_body"] == "Sun center"
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
