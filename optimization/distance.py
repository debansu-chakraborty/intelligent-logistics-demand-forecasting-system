"""Road distance / duration / toll between two places.

1. If GOOGLE_ROUTES_API_KEY is set, the live Google Routes API v2 is used.
2. Otherwise (or if Google fails) an offline estimate is used, based on the
   built-in city coordinates (or lat/lon sent by the user).
The result says which source was used ("google" or "estimate")."""
import math
import os

import requests
from dotenv import load_dotenv
from functools import lru_cache

from .config import AVG_SPEED_KMPH, ROAD_FACTOR
from .locations import lookup

load_dotenv()


class RouteError(Exception):
    """Raised when a route cannot be computed at all."""


def _haversine_km(a, b):
    r = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(h))


def _fmt_duration(seconds: int) -> str:
    h, rem = divmod(int(seconds), 3600)
    m = rem // 60
    return f"{h}h {m}m" if h > 0 else f"{m}m"


def _google_route(origin: str, destination: str):
    api_key = os.getenv("GOOGLE_ROUTES_API_KEY")
    if not api_key:
        return None
    url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,"
                            "routes.travelAdvisory.tollInfo",
    }
    payload = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
        "extraComputations": ["TOLLS"],
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        route = resp.json()["routes"][0]
        distance_km = round(route["distanceMeters"] / 1000.0, 2)
        duration_sec = int(route["duration"].rstrip("s"))
        toll = 0.0
        info = route.get("travelAdvisory", {}).get("tollInfo", {})
        if info.get("estimatedPrice"):
            p = info["estimatedPrice"][0]
            toll = float(p.get("units", 0)) + float(p.get("nanos", 0)) / 1e9
        return {"distance_km": distance_km,
                "duration_text": _fmt_duration(duration_sec),
                "duration_seconds": duration_sec,
                "toll_cost": round(toll, 2), "source": "google"}
    except Exception:
        return None  # fall back to the offline estimate


@lru_cache(maxsize=500)
def get_route_info(origin: str, destination: str,
                   origin_coord=None, dest_coord=None):
    """origin_coord / dest_coord are optional (lat, lon) tuples."""
    g = _google_route(origin, destination)
    if g:
        return g
    a = origin_coord or lookup(origin)
    b = dest_coord or lookup(destination)
    if not a or not b:
        missing = origin if not a else destination
        raise RouteError(
            f"Cannot find the location '{missing}'. Use a known city name, "
            f"set a Google API key, or enter its latitude/longitude.")
    km = round(_haversine_km(a, b) * ROAD_FACTOR, 2)
    secs = int(km / AVG_SPEED_KMPH * 3600)
    return {"distance_km": km, "duration_text": _fmt_duration(secs),
            "duration_seconds": secs, "toll_cost": 0.0, "source": "estimate"}
