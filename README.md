# PulseGrid 2.0 — simulation foundation

**Status: early local prototype, not an emergency response service.** The new Python module ranks fictional resource snapshots. It does not contact hospitals, blood banks, responders or authorities and must not be used for real emergency decisions.

## What exists

- The local-only `legacy/PulseGrid.html` (excluded from the initial public snapshot pending review) is a copy of the existing academic traffic-junction simulation from Downloads. The original is untouched. Its browser-local incident and nearby-hospital features do not dispatch help.
- `geo.py` validates coordinates and snapshots, calculates spherical great-circle distance, and ranks a resource's latest observations by distance. It excludes future, stale and zero-quantity observations. Conflicting snapshots at the same facility and time fail closed.
- `demo.py` runs a reproducible example with fictional coordinates and bed counts. `test_geo.py` exercises distances, validation, freshness, ordering and conflicting updates.

## Open and run

In Finder, choose Go > Go to Folder and enter `~/Documents/Skydive/pulsegrid-2`. Open this folder in VS Code to read the files. In VS Code choose Terminal > New Terminal, then run:

```sh
python3 demo.py
python3 -m unittest discover -v
```

Python 3 and its standard library are sufficient for this milestone; no packages or network access are needed. On 23 Dec 2026, sixteen local tests passed. This is a test result, not a performance benchmark. The local legacy HTML can be opened separately in a browser; it is not connected to the Python module.

## Design

```text
fictional snapshots + query point + as-of time
            -> validate -> latest per facility -> freshness/quantity filter
            -> spherical distance -> deterministic nearest-first list
```

Latest is chosen before filtering quantity, so a newer zero cannot expose an older positive count as available. A caller supplies an explicit timezone-aware as-of time and maximum age. Equal-time conflicting snapshots are rejected rather than selected arbitrarily. Distance is a spherical approximation, not a road route, ETA, reservation or guarantee of availability.

## Limitations and next steps

There is no networked incident backend, authenticated resource update, live data feed, dispatch, map interface, audit trail or production deployment. The legacy copy requires a privacy and dependency review before any publication. Next: add simulated resource persistence, then connect a clearly labelled local interface. Real-world operation would require verified data, access control, reliability, privacy, human oversight and domain validation.

No license has been chosen. This is an early development snapshot.

## Simulated incident persistence

`incident_store.py` is a local SQLite library for synthetic records. `IncidentStore(path)` creates a version-1 database when empty; `report(category, severity, lat, lon, at)` returns an ID, `resolve(id, at)` performs a one-way reported-to-resolved transition, and `list_incidents(status=None)` returns records. Timestamps must be timezone-aware and are normalized to UTC. A conditional update rejects repeated resolution or a resolution before the report; inputs and SQL constraints are checked. `test_incident_store.py` covers persistence, validation, timezones, sequential updates from two connections and rejection of unsupported or nonempty unversioned databases.

Use only fictional data. There is no authentication, encryption, audit log, backup or network API, and the database may be stored in iCloud depending on its path. Version-1 DDL is checked strictly and extra objects are rejected. This is compatibility detection, not an integrity or security guarantee. No migration, recovery or real-world reliability is established. The store is not yet wired to the demo or legacy HTML.
