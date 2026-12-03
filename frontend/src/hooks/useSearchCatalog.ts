import { useCallback, useEffect, useRef, useState } from "react";
import { getSatellites } from "../api/client";
import { loadMoonFeatures } from "../features/moon/moonLabels";
import type { MoonFeature } from "../features/moon/moonFeatureData";
import type { ArtificialSatellite } from "../types/api";

export function useSearchCatalog() {
  const [features, setFeatures] = useState<MoonFeature[]>([]);
  const [satellites, setSatellites] = useState<ArtificialSatellite[]>([]);
  const [moonStatus, setMoonStatus] = useState("Loading official lunar names...");
  const [satelliteStatus, setSatelliteStatus] = useState("Satellites load on first search.");
  const [moonError, setMoonError] = useState(false);
  const [satelliteError, setSatelliteError] = useState(false);
  const [loadSatellites, setLoadSatellites] = useState(false);
  const [revision, setRevision] = useState(0);
  const satelliteRequested = useRef(false);
  const activate = useCallback(() => {
    if (satelliteRequested.current) return;
    satelliteRequested.current = true;
    setLoadSatellites(true);
  }, []);
  const retry = useCallback(() => { setRevision(value => value + 1); activate(); }, [activate]);

  useEffect(() => {
    const controller = new AbortController();
    setMoonError(false);
    setMoonStatus("Loading official lunar names...");
    void loadMoonFeatures(undefined, controller.signal).then(records => {
      if (controller.signal.aborted) return;
      setFeatures(records);
      setMoonStatus(`${records.length.toLocaleString()} lunar records loaded.`);
    }).catch(error => {
      if (controller.signal.aborted) return;
      setMoonError(true);
      setMoonStatus(`Lunar names unavailable. ${error instanceof Error ? error.message : "Check the Moon assets."}`);
    });
    return () => controller.abort();
  }, [revision]);

  useEffect(() => {
    if (!loadSatellites) return;
    const controller = new AbortController();
    let active = true;
    const timeout = window.setTimeout(() => controller.abort(), 30_000);
    setSatelliteError(false);
    setSatelliteStatus("Loading satellites...");
    void getSatellites(controller.signal).then(response => {
      if (!active) return;
      if (!Array.isArray(response.satellites)) throw new Error("Invalid satellite response.");
      setSatellites(response.satellites);
      setSatelliteStatus(`${response.satellites.length} satellites loaded.`);
    }).catch(() => {
      if (!active) return;
      setSatelliteError(true);
      setSatelliteStatus("Satellite service unavailable; body and lunar search still work.");
    }).finally(() => window.clearTimeout(timeout));
    return () => { active = false; controller.abort(); window.clearTimeout(timeout); };
  }, [loadSatellites, revision]);

  return { features, satellites, moonStatus, satelliteStatus, status: `${moonStatus} ${satelliteStatus}`,
    hasError: moonError || satelliteError, activate, retry };
}
