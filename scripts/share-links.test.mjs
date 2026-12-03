import assert from "node:assert/strict";
import test from "node:test";
import {readShareLink, makeShareLink, gazetteerId} from "../public/assets/js/share-links.mjs";

test("body links preserve a stable ID and explicit UTC", () => {
  const url=new URL(makeShareLink("https://example.test/other?secret=ignored", {object:"earth", atUtc:"2026-09-01T12:00:00Z"}));
  assert.equal(url.pathname, "/viewer");
  assert.deepEqual(readShareLink(url.search), {object:"earth", lunar:null, atUtc:"2026-09-01T12:00:00.000Z"});
  assert.ok(!url.href.includes("secret"));
});
test("official lunar IDs do not depend on feature order", () => {
  const id=gazetteerId("https://planetarynames.wr.usgs.gov/Feature/3691");
  assert.equal(id,"3691");
  assert.equal(gazetteerId("http://planetarynames.wr.usgs.gov/Feature/3691"),"3691");
  assert.equal(gazetteerId("https://unofficial.test/Feature/3691"),null);
  const url=new URL(makeShareLink("https://example.test", {lunar:id}));
  assert.equal(readShareLink(url.search).lunar,"3691");
});
test("catalog IDs support more than legacy five digits", () => {
  const url=new URL(makeShareLink("https://example.test",{object:"123456789012345678901234"},"catalog"));
  assert.equal(readShareLink(url.search,"catalog").object,"123456789012345678901234");
});
test("invalid and ambiguous links fail clearly", () => {
  for(const query of ["?at=2026-09-01T12:00:00", "?at=2026-02-30T12:00:00Z",
    "?at=1700-01-01T00:00:00Z","?object=earth&object=moon","?object=<script>",
    "?lunar=1&object=moon","?lunar=arbitrary","?object="]) assert.throws(()=>readShareLink(query),undefined,query);
  assert.throws(()=>readShareLink("?lunar=3691","catalog"));
  assert.throws(()=>readShareLink("?object=0","catalog"));
  assert.throws(()=>makeShareLink("https://example.test",{}));
});
