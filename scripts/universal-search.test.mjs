import assert from "node:assert/strict";
import test from "node:test";

import {
  normalizeSearchText,
  searchCandidates,
} from "../public/assets/js/universal-search.mjs";

const candidates = [
  {
    kind: "object",
    kindPriority: 0,
    secondarySort: 3,
    name: "Earth",
    searchText: "Earth earth planet Earth System",
  },
  {
    kind: "lunar-feature",
    kindPriority: 1,
    secondarySort: -875.7,
    name: "Mare Tranquillitatis",
    searchText: "Mare Tranquillitatis Mare maria Moon lunar feature",
  },
  {
    kind: "lunar-feature",
    kindPriority: 1,
    secondarySort: -84.0,
    name: "Earhart",
    searchText: "Earhart crater Moon lunar feature",
  },
  {
    kind: "satellite",
    kindPriority: 2,
    secondarySort: 0,
    name: "ISS (ZARYA)",
    searchText: "ISS ZARYA artificial Earth satellite",
  },
];

test("partial body names rank the body before similarly named lunar features", () => {
  const results = searchCandidates(candidates, "Ear");
  assert.equal(results[0].name, "Earth");
  assert.equal(results[1].name, "Earhart");
});

test("lunar feature names and feature classes are searchable", () => {
  assert.equal(
    searchCandidates(candidates, "Mare")[0].name,
    "Mare Tranquillitatis",
  );
  assert.equal(
    searchCandidates(candidates, "maria")[0].name,
    "Mare Tranquillitatis",
  );
});

test("artificial satellites participate in the same search", () => {
  assert.equal(searchCandidates(candidates, "zarya")[0].name, "ISS (ZARYA)");
});

test("search normalization is case, spacing, and diacritic insensitive", () => {
  assert.equal(normalizeSearchText("  Réaumur   crater  "), "reaumur crater");
});

test("word-prefix matching respects spaces instead of treating the letter s as a separator", () => {
  const result = searchCandidates(candidates, "earth sat");
  assert.equal(result[0].name, "ISS (ZARYA)");
});

test("blank queries produce no results and limits are enforced", () => {
  assert.deepEqual(searchCandidates(candidates, " "), []);
  assert.equal(searchCandidates(candidates, "a", 2).length, 2);
});
