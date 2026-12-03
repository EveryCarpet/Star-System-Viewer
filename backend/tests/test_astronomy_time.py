"""Scientific and integration checks: all reference data is embedded, not fetched."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import socket
import subprocess
import sys

import pytest

from app.services import astronomy_time as time_module
from app.services import simulation_state_service as service_module
from app.services.approximate_ephemeris_provider import (
    ApproximateEphemerisProvider, COMPUTATIONAL_TIMESCALE,
)
from app.services.astronomy_time import (
    AstronomyTimeConverter, JulianDateParts, select_astronomy_time_converter,
)
from app.services.simulation_state_service import SimulationStateService
from app.services.time_scales import utc_to_tdb_epoch

UTC = timezone.utc
REFERENCE_UTC = datetime(2004, 6, 11, 19, 32, tzinfo=UTC)
# JPL/NAIF, "Time Conversion -- Selected Extra Credit", Cassini lesson:
# https://naif.jpl.nasa.gov/naif/lessons_wgc_r5.html
REFERENCE_TDB_JD = 2453168.314631800
REFERENCE_TOLERANCE_DAYS = 5e-8  # 4.32 ms; not exact floating-point equality.


def elapsed_seconds(first, second):
    return ((second.part1 - first.part1) + (second.part2 - first.part2)) * 86400


def test_official_naif_reference():
    converted = select_astronomy_time_converter().from_utc(REFERENCE_UTC)
    assert converted.tdb.value == pytest.approx(
        REFERENCE_TDB_JD, rel=0, abs=REFERENCE_TOLERANCE_DAYS,
    )
    assert not converted.provisional
    assert converted.warnings == ()


def test_naive_datetime_rejected():
    with pytest.raises(ValueError, match="explicit UTC offset"):
        select_astronomy_time_converter().from_utc(datetime(2004, 6, 11))


def test_offset_normalization_and_contract():
    converter = select_astronomy_time_converter()
    assert isinstance(converter, AstronomyTimeConverter)
    assert converter is select_astronomy_time_converter()
    a = converter.from_utc(datetime.fromisoformat("2004-06-12T01:17:00+05:45"))
    assert a == converter.from_utc(REFERENCE_UTC)
    assert a.requested_utc == REFERENCE_UTC
    assert a.requested_utc.tzinfo == UTC
    for scale in ("utc", "tai", "tt", "tdb"):
        jd = getattr(a, scale)
        assert jd.scale == scale
        assert isinstance(jd.part1, float) and isinstance(jd.part2, float)
        assert jd.part1 > 2_000_000 and 0 <= jd.part2 < 1
        assert jd.value == jd.part1 + jd.part2
    assert a.offline
    assert "skyfield-" in a.converter_id
    assert "iers.npz" in a.leap_second_source and "sha256=" in a.leap_second_source
    with pytest.raises(FrozenInstanceError):
        a.tdb.part2 = 0


@pytest.mark.parametrize("scale", ["utc", "tai", "tt", "tdb"])
def test_microsecond_precision_survives_two_parts(scale):
    converter = select_astronomy_time_converter()
    first = converter.from_utc(REFERENCE_UTC.replace(microsecond=123456))
    second = converter.from_utc(REFERENCE_UTC.replace(microsecond=123457))
    assert elapsed_seconds(getattr(first, scale), getattr(second, scale)) == pytest.approx(
        0.000001, rel=0, abs=3e-11,
    )
    assert first.requested_utc.microsecond == 123456


def test_tai_and_tt_offsets_at_reference():
    result = select_astronomy_time_converter().from_utc(REFERENCE_UTC)
    assert elapsed_seconds(result.utc, result.tai) == pytest.approx(32, abs=1e-10)
    assert elapsed_seconds(result.tai, result.tt) == pytest.approx(32.184, abs=1e-10)


def test_leap_second_day_and_elapsed_atomic_time():
    converter = select_astronomy_time_converter()
    before = converter.from_utc(datetime(2016, 12, 31, 23, 59, 59, tzinfo=UTC))
    after = converter.from_utc(datetime(2017, 1, 1, tzinfo=UTC))
    assert elapsed_seconds(before.tai, after.tai) == pytest.approx(2, abs=2e-10)
    assert elapsed_seconds(before.tt, after.tt) == pytest.approx(2, abs=2e-10)
    # UTC quasi-JD uses the actual civil-day length, not a uniform SI-day interval.
    assert before.utc.part2 == pytest.approx(86399 / 86401, rel=0, abs=1e-15)
    assert after.utc.part1 == 2457754.5 and after.utc.part2 == 0
    assert not before.provisional and not after.provisional


@pytest.mark.parametrize("date", [
    datetime(1800, 1, 1, tzinfo=UTC),
    datetime(1965, 1, 1, tzinfo=UTC),
    datetime(2017, 1, 1, microsecond=1, tzinfo=UTC),
    datetime(2026, 9, 22, tzinfo=UTC),
    datetime(2050, 12, 31, tzinfo=UTC),
])
def test_outside_documented_table_span_is_provisional(date):
    result = select_astronomy_time_converter().from_utc(date)
    assert result.provisional and result.warnings
    assert "provisional" in " ".join(result.warnings)
    assert "expiry not supplied" in result.leap_second_source


def test_cold_conversion_never_uses_network(monkeypatch):
    import skyfield.iokit
    def blocked(*args, **kwargs):
        raise AssertionError("Unexpected network/time-data download")
    time_module._builtin_time_data.cache_clear()
    with monkeypatch.context() as patch:
        patch.setattr(socket, "create_connection", blocked)
        patch.setattr(socket.socket, "connect", blocked)
        patch.setattr(skyfield.iokit, "download", blocked)
        patch.setattr(skyfield.iokit.Loader, "open", blocked)
        converted = select_astronomy_time_converter().from_utc(REFERENCE_UTC)
        assert converted.offline
    time_module._builtin_time_data.cache_clear()


@pytest.mark.parametrize("values", [
    (float("nan"), 0, "tt"), (0, float("inf"), "tai"), (0, 0, "ut1"),
])
def test_invalid_julian_parts_rejected(values):
    with pytest.raises(ValueError):
        JulianDateParts(*values)


def test_metadata_is_additive_and_approximate_positions_are_exactly_unchanged():
    provider = ApproximateEphemerisProvider()
    original = provider.get_snapshot(REFERENCE_UTC)
    result = SimulationStateService(provider).state_at(REFERENCE_UTC)
    metadata = result.time_scales
    assert metadata.status == "available"
    assert metadata.requested_utc == REFERENCE_UTC
    assert metadata.julian_date_unit == "day"
    assert metadata.julian_dates.tdb.scale == "tdb"
    assert not metadata.provisional
    assert result.computational_timescale == COMPUTATIONAL_TIMESCALE
    assert result.time_standard == COMPUTATIONAL_TIMESCALE
    assert "JD(UTC)" in result.computational_timescale
    assert result.julian_date_tt is None and result.julian_date_tdb is None
    assert result.julian_date_utc == original.julian_date_utc
    for body in result.objects:
        vector = body.state_vector.position_km
        assert (vector.x_km, vector.y_km, vector.z_km) == original.states[body.object_id].position_km
        assert body.state_vector.velocity_km_s is None
        assert body.data_quality.label == original.badge_label
    assert result.provider_id == original.provider_id
    assert result.limitations == list(original.known_limitations)


def test_injected_converter_replaces_selection():
    expected = select_astronomy_time_converter().from_utc(REFERENCE_UTC)
    class FakeConverter:
        def from_utc(self, requested_utc):
            assert requested_utc == REFERENCE_UTC
            return replace(expected, converter_id="injected-test-converter")
    result = SimulationStateService(ApproximateEphemerisProvider(), FakeConverter()).state_at(REFERENCE_UTC)
    assert result.time_scales.converter_id == "injected-test-converter"


@pytest.mark.parametrize("failure_stage", ["conversion", "selection", "serialization"])
def test_conversion_failure_preserves_simulation_and_sanitizes_metadata(monkeypatch, caplog, failure_stage):
    detail = r"C:\private\secret-table.dat internal failure"
    class BrokenConverter:
        def from_utc(self, requested):
            if failure_stage == "serialization":
                return None
            raise RuntimeError(detail)
    def selected():
        if failure_stage == "selection":
            raise RuntimeError(detail)
        return BrokenConverter()
    monkeypatch.setattr(service_module, "select_astronomy_time_converter", selected)
    with caplog.at_level(logging.ERROR):
        response = SimulationStateService(ApproximateEphemerisProvider()).state_at(REFERENCE_UTC)
    assert response.time_scales.model_dump() == {
        "status": "unavailable", "warnings": ["time-scale conversion unavailable"],
    }
    public_json = response.model_dump_json()
    assert "secret-table" not in public_json and "Traceback" not in public_json
    assert response.provider_id == "nasa-jpl-approximate-offline"
    assert len(response.objects) == 9
    assert "conversion failed" in caplog.text
    if failure_stage != "serialization":
        assert detail in caplog.text


def test_legacy_bridge_uses_the_same_selected_converter(monkeypatch):
    calls = []
    converter = select_astronomy_time_converter()
    class RecordingConverter:
        def from_utc(self, requested):
            calls.append(requested)
            return converter.from_utc(requested)
    from app.services import time_scales
    monkeypatch.setattr(time_scales, "select_astronomy_time_converter", lambda: RecordingConverter())
    legacy = utc_to_tdb_epoch(REFERENCE_UTC)
    expected = converter.from_utc(REFERENCE_UTC)
    assert calls == [REFERENCE_UTC]
    assert legacy.julian_date_tdb == expected.tdb.value
    assert legacy.skyfield_time.whole == expected.tt.part1
    assert legacy.skyfield_time.tt_fraction == expected.tt.part2


def test_real_http_route_serializes_additive_time_metadata(monkeypatch):
    from app.main import app, get_ephemeris_provider
    from test_public_pilot import request
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_ephemeris_provider] = lambda: ApproximateEphemerisProvider()
    try:
        status, headers, body = request(
            app, "/api/simulation/state", query=b"at_utc=2004-06-11T19%3A32%3A00Z",
        )
        result = json.loads(body)
        assert status == 200
        assert result["time_scales"]["requested_utc"] == "2004-06-11T19:32:00Z"
        assert result["time_scales"]["julian_dates"]["tdb"]["scale"] == "tdb"
        assert result["computational_timescale"] == COMPUTATIONAL_TIMESCALE
        assert result["julian_date_tdb"] is None

        def broken_selection():
            raise RuntimeError("private diagnostic")
        monkeypatch.setattr(service_module, "select_astronomy_time_converter", broken_selection)
        status, _, body = request(
            app, "/api/simulation/state", query=b"at_utc=2004-06-11T19%3A32%3A00Z",
        )
        failed_metadata = json.loads(body)
        assert status == 200
        assert failed_metadata["time_scales"]["status"] == "unavailable"
        assert failed_metadata["objects"] == result["objects"]
        assert b"private diagnostic" not in body
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_module_import_and_public_startup_are_offline(tmp_path):
    script = """
