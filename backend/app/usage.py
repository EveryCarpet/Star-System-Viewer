"""Optional daily event totals, not visitor/session tracking."""
from datetime import datetime, timedelta, timezone
from .database import Database
from .pilot_policy import USAGE_EVENTS


class UsageCounters:
    def __init__(self, database: Database):
        self.database = database

    def initialize(self):
        with self.database.connect() as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS usage_daily (
                utc_day TEXT NOT NULL, event TEXT NOT NULL, count INTEGER NOT NULL,
                PRIMARY KEY(utc_day, event))""")

    def record(self, event: str, now=None):
        if event not in USAGE_EVENTS:
            raise ValueError("Unknown usage event")
        now = now or datetime.now(timezone.utc)
        with self.database.connect() as connection:
            connection.execute("DELETE FROM usage_daily WHERE utc_day < ?", ((now-timedelta(days=30)).date().isoformat(),))
            connection.execute("""INSERT INTO usage_daily VALUES (?, ?, 1)
                ON CONFLICT(utc_day,event) DO UPDATE SET count=count+1""", (now.date().isoformat(), event))

    def prune(self):
        with self.database.connect() as connection:
            cutoff = (datetime.now(timezone.utc)-timedelta(days=29)).date().isoformat()
            connection.execute("DELETE FROM usage_daily WHERE utc_day < ?", (cutoff,))

    def report(self):
        self.prune()
        with self.database.connect() as connection:
            return [dict(row) for row in connection.execute("SELECT * FROM usage_daily ORDER BY utc_day,event")]
