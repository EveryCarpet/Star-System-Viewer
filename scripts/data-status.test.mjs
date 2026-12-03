import assert from "node:assert/strict";
import test from "node:test";
import {describeBodyData, describeCatalogCoverage, describeOrbitData} from "../public/assets/js/data-status.mjs";
import {createBugReport} from "../public/assets/js/bug-report.mjs";
const body = {time_mode:"simulation", state_vector:{epoch_utc:"1900-01-01T00:00:00Z", position_km:{x_km:0, y_km:0, z_km:0}}};

test("historical calculations are not classified stale based on today's wall time", () => {
  const status = describeBodyData(body);
  assert.match(status, /Calculated state/);
  assert.match(status, /1900-01-01/);
  assert.doesNotMatch(status, /stale|expired/);
  assert.match(status, /not a live measurement/);
});
test("fallback and retained failures are disclosed", () => {
  assert.match(describeBodyData({...body, data_quality:{label:"Approximate JPL model"}}), /Approximate calculated/);
  assert.match(describeBodyData(body, {calculationFailed:true}), /Update failed: retaining/);
});
test("cached scientific and parent-relative display states stay distinct", () => {
  assert.match(describeBodyData({...body, time_mode:"snapshot"}), /Not recalculated/);
  assert.match(describeBodyData({...body, time_mode:"parent-relative-snapshot"}), /Only the marker follows/);
  assert.match(describeBodyData({...body, time_mode:"snapshot"}), /not the upstream/);
  assert.match(describeBodyData({}), /Position unavailable/);
});

test("bundled surface references are not mislabeled as a cached sync or current position", () => {
  const result = describeBodyData({...body, reference_parent:{object_id:"earth"}});
  assert.match(result, /Fixed-epoch surface reference/);
  assert.match(result, /not the current position/);
  assert.match(result, /1900-01-01/);
  assert.match(result, /no remote sync/);
  assert.doesNotMatch(result, /Cached|Cache ingestion/);
});

test("fixed asteroid references never claim a current propagated position or a translated parent", () => {
  const status = describeBodyData({...body, reference_only:true});
  assert.match(status, /not the current position/);
  assert.match(status, /Not recalculated/);
  assert.doesNotMatch(status, /follows the parent|Cached/);
});
test("catalog coverage does not promise usable positions or assume unknown means zero", () => {
  assert.match(describeCatalogCoverage({catalog_count:70580, cached_element_count:1}), /70,580 catalog records; 1 cached/);
  assert.match(describeCatalogCoverage({}), /unknown catalog/);
  assert.match(describeCatalogCoverage({catalog_count:0, cached_element_count:0}), /0 catalog records; 0 cached/);
  assert.match(describeCatalogCoverage({catalog_count:-1}), /unknown catalog/);
});
test("SGP4 estimates and unavailable records are labeled independently", () => {
  assert.match(describeOrbitData({}), /No marker is invented/);
  const text = describeOrbitData({position_km:[1,2,3],requested_utc:"2026-09-01T00:00:00Z",source_epoch_utc:"2026-08-31T00:00:00Z"});
  assert.match(text, /2026-09-01/); assert.match(text, /2026-08-31/);
  assert.match(text, /accuracy guarantee/);
});
test("local report export is deterministic and contains only explicit fields", () => {
  const report = createBugReport({summary:" Test ", steps:"Click Earth", actual:"Nothing happens", privateToken:"excluded", url:"excluded"}, new Date("2026-09-06T00:00:00Z"));
  assert.equal(report.summary,"Test");
  assert.equal(report.created_at_utc,"2026-09-06T00:00:00.000Z");
  assert.deepEqual(Object.keys(report), ["schema_version","application","created_at_utc","summary","steps","actual","expected","context"]);
  assert.equal(report.context,"");
});
test("report validates required fields, size, types and dates", () => {
  const input = {summary:"Test",steps:"Click",actual:"Failure"};
  assert.throws(()=>createBugReport({...input,summary:" "}),/summary/);
  assert.throws(()=>createBugReport({...input,context:"x".repeat(2001)}),/2000/);
  assert.throws(()=>createBugReport({...input,actual:{}}),/Invalid actual/);
  assert.throws(()=>createBugReport(input,new Date("invalid")),/date/);
});
