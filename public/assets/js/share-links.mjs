// Stable public IDs, never array indexes or renderer coordinates.
export function gazetteerId(sourceUrl) {
  return /^https?:\/\/planetarynames\.wr\.usgs\.gov\/Feature\/(\d+)\/?$/i.exec(String(sourceUrl))?.[1] ?? null;
}

export function readShareLink(search, page = "viewer") {
  const params = new URLSearchParams(search);
  const object = params.get("object"), lunar = params.get("lunar"), at = params.get("at");
  if (["object", "lunar", "at"].some(key => params.getAll(key).length > 1)) throw new Error("Shared link contains duplicate fields.");
  if (object !== null && !(page === "catalog" ? /^[1-9]\d{0,23}$/ : /^[a-z0-9_\-]{1,80}$/).test(object)) throw new Error("Invalid shared object identifier.");
  if (lunar !== null && (!/^\d{1,12}$/.test(lunar) || page !== "viewer" || object)) throw new Error("Invalid shared lunar feature identifier.");
  let atUtc = null;
  if (at !== null) {
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(at)) throw new Error("Shared time must explicitly be UTC (ending in Z).");
    const time = new Date(at), normalized = at.includes(".") ? at : at.replace("Z", ".000Z");
    if (!Number.isFinite(time.getTime()) || time.toISOString() !== normalized) throw new Error("Shared UTC date does not exist.");
    if (page === "viewer" && (time.getTime() < Date.parse("1800-01-01T00:00:00Z") || time.getTime() > Date.parse("2050-12-31T23:59:59Z"))) throw new Error("Viewer links support UTC dates from 1800 through 2050.");
    atUtc = time.toISOString();
  }
  return {object, lunar, atUtc};
}

export function makeShareLink(origin, {object, lunar, atUtc}, page = "viewer") {
  const url = new URL(page === "catalog" ? "/catalog" : "/viewer", origin);
  if (lunar) url.searchParams.set("lunar", lunar);
  else if (object) url.searchParams.set("object", object);
  else throw new Error("Select an object or an official lunar feature first.");
  if (atUtc) url.searchParams.set("at", new Date(atUtc).toISOString());
  readShareLink(url.search, page);
  return url.href;
}
