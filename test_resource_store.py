import os
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from geo import Snapshot
from resource_store import ResourceStore

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

class ResourceStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "resources.sqlite")
        self.store = ResourceStore(self.path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_persist_idempotence_and_conflict(self):
        a = Snapshot("north", 0, 1, "beds", 3, NOW)
        same_in_other_zone = Snapshot("north", 0, 1, "beds", 3, NOW.astimezone(timezone(timedelta(hours=5))))
        self.assertTrue(self.store.add(a))
        self.assertFalse(self.store.add(same_in_other_zone))
        with self.assertRaises(ValueError):
            self.store.add(Snapshot("north", 0, 1, "beds", 4, NOW))
        self.store.close()
        self.store = ResourceStore(self.path)
        self.assertEqual(self.store.snapshots(), [a])

    def test_rank_after_reopen_uses_latest_as_of(self):
        for s in [Snapshot("a", 0, 0, "beds", 2, NOW - timedelta(minutes=10)), Snapshot("a", 0, 0, "beds", 0, NOW), Snapshot("b", 0, 1, "beds", 1, NOW), Snapshot("b", 0, 1, "beds", 0, NOW + timedelta(minutes=1)), Snapshot("c", 0, 2, "beds", 1, NOW - timedelta(hours=3))]:
            self.store.add(s)
        self.store.close()
        self.store = ResourceStore(self.path)
        ranked = self.store.rank(0, 0, "beds", NOW, timedelta(hours=1))
        self.assertEqual([s.facility_id for s, _ in ranked], ["b"])

    def test_two_connections_serialize_duplicate(self):
        barrier = threading.Barrier(2)
        item = Snapshot("x", 1, 2, "blood", 1, NOW)
        def worker():
            store = ResourceStore(self.path)
            try:
                barrier.wait(timeout=5)
                return store.add(item)
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            results = [f.result(timeout=10) for f in futures]
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(self.store.snapshots(), [item])

    def test_reject_incompatible_and_future_schema(self):
        self.store.close()
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE sqliteX (id INTEGER)")
        with self.assertRaises(ValueError):
            ResourceStore(self.path)
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TABLE sqliteX")
            db.execute("PRAGMA user_version = 2")
        with self.assertRaises(ValueError):
            ResourceStore(self.path)
        with sqlite3.connect(self.path) as db:
            db.execute("PRAGMA user_version = 1")
        self.store = ResourceStore(self.path)

    def test_reject_nonempty_unversioned_database(self):
        path = os.path.join(self.tmp.name, "unknown.sqlite")
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaises(ValueError):
            ResourceStore(path)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)

if __name__ == "__main__":
    unittest.main()
