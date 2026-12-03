import assert from "node:assert/strict";
import test from "node:test";
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import prep from "./prepare-moon-assets.js";
import {searchCandidates} from "../public/assets/js/universal-search.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
function temporaryFiles(t) {
  const parent = path.join(root, "pilot-data", "moon-prep-tests");
  fs.mkdirSync(parent, {recursive: true});
  const folder = fs.mkdtempSync(path.join(parent, "case-"));
  t.after(() => {
    assert.equal(path.dirname(fs.realpathSync(folder)), fs.realpathSync(parent));
    fs.rmSync(folder, {recursive: true, force: true});
  });
  return (name, data) => {const file = path.join(folder, name); fs.writeFileSync(file, data); return file;};
}
function dbf({deleted = false, invalid = false} = {}) {
  const fields = [["name", "C", 40], ["diameter", "N", 10]];
  const header = 33 + 32 * fields.length, length = 51;
  const data = Buffer.alloc(header + length * 2 + 1);
  data[0] = 3; data.writeUInt32LE(2, 4); data.writeUInt16LE(header, 8); data.writeUInt16LE(length, 10);
  fields.forEach(([name, type, size], index) => {
    const offset = 32 + index * 32;
    data.write(name, offset, "ascii"); data[offset + 11] = type.charCodeAt(0); data[offset + 16] = size;
  });
  data[header - 1] = 13;
  ["Synthetic Cr\u00e8me", "Synthetic Plain"].forEach((name, index) => {
    const offset = header + length * index;
    data.fill(32, offset, offset + length);
    data[offset] = deleted && index === 0 ? 42 : 32;
    data.write(name, offset + 1, "utf8"); data.write("5.5", offset + 41, "ascii");
  });
  if (invalid) data[header + 1] = 255;
  data[data.length - 1] = 26;
  return data;
}
function shp() {
  const data = Buffer.alloc(156);
  data.writeInt32BE(9994, 0); data.writeInt32BE(data.length / 2, 24);
  data.writeInt32LE(1000, 28); data.writeInt32LE(1, 32);
  for (let index = 0; index < 2; index++) {
    const offset = 100 + 28 * index;
    data.writeInt32BE(index + 1, offset); data.writeInt32BE(10, offset + 4);
    data.writeInt32LE(1, offset + 8); data.writeDoubleLE(10 + index, offset + 12); data.writeDoubleLE(20, offset + 20);
  }
  return data;
}
test("DBF uses declared UTF-8 bytes, including multibyte names", t => {
  const write = temporaryFiles(t), file = write("moon.dbf", dbf());
  for (const encoding of ["UTF-8", "utf8\n", "65001", "\uFEFFUTF-8"]) {
    const rows = prep.readDbf(file, encoding);
    assert.equal(rows[0].name, "Synthetic Cr\u00e8me");
    assert.equal(rows[0].diameter, 5.5);
    assert.equal(rows[1].name, "Synthetic Plain");
  }
});
test("missing or unsupported CPG never silently falls back to Latin-1", t => {
  const write = temporaryFiles(t), file = write("moon.dbf", dbf());
  for (const encoding of [undefined, "", "1252", "latin1"]) assert.throws(() => prep.readDbf(file, encoding), /refusing to guess/);
});
test("invalid UTF-8 fails rather than inventing replacement characters", t => {
  const write = temporaryFiles(t);
  assert.throws(() => prep.readDbf(write("moon.dbf", dbf({invalid: true})), "UTF-8"), /encoded data/);
});
test("deleted DBF rows preserve matching SHP positions", t => {
  const write = temporaryFiles(t);
  const rows = prep.readDbf(write("moon.dbf", dbf({deleted: true})), "UTF-8");
  const points = prep.readShpPoints(write("moon.shp", shp()));
  assert.equal(rows.length, 2); assert.equal(rows[0], null);
  const features = prep.buildFeatures(rows, points);
  assert.equal(features.length, 1);
  assert.equal(features[0].properties.name, "Synthetic Plain");
  assert.deepEqual(features[0].geometry.coordinates, [11, 20]);
  assert.throws(() => prep.buildFeatures(rows.slice(1), points), /counts differ/);
});
for (const damage of ["short", "count", "length", "terminator"]) {
  test(`malformed DBF ${damage} is rejected`, t => {
    const write = temporaryFiles(t); let data = dbf();
    if (damage === "short") data = data.subarray(0, 20);
    if (damage === "count") data.writeUInt32LE(30000, 4);
    if (damage === "length") data.writeUInt16LE(2, 10);
    if (damage === "terminator") data[96] = 0;
    assert.throws(() => prep.readDbf(write("moon.dbf", data), "UTF-8"), /DBF/);
  });
}
for (const damage of ["short", "count", "type", "nan"]) {
  test(`malformed SHP ${damage} is rejected`, t => {
    const write = temporaryFiles(t); let data = shp();
    if (damage === "short") data = data.subarray(0, 120);
    if (damage === "count") data.writeInt32BE(7, 100);
    if (damage === "type") data.writeInt32LE(11, 108);
    if (damage === "nan") data.writeDoubleLE(NaN, 112);
    assert.throws(() => prep.readShpPoints(write("moon.shp", data)), /SHP/);
  });
}
test("corrected official runtime names and aliases remain searchable", () => {
  const data = JSON.parse(fs.readFileSync(path.join(root, "public/assets/moon/labels/moon_iau_features.geojson"), "utf8"));
  assert.equal(data.metadata.source_encoding, "UTF-8");
  assert.equal(data.features.length, 9085);
  assert.equal(new Set(data.features.map(f => f.properties.link)).size, 9085);
  const candidates = data.features.map(f => ({name: f.properties.name, searchText: `${f.properties.name} ${f.properties.clean_name}`, id: f.properties.link}));
  for (const query of ["R\u00e9aumur C", "Reaumur C"]) {
    const result = searchCandidates(candidates, query)[0];
    assert.equal(result.name, "R\u00e9aumur C");
    assert.equal(result.id, "http://planetarynames.wr.usgs.gov/Feature/12458");
  }
  assert.equal(searchCandidates(candidates, "Mare Tranquillitatis")[0].name, "Mare Tranquillitatis");
});
