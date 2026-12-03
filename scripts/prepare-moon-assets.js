#!/usr/bin/env node
/*
  Prepare first-pass Moon runtime assets from official sources only.

  Inputs, by default:
    public/assets/moon/source/lroc_color_16bit_srgb_8k.tif
    public/assets/moon/source/MOON_nomenclature_center_pts.zip

  Outputs:
    public/assets/moon/textures/moon_color_8k.webp
    public/assets/moon/labels/moon_iau_features.geojson

  No npm dependencies are required. Texture conversion uses optional ImageMagick.
*/

const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const childProcess = require("node:child_process");

const repoRoot = path.resolve(__dirname, "..");
const assetRoot = path.join(repoRoot, "public", "assets", "moon");
const sourceDir = path.join(assetRoot, "source");
const textureDir = path.join(assetRoot, "textures");
const labelDir = path.join(assetRoot, "labels");

const rawTexturePath = process.env.MOON_RAW_TEXTURE || path.join(sourceDir, "lroc_color_16bit_srgb_8k.tif");
const shapefileZipPath = process.env.MOON_SHAPEFILE_ZIP || path.join(sourceDir, "MOON_nomenclature_center_pts.zip");
const runtimeTexturePath = path.join(textureDir, "moon_color_8k.webp");
const runtimeGeoJsonPath = path.join(labelDir, "moon_iau_features.geojson");

if (require.main === module) {
  try { main(); } catch (error) {
    console.error(`[moon-assets] ${error.message}`);
    process.exitCode = 1;
  }
}

function main(args = process.argv.slice(2)) {
  let labelsOnly = false;
  let output = runtimeGeoJsonPath;
  for (let index = 0; index < args.length; index += 1) {
    if (args[index] === "--labels-only") labelsOnly = true;
    else if (args[index] === "--output" && args[index + 1]) output = path.resolve(repoRoot, args[++index]);
    else throw new Error("Use --labels-only and optional --output <project-relative GeoJSON path>.");
  }
  const relativeOutput = path.relative(repoRoot, output);
  if (!relativeOutput || relativeOutput.startsWith("..") || path.isAbsolute(relativeOutput)) {
    throw new Error("Label output must remain inside the project.");
  }
  ensureDirectory(textureDir);
  ensureDirectory(labelDir);
  ensureDirectory(sourceDir);

  if (!labelsOnly) prepareTexture();
  prepareLabels(output);
}

function prepareTexture() {
  if (!fs.existsSync(rawTexturePath)) {
    console.warn(`[moon-assets] NASA texture not found: ${rawTexturePath}`);
    console.warn("[moon-assets] Download lroc_color_16bit_srgb_8k.tif from NASA SVS 4720 and place it in public/assets/moon/source/.");
    return;
  }

  if (hasCommand("magick")) {
    run("magick", [rawTexturePath, "-auto-orient", "-resize", "8192x4096>", "-quality", "86", runtimeTexturePath]);
    console.log(`[moon-assets] Wrote ${path.relative(repoRoot, runtimeTexturePath)} using ImageMagick.`);
    return;
  }

  const python = findPythonWithPillow();
  if (python) {
    const conversionScript = [
      "import sys",
      "from PIL import Image",
      "Image.MAX_IMAGE_PIXELS = None",
      "src, dst = sys.argv[1], sys.argv[2]",
      "with Image.open(src) as image:",
      "    image = image.convert('RGB') if image.mode not in ('RGB', 'RGBA') else image",
      "    image.save(dst, 'WEBP', quality=86, method=6)",
    ].join("\\n");
    run(python, ["-c", conversionScript, rawTexturePath, runtimeTexturePath]);
    console.log(`[moon-assets] Wrote ${path.relative(repoRoot, runtimeTexturePath)} using Python/Pillow.`);
    return;
  }

  console.warn("[moon-assets] Neither ImageMagick 'magick' nor Python/Pillow was found; skipping TIFF -> WebP texture generation.");
  console.warn("[moon-assets] The viewer will use its fallback Moon material until public/assets/moon/textures/moon_color_8k.webp exists.");
}