import asyncio
import socket
def deny(*args, **kwargs):
    raise AssertionError("unexpected network")
original_connect = socket.socket.connect
def no_remote(self, address):
    # Windows asyncio may use a loopback socketpair for its own wakeup channel.
    if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
        return original_connect(self, address)
    return deny()
socket.socket.connect = no_remote
socket.create_connection = deny
import app.main as main
from app.services.astronomy_time import select_astronomy_time_converter
from app.services.approximate_ephemeris_provider import ApproximateEphemerisProvider
from datetime import datetime, timezone
async def check():
    async with main.lifespan(main.app):
        response = main.get_simulation_state("2004-06-11T19:32:00Z", ApproximateEphemerisProvider())
        assert response.time_scales.status == "available"
        assert response.time_scales.offline
asyncio.run(check())
print("offline startup and conversion passed")
"""
    environment = {
        **os.environ, "SSV_PUBLIC_MODE": "1",
        "SOL_SYSTEM_VIEWER_DB_PATH": str(tmp_path / "offline.sqlite3"),
        "PYTHONPATH": str(Path(__file__).resolve().parents[1]),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    process = subprocess.run(
        [sys.executable, "-c", script], env=environment,
        cwd=Path(__file__).resolve().parents[2], capture_output=True, text=True, timeout=30,
    )
    assert process.returncode == 0, process.stderr
    assert "offline startup and conversion passed" in process.stdout
