from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app.database import Database
from app.public_catalog_api import create_public_catalog_router
from app.services.public_catalog_provider import (
    CatalogRevision, EarthMeanElements, PublicDownload, catalog_id, parse_catalog, parse_elements,
)
from app.services.public_catalog_repository import PublicCatalogRepository
from app.services.public_catalog_service import PublicCatalogService, initialize_satrec, propagate_satrec

# Vallado SGP4 verification satellite 00005, also shipped by python-sgp4 (MIT).
# https://celestrak.org/publications/AIAA/2006-6753/
EPOCH = datetime(2000, 6, 27, 18, 50, 19, 733568, tzinfo=timezone.utc)
OMM = {
    "NORAD_CAT_ID": "5", "OBJECT_NAME": "VANGUARD 1", "OBJECT_ID": "1958-002B",
    "EPOCH": "2000-06-27T18:50:19.733568", "MEAN_MOTION": 10.82419157,
    "ECCENTRICITY": .1859667, "INCLINATION": 34.2682, "RA_OF_ASC_NODE": 348.7242,
    "ARG_OF_PERICENTER": 331.7664, "MEAN_ANOMALY": 19.3264, "BSTAR": 2.8098e-5,
    "MEAN_MOTION_DOT": .00000023, "MEAN_MOTION_DDOT": 0,
    "ELEMENT_SET_NO": 475, "REV_AT_EPOCH": 41366, "EPHEMERIS_TYPE": 0, "CLASSIFICATION_TYPE": "U",
}


def catalog_csv(overrides=None):
    rows = [
        {"NORAD_CAT_ID": "5", "OBJECT_NAME": "VANGUARD 1", "OBJECT_TYPE": "PAY", "OPS_STATUS_CODE": "-", "OWNER": "US"},
        {"NORAD_CAT_ID": "100001", "OBJECT_NAME": "TEST PAYLOAD", "OBJECT_TYPE": "PAY", "OPS_STATUS_CODE": "+"},
        {"NORAD_CAT_ID": "799123456", "OBJECT_NAME": "TEST ROCKET", "OBJECT_TYPE": "R/B"},
        {"NORAD_CAT_ID": "100003", "OBJECT_NAME": "TEST DEBRIS", "OBJECT_TYPE": "DEB"},
        {"NORAD_CAT_ID": "100004", "OBJECT_NAME": "TEST UNKNOWN", "OBJECT_TYPE": "UNK", "DATA_STATUS_CODE": "NEA"},
        {"NORAD_CAT_ID": "100005", "OBJECT_NAME": "TEST MOON", "OBJECT_TYPE": "PAY", "ORBIT_CENTER": "MO"},
    ]
    if overrides:
        rows[0].update(overrides)
    fields = ["NORAD_CAT_ID", "OBJECT_NAME", "OBJECT_ID", "OBJECT_TYPE", "OPS_STATUS_CODE", "OWNER",
              "ORBIT_CENTER", "ORBIT_TYPE", "DATA_STATUS_CODE", "DECAY_DATE"]
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows({"ORBIT_CENTER": "EA", "ORBIT_TYPE": "ORB", **row} for row in rows)
    return stream.getvalue().encode()


class FakePublicProvider:
    def __init__(self):
        self.catalog = catalog_csv()
        self.elements = json.dumps([OMM]).encode()
        self.catalog_calls = 0
        self.directory_calls = 0
        self.catalog_revision = EPOCH
        self.element_calls = 0
        self.fail = False

    def fetch_catalog_revision(self):
        # Existing ingestion tests model a revised file at each due refresh.
        # Dedicated update-check tests override this to exercise stable revisions.
        self.catalog_revision = EPOCH + timedelta(seconds=self.directory_calls)
        self.directory_calls += 1
        return CatalogRevision(self.catalog_revision, len(self.catalog))

    def fetch_catalog(self):
        self.catalog_calls += 1
        if self.fail:
            raise OSError("test source offline")
        return PublicDownload(self.catalog, "https://celestrak.org/pub/satcat.csv", self.catalog_revision)

    def fetch_elements(self, identifier):
        self.element_calls += 1
        if self.fail:
            raise OSError("test source offline")
        return PublicDownload(self.elements, "https://celestrak.org/NORAD/elements/gp.php?CATNR=" + identifier, None)


