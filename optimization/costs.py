"""Trip count and itemised rupee cost (Equation 8 of the report)."""
import math

from .config import (COST_PER_KM, HANDLING_COST_PER_TRIP,
                     LOADING_UNLOADING_PER_TRIP, VEHICLE_CAPACITY)
from .distance import get_route_info


def calculate_trips(quantity: float, capacity: int = VEHICLE_CAPACITY) -> int:
    return math.ceil(quantity / capacity) if quantity > 0 else 0


def calculate_route_cost(distance_km, toll, trips):
    return trips * (COST_PER_KM * distance_km + toll
                    + HANDLING_COST_PER_TRIP + LOADING_UNLOADING_PER_TRIP)


def get_route_cost_breakdown(source, destination, quantity,
                             coords=None, capacity=VEHICLE_CAPACITY):
    coords = coords or {}
    info = get_route_info(source, destination,
                          coords.get(source), coords.get(destination))
    trips = calculate_trips(quantity, capacity)
    km, toll = info["distance_km"], info["toll_cost"]
    transport = trips * COST_PER_KM * km
    toll_total = trips * toll
    handling = trips * HANDLING_COST_PER_TRIP
    loading = trips * LOADING_UNLOADING_PER_TRIP

    remaining, loads = quantity, []
    for t in range(trips):
        load = min(capacity, remaining)
        loads.append({"trip": t + 1, "load_units": round(load, 2),
                      "utilization_pct": round(load / capacity * 100, 1)})
        remaining -= load
    return {
        "source": source, "destination": destination,
        "quantity": round(quantity, 2),
        "distance_km": km, "duration": info["duration_text"],
        "route_source": info["source"],
        "trips_required": trips, "trip_loads": loads,
        "capacity_utilization_pct":
            round(quantity / (trips * capacity) * 100, 1) if trips else 0.0,
        "transport_cost": round(transport, 2), "toll_cost": round(toll_total, 2),
        "handling_cost": round(handling, 2),
        "loading_unloading_cost": round(loading, 2),
        "total_cost": round(transport + toll_total + handling + loading, 2),
    }
