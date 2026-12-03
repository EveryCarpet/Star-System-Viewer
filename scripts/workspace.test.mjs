import assert from "node:assert/strict";
import test from "node:test";
import {newRecord, validateRecord, validateTarget, utcTimestamp, surfaceCoordinates, exportBackup, parseBackup, mergeRecords, COORDINATE_SYSTEM} from "../public/assets/js/workspace-model.mjs";
import {lunarSurfaceNormal, coordinatesFromLunarNormal, pickLunarCoordinates} from "../public/assets/js/surface-coordinates.mjs";
import {rotateNormalForCamera} from "../public/assets/js/lunar-navigation.mjs";
import {openWorkspaceStore} from "../public/assets/js/workspace-store.mjs";
const when = new Date("2026-09-01T12:00:00Z");
const pin = (id="pin-one", body_id="moon") => newRecord("surface_annotation",{
  name:"Private crater",body_id,latitude_deg:8.5,longitude_deg_east:31.4,
  coordinate_system:COORDINATE_SYSTEM,surface_model:"sphere"},when,id);
const bookmark = target => newRecord("bookmark",{name:"Earth",target,at_utc:when.toISOString()},when,"bookmark-one");
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-9, `${a} differs from ${b}`);

test("pins are generic body-fixed surface annotations, not official features", () => {
  assert.equal(validateRecord(pin()).body_id,"moon");
  assert.equal(validateRecord(pin("mars-pin","mars")).body_id,"mars");
  assert.equal(pin().surface_model,"sphere");
  assert.throws(()=>validateRecord({...pin(),source:"USGS"}),/Unsupported field/);
  assert.throws(()=>validateRecord({...pin(),elevation:150}),/Unsupported field/);
});
test("explicit degree bounds and canonical antimeridian", () => {
  assert.deepEqual(surfaceCoordinates(90,180),{latitude_deg:90,longitude_deg_east:-180});
  for (const [lat,lon] of [[91,0],[0,181],[NaN,0],[0,Infinity],["0",0]]) assert.throws(()=>surfaceCoordinates(lat,lon));
  assert.throws(()=>validateRecord({...pin(),coordinate_system:"geocentric"}),/coordinate/);
});
test("typed destinations preserve long catalog IDs and reject arbitrary URLs", () => {
  for (const target of [{kind:"body",body_id:"earth"},{kind:"catalog",catalog_id:"123456789012345678901234"},
    {kind:"lunar_feature",feature_id:"3691"},{kind:"surface",body_id:"moon",latitude_deg:0,longitude_deg_east:0}]) {
    assert.deepEqual(bookmark(target).target,target);
  }
  assert.throws(()=>validateTarget({kind:"url",url:"javascript:alert(1)"}));
  assert.throws(()=>validateTarget({kind:"body",body_id:"earth",url:"https://example.com"}));
  assert.throws(()=>validateTarget({kind:"catalog",catalog_id:25544}));
  assert.throws(()=>validateTarget({kind:"__proto__"}));
});
test("UTC never relies on browser local time, and dates must exist", () => {
  assert.equal(utcTimestamp("2026-09-01T12:00:00Z"),when.toISOString());
  for (const input of ["2026-09-01T12:00:00","2026-02-30T12:00:00Z","bad"]) assert.throws(()=>utcTimestamp(input));
  assert.throws(()=>validateRecord({...pin(),modified_at_utc:"2025-01-01T00:00:00Z"}),/precedes/);
  assert.equal(validateRecord({...bookmark({kind:"body",body_id:"earth"}),at_utc:null}).at_utc,null);
});
test("versioned export/import round-trips coordinates and private notes exactly", () => {
  const original = {...pin(),notes:"Line 1\nLine 2: <img src=x>",tags:["survey","future"]};
  assert.deepEqual(parseBackup(exportBackup([original],when)),[original]);
  const data = JSON.parse(exportBackup([pin()],when));
  assert.throws(()=>parseBackup(JSON.stringify({...data,schema_version:2})),/version/);
  assert.throws(()=>parseBackup(JSON.stringify({...data,records:[pin(),pin()]})),/duplicate/);
  assert.throws(()=>parseBackup("{"));
  assert.throws(()=>parseBackup("x".repeat(5*1024*1024+1)),/limit/);
});
test("import conflicts retain local edits, not the newest untrusted timestamp", () => {
  const plan=mergeRecords([pin()],[{...pin(),notes:"imported change",modified_at_utc:"2099-01-01T00:00:00Z"},pin("pin-two")]);
  assert.equal(plan.conflicts,1); assert.equal(plan.additions.length,1);
  assert.equal(mergeRecords([pin()],[pin()]).unchanged,1);
});
test("surface conversion round-trip and outside-disc rejection", () => {
  for (const [lat,lon] of [[0,0],[8.5,31.4],[-32.1,-130],[89.9,179.9]]) {
    const coordinates=coordinatesFromLunarNormal(lunarSurfaceNormal(lat,lon));
    close(coordinates.latitude_deg,lat); close(coordinates.longitude_deg_east,lon);
  }
  assert.equal(pickLunarCoordinates(300,100,{x:100,y:100,visualRadius:100},n=>n),null);
  assert.equal(coordinatesFromLunarNormal({x:0,y:0,z:0}),null);
});
test("screen picking survives pan, zoom, pitch, yaw and roll with 1e-9-degree tolerance", () => {
  for (const angles of [{yaw:0,pitch:0,roll:0},{yaw:32,pitch:23,roll:45},{yaw:180,pitch:130,roll:-50}]) {
    const basis = [{x:1,y:0,z:0},{x:0,y:1,z:0},{x:0,y:0,z:1}].map(n=>rotateNormalForCamera(n,angles));
    const inverse = n => ({x:n.x*basis[0].x+n.y*basis[0].y+n.z*basis[0].z,
      y:n.x*basis[1].x+n.y*basis[1].y+n.z*basis[1].z,z:n.x*basis[2].x+n.y*basis[2].y+n.z*basis[2].z});
    const normal=inverse({x:.2,y:.3,z:Math.sqrt(.87)});
    const expected=coordinatesFromLunarNormal(normal);
    for(const disc of [{x:100,y:90,visualRadius:50},{x:420,y:810,visualRadius:1600}]) {
      const actual=pickLunarCoordinates(disc.x+.2*disc.visualRadius,disc.y-.3*disc.visualRadius,disc,inverse);
      close(actual.latitude_deg,expected.latitude_deg); close(actual.longitude_deg_east,expected.longitude_deg_east);
    }
  }
});
test("storage denial is explicit rather than claiming a memory-only save is persistent", async () => {
  await assert.rejects(openWorkspaceStore({factory:null}),/IndexedDB is unavailable/);
});
