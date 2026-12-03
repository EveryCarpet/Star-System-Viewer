import { useCallback, useEffect, useState } from "react";

import {
  SimulationClock,
  parseUtcDateTimeInput,
} from "../../../public/assets/js/simulation-clock.mjs";

const MODEL_MINIMUM_TIME_MS = Date.parse("1800-01-01T00:00:00Z");
const MODEL_MAXIMUM_TIME_MS = Date.parse("2050-12-31T23:59:59Z");

interface ClockDisplayState {
  currentTimeMs: number;
  isRunning: boolean;
  rate: number;
}

export interface SimulationClockController extends ClockDisplayState {
  readCurrentTimeMs: () => number;
  toggleRunning: () => number;
  returnToNow: () => number;
  setRate: (rate: number) => number;
  setUtcInput: (value: string) => number;
}

export function useSimulationClock(): SimulationClockController {
  const [clock] = useState(
    () =>
      new SimulationClock({
        initialSimulationTimeMs: Date.now(),
        initialWallTimeMs: Date.now(),
        minimumTimeMs: MODEL_MINIMUM_TIME_MS,
        maximumTimeMs: MODEL_MAXIMUM_TIME_MS,
      }),
  );
  const [displayState, setDisplayState] = useState<ClockDisplayState>(() => ({
    currentTimeMs: clock.currentTimeMs(),
    isRunning: clock.running,
    rate: clock.rate,
  }));

  const publish = useCallback(
    (wallTimeMs = Date.now()) => {
      const currentTimeMs = clock.tick(wallTimeMs);
      setDisplayState({
        currentTimeMs,
        isRunning: clock.running,
        rate: clock.rate,
      });
      return currentTimeMs;
    },
    [clock],
  );

  useEffect(() => {
    const intervalId = window.setInterval(() => publish(), 250);
    return () => window.clearInterval(intervalId);
  }, [publish]);

  const readCurrentTimeMs = useCallback(() => clock.tick(Date.now()), [clock]);

  const toggleRunning = useCallback(() => {
    const wallTimeMs = Date.now();
    const currentTimeMs = clock.running ? clock.pause(wallTimeMs) : clock.resume(wallTimeMs);
    publish(wallTimeMs);
    return currentTimeMs;
  }, [clock, publish]);

  const returnToNow = useCallback(() => {
    const wallTimeMs = Date.now();
    clock.setRate(1, wallTimeMs);
    clock.returnToNow(wallTimeMs);
    clock.resume(wallTimeMs);
    return publish(wallTimeMs);
  }, [clock, publish]);

  const setRate = useCallback(
    (rate: number) => {
      const wallTimeMs = Date.now();
      const currentTimeMs = clock.setRate(rate, wallTimeMs);
      publish(wallTimeMs);
      return currentTimeMs;
    },
    [clock, publish],
  );

  const setUtcInput = useCallback(
    (value: string) => {
      const requestedTimeMs = parseUtcDateTimeInput(value);
      if (requestedTimeMs < MODEL_MINIMUM_TIME_MS || requestedTimeMs > MODEL_MAXIMUM_TIME_MS) {
        throw new RangeError("The viewer supports dates from 1800 through 2050.");
      }
      const wallTimeMs = Date.now();
      clock.setTime(requestedTimeMs, wallTimeMs);
      clock.pause(wallTimeMs);
      return publish(wallTimeMs);
    },
    [clock, publish],
  );

  return {
    ...displayState,
    readCurrentTimeMs,
    toggleRunning,
    returnToNow,
    setRate,
    setUtcInput,
  };
}
