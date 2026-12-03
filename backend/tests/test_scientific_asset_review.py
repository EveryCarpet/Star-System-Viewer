import json
from pathlib import Path
import struct
from zipfile import ZipFile

import pytest

from app import scientific_asset_review as review


def dbf(names, *, deleted=()):
    fields = [("name", "C", 50), ("center_lon", "N", 24), ("center_lat", "N", 24),
              ("diameter", "N", 24), ("link", "C", 80)]
    header_size = 33 + len(fields) * 32
    record_size = 1 + sum(f[2] for f in fields)
    data = bytearray(header_size)
    data[0] = 3
    struct.pack_into("<IHH", data, 4, len(names), header_size, record_size)
    for index, (name, kind, size) in enumerate(fields):
        offset = 32 + index * 32
        raw = name.encode("ascii")
        data[offset:offset + len(raw)] = raw
        data[offset + 11] = ord(kind)
        data[offset + 16] = size
    data[-1] = 13
    for index, name in enumerate(names):
        data.append(42 if index in deleted else 32)
        values = [name.encode("utf-8"), str(10 + index).encode(), b"20", b"5", f"https://example.org/Feature/{index}".encode()]
        for (_, _, size), value in zip(fields, values):
            data.extend(value.ljust(size, b" "))
    return bytes(data) + b"\x1a"


def shp(count):
    data = bytearray(100)
    struct.pack_into(">I", data, 0, 9994)
    struct.pack_into("<II", data, 28, 1000, 1)
    for index in range(count):
        data.extend(struct.pack(">II", index + 1, 10))
        data.extend(struct.pack("<Idd", 1, 10 + index, 20))
    struct.pack_into(">I", data, 24, len(data) // 2)
    return bytes(data)


def lunar_fixture(tmp_path, *, deleted=(), encoding=b"UTF-8", extras=None):
    raw = dbf(["Synthetic Cr\u00e8me", "Synthetic Plain"], deleted=deleted)
    points = shp(2)
    archive = tmp_path / "source.zip"
    with ZipFile(archive, "w") as bundle:
        for name, content in {"moon.dbf": raw, "moon.shp": points, "moon.cpg": encoding, **(extras or {})}.items():
            bundle.writestr(name, content)
    rows, _ = review.dbf_rows(raw, "latin1")
    features = [review.feature(row, point) for row, point in zip(rows, review.shp_points(points)) if row is not None]
    labels = tmp_path / "labels.geojson"
    labels.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return archive, labels


def test_reproduces_legacy_and_reports_encoding_without_rewriting(tmp_path):
    archive, labels = lunar_fixture(tmp_path)
    before = labels.read_bytes()
    result = review.lunar_evidence(archive, labels)
    assert result["legacy_semantic_reproduction_verified"] is True
    assert result["source_records"] == result["runtime_features"] == 2
    assert result["utf8_affected_names"] == result["utf8_affected_features"] == 1
    assert result["geometry_unchanged_by_decoding"] is True
    assert result["source_invalid_utf8_fields"] == 0
    assert result["retrieved_at_utc"] is None
    assert result["byte_reproduction_claimed"] is result["runtime_rewritten"] is False
    assert labels.read_bytes() == before


def test_deleted_dbf_records_do_not_shift_point_alignment(tmp_path):
    archive, labels = lunar_fixture(tmp_path, deleted=(0,))
    result = review.lunar_evidence(archive, labels)
    assert result["runtime_features"] == 1
    assert result["utf8_affected_names"] == 0
    assert json.loads(labels.read_text())["features"][0]["geometry"]["coordinates"] == [11, 20]


def test_modified_runtime_coordinates_fail_comparison(tmp_path):
    archive, labels = lunar_fixture(tmp_path)
    data = json.loads(labels.read_text())
    data["features"][0]["geometry"]["coordinates"][0] += 1
    labels.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="legacy conversion"):
        review.lunar_evidence(archive, labels)


def test_corrected_runtime_matches_source_utf8_not_historical_corruption(tmp_path):
    archive, labels = lunar_fixture(tmp_path)
    rows, invalid = review.dbf_rows(dbf(["Synthetic Cr\u00e8me", "Synthetic Plain"]), "utf-8")
    assert invalid == 0
    data = json.loads(labels.read_text())
    data["features"] = [review.feature(row, point) for row, point in zip(rows, review.shp_points(shp(2)))]
    labels.write_text(json.dumps(data))
    result = review.lunar_evidence(archive, labels)
    assert result["utf8_semantic_reproduction_verified"] is True
    assert result["legacy_semantic_reproduction_verified"] is False
    assert result["remaining_affected_names"] == 0
    assert result["runtime_source_encoding"] == "UTF-8"
    assert result["utf8_affected_names"] == 1  # Historical comparison, not a remaining defect.


