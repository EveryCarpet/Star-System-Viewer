import csv
from datetime import timedelta
import io
import json
from types import SimpleNamespace

import pytest

from app.database import Database
from app.desktop_runtime import OfflineCatalog
from app.models import SatelliteLayerResponse
from app.services.desktop_satellites import CsvSatelliteCache, DesktopSatelliteService, parse_group
from app.services.public_catalog_provider import PublicDownload, PublicSourceError, csv_group_url
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.public_catalog_service import initialize_satrec, propagate_satrec
from test_desktop import catalog_fixture, request
from test_legacy_satellite_cache import Clock
from test_public_catalog import OMM


def payload(*rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(OMM))
    writer.writeheader()
    writer.writerows(rows or [OMM])
    return output.getvalue().encode()


class Provider:
    def __init__(self):
        self.calls = []
        self.content = payload()
        self.failure = None

    def fetch_csv_group(self, group):
        self.calls.append(group)
        if self.failure:
            raise self.failure
        return PublicDownload(self.content, csv_group_url(group), None)


@pytest.fixture
def setup(tmp_path):
    database = Database(tmp_path / "catalog.sqlite3")
    database.initialize()
    repository = PublicCatalogRepository(database)
    repository.initialize()
    clock, provider = Clock(), Provider()
    cache = CsvSatelliteCache(repository, provider, clock.now, clock.sleep)
    return repository, clock, provider, cache, DesktopSatelliteService(cache)


def test_csv_and_full_catalog_id_never_round_trip_through_tle():
    rows = parse_group(payload({**OMM, "NORAD_CAT_ID":"100001234567", "OBJECT_NAME":"TEST PUBLIC RECORD"}))
    assert rows[0].norad_id == "100001234567"
    assert initialize_satrec(rows[0]).sgp4_tsince(0)[0] == 0
    with pytest.raises(ValueError):
        csv_group_url("untrusted?FORMAT=TLE")


@pytest.mark.parametrize("content", [b"", b"<html>error</html>", b"OBJECT_NAME,OBJECT_NAME\na,b\n",
    payload(OMM, OMM), payload({**OMM,"MEAN_MOTION":0}), payload({**OMM,"ECCENTRICITY":"nan"}),
    payload({**OMM,"REF_FRAME":"ICRF"}) if "REF_FRAME" in OMM else b"bad headers"])
def test_bad_csv_cannot_become_a_source_snapshot(content):
    with pytest.raises(ValueError):
        parse_group(content)


def test_persistent_cache_avoids_requests_for_positions_tracks_and_restart(setup):
    repo, clock, provider, cache, service = setup
    first = service.satellites(groups=("stations",))
    tracks = service.tracks(groups=("stations",), samples=12)
    assert provider.calls == ["stations"]
    assert len(tracks.tracks[0].points) == 13
    state = first.satellites[0]
    expected, _ = propagate_satrec(initialize_satrec(parse_group(payload())[0]), clock.now())
    assert list(state.position_km.model_dump().values()) == pytest.approx(expected)
    assert state.catalog_id == "5" and state.tle_line_1 is None
    assert state.source_epoch_utc is not None and state.last_ingested_at_utc is not None
    assert state.source_updated_at_utc is None and state.origin_body == "earth"
    restarted = DesktopSatelliteService(CsvSatelliteCache(repo, provider, clock.now, clock.sleep))
    restarted.satellites(groups=("stations",))
    assert provider.calls == ["stations"]
    clock.value += timedelta(hours=2)
    restarted.satellites(groups=("stations",))
    assert provider.calls == ["stations", "stations"]


def test_two_second_pacing_and_shared_stop_prevent_retry_storm(setup):
    repo, clock, provider, cache, service = setup
    service.satellites(groups=("stations","science"))
    assert provider.calls == ["stations","science"] and clock.sleeps == [2]
    clock.value += timedelta(hours=2)
    provider.failure = PublicSourceError(403)
    result = service.satellites(groups=("stations","science"))
    assert len(result.satellites) == 1 and result.warnings
    assert repo.refresh_status()["state"] == "stopped"
    count = len(provider.calls)
    service.satellites(groups=("stations","science"))
    assert len(provider.calls) == count


def test_first_failure_stops_before_other_group_or_repeat_request(setup):
    repo, clock, provider, cache, service = setup
    provider.failure = PublicSourceError(404)
    assert service.satellites().satellites == []
    assert provider.calls == ["stations"]
    assert service.satellites().warnings
    assert provider.calls == ["stations"]
    assert repo.refresh_status()["http_status"] == 404


def test_old_elements_do_not_get_fabricated_positions(setup):
    repo, clock, provider, cache, service = setup
    clock.value += timedelta(days=8)
    result = service.satellites(groups=("stations",))
    assert result.satellites == [] and "seven-day" in result.warnings[0]
    assert service.tracks(groups=("stations",)).tracks == []


def test_desktop_route_is_injected_and_public_write_restrictions_are_unchanged(tmp_path):
    catalog = catalog_fixture(tmp_path)
    calls = []
    def satellites(**kwargs):
        calls.append(kwargs)
        return SatelliteLayerResponse(generated_at_utc=__import__("datetime").datetime.now(__import__("datetime").timezone.utc), satellites=[])
    catalog.satellite_service = SimpleNamespace(satellites=satellites)
    assert request(catalog, "/api/satellites")[0] == 200
    assert calls[0]["limit"] == 144
    config = json.loads(request(catalog, "/api/app-config")[2])
    assert config["public_mode"] is True and config["satellite_layer_format"] == "csv_omm"
    assert config["satellite_overlay_enabled"] is True


def test_interrupted_csv_claim_remains_stopped_across_restart(setup):
    repo, clock, provider, cache, service = setup
    assert repo.claim_download("gp:csv-group:stations", clock.now(), timedelta(hours=2))
    repo.initialize()
    result = service.satellites(groups=("stations",))
    assert result.satellites == [] and result.warnings
    assert provider.calls == []
