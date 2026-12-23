import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from incident_store import IncidentStore
from schema import SCHEMA

class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.db"

    def tearDown(self):
        self.temp.cleanup()

    def test_matching_existing_layout_preserves_rows(self):
        db = sqlite3.connect(self.path)
        db.execute(SCHEMA)
        db.execute("PRAGMA user_version=1")
        db.execute("INSERT INTO incidents VALUES (1,'traffic','low',0,0,'reported','2026-01-01T00:00:00.000000+00:00',NULL)")
        db.commit()
        db.close()
        store = IncidentStore(self.path)
        self.assertEqual(store.list_incidents()[0]["id"], 1)
        store.close()

    def test_wrong_v1_layout_rejected_without_data_loss(self):
        db = sqlite3.connect(self.path)
        db.execute("CREATE TABLE incidents (id INTEGER PRIMARY KEY)")
        db.execute("INSERT INTO incidents VALUES (42)")
        db.execute("PRAGMA user_version=1")
        db.commit()
        db.close()
        with self.assertRaises(ValueError):
            IncidentStore(self.path)
        db = sqlite3.connect(self.path)
        self.assertEqual(db.execute("SELECT id FROM incidents").fetchone()[0], 42)
        db.close()

    def test_extra_object_is_rejected(self):
        db = sqlite3.connect(self.path)
        db.execute(SCHEMA)
        db.execute("CREATE INDEX sqliteX_index ON incidents(status)")
        db.execute("PRAGMA user_version=1")
        db.commit()
        db.close()
        with self.assertRaises(ValueError):
            IncidentStore(self.path)

    def test_initialization_failure_rolls_back(self):
        with patch("incident_store.verify_schema", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                IncidentStore(self.path)
        db = sqlite3.connect(self.path)
        self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
        self.assertEqual(db.execute("SELECT name FROM sqlite_master").fetchall(), [])
        db.close()

if __name__ == "__main__":
    unittest.main()
