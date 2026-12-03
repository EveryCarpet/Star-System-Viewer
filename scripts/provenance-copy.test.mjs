import "./load-test-languages.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {messages} from "../public/assets/js/ui-messages.mjs";
import {LANGUAGES, t} from "../public/assets/js/i18n.mjs";
import {diagnosticPresentation} from "../public/assets/js/diagnostics.mjs";

const read = path => readFileSync(new URL("../" + path, import.meta.url), "utf8");
const copy = [
  {
    "text": "NASA/JPL's approximate model is the default (1800-2050). DE440s requires explicit development opt-in; its presence alone does not activate it. The badge identifies the model actually used.",
    "files": [
      "backend/app/viewer.py"
    ]
  },
  {
    "text": "Projection: heliocentric ecliptic J2000 x/y/z. Only states returned by the active clock provider are recalculated at the displayed UTC. Cached bodies retain their source epochs; parent-relative marker motion is a display approximation. Distances are proportional; body markers are enlarged.",
    "files": [
      "backend/app/viewer.py"
    ]
  },
  {
    "text": "The default clock uses the NASA/JPL approximate model. DE440s requires explicit development opt-in; shadow comparisons do not change displayed positions. The badge identifies the model actually used. Evaluation UTC is a calculation time, not a live measurement.",
    "files": [
      "public/assets/info/index.html"
    ]
  },
  {
    "text": "In the approximate model, Earth means the Earth-Moon barycenter, not Earth's center; the Moon remains cached. Opt-in DE440s can supply separate Earth and Moon centers. Requests containing unsupported physical centers fall back together; system barycenters are not substituted for physical centers.",
    "files": [
      "public/assets/info/index.html"
    ]
  },
  {
    "text": "Only states returned by the active clock provider are recalculated at the displayed UTC. Other bodies retain their source epochs; following a parent's motion is a display approximation, not a new ephemeris.",
    "files": [
      "frontend/src/App.tsx"
    ]
  },
  {
    "text": "Controls show UTC. The approximate model uses JD(UTC) directly; DE440s uses converted two-part JD(TDB). Positions are kilometers; velocities, when available, are kilometers per second. Solar System states are heliocentric J2000 ecliptic; satellite inspection is Earth-centered TEME. Do not mix these frames.",
    "files": [
      "public/assets/info/index.html"
    ]
  }
];

test("application-owned provenance copy matches the controlled provider contract", () => {
  for (const entry of copy) for (const path of entry.files) {
    assert.ok(read(path).includes(entry.text), path);
  }
  for (const path of ["backend/app/viewer.py", "public/assets/info/index.html", "frontend/src/App.tsx"]) {
    assert.doesNotMatch(read(path), /use local DE440s when its kernel is available|local JPL DE440s when available, otherwise|Major-body positions follow the UTC clock/);
  }
});

test("both viewers use the same default and development-opt-in explanation", () => {
  assert.ok(read("frontend/src/components/SimulationControls.tsx").includes(JSON.stringify(copy[0].text)));
  assert.ok(read("backend/app/viewer.py").includes(copy[0].text));
});

test("every revised explanation has all five translations without changing scientific identifiers", () => {
  for (const {text} of copy) {
    assert.ok(messages[text]);
    assert.equal(t(text, {}, "en"), text);
    for (const {id} of LANGUAGES.filter(language => language.id !== "en")) {
      const translated = t(text, {}, id);
      assert.notEqual(translated, text);
      for (const token of ["DE440s", "NASA/JPL", "1800-2050", "J2000", "x/y/z", "JD(UTC)", "JD(TDB)", "TEME"]) {
        if (text.includes(token)) assert.ok(translated.includes(token), id + ": " + token);
      }
    }
  }
});

test("all current fallback reasons translate while retaining exact provider originals", () => {
  const source = read("backend/app/services/controlled_ephemeris_provider.py");
  const block = source.split("FAILURE_MESSAGES = {")[1].split("\n}")[0];
  const reasons = [...block.matchAll(/^\s*"[a-z_]+": "([^"]+)",/gm)].map(match => match[1]);
  assert.equal(reasons.length, 6);
  for (const reason of reasons) for (const {id} of LANGUAGES.filter(language => language.id !== "en")) {
    for (const original of [reason, "The approximate provider was used: " + reason]) {
      const result = diagnosticPresentation(original, id);
      assert.equal(result.status, "translated", id + ": " + original);
      assert.equal(result.original, original);
      assert.notEqual(result.translated, original);
      if (original.includes("DE440s")) assert.ok(result.translated.includes("DE440s"));
    }
  }
});

test("unknown fallback details stay verbatim rather than acquiring invented translations", () => {
  const detail = "UNRECOGNIZED Earth /private-example 123.456 <script>";
  for (const {id} of LANGUAGES.filter(language => language.id !== "en")) {
    const original = "The approximate provider was used: " + detail;
    const result = diagnosticPresentation(original, id);
    assert.equal(result.status, "partial");
    assert.equal(result.original, original);
    assert.ok(result.translated.endsWith(detail));
  }
});
