# Moon Assets

November 25 correction: the prep script now honors the source CPG's UTF-8 declaration
and rejects invalid bytes instead of guessing or inserting replacement characters.
An independent Python comparison verifies all 9,085 generated features against the
preserved source. The correction changes 406 official name fields and text in 856
records, but no coordinates, links/identifiers, record order or clean-name aliases.
The viewer continues to use its existing clean-name presentation/search aliases.
Private pins/bookmarks, the texture and renderer are untouched; old Windows ZIPs
are not rewritten. The [November 20 review](../release/scientific-asset-review.md)
remains the historical baseline, not the status of the corrected source asset.

This folder documents the first-pass Moon asset workflow for Sol System Viewer. The rule for this feature is strict: Moon surface imagery comes from NASA SVS CGI Moon Kit only, and lunar feature labels come from the USGS/IAU Gazetteer only.

## Authoritative Sources

### NASA SVS CGI Moon Kit

- Source page: https://svs.gsfc.nasa.gov/4720/
- Asset family: NASA Scientific Visualization Studio CGI Moon Kit, ID 4720.
- Preferred raw texture: `lroc_color_16bit_srgb_8k.tif`.
- Acceptable runtime derivative: `public/assets/moon/textures/moon_color_8k.webp` generated from the NASA SVS texture.
- NASA notes: the color maps are built for 3D rendering from LRO Camera and LOLA-team data, and the color map is centered on 0 degrees longitude.

### USGS/IAU Gazetteer Moon GIS Data

- Source page: https://planetarynames.wr.usgs.gov/GIS_Downloads
- Moon shapefile URL: https://asc-planetarynames-data.s3.us-west-2.amazonaws.com/MOON_nomenclature_center_pts.zip
- Runtime label output: `public/assets/moon/labels/moon_iau_features.geojson`.
- Coordinate note from USGS GIS downloads: shapefile/KML downloads are east longitude and planetocentric latitude; bodies are cartographically treated as spheres except Mars.
- Label authority: USGS Gazetteer of Planetary Nomenclature on behalf of the IAU Working Group for Planetary System Nomenclature.

## Asset Structure

```text
public/assets/moon/
  textures/
    moon_color_8k.webp          # generated runtime texture, commit only if size is acceptable
  labels/
    moon_iau_features.geojson   # generated runtime labels from USGS/IAU shapefile
  source/
    lroc_color_16bit_srgb_8k.tif          # local only, ignored
    MOON_nomenclature_center_pts.zip      # local only, ignored
```

The requested folders exist at:

- `public/assets/moon/textures/`
- `public/assets/moon/labels/`
- `public/assets/moon/source/`

The backend serves `public/assets` at `/assets`, so the viewer tries:

- `/assets/moon/textures/moon_color_8k.webp`
- `/assets/moon/labels/moon_iau_features.geojson`

## What Stays Local vs Committed

### November 25 verification

The corrected runtime file is 9,875,209 bytes (5,544 fewer than before), with SHA-256
6be080ddb589dc223d876d0ba36eec5acefdbe0c4b74f811604cbdfe73154610.
Two preparations produced identical bytes. The independent source comparison and
old/new comparison cover all 9,085 records; only source-decoded text and preparation
metadata changed. Original sources remain local and unchanged.

Both installed Python environments passed 1,054 tests. JavaScript passed 100 tests,
React passed 11, and translation, TypeScript and production-build checks passed.
The existing 500 kB warning is unchanged. The 37-file packaged asset graph passes
strict verification, but this is not a rebuilt Windows executable. A second release
inventory's old label fingerprint was caught by the first full run and corrected;
the final full runs pass without removing tests.

An isolated offline desktop-backed HTTP check returned 200 for /health and /viewer
and served the corrected official name for feature 12458 (Reaumur C's accented
official name). Unit tests cover accented/unaccented searches and lunar navigation.
The browser helper failed to start with an invalid-directory error, so no fresh
interactive or FPS measurement is claimed. Renderer code and clean-name aliases
are unchanged. The temporary test server was stopped. Private owner data was not
used. Detailed evidence: pilot-data/release-review/lunar-utf8-20261125/.

### Distribution scope

Commit:

- `docs/assets/moon-assets.md`
- `scripts/prepare-moon-assets.js`
- `public/assets/moon/labels/moon_iau_features.geojson` if repository size remains acceptable
- `public/assets/moon/textures/moon_color_8k.webp` when generated from the NASA SVS 8K TIFF and small enough for normal Git
- `.gitkeep` files for empty asset directories

