from pathlib import Path
from types import SimpleNamespace

import pytest

from app import windows_runtime_review as review


@pytest.mark.parametrize("name,family", [
    ("_internal/VCRUNTIME140.dll", "vc-runtime"),
    ("_internal/VCRUNTIME140_1.dll", "vc-runtime"),
    ("vcruntime140d.dll", "vc-runtime"),
    ("numpy.libs/msvcp140-" + "a" * 32 + ".dll", "vc-cpp-runtime"),
    ("msvcp140_1.dll", "vc-cpp-runtime"),
    ("msvcp140d.dll", "vc-cpp-runtime"),
    ("UCRTBASE.DLL", "ucrt"),
    ("ucrtbased.dll", "ucrt"),
    ("api-ms-win-core-file-l1-1-0.dll", "api-set-core"),
    ("api-ms-win-crt-private-l1-1-0.dll", "api-set-crt"),
    ("libcrypto-3-x64.dll", None),
    ("Microsoft.Web.WebView2.Core.dll", None),
    ("not-vcruntime140.dll", None),
    ("vcruntime140.dll.txt", None),
    ("msvcp140.dll.backup", None),
])
def test_candidate_scope(name, family):
    assert review.runtime_family(name) == family


@pytest.mark.parametrize("source,owner,verified,category", [
    ("C:/private/runtime/vcruntime140.dll", "python-runtime-recorded", False, "python-runtime-recorded"),
    ("C:/private/site/numpy.libs/msvcp140.dll", "numpy", True, "installed-distribution-verified"),
    ("C:/private/tools/libheif/libheif/bin/ucrtbase.dll", "unmapped-external", False, "unreviewed-libheif-tools-recorded"),
    ("C:/Windows/System32/ucrtbase.dll", "unmapped-external", False, "windows-system-directory-recorded"),
    ("C:/Windows/SysWOW64/ucrtbase.dll", "unmapped-external", False, "windows-system-directory-recorded"),
    ("C:/SDK/Redist/ucrt/DLLs/x64/ucrtbase.dll", "unmapped-external", False, "windows-sdk-redist-layout-recorded"),
    ("C:/VS/VC/Redist/MSVC/14.44/vcruntime140.dll", "unmapped-external", False, "visual-c-redist-layout-recorded"),
    ("C:/unknown/vcruntime140.dll", "unmapped-external", False, "unreviewed-external-recorded"),
    ("relative/ucrtbase.dll", "unmapped-external", False, "unknown-recorded-source"),
    (None, "unmapped-external", False, "unknown-recorded-source"),
    ("C:/SDK/../private/ucrtbase.dll", "unmapped-external", False, "unknown-recorded-source"),
])
def test_source_strings_do_not_require_filesystem_access(source, owner, verified, category):
    assert review.recorded_source_category(source, owner, verified) == category


def candidate():
    return {"path": "_internal/ucrtbase.dll", "owner": "unmapped-external",
            "bytes": 123, "sha256": "a" * 64, "installed_source_verified": False}


def test_report_is_bounded_to_candidates_and_never_claims_clearance():
    row = review.runtime_record(candidate(), "C:/private/SDK/Redist/ucrt/DLLs/x64/ucrtbase.dll",
                                Path("not-opened.dll"), metadata_reader=lambda p: {"file_version": "10.0.1.2"})
    report = review.runtime_review([row])
    assert report["candidate_count"] == 1
    assert report["candidate_bytes"] == 123
    assert report["status"] == row["redistribution_status"] == "needs_review"
    assert report["release_authorized"] is row["official_archive_match_verified"] is False
    assert "private" not in str(report)
    assert row["recorded_source_category"] == "windows-sdk-redist-layout-recorded"
    assert review.runtime_review([])["status"] == "no_candidates_in_scope"
    assert review.runtime_review([])["release_authorized"] is False


def test_non_candidate_does_not_open_file():
    def forbidden(path):
        pytest.fail("Metadata reader must not be called")
    row = {**candidate(), "path": "_internal/fixture.pyd"}
    assert review.runtime_record(row, None, Path("absent"), metadata_reader=forbidden) is None


def test_pe_reader_only_parses_resources_and_always_closes(tmp_path):
    path = tmp_path / "test.dll"
    path.write_bytes(b"synthetic fixture, not a real PE")
    closed, directories = [], []
    fixed = SimpleNamespace(Signature=0xFEEF04BD, FileVersionMS=(14 << 16) | 44,
                            FileVersionLS=(35211 << 16))
    pe = SimpleNamespace(VS_FIXEDFILEINFO=[fixed], FILE_HEADER=SimpleNamespace(Machine=0x8664),
                         parse_data_directories=lambda **kw: directories.extend(kw["directories"]),
                         close=lambda: closed.append(True))
    def parser(filename, fast_load):
        assert filename == str(path) and fast_load is True
        return pe
    data = review.read_pe_metadata(path, parser=parser)
    assert data == {"file_version": "14.44.35211.0", "machine": "0x8664", "architecture": "x64"}
    assert directories == [2] and closed == [True]
    fixed.Signature = 0
    with pytest.raises(ValueError, match="Cannot read"):
        review.read_pe_metadata(path, parser=parser)
    assert closed == [True, True]


def test_invalid_empty_and_oversized_pe_never_become_review_success(tmp_path, monkeypatch):
    path = tmp_path / "test.dll"
    path.write_bytes(b"")
    with pytest.raises(ValueError, match="empty"):
        review.read_pe_metadata(path)
    path.write_bytes(b"MZ not a PE")
    monkeypatch.setattr(review, "MAX_PE_BYTES", 1)
    with pytest.raises(ValueError, match="limit"):
        review.read_pe_metadata(path)
    monkeypatch.setattr(review, "MAX_PE_BYTES", 100)
    def broken(*args, **kwargs):
        raise ValueError("malformed")
    with pytest.raises(ValueError, match="Cannot read"):
        review.read_pe_metadata(path, parser=broken)
