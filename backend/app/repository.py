from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from .database import Database
from .services.composition_catalog import composition_for_object
from .services.legacy_stellar_provenance import disclose_legacy_placement
from .models import CelestialObject, DataQualityBadge, ObjectListResponse, SourceRecord, SourceTier, StateVector, SyncStatus, Vector3Kilometers, Vector3KilometersPerSecond


class EphemerisRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def has_snapshot(self) -> bool:
        with self.database.connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM object_records").fetchone()
            return bool(row["count"])

    def replace_snapshot(self, objects: Iterable[CelestialObject], sync_status: SyncStatus) -> None:
        object_list = list(objects)
        if any(obj.reference_parent is not None or obj.reference_only for obj in object_list):
            raise ValueError("Runtime-only reference display objects cannot be persisted as synchronized ephemeris records.")
        source_map = {obj.source.source_id: obj.source for obj in object_list}

        with self.database.connect() as connection:
            connection.execute("DELETE FROM state_vectors")
            connection.execute("DELETE FROM object_records")
            connection.execute("DELETE FROM source_records")

            for source in source_map.values():
                connection.execute(
                    """
                    INSERT INTO source_records (
                        source_id, name, provider, provider_url, license_name, tier, badge_label, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        source.source_id,
                        source.name,
                        source.provider,
                        source.provider_url,
                        source.license_name,
                        source.tier.value,
                        source.badge_label,
                        source.notes,
                    ),
                )

            for obj in object_list:
                connection.execute(
                    """
                    INSERT INTO object_records (
                        object_id, slug, name, object_type, radius_km, display_color_hex, source_id, sort_order
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        obj.object_id,
                        obj.slug,
                        obj.name,
                        obj.object_type.value,
                        obj.radius_km,
                        obj.display_color_hex,
                        obj.source.source_id,
                        obj.sort_order,
                    ),
                )
                velocity = obj.state_vector.velocity_km_s
                connection.execute(
                    """
                    INSERT INTO state_vectors (
                        object_id, epoch_utc, reference_frame, origin_body,
                        position_x_km, position_y_km, position_z_km,
                        velocity_x_km_s, velocity_y_km_s, velocity_z_km_s,
                        distance_from_sun_km, distance_from_earth_km, last_synced_at_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        obj.object_id,
                        obj.state_vector.epoch_utc.isoformat(),
                        obj.state_vector.reference_frame,
                        obj.state_vector.origin_body,
                        obj.state_vector.position_km.x_km,
                        obj.state_vector.position_km.y_km,
                        obj.state_vector.position_km.z_km,
                        velocity.x_km_s if velocity else None,
                        velocity.y_km_s if velocity else None,
                        velocity.z_km_s if velocity else None,
                        obj.state_vector.distance_from_sun_km,
                        obj.state_vector.distance_from_earth_km,
                        obj.last_synced_at_utc.isoformat(),
                    ),
                )

            connection.execute(
                """
                INSERT INTO sync_runs (
                    status, started_at_utc, completed_at_utc, successful_at_utc,
                    object_count, source_count, message
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sync_status.status,
                    sync_status.last_sync_started_at_utc.isoformat() if sync_status.last_sync_started_at_utc else None,
                    sync_status.last_sync_completed_at_utc.isoformat() if sync_status.last_sync_completed_at_utc else None,
                    sync_status.last_successful_sync_at_utc.isoformat() if sync_status.last_successful_sync_at_utc else None,
                    sync_status.object_count,
                    sync_status.source_count,
                    sync_status.message,
                ),
            )

    def record_sync_run(self, sync_status: SyncStatus) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO sync_runs (
                    status, started_at_utc, completed_at_utc, successful_at_utc,
                    object_count, source_count, message
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    sync_status.status,
                    sync_status.last_sync_started_at_utc.isoformat() if sync_status.last_sync_started_at_utc else None,
                    sync_status.last_sync_completed_at_utc.isoformat() if sync_status.last_sync_completed_at_utc else None,
                    sync_status.last_successful_sync_at_utc.isoformat() if sync_status.last_successful_sync_at_utc else None,
                    sync_status.object_count,
                    sync_status.source_count,
                    sync_status.message,
                ),
            )

    def fetch_objects(self) -> list[CelestialObject]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    o.object_id,
                    o.slug,
                    o.name,
                    o.object_type,
                    o.radius_km,
                    o.display_color_hex,
                    o.sort_order,
                    s.source_id,
                    s.name AS source_name,
                    s.provider,
                    s.provider_url,
                    s.license_name,
                    s.tier,
                    s.badge_label,
                    s.notes,
                    v.epoch_utc,
                    v.reference_frame,
                    v.origin_body,
                    v.position_x_km,
                    v.position_y_km,
                    v.position_z_km,
                    v.velocity_x_km_s,
                    v.velocity_y_km_s,
                    v.velocity_z_km_s,
                    v.distance_from_sun_km,
                    v.distance_from_earth_km,
                    v.last_synced_at_utc
                FROM object_records AS o
                JOIN source_records AS s ON s.source_id = o.source_id
                JOIN state_vectors AS v ON v.object_id = o.object_id
                ORDER BY o.sort_order ASC, o.name ASC
                """
            ).fetchall()
            return [self._row_to_object(row) for row in rows]

    def fetch_object(self, object_id: str) -> CelestialObject | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT
                    o.object_id,
                    o.slug,
                    o.name,
                    o.object_type,
                    o.radius_km,
                    o.display_color_hex,
                    o.sort_order,
                    s.source_id,
                    s.name AS source_name,
                    s.provider,
                    s.provider_url,
                    s.license_name,
                    s.tier,
                    s.badge_label,
                    s.notes,
                    v.epoch_utc,
                    v.reference_frame,
                    v.origin_body,
                    v.position_x_km,
                    v.position_y_km,
                    v.position_z_km,
                    v.velocity_x_km_s,
                    v.velocity_y_km_s,
                    v.velocity_z_km_s,
                    v.distance_from_sun_km,
                    v.distance_from_earth_km,
                    v.last_synced_at_utc
                FROM object_records AS o
                JOIN source_records AS s ON s.source_id = o.source_id
                JOIN state_vectors AS v ON v.object_id = o.object_id
                WHERE o.object_id = ?
                """,
                (object_id,),
            ).fetchone()
            return self._row_to_object(row) if row else None

    def fetch_sync_status(self) -> SyncStatus:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT status, started_at_utc, completed_at_utc, successful_at_utc, object_count, source_count, message
                FROM sync_runs
                ORDER BY sync_run_id DESC
                LIMIT 1
                """
            ).fetchone()

        if not row:
            return SyncStatus(status="not_synced", message="No snapshot has been synchronized yet.")

        return SyncStatus(
            status=row["status"],
            last_sync_started_at_utc=_parse_optional_datetime(row["started_at_utc"]),
            last_sync_completed_at_utc=_parse_optional_datetime(row["completed_at_utc"]),
            last_successful_sync_at_utc=_parse_optional_datetime(row["successful_at_utc"]),
            object_count=row["object_count"],
            source_count=row["source_count"],
            message=row["message"],
        )

    def _row_to_object(self, row) -> CelestialObject:
        source = SourceRecord(
            source_id=row["source_id"],
            name=row["source_name"],
            provider=row["provider"],
            provider_url=row["provider_url"],
            license_name=row["license_name"],
            tier=SourceTier(row["tier"]),
            badge_label=row["badge_label"],
            notes=row["notes"],
        )
        velocity = None
        if row["velocity_x_km_s"] is not None:
            velocity = Vector3KilometersPerSecond(
                x_km_s=row["velocity_x_km_s"],
                y_km_s=row["velocity_y_km_s"],
                z_km_s=row["velocity_z_km_s"],
            )

        state_vector = StateVector(
            epoch_utc=datetime.fromisoformat(row["epoch_utc"]),
            reference_frame=row["reference_frame"],
            origin_body=row["origin_body"],
            position_km=Vector3Kilometers(
                x_km=row["position_x_km"],
                y_km=row["position_y_km"],
                z_km=row["position_z_km"],
            ),
            velocity_km_s=velocity,
            distance_from_sun_km=row["distance_from_sun_km"],
            distance_from_earth_km=row["distance_from_earth_km"],
        )

        badge = DataQualityBadge(
            label=source.badge_label,
            tier=source.tier,
            summary=source.notes,
        )

        return disclose_legacy_placement(CelestialObject(
            object_id=row["object_id"],
            slug=row["slug"],
            name=row["name"],
            object_type=row["object_type"],
            radius_km=row["radius_km"],
            display_color_hex=row["display_color_hex"],
            source=source,
            data_quality=badge,
            composition=composition_for_object(row["object_id"], row["object_type"]),
            state_vector=state_vector,
            last_synced_at_utc=datetime.fromisoformat(row["last_synced_at_utc"]),
            sort_order=row["sort_order"],
        ))


def _parse_optional_datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None
