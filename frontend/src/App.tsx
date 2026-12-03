import {t, translateMessage, bodyName} from "../../public/assets/js/i18n.mjs";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {LanguageSelector} from "./components/LanguageSelector";
import {useLanguage} from "./hooks/useLanguage";

import {
  getObjects,
  getAssetUrl,
  getOrbitTrails,
  getSimulationState,
  getSyncStatus,
  triggerSync,
} from "./api/client";
import { MetadataPanel } from "./components/MetadataPanel";
import { SimulationControls } from "./components/SimulationControls";
import { SyncStatusPanel } from "./components/SyncStatusPanel";
import { SystemViewer } from "./components/SystemViewer";
import { useSimulationClock } from "./hooks/useSimulationClock";
import { useSearchCatalog } from "./hooks/useSearchCatalog";
import { UniversalSearch } from "./components/UniversalSearch";
import { SearchSelectionDetails } from "./components/SearchSelectionDetails";
import { buildSearchIndex } from "./features/search/searchData";
import type { FocusRequest, SearchResult } from "./features/search/searchData";
import {
  formatProviderBadge,
  isAbortError,
  MAJOR_TRAJECTORY_OBJECT_IDS,
  mergeCatalogWithSimulationState,
} from "./lib/simulationData";
import type {
  CelestialObject,
  OrbitTrail,
  SimulationStateResponse,
  SyncStatus,
} from "./types/api";

