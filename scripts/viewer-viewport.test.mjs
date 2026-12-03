import test from "node:test";
import assert from "node:assert/strict";
import {resizeViewportPan,viewportBaseScale} from "../public/assets/js/viewer-viewport.mjs";

test("viewport scale preserves the existing projection padding and minimum",()=>{
  assert.equal(viewportBaseScale(690,1000),269);
  assert.equal(viewportBaseScale(1170,1080),464);
  assert.equal(viewportBaseScale(20,20),20);
});

test("resize preserves the world-space center, including off-center manual panning",()=>{
  const previous={widthPx:690,heightPx:1000},next={widthPx:1170,heightPx:1080};
  const pan={x:-42000,y:17000},before={...pan};
  const moved=resizeViewportPan(pan,previous,next);
  for(const axis of ["x","y"])
    assert.ok(Math.abs(moved[axis]/viewportBaseScale(next.widthPx,next.heightPx)
      - pan[axis]/viewportBaseScale(previous.widthPx,previous.heightPx))<1e-10);
  assert.deepEqual(pan,before);
  const restored=resizeViewportPan(moved,next,previous);
  assert.ok(Math.abs(restored.x-pan.x)<1e-8 && Math.abs(restored.y-pan.y)<1e-8);
});

test("density-only changes do not pan and temporary zero-size layouts are ignored",()=>{
  const size={widthPx:690,heightPx:1000},pan={x:123,y:-456};
  assert.deepEqual(resizeViewportPan(pan,size,size),pan);
  for(const invalid of [null,{widthPx:0,heightPx:800},{widthPx:Infinity,heightPx:800}])
    assert.deepEqual(resizeViewportPan(pan,invalid,size),pan);
});

