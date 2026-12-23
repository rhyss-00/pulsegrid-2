"""Strict compatibility check for the current simulated incident schema."""
SCHEMA = """CREATE TABLE incidents (
                    id INTEGER PRIMARY KEY,
                    category TEXT NOT NULL CHECK(category IN ('traffic','resource','other')),
                    severity TEXT NOT NULL CHECK(severity IN ('low','medium','high')),
                    latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
                    longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
                    status TEXT NOT NULL CHECK(status IN ('reported','resolved')),
                    reported_at TEXT NOT NULL,
                    resolved_at TEXT,
                    CHECK((status='reported' AND resolved_at IS NULL) OR
                          (status='resolved' AND resolved_at IS NOT NULL))
                )"""

def verify_schema(db):
    rows = db.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name").fetchall()
    if len(rows) != 1 or tuple(rows[0]) != ("table", "incidents", SCHEMA):
        raise ValueError("unknown version-1 schema")