function App() {
  useLanguage();
  const searchCatalog = useSearchCatalog();
  const [focusRequest, setFocusRequest] = useState<FocusRequest | null>(null);
  const [searchSelection, setSearchSelection] = useState<SearchResult | null>(null);
  const focusSequence = useRef(0);
  const [catalogObjects, setCatalogObjects] = useState<CelestialObject[]>([]);
  const [selectedObjectId, setSelectedObjectId] = useState<string | null>(null);
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null);
  const [simulationState, setSimulationState] = useState<SimulationStateResponse | null>(null);
  const [orbitTrails, setOrbitTrails] = useState<OrbitTrail[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSyncing, setIsSyncing] = useState(false);
  const [isStateLoading, setIsStateLoading] = useState(false);
  const [areOrbitsLoading, setAreOrbitsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [stateWarning, setStateWarning] = useState<string | null>(null);
  const [orbitWarnings, setOrbitWarnings] = useState<string[]>([]);
  const [showMoonSurfaceTexture, setShowMoonSurfaceTexture] = useState(true);
  const [showMoonLabels, setShowMoonLabels] = useState(true);
  const stateAbortControllerRef = useRef<AbortController | null>(null);
  const orbitAbortControllerRef = useRef<AbortController | null>(null);

  const {
    currentTimeMs,
    isRunning,
    rate,
    readCurrentTimeMs,
    toggleRunning,
    returnToNow,
    setRate,
    setUtcInput,
  } = useSimulationClock();

  const objects = useMemo(
    () => mergeCatalogWithSimulationState(catalogObjects, simulationState),
    [catalogObjects, simulationState],
  );
  const searchCandidates = useMemo(() => buildSearchIndex(
    catalogObjects, searchCatalog.features, searchCatalog.satellites,
  ), [catalogObjects, searchCatalog.features, searchCatalog.satellites]);

  const loadCatalogSnapshot = useCallback(async () => {
    const [objectResponse, statusResponse] = await Promise.all([getObjects(), getSyncStatus()]);
    const nextObjects = [...objectResponse.objects].sort((left, right) => {
      if (left.sort_order !== right.sort_order) {
        return left.sort_order - right.sort_order;
      }
      return left.name.localeCompare(right.name);
    });

    setCatalogObjects(nextObjects);
    setSyncStatus(statusResponse);
    setSelectedObjectId((currentSelection) => {
      if (currentSelection && nextObjects.some((object) => object.object_id === currentSelection)) {
        return currentSelection;
      }
      return nextObjects.find((object) => object.slug === "earth")?.object_id ?? nextObjects[0]?.object_id ?? null;
    });
    setErrorMessage(null);
  }, []);

  const loadSimulationStateAt = useCallback(async (timeMs: number) => {
    stateAbortControllerRef.current?.abort();
    const controller = new AbortController();
    stateAbortControllerRef.current = controller;
    setIsStateLoading(true);

    try {
      const state = await getSimulationState(new Date(timeMs).toISOString(), controller.signal);
      setSimulationState(state);
      setStateWarning(null);
    } catch (error) {
      if (!isAbortError(error)) {
        const detail = error instanceof Error ? error.message : "Unknown simulation-state error.";
        setStateWarning(`Time-aware state unavailable; the last valid state remains visible. ${detail}`);
      }
    } finally {
      if (stateAbortControllerRef.current === controller) {
        stateAbortControllerRef.current = null;
        setIsStateLoading(false);
      }
    }
  }, []);

  const loadOrbitTrailsAt = useCallback(async (timeMs: number) => {
    orbitAbortControllerRef.current?.abort();
    const controller = new AbortController();
    orbitAbortControllerRef.current = controller;
    setAreOrbitsLoading(true);

    try {
      const response = await getOrbitTrails(
        [...MAJOR_TRAJECTORY_OBJECT_IDS],
        new Date(timeMs).toISOString(),
        controller.signal,
      );
      setOrbitTrails(response.trails);
      setOrbitWarnings(response.warnings);
    } catch (error) {
      if (!isAbortError(error)) {
        const detail = error instanceof Error ? error.message : "Unknown trajectory error.";
        setOrbitWarnings([`Trajectories could not be refreshed; the last valid paths remain visible. ${detail}`]);
      }
    } finally {
      if (orbitAbortControllerRef.current === controller) {
        orbitAbortControllerRef.current = null;
        setAreOrbitsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    let isMounted = true;

    const bootstrap = async () => {
      const requestedTimeMs = readCurrentTimeMs();
      try {
        await Promise.all([loadCatalogSnapshot(), loadSimulationStateAt(requestedTimeMs)]);
        if (isMounted) {
          void loadOrbitTrailsAt(requestedTimeMs);
        }
      } catch (error) {
        if (isMounted) {
          setErrorMessage(error instanceof Error ? error.message : "Failed to load the viewer.");
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    void bootstrap();
    return () => {
      isMounted = false;
      stateAbortControllerRef.current?.abort();
      orbitAbortControllerRef.current?.abort();
    };
  }, [loadCatalogSnapshot, loadOrbitTrailsAt, loadSimulationStateAt, readCurrentTimeMs]);

  useEffect(() => {
    if (isLoading || !isRunning) {
      return undefined;
    }
    const intervalId = window.setInterval(() => {
      void loadSimulationStateAt(readCurrentTimeMs());
    }, 1_000);
    return () => window.clearInterval(intervalId);
  }, [isLoading, isRunning, loadSimulationStateAt, readCurrentTimeMs]);

  const selectedObject = useMemo(
    () => objects.find((object) => object.object_id === selectedObjectId) ?? null,
    [objects, selectedObjectId],
  );

  const handleManualSync = useCallback(async () => {
    setIsSyncing(true);
    try {
      const syncResponse = await triggerSync();
      setSyncStatus(syncResponse.sync_status);
      await loadCatalogSnapshot();
      const requestedTimeMs = readCurrentTimeMs();
      await loadSimulationStateAt(requestedTimeMs);
      void loadOrbitTrailsAt(requestedTimeMs);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Manual sync failed.");
    } finally {
      setIsSyncing(false);
    }
  }, [loadCatalogSnapshot, loadOrbitTrailsAt, loadSimulationStateAt, readCurrentTimeMs]);

  const handleToggleRunning = useCallback(() => {
    void loadSimulationStateAt(toggleRunning());
  }, [loadSimulationStateAt, toggleRunning]);

  const handleReturnToNow = useCallback(() => {
    const requestedTimeMs = returnToNow();
    void loadSimulationStateAt(requestedTimeMs);
    void loadOrbitTrailsAt(requestedTimeMs);
  }, [loadOrbitTrailsAt, loadSimulationStateAt, returnToNow]);

  const handleRateChange = useCallback(
    (nextRate: number) => {
      setErrorMessage(null);
      void loadSimulationStateAt(setRate(nextRate));
    },
    [loadSimulationStateAt, setRate],
  );

  const handleSetUtc = useCallback(
    (value: string) => {
      try {
        const requestedTimeMs = setUtcInput(value);
        setErrorMessage(null);
        void loadSimulationStateAt(requestedTimeMs);
        void loadOrbitTrailsAt(requestedTimeMs);
      } catch (error) {
        setErrorMessage(error instanceof Error ? error.message : "UTC time was not changed.");
      }
    },
    [loadOrbitTrailsAt, loadSimulationStateAt, setUtcInput],
  );

  const handleSelectObject = useCallback((objectId: string) => {
    setSelectedObjectId(objectId);
    setSearchSelection(null);
    setFocusRequest(null);
  }, []);

  const handleResetNavigation = useCallback(() => {
    setSearchSelection(null);
    setFocusRequest(null);
  }, []);

  const handleSearchChoice = useCallback((result: SearchResult) => {
    setSelectedObjectId(result.kind === "object" ? result.objectId : result.kind === "lunar-feature" ? "moon" : null);
    setSearchSelection(result);
    setFocusRequest({ sequence: ++focusSequence.current, result });
  }, []);

  return (
    <div className="app-shell">
      <LanguageSelector />
      <header className="topbar">
        <div className="title-block">
          <p className="eyebrow">{t("Scientific Visualization Prototype")}</p>
          <h1>Sol System Viewer</h1>
          <p className="subtitle">
            {t("The React scene now reads the backend simulation clock, active ephemeris provider, and sampled orbital trajectories. Scientific state remains separate from Three.js scaling and axis remapping.")}</p>
        </div>
        <div className="topbar-badges">
          <a className="surface-badge" href={getAssetUrl("/catalog")} target="_blank" rel="noopener noreferrer">{t("Public artificial-object catalog")}</a>
          <span className="surface-badge">{t("Heliocentric frame")}</span>
          <span className="surface-badge">{t("Ecliptic top-down default")}</span>
          <span className={`surface-badge ${simulationState?.fallback_reason ? "warning" : "success"}`}>
            {translateMessage(formatProviderBadge(simulationState))}
          </span>
        </div>
      </header>

      {errorMessage ? <div className="alert-banner">{translateMessage(errorMessage)}</div> : null}

      <UniversalSearch candidates={searchCandidates} onChoose={handleSearchChoice}
        onActivate={searchCatalog.activate} onRetry={searchCatalog.retry} hasError={searchCatalog.hasError}
        status={[t("{count} catalog bodies.", {count:catalogObjects.length}), translateMessage(searchCatalog.moonStatus), translateMessage(searchCatalog.satelliteStatus)].join(" ")} />

      <main className="layout">
        <aside className="sidebar">
          <SearchSelectionDetails result={searchSelection} />
          <SimulationControls
            currentTimeMs={currentTimeMs}
            isRunning={isRunning}
            rate={rate}
            state={simulationState}
            stateIsLoading={isStateLoading}
            stateWarning={stateWarning}
            orbitTrails={orbitTrails}
            orbitTrailsAreLoading={areOrbitsLoading}
            orbitWarnings={orbitWarnings}
            onToggleRunning={handleToggleRunning}
            onReturnToNow={handleReturnToNow}
            onRateChange={handleRateChange}
            onSetUtc={handleSetUtc}
          />

          <SyncStatusPanel status={syncStatus} isSyncing={isSyncing} onSync={handleManualSync} />
          <section className="panel">
            <div className="panel-header">
              <div>
                <p className="panel-kicker">{t("Snapshot Objects")}</p>
                <h2>{t("Tracked bodies")}</h2>
              </div>
              <span className="panel-stat">{objects.length}</span>
            </div>
            <p className="panel-copy">
              {t("Only states returned by the active clock provider are recalculated at the displayed UTC. Other bodies retain their source epochs; following a parent's motion is a display approximation, not a new ephemeris.")}</p>
            <div className="object-list" role="list" aria-label={t("Tracked bodies")}>
              {objects.map((object) => {
                const isSelected = object.object_id === selectedObjectId;
                return (
                  <button
                    key={object.object_id}
                    type="button"
                    role="listitem"
                    className={`object-list-item ${isSelected ? "selected" : ""}`}
                    onClick={() => handleSelectObject(object.object_id)}
                  >
                    <span className="object-swatch" style={{ backgroundColor: object.display_color_hex }} />
                    <span className="object-text">
                      <strong>{bodyName(object.object_id, object.name)}</strong>
                      <span>{object.object_type.replaceAll("_", " ")}</span>
                    </span>
                    <span className={`tier-badge ${object.data_quality.tier}`}>{object.data_quality.label}</span>
                  </button>
                );
              })}
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <p className="panel-kicker">{t("Moon Layers")}</p>
                <h2>{t("Lunar surface")}</h2>
              </div>
            </div>
            <div className="toggle-group">
              <button
                type="button"
                className={`toggle-card ${showMoonSurfaceTexture ? "active" : ""}`}
                onClick={() => setShowMoonSurfaceTexture((current) => !current)}
              >
                <strong>{t("Moon surface texture")}</strong>
                <span>{t("Use the NASA SVS Moon Kit runtime texture when it exists; otherwise use the fallback material.")}</span>
              </button>
              <button
                type="button"
                className={`toggle-card ${showMoonLabels ? "active" : ""}`}
                onClick={() => setShowMoonLabels((current) => !current)}
              >
                <strong>{t("Moon labels")}</strong>
                <span>{t("Display zoom-filtered official USGS/IAU Gazetteer feature names separate from the texture.")}</span>
              </button>
            </div>
          </section>

          <MetadataPanel object={selectedObject} simulationState={simulationState} />
        </aside>

        <section className="viewer-column">
          <div className="viewer-frame">
            {isLoading ? (
              <div className="viewer-loading">{t("Loading catalog and time-aware ephemeris...")}</div>
            ) : (
              <SystemViewer
                objects={objects}
                orbitTrails={orbitTrails}
                selectedObjectId={selectedObjectId}
                onSelectObject={handleSelectObject}
                showMoonSurfaceTexture={showMoonSurfaceTexture}
                showMoonLabels={showMoonLabels}
                moonFeatures={searchCatalog.features}
                focusRequest={focusRequest}
                onResetNavigation={handleResetNavigation}
              />
            )}
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
