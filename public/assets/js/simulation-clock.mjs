const DEFAULT_MINIMUM_TIME_MS = Date.parse("1800-01-01T00:00:00Z");
const DEFAULT_MAXIMUM_TIME_MS = Date.parse("2050-12-31T23:59:59Z");

function requireFinite(value, label) {
  if (!Number.isFinite(value)) {
    throw new TypeError(label + " must be a finite number.");
  }
  return value;
}

export class SimulationClock {
  constructor({
    initialSimulationTimeMs = Date.now(),
    initialWallTimeMs = Date.now(),
    rate = 1,
    running = true,
    minimumTimeMs = DEFAULT_MINIMUM_TIME_MS,
    maximumTimeMs = DEFAULT_MAXIMUM_TIME_MS,
  } = {}) {
    this.minimumTimeMs = requireFinite(minimumTimeMs, "minimumTimeMs");
    this.maximumTimeMs = requireFinite(maximumTimeMs, "maximumTimeMs");
    if (this.minimumTimeMs >= this.maximumTimeMs) {
      throw new RangeError("minimumTimeMs must be earlier than maximumTimeMs.");
    }

    this.rate = this.#validateRate(rate);
    this.running = Boolean(running);
    this.anchorSimulationTimeMs = this.#clamp(
      requireFinite(initialSimulationTimeMs, "initialSimulationTimeMs"),
    );
    this.anchorWallTimeMs = requireFinite(initialWallTimeMs, "initialWallTimeMs");
  }

  currentTimeMs(wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    const elapsedWallTimeMs = this.running
      ? currentWallTimeMs - this.anchorWallTimeMs
      : 0;
    return this.#clamp(
      this.anchorSimulationTimeMs + elapsedWallTimeMs * this.rate,
    );
  }

  tick(wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    const currentSimulationTimeMs = this.currentTimeMs(currentWallTimeMs);
    if (
      this.running
      && (currentSimulationTimeMs === this.minimumTimeMs
        || currentSimulationTimeMs === this.maximumTimeMs)
    ) {
      this.anchorSimulationTimeMs = currentSimulationTimeMs;
      this.anchorWallTimeMs = currentWallTimeMs;
      this.running = false;
    }
    return currentSimulationTimeMs;
  }

  pause(wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    this.anchorSimulationTimeMs = this.currentTimeMs(currentWallTimeMs);
    this.anchorWallTimeMs = currentWallTimeMs;
    this.running = false;
    return this.anchorSimulationTimeMs;
  }

  resume(wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    this.anchorSimulationTimeMs = this.currentTimeMs(currentWallTimeMs);
    this.anchorWallTimeMs = currentWallTimeMs;
    this.running = true;
    return this.anchorSimulationTimeMs;
  }

  setRate(rate, wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    this.anchorSimulationTimeMs = this.currentTimeMs(currentWallTimeMs);
    this.anchorWallTimeMs = currentWallTimeMs;
    this.rate = this.#validateRate(rate);
    return this.anchorSimulationTimeMs;
  }

  setTime(timeMs, wallTimeMs = Date.now()) {
    this.anchorSimulationTimeMs = this.#clamp(
      requireFinite(timeMs, "timeMs"),
    );
    this.anchorWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    return this.anchorSimulationTimeMs;
  }

  returnToNow(wallTimeMs = Date.now()) {
    const currentWallTimeMs = requireFinite(wallTimeMs, "wallTimeMs");
    return this.setTime(currentWallTimeMs, currentWallTimeMs);
  }

  #validateRate(rate) {
    const numericRate = requireFinite(Number(rate), "rate");
    if (numericRate <= 0) {
      throw new RangeError("Simulation rate must be greater than zero.");
    }
    return numericRate;
  }

  #clamp(value) {
    return Math.min(this.maximumTimeMs, Math.max(this.minimumTimeMs, value));
  }
}

export function parseUtcDateTimeInput(value) {
  const normalized = String(value).trim();
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?$/.test(normalized)) {
    throw new Error("Enter a complete UTC date and time.");
  }
  const parsed = Date.parse(normalized + "Z");
  if (!Number.isFinite(parsed)) {
    throw new Error("Enter a valid UTC date and time.");
  }
  return parsed;
}

export function formatUtcDateTimeInput(timeMs) {
  return new Date(requireFinite(timeMs, "timeMs"))
    .toISOString()
    .slice(0, 19);
}
