import hashlib
import json
import math
from pathlib import Path

import pytest

from app.desktop_reference_data import ASSET_PATH, ASSET_SHA256, load_reference
from app.models import SyncStatus

ROOT = Path(__file__).resolve().parents[2]


def test_public_reference_is_bounded_identified_and_not_a_sync():
    path = ROOT / "public/assets" / ASSET_PATH
    assert path.stat().st_size < 32768
    assert hashlib.sha256(path.read_bytes()).hexdigest() == ASSET_SHA256
    data = load_reference()
    moon = data.moon
    assert moon.object_id == "moon"
    assert moon.state_vector.kernel_target.target_naif_id == 301
    assert moon.reference_parent.state_vector.kernel_target.target_naif_id == 399
    assert moon.state_vector.epoch_utc == moon.reference_parent.state_vector.epoch_utc
    assert moon.state_vector.epoch_utc.year == 2024
    assert data.provenance["kernel_retrieved_at_utc"] is None
    assert data.provenance["evaluation_tdb"]["scale"] == "tdb"
    assert "not current" in moon.source.name
    assert "No remote sync has occurred" in moon.source.notes
    assert "barycenter" in moon.source.notes


@pytest.mark.parametrize("damage", ["epoch", "frame", "origin", "units", "target", "parent_target", "source", "nan", "timescale", "unknown_field"])
def test_reference_metadata_cannot_silently_mix_scientific_states(tmp_path, damage):
    data = json.loads((ROOT / "public/assets" / ASSET_PATH).read_text())
    moon = data["moon"]
    parent = moon["reference_parent"]["state_vector"]
    if damage == "epoch":
        parent["epoch_utc"] = "2025-01-01T00:00:00Z"
    elif damage == "frame":
        parent["reference_frame"] = "another frame"
    elif damage == "origin":
        parent["origin_body"] = "another origin"
    elif damage == "units":
        parent["units"]["distance"] = "astronomical unit"
    elif damage == "target":
        moon["state_vector"]["kernel_target"]["target_naif_id"] = 3
    elif damage == "parent_target":
        parent["kernel_target"]["target_naif_id"] = 3
    elif damage == "source":
        moon["source"]["source_id"] = "pretend-current"
    elif damage == "nan":
        moon["state_vector"]["position_km"]["x_km"] = float("nan")
    elif damage == "timescale":
        data["provenance"]["evaluation_tdb"] = None
    else:
        data["unexpected"] = "not part of this public asset schema"
    raw = json.dumps(data).encode()
    path = tmp_path / "reference.json"
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        load_reference(path, expected_sha256=hashlib.sha256(raw).hexdigest())


@pytest.mark.parametrize("damage", ["missing", "hash", "oversized", "json"])
def test_missing_or_corrupt_reference_fails_cleanly(tmp_path, damage):
    path = tmp_path / "reference.json"
    raw = b"broken JSON"
    if damage == "oversized":
        raw = b"x" * 32769
    elif damage == "hash":
        raw = (ROOT / "public/assets" / ASSET_PATH).read_bytes() + b" "
    if damage != "missing":
        path.write_bytes(raw)
    expected = ASSET_SHA256 if damage == "hash" else hashlib.sha256(raw).hexdigest()
    with pytest.raises((OSError, ValueError)):
        load_reference(path, expected_sha256=expected)


def test_stored_vectors_match_independent_horizons_fixture_without_kernel():
    data = load_reference()
    fixture = json.loads((ROOT / "backend/tests/fixtures/de440s_horizons_reference.json").read_text())
    states = {301: data.moon.state_vector, 399: data.moon.reference_parent.state_vector}
    # Unchanged cross-model tolerances from test_validated_de440.py: DE441 vs DE440.
    for target, state in states.items():
        record = next(row for row in fixture["records"] if row["target_naif_id"] == target)
        reference = next(row for row in record["rows"] if float(row["jd_tdb"]) == 2460676.5)
        xyz = tuple(state.position_km.model_dump().values())
        velocity = tuple(state.velocity_km_s.model_dump().values())
        assert math.dist(xyz, reference["position_km"]) < (0.05 if target == 301 else 0.001)
        assert math.dist(velocity, reference["velocity_km_s"]) < (1e-7 if target == 301 else 2e-9)


def test_runtime_reference_cannot_erase_or_become_a_synced_cache(tmp_path):
    from app.database import Database
    from app.repository import EphemerisRepository
    from app.models import ObjectType
    moon = load_reference().moon
    # A normal body is retained if someone accidentally attempts to persist the
    # runtime-only display object. The guard executes before any DELETE.
    original = moon.model_copy(update={"object_id":"fixture", "object_type":ObjectType.moon, "reference_parent":None})
    database = Database(tmp_path / "science.sqlite3")
    database.initialize()
    repository = EphemerisRepository(database)
    repository.replace_snapshot([original], SyncStatus(status="idle"))
    before = repository.fetch_object("fixture").model_dump(mode="json")
    with pytest.raises(ValueError, match="Runtime-only"):
        repository.replace_snapshot([moon], SyncStatus(status="idle"))
    assert repository.fetch_object("fixture").model_dump(mode="json") == before
    assert repository.fetch_object("moon") is None


def test_new_reference_loader_does_not_change_default_provider():
    from app.services.provider_selection import ProviderConfiguration, select_ephemeris_provider
    from datetime import datetime, timezone
    provider = select_ephemeris_provider(configuration=ProviderConfiguration())
    epoch = datetime(2026, 1, 1, tzinfo=timezone.utc)
    before = provider.get_snapshot(epoch)
    load_reference()
    after = provider.get_snapshot(epoch)
    assert provider.mode == "approximate"
    assert "moon" not in after.states
    assert dict(after.states) == dict(before.states)

