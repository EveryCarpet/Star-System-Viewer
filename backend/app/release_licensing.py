"""Offline checks for SSV's own license documents, not third-party clearance."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

LEGAL_FILES = ("LICENSE", "NOTICE", "LICENSING.md", "THIRD_PARTY_NOTICES.md")
APACHE_TEXT_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
MAX_DOCUMENT_BYTES = 256 * 1024


def read_documents(root: Path) -> dict[str, bytes]:
    root = root.resolve(strict=True)
    documents = {}
    for name in LEGAL_FILES:
        path = root / name
        if path.is_symlink() or not path.is_file() or path.resolve().parent != root:
            raise ValueError(f"Missing or unsafe license document: {name}")
        if not 0 < path.stat().st_size <= MAX_DOCUMENT_BYTES:
            raise ValueError(f"Empty or oversized license document: {name}")
        documents[name] = path.read_bytes()
        documents[name].decode("utf-8")
    # Git may check out CRLF on Windows. Verify text identity without rewriting it.
    license_text = documents["LICENSE"].replace(b"\r\n", b"\n")
    if hashlib.sha256(license_text).hexdigest() != APACHE_TEXT_SHA256:
        raise ValueError("LICENSE must contain the unmodified Apache-2.0 text.")
    return documents


def verify_documents(folder: Path, expected: dict[str, bytes]) -> dict:
    if set(expected) != set(LEGAL_FILES):
        raise ValueError("Expected the complete SSV license document set.")
    actual = read_documents(folder)
    for name in LEGAL_FILES:
        if actual[name] != expected[name]:
            raise ValueError(f"Packaged license document differs from source: {name}")
    return {
        name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in actual.items()
    }


def copy_documents(folder: Path, documents: dict[str, bytes]) -> None:
    if set(documents) != set(LEGAL_FILES):
        raise ValueError("Expected the complete SSV license document set.")
    # Refuse overwrite, including an existing symlink, before writing any files.
    if any((folder / name).exists() or (folder / name).is_symlink() for name in LEGAL_FILES):
        raise FileExistsError("License document destination is not empty.")
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in documents.items():
        with (folder / name).open("xb") as output:
            output.write(data)
    verify_documents(folder, documents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--package", type=Path, help="Verify a build folder instead of backend copies.")
    args = parser.parse_args()
    documents = read_documents(args.root)
    files = verify_documents(args.package or args.root / "backend", documents)
    print(json.dumps({
        "status": "passed", "license": "Apache-2.0", "files": files,
        "scope": "SSV license documents only; not a complete third-party audit",
        "release_authorized": False,
    }, indent=2))


if __name__ == "__main__":
    main()
