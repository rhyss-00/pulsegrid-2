"""Run a fictional end-to-end PulseGrid simulation in temporary databases."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).with_name("simulation.py")
T0 = "2026-01-01T00:00:00+00:00"
T1 = "2026-01-01T00:30:00+00:00"

def invoke(directory, at, *args):
    cmd = [sys.executable, str(CLI), "--incidents", str(directory / "incidents.sqlite3"),
           "--resources", str(directory / "resources.sqlite3"), "--at", at, *args]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    payload = json.loads(result.stdout)
    if payload.get("simulation_only") is not True:
        raise RuntimeError("Expected simulation-only output")
    return payload["result"]

def main():
    print("SIMULATION ONLY — fictional data, not for emergency use")
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        incident = invoke(directory, T0, "report", "resource", "high", "0", "0")
        invoke(directory, T0, "observe", "North", "0.03", "0", "beds", "4")
        invoke(directory, T0, "observe", "East", "0", "0.09", "beds", "6")
        print("Reported fictional incident", incident["id"])
        ranked = invoke(directory, T1, "rank", str(incident["id"]), "beds")
        for item in ranked:
            print(item["facility"], "—", round(item["distance_km"], 2), "km")
        invoke(directory, T1, "resolve", str(incident["id"]))
        resolved = invoke(directory, T1, "list", "--status", "resolved")
        print("Resolved fictional incident", resolved[0]["id"])
    print("Temporary simulation data removed.")

if __name__ == "__main__":
    main()
