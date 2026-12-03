import {t, translateMessage} from "../../../public/assets/js/i18n.mjs";
import { useEffect, useRef, useState } from "react";

import { formatUtcDateTimeInput } from "../../../public/assets/js/simulation-clock.mjs";
import type { OrbitTrail, SimulationStateResponse } from "../types/api";
import {DiagnosticText} from "./DiagnosticText";

interface SimulationControlsProps {
  currentTimeMs: number;
  isRunning: boolean;
  rate: number;
  state: SimulationStateResponse | null;
  stateIsLoading: boolean;
  stateWarning: string | null;
  orbitTrails: OrbitTrail[];
  orbitTrailsAreLoading: boolean;
  orbitWarnings: string[];
  onToggleRunning: () => void;
  onReturnToNow: () => void;
  onRateChange: (rate: number) => void;
  onSetUtc: (value: string) => void;
}

export function SimulationControls({
  currentTimeMs,
  isRunning,
  rate,
  state,
  stateIsLoading,
  stateWarning,
  orbitTrails,
  orbitTrailsAreLoading,
  orbitWarnings,
  onToggleRunning,
  onReturnToNow,
  onRateChange,
  onSetUtc,
}: SimulationControlsProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [utcInput, setUtcInput] = useState(() => formatUtcDateTimeInput(currentTimeMs));

  useEffect(() => {
    if (document.activeElement !== inputRef.current) {
      setUtcInput(formatUtcDateTimeInput(currentTimeMs));
    }
  }, [currentTimeMs]);

  const providerDescription = state
    ? `${state.model_id}; ${state.computational_timescale}; ${state.reference_frame}`
    : "Waiting for the first validated provider response.";

  return (
    <section className="panel simulation-panel">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">{t("Simulation Clock")}</p>
          <h2>{t("Time-aware ephemeris")}</h2>
        </div>
        <span className={`status-pill ${stateWarning ? "error" : state ? "success" : "loading"}`}>
          {t(stateIsLoading ? "calculating" : stateWarning ? "last state retained" : "current")}
        </span>
      </div>

      <time className="simulation-time" dateTime={new Date(currentTimeMs).toISOString()}>
        {new Date(currentTimeMs).toISOString().replace(".000Z", "Z")}
      </time>
      <p className="panel-copy">{t("UTC is the user-facing time. The backend performs the provider-specific conversion.")}</p>
      <p className="panel-copy">{t("NASA/JPL's approximate model is the default (1800-2050). DE440s requires explicit development opt-in; its presence alone does not activate it. The badge identifies the model actually used.")}</p>

      <div className="clock-actions">
        <button type="button" className="viewer-button" onClick={onToggleRunning}>
          {t(isRunning ? "Pause" : "Resume")}
        </button>
        <button type="button" className="viewer-button secondary" onClick={onReturnToNow}>
          {t("Return to now")}</button>
        <label className="clock-field compact">
          <span>{t("Rate")}</span>
          <select value={rate} onChange={(event) => onRateChange(Number(event.target.value))}>
            <option value={1}>1x</option>
            <option value={60}>60x</option>
            <option value={3600}>3,600x</option>
            <option value={86400}>86,400x</option>
          </select>
        </label>
      </div>

      <div className="utc-setter">
        <label className="clock-field">
          <span>{t("Set exact UTC")}</span>
          <input
            ref={inputRef}
            type="datetime-local"
            step="1"
            value={utcInput}
            onChange={(event) => setUtcInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                onSetUtc(utcInput);
              }
            }}
          />
        </label>
        <button type="button" className="viewer-button secondary" onClick={() => onSetUtc(utcInput)}>
          {t("Set UTC")}</button>
      </div>

      <dl className="status-grid simulation-status-grid">
        <div>
          <dt>{t("Provider state")}</dt>
          <dd>{translateMessage(providerDescription)}</dd>
        </div>
        <div>
          <dt>{t("Trajectories")}</dt>
          <dd>{orbitTrailsAreLoading ? t("Sampling...") : t("{count} loaded", {count:orbitTrails.length})}</dd>
        </div>
      </dl>

      {stateWarning ? <DiagnosticText text={stateWarning} /> : null}
      {state?.fallback_reason ? <DiagnosticText text={state.fallback_reason} /> : null}
      {orbitWarnings.map(warning => <DiagnosticText key={warning} text={warning} />)}
    </section>
  );
}
