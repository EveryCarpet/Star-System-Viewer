// Presentation only: never infer a new position or scientific accuracy from cache age.
export function describeBodyData(object, {calculationFailed = false} = {}) {
  const epoch = object?.state_vector?.epoch_utc || "unavailable";
  const position = object?.state_vector?.position_km;
  if (!position || !["x_km", "y_km", "z_km"].every(key => Number.isFinite(position[key]))) {
    return "Position unavailable. A catalog record alone does not locate an object.";
  }
  if (object.reference_only && !object.reference_parent) {
    return `Fixed-epoch reference, not the current position. Scientific vector epoch: ${epoch}. Not recalculated when the simulation clock changes; no remote sync has occurred.`;
  }
  if (object.reference_parent) {
    return `Fixed-epoch surface reference, not the current position. Scientific vector epoch: ${epoch}. Only display placement follows the parent; no remote sync has occurred.`;
  }
  if (object.time_mode === "simulation") {
    const approximate = /approximate/i.test(object.data_quality?.label || "");
    return (calculationFailed
      ? "Update failed: retaining the previous calculation."
      : approximate ? "Approximate calculated state." : "Calculated state.")
      + ` Evaluated at ${epoch}; not a live measurement. The clock can advance between calculations.`;
  }
  const behavior = object.time_mode === "parent-relative-snapshot"
    ? "Cached offset / display approximation. Only the marker follows its parent; this is not a new orbital calculation."
    : "Cached snapshot. Not recalculated when the simulation clock changes.";
  return `${behavior} Scientific vector epoch: ${epoch}. Cache ingestion is not the upstream source-update time.`;
}

export function describeCatalogCoverage(status) {
  const count = value => Number.isSafeInteger(value) && value >= 0 ? value.toLocaleString("en-US") : "unknown";
  return `Artificial-object coverage: ${count(status?.catalog_count)} catalog records; ${count(status?.cached_element_count)} cached orbital-element sets. Neither count means current usable positions. Each selected orbit is checked separately.`;
}

export function describeOrbitData(snapshot) {
  if (!snapshot?.position_km) {
    return "Position unavailable at this inspection time. No marker is invented; the catalog record remains inspectable.";
  }
  return `Propagated estimate at ${snapshot.requested_utc || "unknown UTC"} from elements dated ${snapshot.source_epoch_utc || "unknown UTC"}. Not a live measurement or an accuracy guarantee; see the source warnings.`;
}
