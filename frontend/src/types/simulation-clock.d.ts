declare module "*simulation-clock.mjs" {
  export interface SimulationClockOptions {
    initialSimulationTimeMs?: number;
    initialWallTimeMs?: number;
    rate?: number;
    running?: boolean;
    minimumTimeMs?: number;
    maximumTimeMs?: number;
  }

  export class SimulationClock {
    constructor(options?: SimulationClockOptions);
    minimumTimeMs: number;
    maximumTimeMs: number;
    rate: number;
    running: boolean;
    currentTimeMs(wallTimeMs?: number): number;
    tick(wallTimeMs?: number): number;
    pause(wallTimeMs?: number): number;
    resume(wallTimeMs?: number): number;
    setRate(rate: number, wallTimeMs?: number): number;
    setTime(timeMs: number, wallTimeMs?: number): number;
    returnToNow(wallTimeMs?: number): number;
  }

  export function parseUtcDateTimeInput(value: string): number;
  export function formatUtcDateTimeInput(timeMs: number): string;
}
