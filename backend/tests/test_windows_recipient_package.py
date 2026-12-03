import json
from pathlib import Path
import stat
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from app import windows_recipient_package as delivery
from test_windows_distribution_review import candidate, digest


@pytest.fixture
def ready(candidate):
    root, package, policy, policy_path = candidate
    raw = b"Synthetic complete Python license including Windows conditions."
    archive = package / "bundled-software-notices/notice-texts.zip"
    with ZipFile(archive, "a") as bundle:
        bundle.writestr(delivery.PYTHON_NOTICE, raw)
    audit_path = package / "bundled-software-notices/inventory.json"
    audit = json.loads(audit_path.read_text())
    audit.update(archive_sha256=digest(archive.read_bytes()), notice_file_count=2)
    audit_path.write_text(json.dumps(audit))
    manifest = package / "package-manifest.json"
    files = {p.relative_to(package).as_posix(): delivery.record(p) for p in package.rglob("*")
             if p.is_file() and p != manifest}
    manifest.write_text(json.dumps({"files": files}))
    policy["artifact"]["pinned_files"] = {name: digest((package / name).read_bytes())
                                            for name in policy["artifact"]["pinned_files"]}
    policy["notice_files"][delivery.PYTHON_NOTICE] = {"bytes": len(raw), "sha256": digest(raw)}
    policy["components"].append({"id": "CPython synthetic fixture", "notice_paths": [delivery.PYTHON_NOTICE],
                                  "review_note": "Original full license.", "source_url": "https://example.org/source/1"})
    policy["open_actions"] = [{"id": "microsoft-distribution-terms", "action": "Owner decision remains."},
                              {"id": "recipient-notice-handoff", "action": "Attach recipient guide."}]
    policy_path.write_text(json.dumps(policy))
    info = root / delivery.INFORMATION
    info.parent.mkdir(parents=True)
    info.write_text("Synthetic packaging summary.")
    return root, package, policy, policy_path


def destination(root, name="first"):
    return root / "pilot-data/desktop-delivery" / name


def test_real_review_and_delivery_preserve_inputs_and_terms(ready):
    root, package, _, _ = ready
    originals = {p.relative_to(package): p.read_bytes() for p in package.rglob("*") if p.is_file()}
    output = destination(root)
    report = delivery.prepare(root, package, output)
    assert report["release_authorized"] is False
    assert report["application_rebuilt"] is False
    assert report["original_files_unchanged"] is True
    assert len(report["added_documents"]) == 5
    assert [a["id"] for a in report["open_actions"]] == ["microsoft-distribution-terms"]
    assert not (output / "INCOMPLETE.txt").exists()
    folder = output / delivery.NAME
    for name, raw in originals.items():
        assert (folder / name).read_bytes() == (package / name).read_bytes() == raw
    with ZipFile(package / "bundled-software-notices/notice-texts.zip") as notices:
        assert (folder / "recipient-documents/PYTHON-LICENSE.txt").read_bytes() == notices.read(delivery.PYTHON_NOTICE)
    guide = (folder / "recipient-documents/DEPENDENCIES.md").read_text()
    assert "recipient-notice-handoff" not in guide
    assert "Owner decision remains" in guide
    assert "Completed packaging actions" in guide
    start = (folder / "START-HERE.html").read_text(encoding="utf-8")
    assert "Other-laptop acceptance checklist" in start
    assert "real Windows Save dialog" in start
    assert "not marked passed by automated tests" in start
    delivery.verify_tree(folder, report["files"])
    delivery.verify_archive(output / report["archive"]["name"], report["files"])
    second = delivery.prepare(root, package, destination(root, "second"))
    assert report["archive"] == second["archive"]


def test_cli_parent_segments_use_the_same_verified_package(ready):
    root, package, _, _ = ready
    report = delivery.prepare(root, package / ".." / package.name, destination(root))
    assert report["original_files_unchanged"] is True
    assert report["release_authorized"] is False


