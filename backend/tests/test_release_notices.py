from email.message import Message
import hashlib
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from app import release_notices as notices


class Distribution:
    version = "1.2.3"

    def __init__(self, root):
        self.root = root
        self.metadata = Message()
        self.metadata["Name"] = "fixture-package"
        self.metadata["License-Expression"] = "MIT"
        self.metadata["License-File"] = "LICENSE"
        self.files = [PurePosixPath("fixture.dist-info/licenses/LICENSE"), PurePosixPath("fixture/_vendor/NOTICE.txt")]
        for index, file in enumerate(self.files):
            path = root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"Original notice\r\n" + bytes([index]))

    def locate_file(self, relative):
        return self.root / relative


@pytest.fixture
def inputs(tmp_path):
    distribution = Distribution(tmp_path / "site-packages")
    stdlib = tmp_path / "stdlib"
    stdlib.mkdir()
    (stdlib / "LICENSE.txt").write_bytes(b"Python license fixture\n")
    share = tmp_path / "share"
    (share / "doc/example").mkdir(parents=True)
    (share / "doc/example/copyright").write_bytes(b"OS copyright fixture\n")
    (share / "common-licenses").mkdir()
    (share / "common-licenses/MIT").write_bytes(b"Common license fixture\n")
    return [distribution], {"stdlib_root": stdlib, "share_root": share, "os_packages": [{"name": "example:amd64", "version": "2.0"}]}


def test_inventory_retains_exact_notice_bytes_and_metadata(inputs, tmp_path):
    distributions, options = inputs
    report, files = notices.collect_notices(distributions, **options)
    assert report["status"] == "inventoried" and report["notice_file_count"] == 5
    assert report["python_packages"][0]["license_expression"] == "MIT"
    assert report["python_packages"][0]["version"] == "1.2.3"
    output = tmp_path / "export"
    notices.write_inventory(output, report, files)
    written = json.loads((output / "inventory.json").read_text())
    assert written["archive_sha256"] == hashlib.sha256((output / "notice-texts.zip").read_bytes()).hexdigest()
    with ZipFile(output / "notice-texts.zip") as archive:
        assert set(archive.namelist()) == set(files)
        for name, raw in files.items():
            assert archive.read(name) == raw
    with pytest.raises(FileExistsError):
        notices.write_inventory(output, report, files)


@pytest.mark.parametrize("damage", ["missing_declared", "missing_runtime", "empty_notice", "missing_record", "missing_os", "missing_common"])
def test_incomplete_evidence_is_reported_not_claimed_complete(inputs, damage):
    distributions, options = inputs
    if damage == "missing_declared":
        distributions[0].metadata["License-File"] = "ABSENT.txt"
    elif damage == "missing_runtime":
        (options["stdlib_root"] / "LICENSE.txt").unlink()
    elif damage == "empty_notice":
        (distributions[0].root / distributions[0].files[0]).write_bytes(b"")
    elif damage == "missing_record":
        distributions[0].files = None
    elif damage == "missing_os":
        options["os_packages"] = []
    else:
        (options["share_root"] / "common-licenses/MIT").unlink()
    report, _ = notices.collect_notices(distributions, **options)
    assert report["status"] == "needs_review" and report["issues"]


@pytest.mark.parametrize("path", ["../LICENSE", "/LICENSE", "nested/../../LICENSE", "C:\\private\\LICENSE"])
def test_metadata_cannot_copy_paths_outside_its_root(tmp_path, path):
    collector = notices.Inventory()
    assert collector.add("fixture", tmp_path, path, "python/fixture/" + path) is None
    assert not collector.files and collector.issues


def test_resolved_path_escape_is_refused(tmp_path, monkeypatch):
    collector = notices.Inventory()
    inside = tmp_path / "root"
    outside = tmp_path / "outside" / "LICENSE"
    original = Path.resolve
    monkeypatch.setattr(Path, "resolve", lambda path, **kwargs: outside if path == inside / "LICENSE" else original(path, **kwargs))
    assert collector.add("fixture", inside, "LICENSE", "python/fixture/LICENSE") is None


