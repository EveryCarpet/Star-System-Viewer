import test from "node:test";
import assert from "node:assert/strict";
import { projectTeme } from "../public/assets/catalog/orbit-view.mjs";

test("TEME display transform is deterministic, unit-preserving and non-mutating",()=>{
  const position=[7000,2000,1000];
  assert.deepEqual(projectTeme(position,0,0),[7000,2000]);
  const rotated=projectTeme(position,Math.PI/2,Math.PI/2);
  assert.ok(Math.abs(rotated[0]+2000)<1e-9);
  assert.ok(Math.abs(rotated[1]+1000)<1e-9);
  assert.deepEqual(position,[7000,2000,1000]);
});

test("camera rotations preserve curved trajectories rather than altering orbit samples",()=>{
  const points=Array.from({length:73},(_,i)=>[7000*Math.cos(i*Math.PI/36),7000*Math.sin(i*Math.PI/36),0]);
  const original=structuredClone(points);
  for(let angle=0;angle<6;angle+=.2) points.forEach(point=>assert.ok(projectTeme(point,angle,.3).every(Number.isFinite)));
  assert.deepEqual(points,original);
  assert.ok(Math.abs(projectTeme(points[18],0,.3)[1])>6000);
});
