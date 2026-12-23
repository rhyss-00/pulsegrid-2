"""Local fictional-data CLI. Never use for emergency response."""
import argparse
import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from geo import Snapshot, aware
from incident_store import IncidentStore
from resource_store import ResourceStore

def parser():
    p = argparse.ArgumentParser(description="SIMULATION ONLY: no dispatch or live data")
    p.add_argument("--incidents", default="simulation-incidents.sqlite3", help="incident database path")
    p.add_argument("--resources", default="simulation-resources.sqlite3", help="resource database path")
    p.add_argument("--at", help="timezone-aware ISO timestamp; default is current UTC")
    commands = p.add_subparsers(dest="command", required=True)
    report = commands.add_parser("report", help="record a fictional incident")
    report.add_argument("category", choices=["traffic", "resource", "other"])
    report.add_argument("severity", choices=["low", "medium", "high"])
    report.add_argument("lat", type=float)
    report.add_argument("lon", type=float)
    resolve = commands.add_parser("resolve")
    resolve.add_argument("id", type=int)
    listing = commands.add_parser("list")
    listing.add_argument("--status", choices=["reported", "resolved"])
    observe = commands.add_parser("observe", help="record a fictional resource snapshot")
    observe.add_argument("facility")
    observe.add_argument("lat", type=float)
    observe.add_argument("lon", type=float)
    observe.add_argument("resource")
    observe.add_argument("quantity", type=int)
    rank = commands.add_parser("rank", help="rank simulated resources for a reported incident")
    rank.add_argument("id", type=int)
    rank.add_argument("resource")
    rank.add_argument("--max-age-minutes", type=int, default=60)
    return p

def run(a):
    at = datetime.fromisoformat(a.at.replace("Z", "+00:00")) if a.at else datetime.now(timezone.utc)
    if not aware(at):
        raise ValueError("--at must include a timezone")
    if a.command in ("report", "resolve", "list", "rank"):
        store = IncidentStore(a.incidents)
        try:
            if a.command == "report":
                return {"id": store.report(a.category, a.severity, a.lat, a.lon, at)}
            if a.command == "resolve":
                store.resolve(a.id, at)
                return {"resolved": a.id}
            if a.command == "list":
                return store.list_incidents(a.status)
            found = [row for row in store.list_incidents("reported") if row["id"] == a.id]
            if not found:
                raise ValueError("reported incident not found")
            incident = found[0]
            if at < datetime.fromisoformat(incident["reported_at"]):
                raise ValueError("rank time precedes incident")
        finally:
            store.close()
    resources = ResourceStore(a.resources)
    try:
        if a.command == "observe":
            snapshot = Snapshot(a.facility, a.lat, a.lon, a.resource, a.quantity, at)
            return {"inserted": resources.add(snapshot)}
        if a.max_age_minutes < 0:
            raise ValueError("max age must be nonnegative")
        ranked = resources.rank(incident["latitude"], incident["longitude"], a.resource, at, timedelta(minutes=a.max_age_minutes))
        return [{"facility": s.facility_id, "resource": s.resource, "quantity": s.quantity, "observed_at": s.observed_at.isoformat(), "distance_km": d} for s, d in ranked]
    finally:
        resources.close()

if __name__ == "__main__":
    args = parser().parse_args()
    try:
        print(json.dumps({"simulation_only": True, "result": run(args)}))
    except (ValueError, KeyError, OverflowError, OSError, sqlite3.Error) as exc:
        print("Simulation error: " + str(exc), file=sys.stderr)
        sys.exit(2)
