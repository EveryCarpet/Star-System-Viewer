import assert from "node:assert/strict";
import test from "node:test";

import {
  SimulationClock,
  formatUtcDateTimeInput,
  parseUtcDateTimeInput,
} from "../public/assets/js/simulation-clock.mjs";

test("running clock advances simulation time by the selected rate", () => {
  const clock = new SimulationClock({
    initialSimulationTimeMs: 1_000_000,
    initialWallTimeMs: 10_000,
    rate: 60,
  });
  assert.equal(clock.currentTimeMs(12_000), 1_120_000);
});

test("pause, rate change, resume, and return-to-now are deterministic", () => {
  const clock = new SimulationClock({
    initialSimulationTimeMs: Date.parse("2025-01-01T00:00:00Z"),
    initialWallTimeMs: 1_000,
  });

  const pausedAt = clock.pause(2_000);
  assert.equal(pausedAt, Date.parse("2025-01-01T00:00:01Z"));
  assert.equal(clock.currentTimeMs(50_000), pausedAt);

  clock.setRate(3_600, 50_000);
  clock.resume(50_000);
  assert.equal(clock.currentTimeMs(51_000), pausedAt + 3_600_000);

  clock.returnToNow(2_000_000_000_000);
  assert.equal(clock.currentTimeMs(2_000_000_000_000), 2_000_000_000_000);
});

test("the model boundary clamps and pauses the clock", () => {
  const maximum = Date.parse("2050-12-31T23:59:59Z");
  const clock = new SimulationClock({
    initialSimulationTimeMs: maximum - 500,
    initialWallTimeMs: 0,
  });
  assert.equal(clock.tick(1_000), maximum);
  assert.equal(clock.running, false);
});

test("datetime-local values are deliberately interpreted as UTC", () => {
  const value = "2026-08-28T16:45:30";
  const parsed = parseUtcDateTimeInput(value);
  assert.equal(parsed, Date.parse("2026-08-28T16:45:30Z"));
  assert.equal(formatUtcDateTimeInput(parsed), value);
  assert.throws(() => parseUtcDateTimeInput("2026-08-28"), /complete UTC/);
});

test("invalid rates are rejected", () => {
  assert.throws(
    () => new SimulationClock({ rate: 0 }),
    /greater than zero/,
  );
});
