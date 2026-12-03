import test from "node:test";
import assert from "node:assert/strict";
import {clipPolylineToViewport, strokeDashedPolylineInViewport} from "../public/assets/js/viewport-paths.mjs";

test("a path surrounding the viewport without crossing it submits no geometry", () => {
  const points=[{x:-1e9,y:-1e9},{x:1e9,y:-1e9},{x:1e9,y:1e9},{x:-1e9,y:1e9},{x:-1e9,y:-1e9}];
  assert.deepEqual(clipPolylineToViewport(points,800,600),[]);
});

test("outside endpoints still draw a crossing segment and retain dash phase distance", () => {
  const points=[{x:-1e9,y:50},{x:1e9,y:50}];
  const original=structuredClone(points);
  const runs=clipPolylineToViewport(points,100,100,0);
  assert.deepEqual(runs,[{points:[{x:0,y:50},{x:100,y:50}],startDistancePx:1e9}]);
  assert.deepEqual(points,original);
});

test("connected visible segments stay connected; re-entry never creates a connecting chord", () => {
  const runs=clipPolylineToViewport([
    {x:10,y:10},{x:90,y:10},{x:110,y:10},{x:110,y:90},{x:90,y:90},{x:10,y:90},
  ],100,100,0);
  assert.deepEqual(runs,[
    {points:[{x:10,y:10},{x:90,y:10},{x:100,y:10}],startDistancePx:0},
    {points:[{x:100,y:90},{x:90,y:90},{x:10,y:90}],startDistancePx:190},
  ]);
});

test("vertical, reversed, diagonal and boundary segments clip correctly", () => {
  for (const [points,expected] of [
    [[{x:50,y:200},{x:50,y:-100}],[{x:50,y:100},{x:50,y:0}]],
    [[{x:-50,y:-50},{x:150,y:150}],[{x:0,y:0},{x:100,y:100}]],
    [[{x:0,y:20},{x:0,y:80}],[{x:0,y:20},{x:0,y:80}]],
  ]) assert.deepEqual(clipPolylineToViewport(points,100,100,0)[0].points,expected);
  assert.deepEqual(clipPolylineToViewport([{x:-1,y:-5},{x:-1,y:200}],100,100,0),[]);
  assert.deepEqual(clipPolylineToViewport([{x:-10,y:10},{x:10,y:-10}],100,100,0),[]);
});

test("padding preserves antialiasing, and invalid/degenerate geometry cannot poison a path", () => {
  assert.equal(clipPolylineToViewport([{x:-2,y:0},{x:-2,y:100}],100,100).length,1);
  assert.deepEqual(clipPolylineToViewport([{x:0,y:0},{x:0,y:0}],100,100),[]);
  assert.deepEqual(clipPolylineToViewport([],0,100),[]);
  const runs=clipPolylineToViewport([{x:0,y:0},{x:NaN,y:2},{x:20,y:20},{x:40,y:20}],100,100);
  assert.deepEqual(runs,[{points:[{x:20,y:20},{x:40,y:20}],startDistancePx:0}]);
});

test("dash offsets carry along clipped paths, including odd dash patterns", () => {
  for (const dash of [[4,8],[3,5,7]]) {
    const calls=[], context={
      lineDashOffset:2, save(){}, restore(){}, setLineDash(value){assert.deepEqual(value,dash);},
      beginPath(){},moveTo(x,y){calls.push(["move",x,y]);},lineTo(x,y){calls.push(["line",x,y]);},
      stroke(){calls.push(["stroke",this.lineDashOffset]);},
    };
    strokeDashedPolylineInViewport(context,[{x:-111,y:50},{x:150,y:50}],100,100,dash,0);
    const period=dash.reduce((a,b)=>a+b)*(dash.length%2?2:1);
    assert.deepEqual(calls,[["move",0,50],["line",100,50],["stroke",113%period]]);
  }
});

test("fully offscreen paths never call the Canvas stroke API", () => {
  strokeDashedPolylineInViewport({stroke(){assert.fail("offscreen stroke");}},
    [{x:1e9,y:1e9},{x:2e9,y:2e9}],800,600,[4,8]);
});

