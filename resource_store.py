"""SQLite resource snapshots for fictional simulations, not live dispatch."""
import sqlite3
from datetime import datetime
from geo import Snapshot, rank_resources
from incident_store import utc_text

CREATE_SQL = "CREATE TABLE snapshots (facility_id TEXT NOT NULL, resource TEXT NOT NULL, observed_at TEXT NOT NULL, latitude REAL NOT NULL, longitude REAL NOT NULL, quantity INTEGER NOT NULL CHECK (quantity >= 0), PRIMARY KEY (facility_id, resource, observed_at))"

class ResourceStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            objects = self.db.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'").fetchall()
            if version == 0 and not objects:
                self.db.execute(CREATE_SQL)
                self.db.execute("PRAGMA user_version = 1")
            elif version != 1:
                raise ValueError("unsupported or unversioned resource database")
            objects = self.db.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'").fetchall()
            if objects != [("table", "snapshots", CREATE_SQL)]:
                raise ValueError("incompatible resource schema")
            self.db.commit()
        except Exception:
            self.db.rollback()
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def add(self, snapshot):
        if not isinstance(snapshot, Snapshot):
            raise ValueError("expected Snapshot")
        key = (snapshot.facility_id, snapshot.resource, utc_text(snapshot.observed_at))
        values = (snapshot.latitude, snapshot.longitude, snapshot.quantity)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT latitude, longitude, quantity FROM snapshots WHERE facility_id=? AND resource=? AND observed_at=?", key).fetchone()
            if row is not None and row != values:
                raise ValueError("conflicting snapshot at the same time")
            if row is None:
                self.db.execute("INSERT INTO snapshots VALUES (?, ?, ?, ?, ?, ?)", key + values)
            self.db.commit()
            return row is None
        except Exception:
            self.db.rollback()
            raise

    def snapshots(self):
        rows = self.db.execute("SELECT facility_id, latitude, longitude, resource, quantity, observed_at FROM snapshots ORDER BY facility_id, resource, observed_at").fetchall()
        return [Snapshot(a, b, c, d, e, datetime.fromisoformat(f)) for a, b, c, d, e, f in rows]

    def rank(self, lat, lon, resource, as_of, max_age):
        return rank_resources(self.snapshots(), lat, lon, resource, as_of, max_age)
