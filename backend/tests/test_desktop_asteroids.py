import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3

import pytest

from app.desktop_asteroid_data import ASSET_PATH, ASSET_SHA256, load_asteroids
from app.models import SyncStatus
from app.services.horizons_ephemeris import BODY_DEFINITIONS, HORIZONS_REFERENCE_FRAME, SMALL_BODY_OBJECT_IDS
from test_desktop import catalog_fixture, request

ROOT = Path(__file__).resolve().parents[2]


def test_public_asteroid_references_are_real_named_bounded_and_not_current():
    path = ROOT / "public/assets" / ASSET_PATH
    assert path.stat().st_size < 131072
    assert hashlib.sha256(path.read_bytes()).hexdigest() == ASSET_SHA256
    data = load_asteroids()
    assert {body.object_id for body in data.objects} == SMALL_BODY_OBJECT_IDS
    for body in data.objects:
        assert body.reference_only and body.reference_parent is None
        assert body.state_vector.epoch_utc.isoformat() == "2026-08-03T19:18:11+00:00"
        assert body.state_vector.units.distance == "kilometer"
        assert body.source.provider_url == "https://ssd.jpl.nasa.gov/api/horizons.api"
        assert "not current" in body.data_quality.label
    assert data.provenance["original_retrieval_at_utc"] is None


@pytest.mark.parametrize("damage", ["missing", "hash", "oversized"])
def test_bad_public_reference_fails_closed(tmp_path, damage):
    path = tmp_path / "reference.json"
    if damage == "hash":
        path.write_bytes((ROOT / "public/assets" / ASSET_PATH).read_bytes() + b" ")
    elif damage == "oversized":
        path.write_bytes(b"x" * 131073)
    with pytest.raises((OSError, ValueError)):
        load_asteroids(path)


def test_missing_asteroid_asset_preserves_planets_and_moon(tmp_path, monkeypatch):
    def missing():
        raise OSError("missing")
    monkeypatch.setattr("app.desktop_asteroid_data.load_asteroids", missing)
    catalog = catalog_fixture(tmp_path)
    assert len(json.loads(request(catalog,"/api/objects")[2])["objects"]) == 10
    config = json.loads(request(catalog,"/api/app-config")[2])
    assert config["desktop_asteroids"]["status"] == "unavailable"
    assert not catalog.main.repository.has_snapshot()


def test_reference_objects_cannot_replace_a_synced_cache(tmp_path):
    catalog = catalog_fixture(tmp_path)
    with pytest.raises(ValueError, match="Runtime-only"):
        catalog.main.repository.replace_snapshot(load_asteroids().objects, SyncStatus(status="idle"))
    assert not catalog.main.repository.has_snapshot()


def test_export_only_reads_allowlisted_numeric_public_fields(tmp_path):
    spec = importlib.util.spec_from_file_location("prepare_asteroids", ROOT / "scripts/prepare-asteroid-references.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = tmp_path / "fixture.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE object_records(object_id TEXT, source_id TEXT, name TEXT, notes TEXT);
            CREATE TABLE state_vectors(object_id TEXT,epoch_utc TEXT,reference_frame TEXT,origin_body TEXT,
                position_x_km REAL,position_y_km REAL,position_z_km REAL,
                velocity_x_km_s REAL,velocity_y_km_s REAL,velocity_z_km_s REAL,
                distance_from_sun_km REAL,distance_from_earth_km REAL);
            """)
        for object_id in [*SMALL_BODY_OBJECT_IDS, "private-object"]:
            connection.execute("INSERT INTO object_records VALUES (?,?,?,?)",
                (object_id,"jpl-horizons-vectors","PRIVATE NAME","SECRET PRIVATE NOTES"))
            connection.execute("INSERT INTO state_vectors VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (object_id,"2026-08-03T19:18:11+00:00",HORIZONS_REFERENCE_FRAME,"sun",1,2,3,4,5,6,7,8))
    before = path.read_bytes()
    exported = module.build_reference(path)
    raw = json.dumps(exported)
    assert "PRIVATE" not in raw and "private-object" not in raw
    assert str(path) not in raw
    assert len(exported["objects"]) == 18
    assert path.read_bytes() == before
