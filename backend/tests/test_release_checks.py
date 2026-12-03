from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import sqlite3

import pytest

from app.backup_verification import inspect_backup
from app.database import Database
from app.pilot_ops import backup_database, restore_database
from app.release_checks import DEFAULT_ASSETS, asset_references, check_release_assets
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.jpl_request_store import JplRequestError, JplRequestStore


@pytest.fixture
def assets(tmp_path):
    target = tmp_path / "assets"
    # Copy only the validated runtime graph, not raw assets, local notes or caches.
    for relative in check_release_assets()["assets"]:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DEFAULT_ASSETS / relative, destination)
    return target


def test_complete_assets_and_no_runtime_authoring_dictionary():
    result = check_release_assets()
    assert result["status"] == "passed"
    assert set(result["locales"]) == {"ar", "zh", "fr", "ru", "es"}
    assert all(item["messages"] > 500 for item in result["locales"].values())
    assert "js/ui-messages.mjs" not in result["assets"]
    assert result["lunar_features"] > 0


def test_exact_runtime_package_passes_strict_check(assets):
    assert check_release_assets(assets, strict_package=True)["strict_package"] is True


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_public_reference_must_be_present_and_hash_verified_at_build_time(assets, damage):
    from app.desktop_reference_data import ASSET_PATH
    path = assets / ASSET_PATH
    if damage == "missing":
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Missing|hash"):
        check_release_assets(assets)


@pytest.mark.parametrize("relative", [
    "moon/source/raw.tif", "moon/source/labels.zip", ".env",
    "private-notes.txt", "js/ui-messages.mjs", "js/unused.mjs",
])
def test_packaged_raw_private_or_unused_files_fail_without_removing_source(assets, relative):
    path = assets / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("fixture only", encoding="utf-8")
    assert check_release_assets(assets)["status"] == "passed"
    with pytest.raises(ValueError, match="Unexpected packaged assets"):
        check_release_assets(assets, strict_package=True)
    assert path.read_text(encoding="utf-8") == "fixture only"


def test_build_check_reproduces_missing_locale_image_regression(assets):
    for path in (assets / "js/locales").glob("*.json"):
        path.unlink()
    with pytest.raises(ValueError, match="Missing"):
        check_release_assets(assets)


def test_missing_transitive_module_and_linux_case_errors_fail(assets):
    path = assets / "js/workspace-model.mjs"
    path.rename(path.with_name("WORKSPACE-model.mjs"))
    with pytest.raises(ValueError, match="cased.*workspace-model"):
        check_release_assets(assets)


