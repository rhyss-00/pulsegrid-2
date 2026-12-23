"""Geographic ranking for simulated resource snapshots, not navigation."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import asin, cos, isfinite, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0088

def coordinates(lat, lon):
    for value, limit in ((lat, 90), (lon, 180)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("coordinates must be numbers")
        if not isfinite(value) or not -limit <= value <= limit:
            raise ValueError("coordinate out of range")
    return float(lat), float(lon)

def distance_km(lat1, lon1, lat2, lon2):
    """Spherical straight-line distance; not travel time or road distance."""
    lat1, lon1 = coordinates(lat1, lon1)
    lat2, lon2 = coordinates(lat2, lon2)
    a, b = radians(lat1), radians(lat2)
    dlat, dlon = b - a, radians(lon2 - lon1)
    h = sin(dlat / 2) ** 2 + cos(a) * cos(b) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(min(1.0, max(0.0, h))))

def aware(value):
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None

@dataclass(frozen=True)
class Snapshot:
    facility_id: str
    latitude: float
    longitude: float
    resource: str
    quantity: int
    observed_at: datetime

    def __post_init__(self):
        if not isinstance(self.facility_id, str) or not self.facility_id.strip():
            raise ValueError("facility_id required")
        if not isinstance(self.resource, str) or not self.resource.strip():
            raise ValueError("resource required")
        coordinates(self.latitude, self.longitude)
        if type(self.quantity) is not int or self.quantity < 0:
            raise ValueError("quantity must be a nonnegative integer")
        if not aware(self.observed_at):
            raise ValueError("observed_at must have a timezone")

def rank_resources(snapshots, lat, lon, resource, as_of, max_age):
    """Rank each facility's latest eligible snapshot, then filter freshness."""
    coordinates(lat, lon)
    if not isinstance(resource, str) or not resource.strip():
        raise ValueError("resource required")
    if not aware(as_of) or not isinstance(max_age, timedelta) or max_age < timedelta(0):
        raise ValueError("timezone-aware as_of and nonnegative max_age required")
    latest, seen = {}, {}
    for item in snapshots:
        if not isinstance(item, Snapshot):
            raise ValueError("expected Snapshot")
        if item.resource != resource or item.observed_at > as_of:
            continue
        key = (item.facility_id, item.observed_at)
        if key in seen and seen[key] != item:
            raise ValueError("conflicting snapshots at the same time")
        seen[key] = item
        previous = latest.get(item.facility_id)
        if previous is None or item.observed_at > previous.observed_at:
            latest[item.facility_id] = item
    result = []
    for item in latest.values():
        if item.quantity > 0 and as_of - item.observed_at <= max_age:
            result.append((item, distance_km(lat, lon, item.latitude, item.longitude)))
    return sorted(result, key=lambda pair: (pair[1], pair[0].facility_id))
