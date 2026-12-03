// Scientific vectors remain unchanged. This is only a fixed-offset display transform.
export function isFixedReference(object) {
  return Boolean(object?.reference_parent || object?.reference_only);
}

export function referenceOffsetKm(snapshot, parentId, snapshotParent) {
  const anchor = snapshot?.reference_parent;
  const child = snapshot?.state_vector;
  let parent = snapshotParent?.state_vector;
  if (anchor) {
    parent = anchor.state_vector;
    if (anchor.object_id !== parentId || !child || !parent
        || parent.epoch_utc !== child.epoch_utc
        || parent.reference_frame !== child.reference_frame
        || parent.origin_body !== child.origin_body
        || parent.units?.distance !== "kilometer" || child.units?.distance !== "kilometer") return null;
  }
  const left = child?.position_km, right = parent?.position_km;
  if (!left || !right || !["x_km","y_km","z_km"].every(key =>
      Number.isFinite(left[key]) && Number.isFinite(right[key]))) return null;
  return {x_km:left.x_km-right.x_km, y_km:left.y_km-right.y_km, z_km:left.z_km-right.z_km};
}

// Apply the same display placement before the first clock response and thereafter.
// The scientific state and its fixed epoch are never rewritten.
export function placeReferenceObjects(objects) {
  const byId = new Map(objects.map(object => [object.object_id, object]));
  return objects.map(object => {
    const anchor = object.reference_parent;
    if (!anchor) return object;
    const parent = byId.get(anchor.object_id);
    const offset = referenceOffsetKm(object, anchor.object_id);
    const position = parent?.display_position_km ?? parent?.state_vector?.position_km;
    if (!offset || !position || !["x_km", "y_km", "z_km"].every(key => Number.isFinite(position[key]))) return object;
    return {...object, time_mode: "parent-relative-snapshot", display_position_km: {
      x_km: position.x_km + offset.x_km,
      y_km: position.y_km + offset.y_km,
      z_km: position.z_km + offset.z_km,
    }};
  });
}

