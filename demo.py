"""A reproducible example using fictional coordinates and quantities."""
from datetime import datetime, timedelta, timezone
from geo import Snapshot, rank_resources

def main():
    now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    records = [
        Snapshot("North", 0.03, 0, "beds", 4, now - timedelta(minutes=10)),
        Snapshot("East", 0, 0.09, "beds", 2, now - timedelta(minutes=30)),
        Snapshot("Old", 0, 0.01, "beds", 8, now - timedelta(hours=2)),
        Snapshot("Empty", 0, 0.02, "beds", 0, now),
    ]
    print("SIMULATION ONLY. Fictional facilities; not for emergency use.")
    print("Straight-line distances from (0, 0); snapshots aged at most one hour:")
    for item, km in rank_resources(records, 0, 0, "beds", now, timedelta(hours=1)):
        print(f"{item.facility_id}: {item.quantity} beds, {km:.2f} km, observed {item.observed_at.isoformat()}")

if __name__ == "__main__":
    main()
