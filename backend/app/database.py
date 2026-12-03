from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS source_records (
    source_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    provider TEXT NOT NULL,
    provider_url TEXT NOT NULL,
    license_name TEXT NOT NULL,
    tier TEXT NOT NULL,
    badge_label TEXT NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS object_records (
    object_id TEXT PRIMARY KEY,
    slug TEXT NOT NULL,
    name TEXT NOT NULL,
    object_type TEXT NOT NULL,
    radius_km REAL,
    display_color_hex TEXT NOT NULL,
    source_id TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (source_id) REFERENCES source_records(source_id)
);

CREATE TABLE IF NOT EXISTS state_vectors (
    object_id TEXT PRIMARY KEY,
    epoch_utc TEXT NOT NULL,
    reference_frame TEXT NOT NULL,
    origin_body TEXT NOT NULL,
    position_x_km REAL NOT NULL,
    position_y_km REAL NOT NULL,
    position_z_km REAL NOT NULL,
    velocity_x_km_s REAL,
    velocity_y_km_s REAL,
    velocity_z_km_s REAL,
    distance_from_sun_km REAL,
    distance_from_earth_km REAL,
    last_synced_at_utc TEXT NOT NULL,
    FOREIGN KEY (object_id) REFERENCES object_records(object_id)
);

CREATE TABLE IF NOT EXISTS sync_runs (
    sync_run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL,
    started_at_utc TEXT,
    completed_at_utc TEXT,
    successful_at_utc TEXT,
    object_count INTEGER NOT NULL DEFAULT 0,
    source_count INTEGER NOT NULL DEFAULT 0,
    message TEXT NOT NULL DEFAULT ''
);
"""


class Database:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    @contextmanager
    def connect(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA_SQL)
