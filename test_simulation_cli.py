import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = str(Path(__file__).with_name("simulation.py"))
T0 = "2026-01-01T00:00:00+00:00"

class SimulationCLITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.incidents = str(Path(self.tmp.name) / "incidents.sqlite3")
        self.resources = str(Path(self.tmp.name) / "resources.sqlite3")

    def invoke(self, at, *args, ok=True):
        command = [sys.executable, CLI, "--incidents", self.incidents, "--resources", self.resources, "--at", at, *args]
        result = subprocess.run(command, capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertTrue(payload["simulation_only"])
            return payload["result"]
        self.assertEqual(result.returncode, 2)
        self.assertIn("Simulation error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_report_observe_rank_deplete_and_resolve_across_processes(self):
        self.assertEqual(self.invoke(T0, "report", "resource", "high", "0", "0")["id"], 1)
        self.assertTrue(self.invoke(T0, "observe", "North", "0.03", "0", "beds", "4")["inserted"])
        self.assertTrue(self.invoke(T0, "observe", "East", "0", "0.09", "beds", "6")["inserted"])
        at = "2026-01-01T00:30:00+00:00"
        ranked = self.invoke(at, "rank", "1", "beds")
        self.assertEqual([r["facility"] for r in ranked], ["North", "East"])
        self.assertLess(ranked[0]["distance_km"], ranked[1]["distance_km"])
        self.invoke("2026-01-01T00:20:00+00:00", "observe", "North", "0.03", "0", "beds", "0")
        self.assertEqual([r["facility"] for r in self.invoke(at, "rank", "1", "beds")], ["East"])
        self.invoke("2026-01-01T00:40:00+00:00", "resolve", "1")
        self.assertEqual(self.invoke(at, "list", "--status", "resolved")[0]["id"], 1)
        self.invoke(at, "rank", "1", "beds", ok=False)

    def test_idempotence_conflict_freshness_and_validation(self):
        self.invoke(T0, "report", "other", "low", "0", "0")
        self.assertTrue(self.invoke(T0, "observe", "A", "0", "0", "blood", "2")["inserted"])
        self.assertFalse(self.invoke(T0, "observe", "A", "0", "0", "blood", "2")["inserted"])
        self.invoke(T0, "observe", "A", "0", "0", "blood", "3", ok=False)
        self.assertEqual(self.invoke("2026-01-01T02:00:00+00:00", "rank", "1", "blood"), [])
        self.invoke("2025-12-31T23:59:00+00:00", "rank", "1", "blood", ok=False)
        self.invoke("2026-01-01T00:00:00", "report", "other", "low", "0", "0", ok=False)
        self.invoke(T0, "rank", "999", "blood", ok=False)
        self.invoke(T0, "observe", "A", "0", "0", "blood", "-1", ok=False)

if __name__ == "__main__":
    unittest.main()
