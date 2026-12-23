"""Local simulated incident records. No dispatch or authentication."""
import sqlite3
from datetime import timezone
from geo import aware, coordinates
from schema import SCHEMA, verify_schema

CATEGORIES = ("traffic", "resource", "other")
SEVERITIES = ("low", "medium", "high")
STATUSES = ("reported", "resolved")

def utc_text(value):
    if not aware(value):
        raise ValueError("timestamp must have a timezone")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")

class IncidentStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=5)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("BEGIN IMMEDIATE")
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            objects = self.db.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
            if version == 0 and not objects:
                self.db.execute(SCHEMA)
                self.db.execute("PRAGMA user_version = 1")
            elif version != 1:
                raise ValueError("unsupported or unversioned database")
            verify_schema(self.db)
            self.db.commit()
        except Exception:
            self.db.rollback()
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def report(self, category, severity, lat, lon, at):
        if category not in CATEGORIES or severity not in SEVERITIES:
            raise ValueError("unknown category or severity")
        lat, lon = coordinates(lat, lon)
        at = utc_text(at)
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO incidents(category,severity,latitude,longitude,status,reported_at) VALUES(?,?,?,?,?,?)",
                (category, severity, lat, lon, "reported", at))
            return cursor.lastrowid

    def resolve(self, incident_id, at):
        if type(incident_id) is not int or incident_id < 1:
            raise ValueError("positive integer id required")
        at = utc_text(at)
        with self.db:
            cursor = self.db.execute(
                "UPDATE incidents SET status='resolved', resolved_at=? WHERE id=? AND status='reported' AND reported_at<=?",
                (at, incident_id, at))
            if cursor.rowcount != 1:
                exists = self.db.execute("SELECT 1 FROM incidents WHERE id=?", (incident_id,)).fetchone()
                if exists is None:
                    raise KeyError(incident_id)
                raise ValueError("already resolved or resolution precedes report")

    def list_incidents(self, status=None):
        if status is not None and status not in STATUSES:
            raise ValueError("unknown status")
        sql = "SELECT * FROM incidents"
        params = ()
        if status is not None:
            sql += " WHERE status=?"
            params = (status,)
        return [dict(row) for row in self.db.execute(sql + " ORDER BY id", params)]
