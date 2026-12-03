import assert from "node:assert/strict";
import test from "node:test";
import {isFixedReference, placeReferenceObjects, referenceOffsetKm} from "../public/assets/js/reference-positions.mjs";

function state(x) {
  return {epoch_utc:"2025-01-01T00:00:00Z", reference_frame:"ECLIPJ2000", origin_body:"Sun",
    units:{distance:"kilometer"}, position_km:{x_km:x, y_km:0, z_km:0}};
}
function moon() {
  return {object_id:"moon", state_vector:state(15), reference_parent:{object_id:"earth", state_vector:state(10)}};
}

test("fixed reference uses its same-epoch physical parent, never the current Earth snapshot", () => {
  const child = moon(), original = structuredClone(child);
  assert.deepEqual(referenceOffsetKm(child, "earth", {state_vector:state(900)}), {x_km:5, y_km:0, z_km:0});
  const parent = {object_id:"earth", state_vector:state(100)};
  const placed = placeReferenceObjects([parent, child]);
  assert.deepEqual(placed[1].display_position_km, {x_km:105, y_km:0, z_km:0});
  assert.deepEqual(child, original);
  assert.strictEqual(placed[0], parent);
  assert.equal(isFixedReference(placed[1]), true);
  assert.equal(placed[1].time_mode, "parent-relative-snapshot");
});

for (const field of ["epoch_utc", "reference_frame", "origin_body", "units", "nonfinite", "parent_id"]) {
  test(`invalid reference ${field} is not silently placed`, () => {
    const child = moon();
    const anchor = child.reference_parent;
    if (field === "nonfinite") anchor.state_vector.position_km.x_km = NaN;
    else if (field === "units") anchor.state_vector.units.distance = "AU";
    else if (field === "parent_id") anchor.object_id = "mars";
    else anchor.state_vector[field] = "wrong";
    assert.equal(referenceOffsetKm(child, "earth"), null);
    assert.equal(placeReferenceObjects([{object_id:"earth", state_vector:state(100)}, child])[1].display_position_km, undefined);
  });
}

test("normal cached offsets remain compatible and missing parents degrade without mutation", () => {
  const child = {object_id:"cached-moon", state_vector:state(15)};
  assert.deepEqual(referenceOffsetKm(child, "earth", {state_vector:state(10)}), {x_km:5, y_km:0, z_km:0});
  assert.strictEqual(placeReferenceObjects([child])[0], child);
  const reference = moon();
  assert.strictEqual(placeReferenceObjects([reference])[0], reference);
  assert.equal(isFixedReference(child), false);
});

test("unparented asteroid references retain their original scientific and display location", () => {
  const object = {object_id:"ceres", reference_only:true, state_vector:state(123)};
  assert.equal(isFixedReference(object), true);
  assert.strictEqual(placeReferenceObjects([object])[0], object);
});
