import copy
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest

from app import windows_native_sources as review


def digest(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


@pytest.fixture
def wheel_case(tmp_path):
    wheel = tmp_path / "fixture_package-1.0-py3-none-any.whl"
    binary = b"synthetic native bytes; never executed"
    notice = b"original notice, preserved verbatim\r\n"
    with ZipFile(wheel, "w") as archive:
        archive.writestr("fixture/native.dll", binary)
        archive.writestr("fixture_package-1.0.dist-info/licenses/LICENSE", notice)
    source = {
        "filename": wheel.name, "size": wheel.stat().st_size,
        "digests": {"sha256": hashlib.sha256(wheel.read_bytes()).hexdigest()},
        "url": "https://files.pythonhosted.org/packages/fixture/" + wheel.name,
        "packagetype": "bdist_wheel", "yanked": False,
    }
    return {
        "wheel": wheel, "index": {"info": {"name": "Fixture_Package", "version": "1.0"}, "urls": [source]},
        "collected": [{"path": "_internal/fixture/native.dll", "native": True,
                       "owner": "fixture-package", **digest(binary)}],
        "notices": {"python/fixture-package/fixture_package-1.0.dist-info/licenses/LICENSE": notice},
    }


def receipt(case):
    return review.wheel_receipt(case["index"], case["wheel"], "fixture-package", "1.0",
                                case["collected"], case["notices"])


def bound(case, receipts=None):
    return review.bind_receipts(receipts if receipts is not None else [receipt(case)],
                                case["collected"], [{"name": "fixture_package", "version": "1.0"}],
                                case["notices"])


def test_exact_native_and_notice_bytes_do_not_imply_legal_clearance(wheel_case):
    case = wheel_case
    before = copy.deepcopy(case)
    row = receipt(case)
    report = bound(case)
    assert row["native_files"][0]["wheel_member"] == "fixture/native.dll"
    assert row["notice_files"][0]["sha256"] == digest(next(iter(case["notices"].values())))["sha256"]
    assert row["redistribution_status"] == "needs_review"
    assert report["pypi_matched_native_files"] == 1
    assert report["not_matched_by_this_review"] == {}
    assert report["release_authorized"] is False
    assert case == before


@pytest.mark.parametrize("change", ["name", "version", "filename", "hash", "size", "yanked", "type", "duplicate"])
def test_wheel_identity_and_index_integrity_fail_closed(wheel_case, change):
    case = wheel_case
    source = case["index"]["urls"][0]
    if change in {"name", "version"}:
        case["index"]["info"][change] = "different"
    elif change == "hash":
        source["digests"]["sha256"] = "0" * 64
    elif change == "size":
        source["size"] += 1
    elif change == "yanked":
        source["yanked"] = True
    elif change == "type":
        source["packagetype"] = "sdist"
    elif change == "duplicate":
        case["index"]["urls"].append(copy.deepcopy(source))
    else:
        source["filename"] = "different.whl"
    with pytest.raises(ValueError):
        receipt(case)


@pytest.mark.parametrize("url", [
    "http://files.pythonhosted.org/packages/fixture/",
    "https://example.invalid/packages/fixture/",
    "https://files.pythonhosted.org.evil.invalid/packages/fixture/",
    "https://user:secret@files.pythonhosted.org/packages/fixture/",
    "https://files.pythonhosted.org:444/packages/fixture/",
])
def test_unexpected_wheel_hosts_and_credentials_are_rejected(wheel_case, url):
    wheel_case["index"]["urls"][0]["url"] = url + wheel_case["wheel"].name
    with pytest.raises(ValueError, match="source"):
        receipt(wheel_case)


@pytest.mark.parametrize("name", ["../outside", "/outside", "C:/outside", "a\\b", "a//b", "./a", "a/../b", ""])
def test_unsafe_archive_names_are_rejected(name):
    with pytest.raises(ValueError, match="Unsafe"):
        review.safe_member(name)


@pytest.mark.parametrize("kind", ["duplicate", "link", "escape", "oversized", "changed_native", "changed_notice"])
def test_archive_contents_are_validated_without_extracting(wheel_case, tmp_path, kind):
    case = wheel_case
    if kind == "changed_native":
        case["collected"][0]["sha256"] = "0" * 64
    elif kind == "changed_notice":
        key = next(iter(case["notices"]))
        case["notices"][key] += b"changed"
    else:
        with ZipFile(case["wheel"], "a") as archive:
            if kind == "duplicate":
                archive.writestr("FIXTURE/NATIVE.DLL", b"different case duplicate")
            elif kind == "link":
                entry = ZipInfo("link")
                entry.create_system = 3
                entry.external_attr = 0o120777 << 16
                archive.writestr(entry, b"../outside")
            elif kind == "escape":
                archive.writestr("../outside", b"must not extract")
            else:
                archive.writestr("empty", b"")
        source = case["index"]["urls"][0]
        source.update(size=case["wheel"].stat().st_size,
                      digests={"sha256": hashlib.sha256(case["wheel"].read_bytes()).hexdigest()})
    if kind == "oversized":
        from unittest.mock import patch
        with patch.object(review, "MAX_EXPANDED_BYTES", 1):
            with pytest.raises(ValueError, match="budget"):
                receipt(case)
    else:
        with pytest.raises(ValueError):
            receipt(case)
    assert not (tmp_path / "outside").exists()


@pytest.mark.parametrize("change", ["version", "binary", "membership", "duplicate", "notice", "notice_membership", "schema", "wheel_hash"])
def test_receipt_binding_rejects_stale_or_changed_evidence(wheel_case, change):
    case = wheel_case
    row = receipt(case)
    if change == "version":
        row["version"] = "2.0"
    elif change == "binary":
        case["collected"][0]["sha256"] = "0" * 64
    elif change == "membership":
        row["native_files"] = []
    elif change == "duplicate":
        row["native_files"] *= 2
    elif change == "notice":
        case["notices"][next(iter(case["notices"]))] += b"edited"
    elif change == "notice_membership":
        row["notice_files"] = []
    elif change == "schema":
        row["schema_version"] = 99
    else:
        row["wheel_sha256"] = "not a hash"
    with pytest.raises(ValueError):
        bound(case, [row])


def test_receipts_cannot_be_duplicated(wheel_case):
    row = receipt(wheel_case)
    with pytest.raises(ValueError):
        bound(wheel_case, [row, row])


@pytest.mark.parametrize("damage", [None, "index_hash", "input_hash", "missing", "escape"])
def test_local_wheel_recipe_is_bound_to_exact_inputs(wheel_case, tmp_path, damage):
    case = wheel_case
    index = tmp_path / "pypi.json"
    index.write_text(json.dumps(case["index"]))
    recipe = tmp_path / "inputs.json"
    spec = {"package": "fixture-package", "index": "pypi.json", "wheel": case["wheel"].name,
            "index_sha256": hashlib.sha256(index.read_bytes()).hexdigest()}
    if damage == "index_hash":
        spec["index_sha256"] = "0" * 64
    elif damage == "escape":
        spec["wheel"] = "../outside.whl"
    recipe.write_text(json.dumps({"schema_version": 1, "inputs": [] if damage == "missing" else [spec]}))
    evidence = {"path": "inputs.json", "sha256": hashlib.sha256(recipe.read_bytes()).hexdigest()}
    if damage == "input_hash":
        evidence["sha256"] = "0" * 64
    case["collected"][0]["installed_source_verified"] = True
    if damage:
        with pytest.raises(ValueError):
            review.receipts_from_inputs(tmp_path, evidence, case["collected"],
                                       [{"name": "fixture_package", "version": "1.0"}], case["notices"])
    else:
        rows = review.receipts_from_inputs(tmp_path, evidence, case["collected"],
                                           [{"name": "fixture_package", "version": "1.0"}], case["notices"])
        assert len(rows) == 1
        assert review.bind_receipts(rows, case["collected"],
                                    [{"name": "fixture_package", "version": "1.0"}],
                                    case["notices"])["pypi_matched_native_files"] == 1


def test_unknown_runtime_and_tls_inputs_are_explicit_not_covered_by_package_license(wheel_case):
    row = receipt(wheel_case)
    wheel_case["collected"] += [
        {"path": "_internal/python312.dll", "native": True, "owner": "python-runtime-recorded", **digest(b"runtime")},
        {"path": "_internal/codex-rejected-cas.pem", "native": False,
         "owner": "python-runtime-recorded", **digest(b"public certificate fixture")},
    ]
    report = bound(wheel_case, [row])
    assert report["pypi_matched_native_files"] == 1
    assert report["not_matched_by_this_review"] == {"python-runtime-recorded": 1}
    assert report["runtime_specific_tls_status"] == "needs_review"
    assert report["runtime_specific_tls_inputs"][0]["path"].endswith(".pem")
    assert report["release_authorized"] is False


def test_curated_index_is_small_has_no_private_host_paths_and_is_not_binary_clearance():
    root = Path(__file__).resolve().parents[2]
    rows = review.reviewed_receipts(root)
    assert len(rows) == len({row["package"] for row in rows}) == 11
    assert sum(len(row["native_files"]) for row in rows) == 33
    assert all(row["redistribution_status"] == "needs_review" for row in rows)
    text = json.dumps(rows)
    assert "C:\\\\Users" not in text and "OneDrive" not in text