@pytest.mark.parametrize("name", ["../escape.txt", "C:/outside.txt", "other.dbf"])
def test_unsafe_or_ambiguous_archive_rejected(tmp_path, name):
    archive, labels = lunar_fixture(tmp_path, extras={name: b"unsafe"})
    with pytest.raises(ValueError):
        review.lunar_evidence(archive, labels)


def test_archive_member_budget(tmp_path, monkeypatch):
    archive, labels = lunar_fixture(tmp_path)
    monkeypatch.setattr(review, "MAX_MEMBER_BYTES", 1)
    with pytest.raises(ValueError, match="Unsafe"):
        review.lunar_evidence(archive, labels)


def test_unexpected_source_encoding_rejected(tmp_path):
    archive, labels = lunar_fixture(tmp_path, encoding=b"1252")
    with pytest.raises(ValueError, match="UTF-8"):
        review.lunar_evidence(archive, labels)


@pytest.mark.parametrize("damage", ["short", "count", "length"])
def test_corrupt_dbf_fails_cleanly(damage):
    data = bytearray(dbf(["Synthetic"]))
    if damage == "short":
        data = data[:20]
    elif damage == "count":
        struct.pack_into("<I", data, 4, 999999)
    else:
        struct.pack_into("<H", data, 10, 1)
    with pytest.raises(ValueError):
        review.dbf_rows(bytes(data), "utf-8")


def test_invalid_utf8_is_counted_not_called_lossless():
    data = dbf(["Synthetic"]).replace(b"Synthetic", b"\xffynthetic", 1)
    rows, invalid = review.dbf_rows(data, "utf-8")
    assert invalid == 1
    assert "\ufffd" in rows[0]["name"]


@pytest.mark.parametrize("damage", ["length", "nan"])
def test_corrupt_shp_rejected(damage):
    data = bytearray(shp(1))
    if damage == "length":
        data.pop()
    else:
        struct.pack_into("<d", data, 112, float("nan"))
    with pytest.raises(ValueError):
        review.shp_points(bytes(data))


@pytest.fixture
def source_tree(tmp_path):
    name = "public/assets/data/synthetic.json"
    path = tmp_path / name
    path.parent.mkdir(parents=True)
    path.write_text('{"synthetic":true}')
    policy = {"schema_version": 1, "review_date": "2026-11-20", "release_authorized": False,
              "groups": [{"id": "fixture", "files": [{"path": name, **review.identity(path)}]}],
              "open_findings": ["synthetic test pending"], "source_policy_checks": []}
    folder = tmp_path / "docs/release"
    folder.mkdir(parents=True)
    (tmp_path / review.POLICY).write_text(json.dumps(policy))
    (tmp_path / review.SOURCE_LIST).write_text(json.dumps({"files": [name]}))
    return tmp_path, path, policy


def test_source_review_is_offline_and_does_not_require_raw_inputs(source_tree):
    root, _, _ = source_tree
    result = review.review(root)
    assert result["reviewed_files"] == 1
    assert result["release_authorized"] is False
    assert result["local_evidence"]["status"].startswith("not_requested")
    assert result["open_findings"]


def test_source_drift_rejected(source_tree):
    root, path, _ = source_tree
    path.write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        review.review(root)


def test_new_unreviewed_scientific_export_rejected_without_reading_it(source_tree):
    root, path, _ = source_tree
    (root / review.SOURCE_LIST).write_text(json.dumps({"files": [path.relative_to(root).as_posix(), "public/assets/data/unreviewed.json"]}))
    with pytest.raises(ValueError, match="Unreviewed"):
        review.review(root)


def test_package_asset_identity_and_mismatch(source_tree):
    root, path, _ = source_tree
    package = root / "pilot-data/package"
    target = package / "_internal" / path.relative_to(root)
    target.parent.mkdir(parents=True)
    target.write_bytes(path.read_bytes())
    result = review.review(root, package_relative="pilot-data/package")
    assert result["packaged_physical_assets_verified"] == [path.relative_to(root).as_posix()]
    target.write_text("changed")
    with pytest.raises(ValueError, match="Packaged"):
        review.review(root, package_relative="pilot-data/package")


@pytest.mark.parametrize("name", ["../outside", "/absolute", "C:/outside", "OneDrive/file"])
def test_path_escape_rejected_before_open(tmp_path, name):
    with pytest.raises(ValueError, match="project-relative"):
        review.local_path(tmp_path, name)


def test_policy_cannot_claim_publication_authorization(source_tree):
    root, _, policy = source_tree
    policy["release_authorized"] = True
    (root / review.POLICY).write_text(json.dumps(policy))
    with pytest.raises(ValueError, match="cannot approve"):
        review.review(root)
