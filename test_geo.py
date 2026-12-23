import unittest
from datetime import datetime, timedelta, timezone
from math import pi
from geo import EARTH_RADIUS_KM, Snapshot, coordinates, distance_km, rank_resources

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def snapshot(name, lon=0, qty=1, age=0, kind="beds"):
    return Snapshot(name, 0, lon, kind, qty, NOW - timedelta(minutes=age))

class GeoTests(unittest.TestCase):
    def test_distance_reference_and_edges(self):
        self.assertEqual(distance_km(0, 0, 0, 0), 0)
        self.assertAlmostEqual(distance_km(0, 0, 0, 1), 111.195, places=2)
        self.assertAlmostEqual(distance_km(0, 179.5, 0, -179.5), 111.195, places=2)
        self.assertAlmostEqual(distance_km(0, 0, 0, 180), pi * EARTH_RADIUS_KM, places=6)
        self.assertAlmostEqual(distance_km(20, 30, -40, 50), distance_km(-40, 50, 20, 30))

    def test_invalid_coordinates_and_snapshot(self):
        for lat, lon in [(91, 0), (0, -181), (float("nan"), 0), (0, float("inf")), (True, 0), ("0", 0)]:
            with self.subTest(lat=lat, lon=lon), self.assertRaises(ValueError):
                coordinates(lat, lon)
        for qty in [-1, 1.5, True]:
            with self.subTest(qty=qty), self.assertRaises(ValueError):
                snapshot("x", qty=qty)
        with self.assertRaises(ValueError):
            Snapshot("x", 0, 0, "beds", 1, datetime(2026, 1, 1))

    def test_filter_freshness_resource_and_order(self):
        items = [snapshot("far", 2), snapshot("b", 1, age=60),
                 snapshot("a", 1), snapshot("stale", 0, age=61),
                 snapshot("future", 0, age=-1), snapshot("empty", 0, qty=0),
                 snapshot("blood", 0, kind="blood")]
        result = rank_resources(items, 0, 0, "beds", NOW, timedelta(hours=1))
        self.assertEqual([item.facility_id for item, _ in result], ["a", "b", "far"])

    def test_latest_zero_overrides_older_positive_regardless_of_order(self):
        older = snapshot("x", qty=4, age=10)
        newer = snapshot("x", qty=0, age=1)
        for items in ([older, newer], [newer, older]):
            self.assertEqual(rank_resources(items, 0, 0, "beds", NOW, timedelta(hours=1)), [])

    def test_conflicts_fail_closed_and_identical_duplicates_collapse(self):
        one = snapshot("x", qty=1)
        conflict = snapshot("x", qty=2)
        with self.assertRaises(ValueError):
            rank_resources([one, conflict], 0, 0, "beds", NOW, timedelta(hours=1))
        self.assertEqual(len(rank_resources([one, one], 0, 0, "beds", NOW, timedelta(hours=1))), 1)

    def test_query_validation(self):
        with self.assertRaises(ValueError):
            rank_resources([], 0, 0, "beds", datetime(2026, 1, 1), timedelta(0))
        with self.assertRaises(ValueError):
            rank_resources([], 0, 0, "beds", NOW, timedelta(seconds=-1))
        with self.assertRaises(ValueError):
            rank_resources([object()], 0, 0, "beds", NOW, timedelta(0))

if __name__ == "__main__":
    unittest.main()
