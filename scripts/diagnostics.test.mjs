import "./load-test-languages.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {diagnosticPresentation, diagnosticNotice, diagnosticHtml} from "../public/assets/js/diagnostics.mjs";
import {LANGUAGES,t} from "../public/assets/js/i18n.mjs";
import {describeBodyData} from "../public/assets/js/data-status.mjs";

const source="Local high-precision JPL Development Ephemeris state evaluated at TDB; Earth and Moon are separate center states.";
test("known provider diagnostics translate in all five languages with their source unchanged",()=>{
  for(const {id} of LANGUAGES.filter(language=>language.id!=="en")) {
    const result=diagnosticPresentation(source,id);
    assert.equal(result.status,"translated");
    assert.equal(result.original,source);
    assert.notEqual(result.translated,source);
    assert.ok(result.translated.includes("TDB"));
  }
  assert.equal(diagnosticPresentation(source,"en").status,"original");
  assert.equal(diagnosticPresentation(source,"unsupported").status,"original");
});
test("unknown diagnostics and whitespace remain verbatim, not disguised as translations",()=>{
  const original="Unexpected provider error.\n\n  Status: XYZ; code 123.456";
  assert.deepEqual(diagnosticPresentation(original,"es"),{original,translated:original,status:"unavailable"});
  assert.notEqual(diagnosticNotice("unavailable","es"),diagnosticNotice("unavailable","en"));
});
test("mixed diagnostics preserve unknown clauses and original separators",()=>{
  const original="Calculated state.\n\nUnknown error 123.456.";
  const result=diagnosticPresentation(original,"fr");
  assert.equal(result.status,"partial");
  assert.equal(result.original,original);
  assert.equal(result.translated,t("Calculated state.",{},"fr")+"\n\nUnknown error 123.456.");
});
test("barycenter and propagated-age caveats are not lost during translation",()=>{
  for(const {id} of LANGUAGES.filter(language=>language.id!=="en")) {
    for(const message of [
      "DE440s contains planetary-system barycenter segments, rather than center-of-body segments, for Mars, Jupiter, Saturn, Uranus, and Neptune; those five display states are identified as system barycenters.",
      "Requested UTC is more than seven days from the element epoch; refresh or inspect near that epoch.",
      "SATCAT reports NIE: public elements unavailable. No trajectory is inferred.",
    ]) {
      const result=diagnosticPresentation(message,id);
      assert.equal(result.status,"translated");
      assert.equal(result.original,message);
    }
  }
});
test("clock status retains its ISO epoch, with display-only isolation in Arabic",()=>{
  const epoch="2026-09-11T12:34:56Z";
  const value=describeBodyData({time_mode:"simulation",state_vector:{epoch_utc:epoch,position_km:{x_km:1,y_km:2,z_km:3}}});
  const result=diagnosticPresentation(value,"ar");
  assert.equal(result.status,"translated");
  assert.ok(result.translated.includes("\u2068"+epoch+"\u2069"));
  assert.equal(result.original,value);
  assert.ok(!result.original.includes("\u2068"));
});
test("only recognized diagnostic wrappers recurse; unknown detail is disclosed",()=>{
  const prefix="High-precision local ephemeris was unavailable; the approximate provider was used instead. Reason: ";
  assert.equal(diagnosticPresentation(prefix+"Local DE440s kernel not found. The host must install the documented kernel.","fr").status,"translated");
  const raw=prefix+"UNKNOWN <script> Earth 3.14";
  const result=diagnosticPresentation(raw,"fr");
  assert.equal(result.status,"partial");
  assert.ok(result.translated.endsWith("UNKNOWN <script> Earth 3.14"));
  assert.equal(result.original,raw);
});
test("HTML adapter escapes raw diagnostics; translations never become executable markup",()=>{
  const rendered=diagnosticHtml('"><script>alert(1)</script>&');
  assert.ok(!rendered.includes("<script>"));
  assert.ok(rendered.includes("&quot;&gt;&lt;script&gt;"));
});
test("wrapped legacy prose matches without changing the source",()=>{
  const key="This is an evolving exploration prototype, not a spacecraft navigation, collision-avoidance or mission-planning service. It is not an operational GPS network. Public catalog coverage is not a complete census of objects in space, and missing positions are never filled with invented coordinates.";
  const wrapped=key.replaceAll(". ",".\n  ");
  const result=diagnosticPresentation(wrapped,"fr");
  assert.equal(result.original,wrapped);
  assert.equal(result.status,"translated");
});