def test_existing_output_is_never_overwritten(ready):
    root, package, _, _ = ready
    output = destination(root)
    output.mkdir(parents=True)
    keep = output / "keep.txt"
    keep.write_text("prior evidence")
    with pytest.raises(FileExistsError):
        delivery.prepare(root, package, output)
    assert keep.read_text() == "prior evidence"


@pytest.mark.parametrize("relative", ["outside", "pilot-data/desktop-delivery", "pilot-data/desktop-delivery/OneDrive-test"])
def test_output_boundary_checked_before_source_access(ready, relative):
    root, _, _, _ = ready
    with pytest.raises(ValueError, match="NEW directory"):
        delivery.prepare(root, root / "nonexistent", root / relative)


def test_changed_source_fails_before_output(ready):
    root, package, _, _ = ready
    (package / "Star-System-Viewer.exe").write_bytes(b"changed")
    with pytest.raises(ValueError, match="differs"):
        delivery.prepare(root, package, destination(root))
    assert not destination(root).exists()


def test_dangling_windows_junction_rejected_before_source_read(ready, monkeypatch):
    root, _, _, _ = ready
    junction = destination(root, "dangling-junction")
    original = Path.lstat

    def inspect(path, *args, **kwargs):
        if path == junction:
            return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)
        return original(path, *args, **kwargs)

    # Simulate Windows metadata without needing privileges or creating an external link.
    monkeypatch.setattr(Path, "lstat", inspect)
    with pytest.raises(ValueError, match="Linked recipient output"):
        delivery.prepare(root, root / "source-must-not-be-read", junction / "output")


def test_copy_failure_never_leaves_a_success_receipt(ready, monkeypatch):
    root, package, _, _ = ready
    original = delivery.shutil.copyfile

    def corrupt_copy(source, target):
        original(source, target)
        target.write_bytes(b"changed during copy")

    monkeypatch.setattr(delivery.shutil, "copyfile", corrupt_copy)
    with pytest.raises(ValueError, match="changed during copy"):
        delivery.prepare(root, package, destination(root))
    assert (destination(root) / "INCOMPLETE.txt").exists()
    assert not (destination(root) / "delivery-manifest.json").exists()


@pytest.mark.parametrize("change", ["extra", "changed"])
def test_added_or_changed_delivery_files_fail_verification(ready, change):
    root, package, _, _ = ready
    output = destination(root)
    report = delivery.prepare(root, package, output)
    folder = output / delivery.NAME
    target = folder / ("private.sqlite3" if change == "extra" else "START-HERE.html")
    target.write_bytes(b"unreviewed")
    with pytest.raises(ValueError, match="membership|bytes"):
        delivery.verify_tree(folder, report["files"])


def test_extra_archive_member_rejected(ready):
    root, package, _, _ = ready
    output = destination(root)
    report = delivery.prepare(root, package, output)
    archive = output / report["archive"]["name"]
    with ZipFile(archive, "a") as bundle:
        bundle.writestr("unexpected.txt", b"unreviewed")
    with pytest.raises(ValueError, match="membership"):
        delivery.verify_archive(archive, report["files"])


def test_html_escapes_notes_and_has_no_active_network_resources():
    report = {"components": [{"id": "<script>bad</script>", "review_note": "<img src='remote'>",
                               "notice_paths": ["<bad>"], "source_url": "https://example.org/?a=1&b=2"}],
              "open_actions": [{"action": "<pending>"}]}
    page = delivery.start_page(report)
    assert "&lt;script&gt;" in page and "&lt;img" in page and "&lt;pending&gt;" in page
    assert '<script' not in page and '<img' not in page and '<iframe' not in page
    assert 'a=1&amp;b=2' in page


@pytest.mark.parametrize("url", ["javascript:alert(1)", "http://example.org", "file:///local", "https:///absent-host"])
def test_unsafe_source_link_fails_before_output(ready, url):
    root, package, policy, policy_path = ready
    policy["components"][0]["source_url"] = url
    policy_path.write_text(json.dumps(policy))
    with pytest.raises(ValueError, match="HTTPS"):
        delivery.prepare(root, package, destination(root))
    assert not destination(root).exists()
