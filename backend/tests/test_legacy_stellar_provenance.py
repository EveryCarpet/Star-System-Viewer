from datetime import datetime, timezone

import pytest

from app.database import Database
from app.models import SourceTier, SyncStatus
from app.repository import EphemerisRepository
from app.services import horizons_ephemeris as horizons
from app.services.legacy_stellar_provenance import RECORDS, SOURCE_ID, disclose_legacy_placement


@pytest.fixture
def objects(monkeypatch):
    # Synthetic vectors prevent every external request; fixed illustrations remain untouched.
    monkeypatch.setattr(horizons.JplHorizonsEphemerisProvider, "_fetch_vector",
                        lambda self, command, epoch: horizons.HorizonsVector(epoch, (1., 2., 3.), (0., 0., 0.)))
    return horizons.JplHorizonsEphemerisProvider(None).fetch_objects()


@pytest.mark.parametrize("body_id", list(RECORDS))
def test_six_legacy_records_are_explicit_without_changing_positions(objects, body_id):
    obj = next(obj for obj in objects if obj.object_id == body_id)
    original = next(body for body in horizons.FIXED_CATALOG_OBJECTS if body.object_id == body_id)
    assert tuple(obj.state_vector.position_km.model_dump().values()) == original.position_km
    assert obj.state_vector.velocity_km_s is None
    assert obj.source.tier == SourceTier.lower_precision
    assert "epoch unknown" in obj.data_quality.label
    provenance = obj.catalog_placement
    assert provenance.coordinate_epoch_utc is None
    assert provenance.original_retrieved_at_utc is None
    assert not provenance.source_record_recovered
    assert not provenance.proper_motion_applied and not provenance.orbital_phase_known
    assert "Snapshot timestamp" in provenance.compatibility_epoch_role
    assert provenance.target_kind == RECORDS[body_id][0]
    assert obj.model_dump(mode="json")["catalog_placement"]["coordinate_epoch_utc"] is None


def test_system_marker_and_planet_offsets_do_not_claim_physical_ephemerides(objects):
    by_id = {obj.object_id: obj for obj in objects}
    assert "not a physical star" in by_id["alpha_centauri_system"].catalog_placement.method
    for body_id in ("proxima_centauri_b", "proxima_centauri_d"):
        assert "not a measured location" in by_id[body_id].catalog_placement.method
        assert "confirmation-status" in by_id[body_id].catalog_placement.method
    assert by_id["earth"].catalog_placement is None
    assert by_id["earth"].source.source_id != SOURCE_ID


def test_old_cache_gets_disclosure_without_migration_or_resync(tmp_path, objects):
    db = Database(tmp_path / "synthetic.sqlite3")
    db.initialize()
    repo = EphemerisRepository(db)
    legacy = [obj.model_copy(update={"catalog_placement": None,
               "source": obj.source.model_copy(update={"notes": "Old retained claim", "tier": SourceTier.derived})})
              for obj in objects if obj.object_id in RECORDS]
    repo.replace_snapshot(legacy, SyncStatus(status="success", object_count=6, source_count=1))
    first = repo.fetch_objects()
    assert len(first) == 6
    for before, after in zip(legacy, first):
        assert after.catalog_placement is not None
        assert after.state_vector == before.state_vector
        assert after.last_synced_at_utc == before.last_synced_at_utc
        assert repo.fetch_object(after.object_id) == after
    with db.connect() as connection:
        row = connection.execute("SELECT notes FROM source_records WHERE source_id=?", (SOURCE_ID,)).fetchone()
        assert row["notes"] == "Old retained claim"


def test_future_genuine_provider_is_never_downgraded(objects):
    legacy = next(obj for obj in objects if obj.object_id == "proxima_centauri")
    future = legacy.model_copy(update={"catalog_placement": None,
        "source": legacy.source.model_copy(update={"source_id": "synthetic-future-provider", "tier": SourceTier.authoritative})})
    assert disclose_legacy_placement(future) is future


def test_clock_does_not_turn_unknown_catalog_epoch_into_a_measurement(objects):
    obj = next(obj for obj in objects if obj.object_id == "proxima_centauri_b")
    for year in (1900, 2026, 2049):
        changed = obj.model_copy(update={"state_vector": obj.state_vector.model_copy(
            update={"epoch_utc": datetime(year, 1, 1, tzinfo=timezone.utc)})})
        result = disclose_legacy_placement(changed)
        assert result.catalog_placement.coordinate_epoch_utc is None
        assert result.state_vector.position_km == obj.state_vector.position_km