class PublicCatalogTests(TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = PublicCatalogRepository(Database(Path(self.directory.name) / "catalog.sqlite3"))
        self.repo.initialize()
        self.provider = FakePublicProvider()
        self.now = EPOCH
        self.service = PublicCatalogService(self.repo, self.provider, self.provider, lambda: self.now)

    def load_orbit(self):
        self.service.sync_catalog()
        self.service.sync_elements("5")

    def test_all_object_types_and_unknown_activity_are_preserved(self):
        rows = parse_catalog(catalog_csv())
        self.assertEqual({r.object_type for r in rows}, {"spacecraft", "rocket_body", "debris", "unknown"})
        self.assertEqual([r.activity for r in rows[:3]], ["inactive", "active", "not_applicable"])
        self.assertEqual(rows[-1].activity, "unknown")
        self.assertEqual(rows[2].catalog_id, "799123456")
        self.assertEqual(catalog_id("00100001"), "100001")

    def test_reference_sgp4_state_is_in_km_and_km_per_second(self):
        elements = EarthMeanElements.model_validate(OMM)
        position, velocity = propagate_satrec(initialize_satrec(elements), EPOCH)
        # 1e-5 km (1 cm) and 1e-8 km/s compare arithmetic, NOT physical GP accuracy.
        for actual, expected in zip(position, (7022.46529266, -1400.08296755, .03995155)):
            self.assertAlmostEqual(actual, expected, delta=1e-5)
        for actual, expected in zip(velocity, (1.893841015, 6.405893759, 4.534807250)):
            self.assertAlmostEqual(actual, expected, delta=1e-8)

    def test_nine_digit_id_does_not_affect_physics_or_get_truncated(self):
        large = EarthMeanElements.model_validate({**OMM, "NORAD_CAT_ID": "799123456"})
        base = EarthMeanElements.model_validate(OMM)
        self.assertEqual(large.norad_id, "799123456")
        self.assertEqual(propagate_satrec(initialize_satrec(large), EPOCH), propagate_satrec(initialize_satrec(base), EPOCH))

    def test_explicit_celestrak_defaults_and_incompatible_frames(self):
        model = parse_elements(json.dumps([OMM]).encode(), "5")
        self.assertEqual((model.center, model.frame, model.time_system, model.theory), ("EARTH", "TEME", "UTC", "SGP4"))
        self.assertEqual(model.epoch, EPOCH)
        for key, value in (("CENTER_NAME", "MOON"), ("REF_FRAME", "J2000"), ("TIME_SYSTEM", "TDB"),
                           ("MEAN_ELEMENT_THEORY", "OTHER"), ("ECCENTRICITY", float("nan")), ("NORAD_CAT_ID", "7")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                parse_elements(json.dumps([{**OMM, key: value}]).encode(), "5")

    def test_sync_cooldowns_survive_service_restart(self):
        self.load_orbit()
        restarted = PublicCatalogService(self.repo, self.provider, self.provider, lambda: self.now)
        restarted.sync_catalog()
        restarted.sync_elements("5")
        self.assertEqual((self.provider.catalog_calls, self.provider.element_calls), (1, 1))
        self.assertEqual(restarted.inspect("5", EPOCH)["availability"], "propagated")

    def test_failed_catalog_refresh_preserves_snapshot_and_throttles_retries(self):
        self.service.sync_catalog()
        self.now += timedelta(hours=13)
        self.provider.fail = True
        self.service.sync_catalog()
        self.service.sync_catalog()
        self.assertEqual(self.provider.catalog_calls, 2)
        self.assertEqual(self.repo.status()["catalog_count"], 6)
        self.assertIn("offline", self.repo.status()["catalog_download"]["error"])

    def test_bad_catalog_does_not_replace_previous_cache(self):
        self.service.sync_catalog()
        self.now += timedelta(hours=13)
        self.provider.catalog = b"<html>Upstream unavailable</html>"
        self.service.sync_catalog()
        self.assertEqual(self.repo.status()["catalog_count"], 6)
        self.assertTrue(self.repo.status()["catalog_download"]["error"])

    def test_unavailable_metadata_never_causes_fetch_or_fabricated_position(self):
        self.service.sync_catalog()
        for identifier in ("100004", "100005"):
            self.service.sync_elements(identifier)
            data = self.service.inspect(identifier, EPOCH)
            self.assertIsNone(data["position_km"])
            self.assertIsNone(data["velocity_km_s"])
            self.assertEqual(data["track_position_km"], [])
        self.assertEqual(self.provider.element_calls, 0)
        non_earth = self.service.inspect("100005", EPOCH)
        self.assertIsNone(non_earth["reference_frame"])
        self.assertIsNone(non_earth["origin"])
        self.assertIsNone(non_earth["method"])

    def test_new_unavailable_status_suppresses_previously_cached_orbit(self):
        self.load_orbit()
        self.now += timedelta(hours=13)
        self.provider.catalog = catalog_csv({"DATA_STATUS_CODE": "NEA"})
        self.service.sync_catalog()
        self.assertIsNone(self.service.inspect("5", EPOCH)["position_km"])
        self.service.sync_elements("5")
        self.assertEqual(self.provider.element_calls, 1)

    def test_inspection_is_offline_and_source_times_are_distinct(self):
        self.load_orbit()
        self.provider.fail = True
        data = self.service.inspect("5", EPOCH)
        self.assertEqual(data["origin"], "Earth center")
        self.assertEqual(data["reference_frame"], "TEME")
        self.assertEqual(data["timescale"], "UTC")
        self.assertEqual(data["source_epoch_utc"], EPOCH.isoformat())
        self.assertIsNone(data["orbit_source"]["source_updated_at_utc"])
        self.assertEqual(data["orbit_source"]["ingested_at_utc"], EPOCH.isoformat())
        self.assertEqual(len(data["track_position_km"]), 73)
        self.assertEqual((self.provider.catalog_calls, self.provider.element_calls), (1, 1))

    def test_stale_epoch_rejected_and_naive_requested_time_rejected(self):
        self.load_orbit()
        self.assertIsNone(self.service.inspect("5", EPOCH + timedelta(days=8))["position_km"])
        with self.assertRaises(ValueError):
            self.service.inspect("5", EPOCH.replace(tzinfo=None))

    def test_filters_paging_literal_wildcards_and_non_earth_records(self):
        self.service.sync_catalog()
        self.assertEqual(self.repo.search()["total"], 5)
        self.assertEqual(self.repo.search(center=None)["total"], 6)
        self.assertEqual(self.repo.search(query="United States")["total"], 1)
        self.assertEqual(self.repo.search(query="799123456")["total"], 1)
        self.assertEqual(self.repo.search(object_type="debris")["total"], 1)
        self.assertEqual(self.repo.search(activity="inactive")["total"], 1)
        self.assertEqual(self.repo.search(unavailable=True)["total"], 1)
        self.assertEqual(self.repo.search(query="% _")["total"], 0)
        self.assertEqual(len(self.repo.search(limit=2, offset=2)["records"]), 2)

    def test_orbit_download_failure_retains_good_elements(self):
        self.load_orbit()
        self.now += timedelta(hours=3)
        self.provider.fail = True
        self.service.sync_elements("5")
        data = self.service.inspect("5", self.now)
        self.assertEqual(data["availability"], "propagated")
        self.assertTrue(any("offline" in warning for warning in data["warnings"]))

    def test_router_uses_injected_service_and_invalid_identifiers_reject(self):
        from fastapi import HTTPException
        self.load_orbit()
        router = create_public_catalog_router(self.service)
        endpoint = next(r.endpoint for r in router.routes if r.path.endswith("/{identifier}/state"))
        self.assertEqual(endpoint("5", EPOCH.isoformat())["availability"], "propagated")
        with self.assertRaises(HTTPException) as caught:
            endpoint("5", "2000-06-27T18:50:19")
        self.assertEqual(caught.exception.status_code, 422)
        with self.assertRaises(HTTPException) as caught:
            endpoint("../../private", EPOCH.isoformat())
        self.assertEqual(caught.exception.status_code, 422)

    def test_decayed_records_are_searchable_but_not_plotted(self):
        self.provider.catalog = catalog_csv({"DECAY_DATE": "2000-06-26", "OPS_STATUS_CODE": "D"})
        self.service.sync_catalog()
        self.assertEqual(self.repo.search(query="VANGUARD")["total"], 0)
        self.assertEqual(self.repo.search(query="VANGUARD", include_decayed=True)["total"], 1)
        self.assertEqual(self.repo.search(activity="decayed")["total"], 1)
        self.service.sync_elements("5")
        self.assertEqual(self.provider.element_calls, 0)
        self.assertIsNone(self.service.inspect("5", EPOCH)["position_km"])

    def test_no_elements_reply_is_cached_without_faking_a_state(self):
        self.service.sync_catalog()
        self.provider.elements = b"[]"
        self.service.sync_elements("5")
        result = self.service.inspect("5", EPOCH)
        self.assertIn("no public orbital elements", result["reason"])
        self.assertIsNone(result["position_km"])
        self.now += timedelta(minutes=3)
        self.service.sync_elements("5")
        self.assertEqual(self.provider.element_calls, 1)
