import {t, bodyName, getLanguage} from "../../../public/assets/js/i18n.mjs";
import type { CelestialObject, SimulationStateResponse } from "../types/api";
import {DiagnosticText} from "./DiagnosticText";

interface MetadataPanelProps {
  object: CelestialObject | null;
  simulationState: SimulationStateResponse | null;
}

function formatTimestamp(value: string): string {
  return new Intl.DateTimeFormat(getLanguage(), {
    calendar: "gregory",
    numberingSystem: "latn",
    dateStyle: "medium",
    timeStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(value));
}

function formatDistance(value?: number | null): string {
  if (value === undefined || value === null) {
    return t("Not available");
  }
  return `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(value)} km`;
}

function formatVector(value: { x_km: number; y_km: number; z_km: number }): string {
  const formatter = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 3,
    minimumFractionDigits: 3,
  });
  return `(${formatter.format(value.x_km)}, ${formatter.format(value.y_km)}, ${formatter.format(value.z_km)}) km`;
}

function formatVelocity(value?: { x_km_s: number; y_km_s: number; z_km_s: number } | null): string {
  if (!value) {
    return t("Not available in current snapshot");
  }
  const formatter = new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 6,
    minimumFractionDigits: 3,
  });
  return `(${formatter.format(value.x_km_s)}, ${formatter.format(value.y_km_s)}, ${formatter.format(value.z_km_s)}) km/s`;
}

export function MetadataPanel({ object, simulationState }: MetadataPanelProps) {
  if (!object) {
    return (
      <section className="panel metadata-panel">
        <div className="panel-header">
          <div>
            <p className="panel-kicker">{t("Object Metadata")}</p>
            <h2>{t("No selection")}</h2>
          </div>
        </div>
        <p className="empty-state">
          {t("Choose a body from the list or click it in the 3D viewer to inspect its source, epoch, and state vector.")}</p>
      </section>
    );
  }

  const followsSimulationClock = simulationState?.objects.some(
    (candidate) => candidate.object_id === object.object_id,
  ) ?? false;

  return (
    <section className="panel metadata-panel">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">{t("Object Metadata")}</p>
          <h2>{bodyName(object.object_id, object.name)}</h2>
        </div>
        <span className={`tier-badge ${object.data_quality.tier}`}>{object.data_quality.label}</span>
      </div>

      <p className="panel-copy">
        {t("{type} sourced from {provider}.", {type:object.object_type.replaceAll("_", " "), provider:object.source.provider})}
      </p>
      <DiagnosticText text={object.data_quality.summary} />

      <dl className="metadata-grid">
        <div>
          <dt>{t("Name")}</dt>
          <dd>{object.name}</dd>
        </div>
        <div>
          <dt>{t("Type")}</dt>
          <dd>{object.object_type.replaceAll("_", " ")}</dd>
        </div>
        <div>
          <dt>{t("Epoch")}</dt>
          <dd><bdi dir="ltr">{formatTimestamp(object.state_vector.epoch_utc)} UTC</bdi></dd>
        </div>
        <div>
          <dt>{t("Reference frame")}</dt>
          <dd>{object.state_vector.reference_frame}</dd>
        </div>
        <div>
          <dt>{t("Origin body")}</dt>
          <dd>{object.state_vector.origin_body}</dd>
        </div>
        {followsSimulationClock && simulationState ? (
          <>
            <div>
              <dt>{t("Ephemeris provider")}</dt>
              <dd>{simulationState.provider_id}</dd>
            </div>
            <div>
              <dt>{t("Model")}</dt>
              <dd>{simulationState.model_id}</dd>
            </div>
            <div>
              <dt>{t("Computational timescale")}</dt>
              <dd>{simulationState.computational_timescale}</dd>
            </div>
            <div>
              <dt>{t("Precision")}</dt>
              <dd>{simulationState.precision}</dd>
            </div>
          </>
        ) : null}
        <div>
          <dt>{t("Catalog last synced")}</dt>
          <dd><bdi dir="ltr">{object.reference_parent || object.reference_only ? t("Not available yet") : `${formatTimestamp(object.last_synced_at_utc)} UTC`}</bdi></dd>
        </div>
        <div>
          <dt>{t("Position vector")}</dt>
          <dd><bdi dir="ltr">{formatVector(object.state_vector.position_km)}</bdi></dd>
        </div>
        <div>
          <dt>{t("Velocity vector")}</dt>
          <dd><bdi dir="ltr">{formatVelocity(object.state_vector.velocity_km_s)}</bdi></dd>
        </div>
        <div>
          <dt>{t("Distance from Sun")}</dt>
          <dd>{formatDistance(object.state_vector.distance_from_sun_km)}</dd>
        </div>
        <div>
          <dt>{t("Distance from Earth")}</dt>
          <dd>{formatDistance(object.state_vector.distance_from_earth_km)}</dd>
        </div>
        <div>
          <dt>{t("Source")}</dt>
          <dd>{object.source.name}</dd>
        </div>
        <div>
          <dt>{t("License")}</dt>
          <dd>{object.source.license_name}</dd>
        </div>
      </dl>

      {object.state_vector.known_limitations.length > 0 || (followsSimulationClock && simulationState?.limitations.length) ? (
        <div className="source-card limitation-card">
          <h3>{t("Known limitations")}</h3>
          <ul>
            {[...new Set([...object.state_vector.known_limitations,...(followsSimulationClock ? simulationState?.limitations || [] : [])])].map((limitation) => (
              <li key={limitation}><DiagnosticText text={limitation} /></li>
            ))}
          </ul>
        </div>
      ) : null}

      {object.composition && (
        <div className="source-card">
          <h3>{t("Composition and water/ice")}</h3>
          <p>{object.composition.summary}</p>
          <dl className="metadata-grid">
            <div>
              <dt>{t("Confidence")}</dt>
              <dd>{object.composition.confidence.replaceAll("_", " ")}</dd>
            </div>
            <div>
              <dt>{t("Principal components")}</dt>
              <dd>{object.composition.principal_components.join("; ")}</dd>
            </div>
            <div>
              <dt>{t("Water / ice status")}</dt>
              <dd>{object.composition.water_ice_status.replaceAll("_", " ")}</dd>
            </div>
            <div>
              <dt>{t("Water / ice evidence")}</dt>
              <dd>{object.composition.water_ice_summary}</dd>
            </div>
          </dl>
          <p>{object.composition.evidence_note}</p>
          <a href={object.composition.source_url} target="_blank" rel="noreferrer">
            {object.composition.source_name}
          </a>
        </div>
      )}

      <div className="source-card">
        <h3>{t("Source record")}</h3>
        <DiagnosticText text={object.source.notes} />
        <a href={object.source.provider_url} target="_blank" rel="noreferrer">
          {object.source.provider_url}
        </a>
      </div>
    </section>
  );
}
