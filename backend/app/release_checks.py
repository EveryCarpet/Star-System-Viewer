"""Read-only release asset checks; no database initialization or downloads.

This checks the current viewer's literal local asset graph, not arbitrary JS.
Docker runs it against files actually copied into the image.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re

from .viewer import VIEWER_HTML
from .resource_paths import resource_root

LOCAL_ASSET = re.compile(
    r"""["']((?:/assets/|\.\.?/)[^"'?#\s]+\.(?:mjs|css|json|geojson|webp))(?:[?#][^"'\s]*)?["']"""
)
LOCALE_FILE = re.compile(r"(ar|zh|fr|ru|es)\.([a-f0-9]{16})\.json")
LANGUAGES = {"ar", "zh", "fr", "ru", "es"}
MANIFEST_RESOURCE = re.compile(
    r'(ar|zh|fr|ru|es): \{version:"([a-f0-9]{16})",url:new URL\("\./locales/([^"]+)",import\.meta\.url\)\.href\}'
)
DEFAULT_ASSETS = resource_root() / "public" / "assets"


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _asset_path(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Asset escapes the public asset directory: {relative}")
    # NTFS accepts wrong casing; Linux release files do not. Check before opening.
    current = root
    for part in PurePosixPath(relative).parts:
        if not current.is_dir() or part not in {entry.name for entry in current.iterdir()}:
            raise ValueError(f"Missing or incorrectly cased release asset: {relative}")
        current /= part
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"Empty or missing release asset: {relative}")
    return path


def asset_references(text: str, relative: str) -> set[str]:
    result = set()
    for match in LOCAL_ASSET.finditer(text):
        value = match[1]
        path = value.removeprefix("/assets/") if value.startswith("/assets/") else (
            posixpath.join(posixpath.dirname(relative), value)
        )
        normalized = posixpath.normpath(path)
        if normalized.startswith("../") or normalized.startswith("/"):
            raise ValueError(f"Asset reference escapes public assets: {value}")
        result.add(normalized)
    return result


def check_release_assets(root: Path = DEFAULT_ASSETS, *, strict_package: bool = False) -> dict:
    root = root.resolve(strict=True)
    manifest = _asset_path(root, "js/translation-manifest.mjs").read_text(encoding="utf-8")
    declarations = MANIFEST_RESOURCE.findall(manifest)
    if len(declarations) != len(LANGUAGES) or {item[0] for item in declarations} != LANGUAGES:
        raise ValueError("Invalid generated translation manifest; expected five language resources.")
    for locale, version, filename in declarations:
        if filename != f"{locale}.{version}.json":
            raise ValueError("Translation manifest version differs from its asset filename.")
    pending = {"catalog/index.html", "info/index.html", "js/translation-manifest.mjs"}
    # Read by the desktop backend, not a frontend fetch; still part of the exact runtime graph.
    from .desktop_reference_data import ASSET_PATH, load_reference
    load_reference(_asset_path(root, ASSET_PATH))
    pending.add(ASSET_PATH)
    from .desktop_asteroid_data import ASSET_PATH as ASTEROID_ASSET_PATH, load_asteroids
    load_asteroids(_asset_path(root, ASTEROID_ASSET_PATH))
    pending.add(ASTEROID_ASSET_PATH)
    pending.update(asset_references(VIEWER_HTML, "viewer.html"))
    checked: dict[str, dict] = {}
    locales: dict[str, dict] = {}
    while pending:
        relative = min(pending)
        pending.remove(relative)
        if relative in checked:
            continue
        path = _asset_path(root, relative)
        checked[relative] = {"bytes": path.stat().st_size, "sha256": file_sha256(path)}
        if path.suffix in {".mjs", ".css", ".html"}:
            pending.update(asset_references(path.read_text(encoding="utf-8"), relative) - checked.keys())
        locale_match = LOCALE_FILE.fullmatch(path.name) if relative.startswith("js/locales/") else None
        if locale_match:
            locale, version = locale_match.groups()
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"Locale payload must be an object: {relative}")
            messages = data.get("messages")
            if data.get("locale") != locale or data.get("version") != version or not isinstance(messages, dict) or not messages:
                raise ValueError(f"Invalid locale metadata: {relative}")
            for key, value in messages.items():
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Empty/non-text translation: {relative}")
                if sorted(re.findall(r"\{(\w+)\}", key)) != sorted(re.findall(r"\{(\w+)\}", value)):
                    raise ValueError(f"Translation parameters differ: {relative}")
            canonical = json.dumps(messages, ensure_ascii=False, separators=(",", ":")).encode()
            if hashlib.sha256(canonical).hexdigest()[:16] != version:
                raise ValueError(f"Stale or altered translation asset: {relative}")
            if locale in locales:
                raise ValueError(f"Multiple runtime versions for locale {locale}")
            locales[locale] = {"path": relative, "messages": len(messages), "version": version}
        elif path.suffix == ".json" and relative not in {ASSET_PATH, ASTEROID_ASSET_PATH}:
            raise ValueError(f"Unrecognized runtime JSON asset; update the release checker: {relative}")

    if set(locales) != LANGUAGES:
        raise ValueError("Release must include all five manifest-selected language dictionaries.")
    texture = _asset_path(root, "moon/textures/moon_color_8k.webp")
    with texture.open("rb") as stream:
        header = stream.read(12)
    if header[:4] != b"RIFF" or header[8:12] != b"WEBP":
        raise ValueError("Moon runtime texture is not a WebP file.")
    labels = _asset_path(root, "moon/labels/moon_iau_features.geojson")
    with labels.open(encoding="utf-8") as stream:
        features = json.load(stream)
    if not isinstance(features, dict) or features.get("type") != "FeatureCollection" or not isinstance(features.get("features"), list) or not features["features"]:
        raise ValueError("Moon labels must be a non-empty GeoJSON FeatureCollection.")
    if strict_package:
        # Developer source folders may contain raw imagery and authoring dictionaries.
        # The deployed asset directory must contain only the validated runtime graph.
        unexpected = sorted(
            path.relative_to(root).as_posix() for path in root.rglob("*")
            if path.is_symlink() or (path.is_file() and path.relative_to(root).as_posix() not in checked)
        )
        if unexpected:
            raise ValueError("Unexpected packaged assets (raw/private/unused): " + ", ".join(unexpected[:8]))
    return {
        "status": "passed", "asset_count": len(checked),
        "strict_package": strict_package,
        "asset_bytes": sum(item["bytes"] for item in checked.values()),
        "locales": locales, "lunar_features": len(features["features"]), "assets": checked,
        "limits": "Structural/package checks only; not source licensing, human translation review, browser QA or Linux runtime validation.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets-root", type=Path, default=DEFAULT_ASSETS)
    parser.add_argument("--strict-package", action="store_true", help="Reject files outside the runtime graph; use for images, not the developer source tree.")
    args = parser.parse_args()
    try:
        result = check_release_assets(args.assets_root, strict_package=args.strict_package)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "failed", "error": str(error)}))
        raise SystemExit(1) from error
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