function prepareLabels(output = runtimeGeoJsonPath) {
  if (!fs.existsSync(shapefileZipPath)) {
    console.warn(`[moon-assets] USGS/IAU Moon shapefile not found: ${shapefileZipPath}`);
    console.warn("[moon-assets] Download MOON_nomenclature_center_pts.zip from the USGS GIS downloads page.");
    throw new Error("Label source is missing; existing runtime labels were not replaced.");
  }

  // Keep preparation and cleanup inside the ignored source folder, not a user profile.
  const tmpDir = fs.mkdtempSync(path.join(sourceDir, ".prepare-"));
  try {
    extractZip(shapefileZipPath, tmpDir);
    const shpPath = findFirstFile(tmpDir, ".shp");
    const dbfPath = findFirstFile(tmpDir, ".dbf");
    if (!shpPath || !dbfPath) {
      throw new Error("The zip did not contain both .shp and .dbf files.");
    }

    const cpgPath = dbfPath.slice(0, -4) + ".cpg";
    if (path.basename(shpPath, path.extname(shpPath)) !== path.basename(dbfPath, path.extname(dbfPath))
        || path.dirname(shpPath) !== path.dirname(dbfPath) || !fs.existsSync(cpgPath)) {
      throw new Error("Expected a matching SHP, DBF and source-declared CPG encoding.");
    }
    const rows = readDbf(dbfPath, fs.readFileSync(cpgPath, "utf8"));
    const points = readShpPoints(shpPath);
    const features = buildFeatures(rows, points);

    const geojson = {
      type: "FeatureCollection",
      name: "moon_iau_features",
      metadata: {
        source: "USGS/IAU Gazetteer of Planetary Nomenclature Moon center-point shapefile",
        source_url: "https://asc-planetarynames-data.s3.us-west-2.amazonaws.com/MOON_nomenclature_center_pts.zip",
        coordinate_system: "east-positive longitude, planetocentric latitude; Moon treated as a sphere per USGS GIS downloads note",
        generated_by: "scripts/prepare-moon-assets.js",
        source_encoding: "UTF-8",
        source_sha256: createHash("sha256").update(fs.readFileSync(shapefileZipPath)).digest("hex"),
        source_retrieved_at_utc: null,
        conversion_revision: "utf8-cpg-v1",
        feature_count: features.length,
      },
      features,
    };

    ensureDirectory(path.dirname(output));
    fs.writeFileSync(output, JSON.stringify(geojson), "utf8");
    console.log(`[moon-assets] Wrote ${path.relative(repoRoot, output)} with ${features.length} official features.`);
  } finally {
    if (path.dirname(fs.realpathSync(tmpDir)) !== fs.realpathSync(sourceDir)) {
      throw new Error("Refusing cleanup outside the preparation folder.");
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

function buildFeatures(rows, points) {
  if (rows.length !== points.length) throw new Error("SHP/DBF record counts differ; refusing to shift or truncate features.");
  return rows.flatMap((row, index) => {
    const point = points[index];
    return row && row.name && point && point.lon !== null && point.lat !== null ? [toFeature(row, point)] : [];
  });
}

function toFeature(row, point) {
  const lat = numberOrNull(row.center_lat) ?? point.lat;
  const lon = numberOrNull(row.center_lon) ?? point.lon;
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || lon < 0 || lon > 360) {
    throw new Error("Invalid lunar center latitude/longitude.");
  }
  const properties = {
    name: stringOrNull(row.name),
    clean_name: stringOrNull(row.clean_name),
    type: stringOrNull(row.type),
    code: stringOrNull(row.code),
    diameter_km: numberOrNull(row.diameter),
    lat_planetocentric: lat,
    lon_east: lon,
    approval_status: stringOrNull(row.approval),
    approval_date: stringOrNull(row.approvaldt),
    origin: stringOrNull(row.origin),
    quad_name: stringOrNull(row.quad_name),
    quad_code: stringOrNull(row.quad_code),
    link: stringOrNull(row.link),
    source_authority: "USGS/IAU Gazetteer of Planetary Nomenclature",
    raw: stripNulls(row),
  };

  return {
    type: "Feature",
    geometry: {
      type: "Point",
      coordinates: [lon, lat],
    },
    properties,
  };
}

function readShpPoints(filePath) {
  const data = fs.readFileSync(filePath);
  if (data.length < 100 || data.readInt32BE(0) !== 9994 || data.readInt32BE(24) * 2 !== data.length
      || data.readInt32LE(28) !== 1000 || data.readInt32LE(32) !== 1) {
    throw new Error("Expected a complete point SHP file.");
  }
  const points = [];
  let offset = 100;

  while (offset < data.length) {
    if (offset + 8 > data.length || points.length >= 20000) throw new Error("Invalid SHP record budget/header.");
    const recordNumber = data.readInt32BE(offset);
    const contentWords = data.readInt32BE(offset + 4);
    const contentBytes = contentWords * 2;
    offset += 8;

    if (recordNumber !== points.length + 1 || contentBytes < 4 || offset + contentBytes > data.length) {
      throw new Error("Truncated or invalid SHP record.");
    }

    const shapeType = data.readInt32LE(offset);
    if (shapeType === 1 && contentBytes === 20) {
      if (!Number.isFinite(data.readDoubleLE(offset + 4)) || !Number.isFinite(data.readDoubleLE(offset + 12))) {
        throw new Error("Non-finite SHP coordinate.");
      }
      points.push({
        lon: data.readDoubleLE(offset + 4),
        lat: data.readDoubleLE(offset + 12),
        shapeType,
        recordNumber,
      });
    } else if (shapeType === 0 && contentBytes === 4) {
      points.push({ lon: null, lat: null, shapeType, recordNumber });
    } else {
      throw new Error("Unsupported SHP record type.");
    }

    offset += contentBytes;
  }

  return points;
}

function readDbf(filePath, declaredEncoding) {
  if (!["UTF-8", "UTF8", "65001"].includes(String(declaredEncoding ?? "").replace(/^\uFEFF/, "").trim().toUpperCase())) {
    throw new Error("Expected source-declared UTF-8 CPG encoding; refusing to guess.");
  }
  const decoder = new TextDecoder("utf-8", { fatal: true });
  const data = fs.readFileSync(filePath);
  if (data.length < 33) throw new Error("Truncated DBF header.");
  const recordCount = data.readUInt32LE(4);
  const headerLength = data.readUInt16LE(8);
  const recordLength = data.readUInt16LE(10);
  if (recordCount < 1 || recordCount > 20000 || headerLength < 33 || (headerLength - 33) % 32
      || headerLength > data.length || data[headerLength - 1] !== 13
      || headerLength + recordCount * recordLength > data.length) throw new Error("Invalid DBF dimensions.");
  const fields = [];
  let offset = 32;

  while (offset < headerLength - 1) {
    const name = data.subarray(offset, offset + 11).toString("ascii").replace(/\0.*$/, "").trim();
    const type = String.fromCharCode(data[offset + 11]);
    const length = data[offset + 16];
    if (!name || !length || !["C", "N", "F"].includes(type) || fields.some(field => field.name === name)) {
      throw new Error("Unsupported or duplicate DBF field.");
    }
    fields.push({ name, type, length });
    offset += 32;
  }
  if (fields.reduce((sum, field) => sum + field.length, 1) !== recordLength) throw new Error("DBF field lengths do not match records.");

  const rows = [];
  let recordOffset = headerLength;
  for (let recordIndex = 0; recordIndex < recordCount; recordIndex += 1) {
    const record = data.subarray(recordOffset, recordOffset + recordLength);
    recordOffset += recordLength;
    if (record[0] === 0x2a) {
      rows.push(null); // Deleted records still occupy a corresponding SHP slot.
      continue;
    }
    if (record[0] !== 0x20) throw new Error("Invalid DBF deletion flag.");

    let cursor = 1;
    const row = {};
    for (const field of fields) {
      const raw = decoder.decode(record.subarray(cursor, cursor + field.length)).trim();
      row[field.name] = parseDbfValue(raw, field.type);
      cursor += field.length;
    }
    rows.push(row);
  }

  return rows;
}

function parseDbfValue(value, type) {
  if (value === "") {
    return null;
  }
  if (type === "N" || type === "F") {
    const next = Number(value);
    if (!Number.isFinite(next)) throw new Error("Invalid DBF number.");
    return next;
  }
  return value;
}

function stringOrNull(value) {
  return typeof value === "string" && value.length > 0 ? value : null;
}

function numberOrNull(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function stripNulls(value) {
  const next = {};
  for (const [key, entry] of Object.entries(value)) {
    if (entry !== null && entry !== undefined && entry !== "") {
      next[key] = entry;
    }
  }
  return next;
}

function extractZip(zipPath, destination) {
  if (process.platform === "win32") {
    // Use .NET directly: some Windows installations cannot load the Archive module.
    // Check the small official archive before extracting into the fresh local folder.
    run("powershell", ["-NoProfile", "-Command", [
      "$ErrorActionPreference='Stop'",
      "Add-Type -AssemblyName System.IO.Compression.FileSystem",
      `$source=${quotePowerShell(zipPath)}`,
      `$target=${quotePowerShell(destination)}`,
      "$archive=[IO.Compression.ZipFile]::OpenRead($source)",
      "try {",
      " if($archive.Entries.Count -gt 32){throw 'Too many archive members'}",
      " $total=0; $seen=@{}",
      " foreach($entry in $archive.Entries){",
      "  $full=[IO.Path]::GetFullPath((Join-Path $target $entry.FullName))",
      "  if(-not $full.StartsWith($target+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or $entry.FullName.Contains(':') -or $seen.ContainsKey($full)){throw 'Unsafe archive path'}",
      "  $seen[$full]=$true; $total+=$entry.Length",
      "  if($entry.Length -le 0 -or $entry.Length -gt 32MB -or (($entry.ExternalAttributes -shr 16) -band 61440) -eq 40960){throw 'Unsupported archive member'}",
      " }",
      " if($total -gt 64MB){throw 'Archive exceeds preparation budget'}",
      "} finally {$archive.Dispose()}",
      "[IO.Compression.ZipFile]::ExtractToDirectory($source,$target)",
    ].join("\n")]);
    return;
  }
  run("unzip", ["-q", "-o", zipPath, "-d", destination]);
}

function findFirstFile(root, extension) {
  const entries = fs.readdirSync(root, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = path.join(root, entry.name);
    if (entry.isDirectory()) {
      const nested = findFirstFile(fullPath, extension);
      if (nested) return nested;
    } else if (entry.name.toLowerCase().endsWith(extension)) {
      return fullPath;
    }
  }
  return null;
}

function findPythonWithPillow() {
  const candidates = [
    process.env.PYTHON,
    path.join(repoRoot, "backend", ".venv", process.platform === "win32" ? "Scripts" : "bin", process.platform === "win32" ? "python.exe" : "python"),
    "python",
    "python3",
  ].filter(Boolean);

  for (const candidate of candidates) {
    const result = childProcess.spawnSync(candidate, ["-c", "import PIL"], { stdio: "ignore" });
    if (result.status === 0) {
      return candidate;
    }
  }
  return null;
}

function hasCommand(command) {
  const check = process.platform === "win32" ? "where" : "command";
  const args = process.platform === "win32" ? [command] : ["-v", command];
  const result = childProcess.spawnSync(check, args, { stdio: "ignore", shell: process.platform !== "win32" });
  return result.status === 0;
}

function run(command, args) {
  const result = childProcess.spawnSync(command, args, { stdio: "inherit" });
  if (result.status !== 0) {
    throw new Error(`${command} exited with status ${result.status}`);
  }
}

function ensureDirectory(directory) {
  fs.mkdirSync(directory, { recursive: true });
}

function quotePowerShell(value) {
  return `'${String(value).replace(/'/g, "''")}'`;
}

module.exports = { readDbf, readShpPoints, buildFeatures, toFeature };
