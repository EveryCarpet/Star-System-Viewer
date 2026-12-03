from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from ..models import CelestialObject, SyncStatus
from ..repository import EphemerisRepository


class EphemerisProvider(Protocol):
    def fetch_objects(self) -> list[CelestialObject]: ...


class SyncService:
    def __init__(self, repository: EphemerisRepository, provider: EphemerisProvider) -> None:
        self.repository = repository
        self.provider = provider

    def bootstrap_if_empty(self) -> None:
        if not self.repository.has_snapshot():
            self.run_manual_sync()

    def list_objects(self) -> list[CelestialObject]:
        return self.repository.fetch_objects()

    def get_object(self, object_id: str) -> CelestialObject | None:
        return self.repository.fetch_object(object_id)

    def get_sync_status(self) -> SyncStatus:
        return self.repository.fetch_sync_status()

    def run_manual_sync(self) -> SyncStatus:
        started_at_utc = datetime.now(timezone.utc)
        try:
            objects = self.provider.fetch_objects()
            completed_at_utc = datetime.now(timezone.utc)
            source_labels = ", ".join(sorted({obj.source.badge_label for obj in objects}))
            sync_status = SyncStatus(
                status="success",
                last_sync_started_at_utc=started_at_utc,
                last_sync_completed_at_utc=completed_at_utc,
                last_successful_sync_at_utc=completed_at_utc,
                object_count=len(objects),
                source_count=len({obj.source.source_id for obj in objects}),
                message=f"Synchronized {len(objects)} heliocentric state vectors from {source_labels}.",
            )
            self.repository.replace_snapshot(objects, sync_status)
            return sync_status
        except Exception as exc:  # pragma: no cover - error path is still persisted.
            completed_at_utc = datetime.now(timezone.utc)
            previous_status = self.repository.fetch_sync_status()
            sync_status = SyncStatus(
                status="error",
                last_sync_started_at_utc=started_at_utc,
                last_sync_completed_at_utc=completed_at_utc,
                last_successful_sync_at_utc=previous_status.last_successful_sync_at_utc,
                object_count=previous_status.object_count,
                source_count=previous_status.source_count,
                message=f"Manual sync failed: {exc}",
            )
            self.repository.record_sync_run(sync_status)
            return sync_status