Keep local / ignored:

- `public/assets/moon/source/*`
- raw NASA `.tif`, `.tiff`, `.exr`, `.img`, `.lbl` files
- raw downloaded shapefile zips
- temporary extraction folders

Do not commit the raw 8K TIFF unless Git LFS is intentionally configured.

## Manual Download Instructions

1. Open the NASA SVS CGI Moon Kit page: https://svs.gsfc.nasa.gov/4720/
2. Download `lroc_color_16bit_srgb_8k.tif`.
3. Place it at `public/assets/moon/source/lroc_color_16bit_srgb_8k.tif`.
4. Open the USGS/IAU GIS downloads page: https://planetarynames.wr.usgs.gov/GIS_Downloads
5. Download the current Moon shapefile: `MOON_nomenclature_center_pts.zip`.
6. Place it at `public/assets/moon/source/MOON_nomenclature_center_pts.zip`.
7. Run the prep script from the repository root:

```powershell
node scripts/prepare-moon-assets.js
```

For label-only preparation without touching the texture, stage a candidate first:

```powershell
node scripts/prepare-moon-assets.js --labels-only --output pilot-data/moon-label-candidate.geojson
node --test scripts/moon-assets.test.mjs scripts/universal-search.test.mjs scripts/lunar-navigation.test.mjs
```

Omit --output only when deliberately replacing the runtime label file. The script
requires matching SHP/DBF/CPG files, preserves deleted-record alignment and rejects
truncated/mismatched records. It retains numeric scientific fields and original
source links. Preparation metadata records source SHA-256 and declared encoding;
unknown historical retrieval time stays null. Repeating preparation with the same
input produces the same bytes. No network request or new dependency is needed.

Optional path overrides:

```powershell
$env:MOON_RAW_TEXTURE = "C:\path\to\lroc_color_16bit_srgb_8k.tif"
$env:MOON_SHAPEFILE_ZIP = "C:\path\to\MOON_nomenclature_center_pts.zip"
node scripts/prepare-moon-assets.js
```

## Prep Script Requirements

The script intentionally avoids npm dependencies. It uses:

- Node.js built-ins for DBF/SHP point parsing.
- PowerShell/.NET `ZipFile` on Windows or `unzip` on other systems for zip extraction.
  Windows preparation validates archive paths/counts/sizes before extraction and
  uses a fresh ignored folder under the project source directory. It does not need
  the PowerShell Archive module or an execution-policy change.
- Optional ImageMagick `magick` for TIFF to WebP conversion.
- Optional Python/Pillow fallback when ImageMagick is unavailable.

If neither ImageMagick nor Python/Pillow is available, the script leaves the texture ungenerated and the viewer falls back to a neutral Moon material. Labels can still be generated.

## Attribution Guidance

The [2026-10-02 source-use review](../release/source-use-review-2026-10-02.md)
links the item-specific NASA SVS guidance and the Gazetteer's explicit public-domain
FAQ, and records current raw/runtime hashes. The current GeoJSON lacks a historical
download timestamp; do not invent one from its file modification or review date.
Record actual retrieval time, raw hashes and conversion command on the next
intentional preparation. This review did not replace the current assets.

In UI or release notes, credit:

- Moon texture: NASA Scientific Visualization Studio CGI Moon Kit, visualizer Ernie Wright, using Lunar Reconnaissance Orbiter Camera and LOLA-derived products.
- Lunar names: Gazetteer of Planetary Nomenclature, maintained by USGS Astrogeology Science Center on behalf of the IAU Working Group for Planetary System Nomenclature.

Do not imply that NASA or USGS endorses this application.

## Coordinate and Orientation Caveats

- The label GeoJSON stores coordinates as `[lon_east, lat_planetocentric]` in degrees.
- Longitudes may be in the 0 to 360 east-positive system provided by USGS.
- Rendering utilities normalize longitudes where needed for sphere placement.
- The first-pass Moon assumes a spherical Moon with planetocentric latitude and east-positive longitude.
- The NASA SVS texture is equirectangular and centered on 0 degrees longitude. If labels appear mirrored or shifted, inspect the `longitudeOffsetDegrees` and `flipEastLongitude` options in the lunar coordinate utility before changing data.
- This first pass does not implement libration, terrain displacement, or IAU body-fixed orientation relative to the live ephemeris frame.
