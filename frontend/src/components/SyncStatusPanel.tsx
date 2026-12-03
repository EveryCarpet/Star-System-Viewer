import {t, getLanguage} from "../../../public/assets/js/i18n.mjs";
import type { SyncStatus } from "../types/api";
import {DiagnosticText} from "./DiagnosticText";

interface SyncStatusPanelProps {
  status: SyncStatus | null;
  isSyncing: boolean;
  onSync: () => void;
}

function formatTimestamp(value?: string | null): string {
  if (!value) {
    return t("Not available yet");
  }
  return new Intl.DateTimeFormat(getLanguage(), {
    calendar: "gregory",
    numberingSystem: "latn",
    dateStyle: "medium",
    timeStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(value));
}

export function SyncStatusPanel({ status, isSyncing, onSync }: SyncStatusPanelProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <p className="panel-kicker">{t("Backend Sync")}</p>
          <h2>{t("Snapshot status")}</h2>
        </div>
        <span className={`status-pill ${status?.status ?? "idle"}`}>{t(status?.status ?? "loading")}</span>
      </div>

      <p className="panel-copy">
        {t("The backend owns source access and normalization. The frontend only reads the internal API and requests manual refreshes.")}</p>

      <dl className="status-grid">
        <div>
          <dt>{t("Last successful sync")}</dt>
          <dd><bdi dir="ltr">{formatTimestamp(status?.last_successful_sync_at_utc)}{status?.last_successful_sync_at_utc ? " UTC" : ""}</bdi></dd>
        </div>
        <div>
          <dt>{t("Last completed sync")}</dt>
          <dd><bdi dir="ltr">{formatTimestamp(status?.last_sync_completed_at_utc)}{status?.last_sync_completed_at_utc ? " UTC" : ""}</bdi></dd>
        </div>
        <div>
          <dt>{t("Objects cached")}</dt>
          <dd>{status?.object_count ?? 0}</dd>
        </div>
        <div>
          <dt>{t("Sources cached")}</dt>
          <dd>{status?.source_count ?? 0}</dd>
        </div>
      </dl>

      <div className="status-message"><DiagnosticText text={status?.message ?? "Waiting for backend status..."} /></div>

      <button type="button" className="sync-button" onClick={onSync} disabled={isSyncing}>
        {isSyncing ? t("Syncing snapshot...") : t("Manual sync")}
      </button>
    </section>
  );
}