@pytest.mark.parametrize("damage", ["changed_text", "missing_parameter", "empty_dictionary", "wrong_locale", "array"])
def test_broken_locale_data_fails_preflight(assets, damage):
    path = next((assets / "js/locales").glob("fr.*.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    if damage == "changed_text":
        data["messages"]["Pause"] = "changed fixture"
    elif damage == "missing_parameter":
        data["messages"]["Loading {language}..."] = "Missing parameter"
    elif damage == "empty_dictionary":
        data["messages"] = {}
    elif damage == "wrong_locale":
        data["locale"] = "es"
    else:
        data = []
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError):
        check_release_assets(assets)


def test_manifest_version_must_match_the_runtime_payload(assets):
    path = assets / "js/translation-manifest.mjs"
    manifest = path.read_text(encoding="utf-8")
    manifest = re.sub(r'version:"[a-f0-9]{16}"', 'version:"0000000000000000"', manifest, count=1)
    path.write_text(manifest, encoding="utf-8")
    with pytest.raises(ValueError, match="manifest version"):
        check_release_assets(assets)


@pytest.mark.parametrize("filename", ["moon/textures/moon_color_8k.webp", "moon/labels/moon_iau_features.geojson"])
def test_invalid_moon_release_asset_is_not_silently_accepted(assets, filename):
    (assets / filename).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Moon"):
        check_release_assets(assets)


def test_literal_dependency_resolution_is_scoped():
    assert asset_references('import "./x.mjs"; new URL("../js/locales/fr.123.json",import.meta.url);', "info/main.mjs") == {
        "info/x.mjs", "js/locales/fr.123.json",
    }
    with pytest.raises(ValueError, match="escapes"):
        asset_references('import "../../secret.mjs";', "js/main.mjs")


def test_docker_invokes_actual_copied_asset_check():
    root = Path(__file__).resolve().parents[2]
    docker = (root / "Dockerfile").read_text()
    assert docker.index("COPY public/assets") < docker.index("RUN python -m app.release_checks")
    assert "RUN python -m app.release_checks --strict-package" in docker
    assert re.search(r"FROM python:3\.12-slim@sha256:[a-f0-9]{64}", docker)
    assert "SQLITE_TMPDIR=/var/data" in docker
    rules = (root / ".dockerignore").read_text().splitlines()
    for locale in ("ar", "zh", "fr", "ru", "es"):
        assert f"!public/assets/js/locales/{locale}.*.json" in rules
    assert rules[1] == "**"
    assert not any(rule.startswith("!") and rule.endswith("/") for rule in rules)
    assert "!backend/app/**/*.py" in rules
    assert "public/assets/moon/source/**" in rules
    for forbidden in ("**/*.bsp", "**/*.sqlite3", "**/.env*", "**/node_modules/**"):
        assert forbidden in rules


@pytest.fixture
def science_db(tmp_path):
    path = tmp_path / "science.sqlite3"
    database = Database(path)
    database.initialize()
    with database.connect() as connection:
        connection.execute("INSERT INTO source_records VALUES ('fixture','Fixture','test','https://example.invalid','test','approximate','test','Fixture only')")
        connection.execute("INSERT INTO object_records VALUES ('earth','earth','Earth','planet',6371,'#00f','fixture',1)")
        connection.execute("""INSERT INTO state_vectors VALUES
            ('earth','2026-01-01T00:00:00Z','fixture frame','fixture origin',1,2,3,NULL,NULL,NULL,3.74,0,'2026-01-02T00:00:00Z')""")
        connection.execute("CREATE TABLE usage_daily (utc_day TEXT, event TEXT, count INTEGER)")
        connection.execute("INSERT INTO usage_daily VALUES ('2026-01-01','viewer_open',3)")
    return path


def test_read_only_verification_and_restore_preserve_science(science_db, tmp_path):
    before_bytes = science_db.read_bytes()
    before = inspect_backup(science_db)
    backup = tmp_path / "backup.sqlite3"
    backup_database(science_db, backup, public_copy=True)
    public_copy = inspect_backup(backup)
    assert before["science_sha256"] == public_copy["science_sha256"]
    assert before["usage_rows"] == 1 and public_copy["usage_rows"] == 0
    destination = tmp_path / "restored.sqlite3"
    result = restore_database(backup, destination)
    assert result["science_records_match"] and not result["service_configuration_changed"]
    assert result["restored"]["cached_epoch_min_utc"] == before["cached_epoch_min_utc"]
    assert result["restored"]["science_sha256"] == before["science_sha256"]
    assert not result["restored"]["private_browser_places_included"]
    assert science_db.read_bytes() == before_bytes
    # Connections must really be closed, not just committed, especially on Windows.
    destination.rename(tmp_path / "closed.sqlite3")


def test_restore_refuses_existing_or_same_destination(science_db, tmp_path):
    existing = tmp_path / "existing.sqlite3"
    existing.write_bytes(b"keep this data")
    with pytest.raises(FileExistsError):
        restore_database(science_db, existing)
    assert existing.read_bytes() == b"keep this data"
    with pytest.raises(ValueError, match="differ"):
        restore_database(science_db, science_db)


def test_missing_or_corrupt_backup_does_not_create_a_database(tmp_path):
    missing = tmp_path / "missing.sqlite3"
    destination = tmp_path / "restore.sqlite3"
    with pytest.raises(FileNotFoundError):
        restore_database(missing, destination)
    assert not missing.exists() and not destination.exists()
    corrupt = tmp_path / "corrupt.sqlite3"
    corrupt.write_bytes(b"not sqlite")
    with pytest.raises(sqlite3.DatabaseError):
        restore_database(corrupt, destination)
    assert not destination.exists()


def test_structurally_valid_but_incomplete_cache_is_rejected(science_db):
    with closing(sqlite3.connect(science_db)) as connection:
        connection.execute("DELETE FROM state_vectors")
        connection.commit()
    with pytest.raises(ValueError, match="missing"):
        inspect_backup(science_db)


def test_fingerprint_detects_changed_vector_source_and_epoch(science_db):
    original = inspect_backup(science_db)
    with closing(sqlite3.connect(science_db)) as connection:
        connection.execute("UPDATE state_vectors SET position_x_km=20,epoch_utc='2026-02-01T00:00:00Z'")
        connection.execute("UPDATE source_records SET notes='changed source fixture'")
        connection.commit()
    assert inspect_backup(science_db)["science_sha256"] != original["science_sha256"]


def test_refresh_stop_is_preserved_and_fingerprinted_by_backup_restore(science_db, tmp_path):
    repo = PublicCatalogRepository(Database(science_db))
    repo.initialize()
    before = inspect_backup(science_db)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    attempt = repo.claim_download("satcat", now, timedelta(hours=12))
    repo.record_failure("satcat", attempt, now, "Source returned HTTP 503.", "http_status", 503)
    stopped = inspect_backup(science_db)
    assert before["science_sha256"] != stopped["science_sha256"]
    destination = tmp_path / "stopped-copy.sqlite3"
    result = restore_database(science_db, destination)
    assert result["science_records_match"]
    restored = PublicCatalogRepository(Database(destination))
    restored.initialize()
    assert restored.refresh_status() == repo.refresh_status()
    assert restored.claim_download("gp:5", now + timedelta(days=30), timedelta(hours=2)) is None
    original_download = restored.download_status("satcat")
    restored.resume_refresh(attempt, now)
    assert restored.download_status("satcat") == original_download
    # Guard-only changes must affect the fingerprint, not just download errors.
    assert inspect_backup(destination)["science_sha256"] != stopped["science_sha256"]


def test_jpl_cache_and_stop_roundtrip_without_losing_original_payload(science_db, tmp_path):
    store = JplRequestStore(Database(science_db))
    store.initialize()
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    attempt, _ = store.claim("horizons", now)
    raw = b'{"fixture":"exact bytes"}'
    store.succeed(attempt, "fixture-key", "horizons", "1.3", raw, now)
    attempt, _ = store.claim("sbdb", now + timedelta(seconds=2))
    store.fail(attempt, JplRequestError("http_status", "Fixture failure", 503), now)
    before = inspect_backup(science_db)
    target = tmp_path / "jpl-restored.sqlite3"
    assert restore_database(science_db, target)["science_records_match"]
    copy = JplRequestStore(Database(target))
    copy.initialize()
    assert copy.status() == store.status()
    assert copy.cached("fixture-key", now) == raw
    copy.resume(attempt, now)
    assert inspect_backup(target)["science_sha256"] != before["science_sha256"]
    # Resume changes only guard metadata; original response bytes stay unchanged.
    assert copy.cached("fixture-key", now) == raw


def test_catalog_update_check_is_backed_up_restored_and_fingerprinted(science_db, tmp_path):
    from app.services.public_catalog_service import PublicCatalogService
    from test_catalog_update_checks import StableProvider
    from test_public_catalog import EPOCH

    repo = PublicCatalogRepository(Database(science_db))
    repo.initialize()
    source = StableProvider()
    service = PublicCatalogService(repo, source, source, lambda: EPOCH)
    service.sync_catalog()
    before = inspect_backup(science_db)
    backup = tmp_path / "update-check-backup.sqlite3"
    backup_database(science_db, backup, public_copy=True)
    destination = tmp_path / "update-check-restored.sqlite3"
    assert restore_database(backup, destination)["science_records_match"]
    restored = PublicCatalogRepository(Database(destination))
    restored.initialize()
    assert restored.catalog_update_status() == repo.catalog_update_status()
    assert restored.download_status("satcat") == repo.download_status("satcat")
    assert inspect_backup(destination)["science_sha256"] == before["science_sha256"]
    # Change only the check record: it must participate in the logical fingerprint.
    with restored.database.connect() as connection:
        connection.execute("UPDATE public_catalog_update_check SET checked_at_utc='2000-06-28T00:00:00Z'")
    assert inspect_backup(destination)["science_sha256"] != before["science_sha256"]


def test_legacy_groups_and_failure_guard_roundtrip_in_backup(science_db, tmp_path):
    from app.services.legacy_satellite_cache import LegacySatelliteCache, TLE_CACHE_TTL
    from test_legacy_satellite_cache import Clock, GroupProvider, TLE

    repo = PublicCatalogRepository(Database(science_db))
    repo.initialize()
    clock, source = Clock(), GroupProvider()
    cache = LegacySatelliteCache(repo, source, clock.now, clock.sleep)
    cache.get_group("stations")
    clock.value += TLE_CACHE_TTL
    source.failure = OSError("fixture offline")
    with pytest.raises(RuntimeError):
        cache.get_group("stations")
    before = inspect_backup(science_db)
    backup = tmp_path / "legacy-backup.sqlite3"
    backup_database(science_db, backup, public_copy=True)
    destination = tmp_path / "legacy-restored.sqlite3"
    assert restore_database(backup, destination)["science_records_match"]
    restored = PublicCatalogRepository(Database(destination))
    restored.initialize()
    assert restored.get_tle_group("stations") == repo.get_tle_group("stations")
    assert restored.get_tle_group("stations")["content"] == TLE
    assert restored.refresh_status() == repo.refresh_status()
    assert restored.legacy_group_status() == repo.legacy_group_status()
    with pytest.raises(RuntimeError):
        LegacySatelliteCache(restored, source, clock.now, clock.sleep).get_group("stations")
    assert source.group_calls == ["stations", "stations"]
    with restored.database.connect() as connection:
        connection.execute("UPDATE legacy_satellite_groups SET content=?", (b"changed fixture",))
    assert inspect_backup(destination)["science_sha256"] != before["science_sha256"]
