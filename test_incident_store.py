import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from incident_store import IncidentStore

NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "sim.db"
        self.store = IncidentStore(self.path)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_persistence_and_status_filter(self):
        first = self.store.report("traffic", "high", 1, 2, NOW)
        second = self.store.report("resource", "low", -1, -2, NOW)
        self.store.resolve(first, NOW + timedelta(minutes=5))
        self.store.close()
        self.store = IncidentStore(self.path)
        self.assertEqual([r["id"] for r in self.store.list_incidents("reported")], [second])
        resolved = self.store.list_incidents("resolved")
        self.assertEqual(resolved[0]["id"], first)
        self.assertEqual(resolved[0]["resolved_at"], "2026-01-01T12:05:00.000000+00:00")

    def test_invalid_input_does_not_write(self):
        for args in [("bad", "low", 0, 0, NOW), ("other", "urgent", 0, 0, NOW),
                     ("other", "low", 91, 0, NOW), ("other", "low", 0, 0, datetime(2026, 1, 1))]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.store.report(*args)
        self.assertEqual(self.store.list_incidents(), [])
        with self.assertRaises(ValueError):
            self.store.list_incidents("unknown")

    def test_transition_guards_across_connections(self):
        incident = self.store.report("other", "medium", 0, 0, NOW)
        other = IncidentStore(self.path)
        try:
            with self.assertRaises(ValueError):
                other.resolve(incident, NOW - timedelta(seconds=1))
            self.assertEqual(self.store.list_incidents()[0]["status"], "reported")
            self.store.resolve(incident, NOW)
            with self.assertRaises(ValueError):
                other.resolve(incident, NOW + timedelta(seconds=1))
            with self.assertRaises(KeyError):
                other.resolve(999, NOW)
            with self.assertRaises(ValueError):
                other.resolve(True, NOW)
        finally:
            other.close()

    def test_timezones_normalize_before_comparison(self):
        offset = timezone(timedelta(hours=2))
        local = NOW.astimezone(offset)
        incident = self.store.report("traffic", "low", 0, 0, local)
        with self.assertRaises(ValueError):
            self.store.resolve(incident, NOW - timedelta(microseconds=1))
        self.store.resolve(incident, NOW)
        self.assertEqual(self.store.list_incidents()[0]["reported_at"], "2026-01-01T12:00:00.000000+00:00")

    def test_unknown_database_rejected_without_modifying_it(self):
        path = Path(self.temp.name) / "foreign.db"
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE foreign_data (value TEXT)")
            db.execute("INSERT INTO foreign_data VALUES ('kept')")
        with self.assertRaises(ValueError):
            IncidentStore(path)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT value FROM foreign_data").fetchone()[0], "kept")
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)

    def test_future_version_rejected(self):
        path = Path(self.temp.name) / "future.db"
        with sqlite3.connect(path) as db:
            db.execute("PRAGMA user_version = 2")
        with self.assertRaises(ValueError):
            IncidentStore(path)

if __name__ == "__main__":
    unittest.main()
