import {t} from "../../../public/assets/js/i18n.mjs";
import {DiagnosticText} from "./DiagnosticText";
import type { SearchResult } from "../features/search/searchData";
import { getMoonFeatureLat, getMoonFeatureLonEast } from "../features/moon/moonFeatureData";

export function SearchSelectionDetails({ result }: { result: SearchResult | null }) {
  if (!result || result.kind === "object") return null;
  const satellite = result.kind === "satellite" ? result.satellite : null;
  const feature = result.kind === "lunar-feature" ? result.feature : null;
  const vector = satellite?.position_km;
  return <section className="panel search-details">
    <p className="panel-kicker">{t(satellite ? "Artificial satellite" : "Official lunar feature")}</p>
    <h2>{result.name}</h2>
    {feature && <>
      <p>{feature.properties?.type} | {feature.properties?.approval_status}</p>
      <p>{t("{latitude} degrees latitude, {longitude} degrees east longitude.", {
        latitude: getMoonFeatureLat(feature)?.toFixed(4),
        longitude: getMoonFeatureLonEast(feature)?.toFixed(4),
      })}</p>
      <p>{feature.properties?.origin}</p>
      <p>{t("The highlighted ring marks the Gazetteer center. Nearby terrain uses a spherical Moon without libration.")}</p>
    </>}
    {satellite && vector && <>
      <span className={`tier-badge ${satellite.data_quality.tier}`}>{satellite.data_quality.label}</span>
      <dl className="metadata-grid">
        <div><dt>{t("Catalog ID")}</dt><dd>{satellite.object_id}</dd></div>
        <div><dt>{t("Owner")}</dt><dd>{satellite.owner_name || satellite.owner_code || t("Unknown")}</dd></div>
        <div><dt>{t("Snapshot UTC")}</dt><dd>{satellite.epoch_utc}</dd></div>
        <div><dt>{t("Frame and origin")}</dt><dd>{satellite.reference_frame}; {satellite.origin_body}</dd></div>
        <div><dt>{t("Position (km)")}</dt><dd>{[vector.x_km, vector.y_km, vector.z_km].map(v => v.toFixed(3)).join(", ")}</dd></div>
        <div><dt>{t("Speed (km/s)")}</dt><dd>{satellite.velocity_km_s ? Math.hypot(...Object.values(satellite.velocity_km_s)).toFixed(5) : t("Unavailable")}</dd></div>
      </dl>
      <DiagnosticText text={satellite.data_quality.summary} />
      <p>{t("This Earth-centered inspection shows the satellite at its recorded epoch. The Solar System clock does not propagate it.")}</p>
    </>}
    <p>{satellite?.source.name || feature?.properties?.source_authority}</p>
  </section>;
}
