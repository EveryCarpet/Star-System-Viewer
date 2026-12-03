export const WORKSPACE_FORMAT = "ssv-personal-workspace";
export const MAX_RECORDS = 5000;
export const MAX_BACKUP_BYTES = 5 * 1024 * 1024;
export const COORDINATE_SYSTEM = "planetocentric-east-positive";

function object(value, keys, label) {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error(`Invalid ${label}.`);
  if (Object.keys(value).some(key => !keys.includes(key))) throw new Error(`Unsupported field in ${label}; no data was imported.`);
}
function text(value, maximum, label, required = false) {
  if (typeof value !== "string" || value.length > maximum || (required && !value.trim())) throw new Error(`Invalid ${label} (maximum ${maximum} characters).`);
  return value.trim();
}
function identifier(value, label) {
  if (typeof value !== "string" || !/^[a-zA-Z0-9_-]{1,80}$/.test(value)) throw new Error(`Invalid ${label}.`);
  return value;
}
function bodyId(value) {
  if (typeof value !== "string" || !/^[a-z0-9_-]{1,80}$/.test(value)) throw new Error("Invalid body identifier.");
  return value;
}
export function utcTimestamp(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(value)) throw new Error("Time must be an explicit UTC timestamp ending in Z.");
  const date = new Date(value), expected = value.includes(".") ? value : value.replace("Z", ".000Z");
  if (!Number.isFinite(date.getTime()) || date.toISOString() !== expected) throw new Error("UTC date does not exist.");
  return date.toISOString();
}
export function surfaceCoordinates(latitude, longitude) {
  if (typeof latitude !== "number" || !Number.isFinite(latitude) || Math.abs(latitude) > 90
      || typeof longitude !== "number" || !Number.isFinite(longitude) || Math.abs(longitude) > 180) {
    throw new Error("Latitude must be -90 to 90 degrees; east-positive longitude must be -180 to 180 degrees.");
  }
  return {latitude_deg: latitude, longitude_deg_east: longitude === 180 ? -180 : longitude};
}
export function validateTarget(target) {
  const keys = {
    body: ["kind", "body_id"], catalog: ["kind", "catalog_id"], lunar_feature: ["kind", "feature_id"],
    surface: ["kind", "body_id", "latitude_deg", "longitude_deg_east"],
  };
  if (!Object.hasOwn(keys,target?.kind)) throw new Error("Unsupported bookmark destination.");
  object(target, keys[target.kind], "bookmark destination");
  if (target.kind === "body") return {kind:"body", body_id:bodyId(target.body_id)};
  if (target.kind === "surface") return {kind:"surface", body_id:bodyId(target.body_id), ...surfaceCoordinates(target.latitude_deg, target.longitude_deg_east)};
  const field = target.kind === "catalog" ? "catalog_id" : "feature_id";
  const pattern = target.kind === "catalog" ? /^[1-9]\d{0,23}$/ : /^\d{1,12}$/;
  if (typeof target[field] !== "string" || !pattern.test(target[field])) throw new Error("Invalid catalog/feature identifier.");
  return {kind:target.kind, [field]:target[field]};
}
export function validateRecord(record) {
  const common = ["id", "kind", "name", "notes", "tags", "created_at_utc", "modified_at_utc"];
  const pin = record?.kind === "surface_annotation";
  if (!pin && record?.kind !== "bookmark") throw new Error("Unsupported saved-record type.");
  object(record, [...common, ...(pin
    ? ["body_id", "latitude_deg", "longitude_deg_east", "coordinate_system", "surface_model"]
    : ["target", "at_utc"])], "saved record");
  if (!Array.isArray(record.tags) || record.tags.length > 20) throw new Error("Use at most 20 tags.");
  const base = {
    id:identifier(record.id, "record ID"), kind:record.kind,
    name:text(record.name,120,"name",true), notes:text(record.notes,5000,"notes"),
    tags:[...new Set(record.tags.map(tag => text(tag,40,"tag",true)))],
    created_at_utc:utcTimestamp(record.created_at_utc), modified_at_utc:utcTimestamp(record.modified_at_utc),
  };
  if (base.modified_at_utc < base.created_at_utc) throw new Error("Modified date precedes creation date.");
  if (pin) {
    if (record.coordinate_system !== COORDINATE_SYSTEM || record.surface_model !== "sphere") throw new Error("Unsupported surface coordinate system or terrain model.");
    return {...base, body_id:bodyId(record.body_id), ...surfaceCoordinates(record.latitude_deg,record.longitude_deg_east),
      coordinate_system:COORDINATE_SYSTEM, surface_model:"sphere"};
  }
  return {...base, target:validateTarget(record.target), at_utc:record.at_utc === null ? null : utcTimestamp(record.at_utc)};
}
export function newRecord(kind, values, now = new Date(), id = globalThis.crypto.randomUUID()) {
  return validateRecord({id,kind,name:"Untitled",notes:"",tags:[],
    created_at_utc:now.toISOString(),modified_at_utc:now.toISOString(),...values});
}
export function parseBackup(json) {
  if (typeof json !== "string" || new TextEncoder().encode(json).length > MAX_BACKUP_BYTES) throw new Error("Backup exceeds the 5 MiB import limit.");
  let backup;
  try { backup = JSON.parse(json); } catch { throw new Error("The file is not valid JSON."); }
  object(backup, ["format", "schema_version", "exported_at_utc", "records"], "backup");
  if (backup.format !== WORKSPACE_FORMAT || backup.schema_version !== 1) throw new Error("Unsupported backup format/version. Existing data is unchanged.");
  utcTimestamp(backup.exported_at_utc);
  if (!Array.isArray(backup.records) || backup.records.length > MAX_RECORDS) throw new Error("A backup can contain at most 5,000 records.");
  const records = backup.records.map(validateRecord);
  if (new Set(records.map(record => record.id)).size !== records.length) throw new Error("Backup contains duplicate record IDs.");
  return records;
}
export function exportBackup(records, now = new Date()) {
  const backup = {format:WORKSPACE_FORMAT,schema_version:1,exported_at_utc:now.toISOString(),
    records:records.map(validateRecord).sort((a,b) => a.id.localeCompare(b.id))};
  const json = JSON.stringify(backup, null, 2);
  parseBackup(json);
  return json;
}
export const sameRecord = (a,b) => JSON.stringify(validateRecord(a)) === JSON.stringify(validateRecord(b));
export function mergeRecords(existing, incoming) {
  const map = new Map(existing.map(record => [record.id,record]));
  const additions = [];
  let unchanged = 0, conflicts = 0;
  for (const record of incoming) {
    const previous = map.get(record.id);
    if (!previous) { additions.push(record); map.set(record.id,record); }
    else if (sameRecord(previous,record)) unchanged++;
    else conflicts++; // Preserve local edits instead of trusting imported timestamps.
  }
  if (map.size > MAX_RECORDS) throw new Error("Import would exceed 5,000 saved records. Nothing was imported.");
  exportBackup([...map.values()]); // Keep the entire workspace exportable.
  return {additions, unchanged, conflicts};
}
