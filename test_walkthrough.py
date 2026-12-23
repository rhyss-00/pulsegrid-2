import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class WalkthroughTests(unittest.TestCase):
    def test_fictional_workflow_from_another_directory(self):
        script = Path(__file__).with_name("walkthrough.py")
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run([sys.executable, str(script)], cwd=cwd,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(Path(cwd).iterdir()), [])
        lines = result.stdout.splitlines()
        self.assertIn("SIMULATION ONLY", lines[0])
        self.assertEqual(lines[1], "Reported fictional incident 1")
        self.assertTrue(lines[2].startswith("North "))
        self.assertTrue(lines[3].startswith("East "))
        self.assertEqual(lines[4], "Resolved fictional incident 1")
        self.assertEqual(lines[5], "Temporary simulation data removed.")

if __name__ == "__main__":
    unittest.main()
