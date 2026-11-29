"""Lightweight Bengaluru geographic feasibility and travel estimation helpers."""

import math

BENGALURU_LOCALITY_COORDS: dict[str, tuple[float, float]] = {
    "bengaluru": (12.9716, 77.5946),
    "central bengaluru": (12.9716, 77.5946),
    "mg road": (12.9756, 77.6066),
    "cubbon park": (12.9764, 77.5929),
    "indiranagar": (12.9784, 77.6408),
    "koramangala": (12.9352, 77.6245),
    "jayanagar": (12.9299, 77.5824),
    "basavanagudi": (12.9406, 77.5738),
    "malleswaram": (13.0055, 77.5692),
    "sadashivanagar": (13.0068, 77.5813),
    "whitefield": (12.9698, 77.7500),
    "hsr layout": (12.9121, 77.6446),
    "electronic city": (12.8452, 77.6602),
    "yelahanka": (13.1007, 77.5963),
    "hebbal": (13.0354, 77.5988),
    "jakkur": (13.0785, 77.6080),
}


def resolve_locality_coords(locality: str | None, city: str) -> tuple[float, float] | None:
    """Resolve approximate centroid coordinates for known Bengaluru localities."""
    if locality:
        key = locality.strip().lower()
        if key in BENGALURU_LOCALITY_COORDS:
            return BENGALURU_LOCALITY_COORDS[key]
    city_key = city.strip().lower()
    if city_key in {"bengaluru", "bangalore"}:
        return BENGALURU_LOCALITY_COORDS["bengaluru"]
    return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute approximate straight-line Haversine distance in km (not road distance)."""
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def estimate_conservative_travel_minutes(
    distance_km: float | None,
    transport_modes: list[str],
    fallback_minutes: int | None,
) -> int | None:
    """Estimate conservative one-way travel time in minutes (never presented as live traffic)."""
    if distance_km is None:
        return fallback_minutes
    # Conservative Bengaluru speed assumptions (km/h)
    if "WALK" in transport_modes and distance_km <= 3.0:
        speed_kmh = 4.5
    elif "METRO" in transport_modes:
        speed_kmh = 26.0
    elif "BIKE" in transport_modes or "CAR" in transport_modes or "AUTO_CAB" in transport_modes:
        speed_kmh = 20.0
    else:
        speed_kmh = 18.0
    est = max(10, math.ceil((distance_km / speed_kmh) * 60) + 10)
    if fallback_minutes is not None:
        return max(est, fallback_minutes)
    return est