def test_inventory_budgets_are_enforced(tmp_path, monkeypatch):
    (tmp_path / "LICENSE").write_bytes(b"1234")
    collector = notices.Inventory()
    monkeypatch.setattr(notices, "MAX_FILE_BYTES", 3)
    assert collector.add("fixture", tmp_path, "LICENSE", "a/LICENSE") is None
    monkeypatch.setattr(notices, "MAX_FILE_BYTES", 10)
    monkeypatch.setattr(notices, "MAX_TOTAL_BYTES", 3)
    assert collector.add("fixture", tmp_path, "LICENSE", "a/LICENSE") is None
    monkeypatch.setattr(notices, "MAX_TOTAL_BYTES", 10)
    monkeypatch.setattr(notices, "MAX_FILES", 0)
    assert collector.add("fixture", tmp_path, "LICENSE", "a/LICENSE") is None


def test_dpkg_inventory_excludes_removed_packages_and_has_timeout():
    def run(command, **kwargs):
        assert command[:2] == ["dpkg-query", "-W"] and kwargs["timeout"] == 30 and kwargs["check"]
        return SimpleNamespace(stdout="example:amd64\t1.0\tinstalled\nremoved\t1\tconfig-files\n")
    assert notices.debian_package_rows(run) == [{"name": "example:amd64", "version": "1.0"}]
    with pytest.raises(ValueError):
        notices.debian_package_rows(lambda *args, **kwargs: SimpleNamespace(stdout="bad\trow\n"))


def test_notice_detection_includes_vendored_text_without_source_files():
    for path in ["pkg/_vendor/LICENSE.BSD", "pkg.dist-info/licenses/third-party/attribution.txt", "pkg/COPYING", "pkg/NOTICE"]:
        assert notices.notice_candidate(PurePosixPath(path))
    assert not notices.notice_candidate(PurePosixPath("pkg/license_parser.py"))
    assert not notices.notice_candidate(PurePosixPath("pkg/source.py"))


def test_cli_rejects_windows_without_inspecting_host(tmp_path, monkeypatch):
    monkeypatch.setattr(notices.platform, "system", lambda: "Windows")
    monkeypatch.setattr("sys.argv", ["release_notices", "--output", str(tmp_path / "out")])
    with pytest.raises(SystemExit) as error:
        notices.main()
    assert error.value.code == 1 and not (tmp_path / "out").exists()


def test_explicit_license_file_with_unusual_name_is_preserved(inputs):
    distributions, options = inputs
    distribution = distributions[0]
    file = PurePosixPath("fixture.dist-info/third-party-terms.txt")
    (distribution.root / file).write_bytes(b"Original specially named terms")
    distribution.files.append(file)
    distribution.metadata["License-File"] = file.name
    report, files = notices.collect_notices(distributions, **options)
    assert report["status"] == "inventoried"
    assert files[f"python/fixture-package/{file}"] == b"Original specially named terms"


@pytest.mark.parametrize("duplicate", [False, True])
def test_empty_or_duplicate_python_inventory_needs_review(inputs, duplicate):
    distributions, options = inputs
    report, _ = notices.collect_notices(distributions * 2 if duplicate else [], **options)
    assert report["status"] == "needs_review"


@pytest.mark.parametrize("incomplete", [False, True])
def test_cli_exports_evidence_and_returns_review_exit_code(inputs, tmp_path, monkeypatch, capsys, incomplete):
    distributions, options = inputs
    if incomplete:
        distributions[0].files = None
    collect = notices.collect_notices
    monkeypatch.setattr(notices.platform, "system", lambda: "Linux")
    monkeypatch.setattr(notices.metadata, "distributions", lambda: distributions)
    monkeypatch.setattr(notices, "debian_package_rows", lambda: options["os_packages"])
    monkeypatch.setattr(notices, "collect_notices", lambda distributions, **kwargs: collect(distributions, **options))
    monkeypatch.setattr("sys.argv", ["release_notices", "--output", str(tmp_path / "out")])
    assert notices.main() == (2 if incomplete else 0)
    assert (tmp_path / "out/notice-texts.zip").is_file()
    assert json.loads(capsys.readouterr().out)["status"] == ("needs_review" if incomplete else "inventoried")
