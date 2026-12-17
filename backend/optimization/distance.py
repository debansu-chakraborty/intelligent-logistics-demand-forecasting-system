import os
import requests

from functools import lru_cache
from dotenv import load_dotenv


# ==========================================
# LOAD ENVIRONMENT
# ==========================================

load_dotenv()


GOOGLE_MAPS_API_KEY = os.getenv(
    "GOOGLE_MAPS_API_KEY"
)


ROUTES_API_URL = (
    "https://routes.googleapis.com/"
    "directions/v2:computeRoutes"
)


# ==========================================
# LIVE ROUTE DATA
# ==========================================

@lru_cache(maxsize=500)
def get_route_distance(source, destination):

    if not GOOGLE_MAPS_API_KEY:
        raise RuntimeError(
            "GOOGLE_MAPS_API_KEY is not configured in .env"
        )

    headers = {
        "Content-Type": "application/json",

        "X-Goog-Api-Key":
            GOOGLE_MAPS_API_KEY,

        "X-Goog-FieldMask": (
            "routes.distanceMeters,"
            "routes.duration,"
            "routes.travelAdvisory.tollInfo"
        )
    }


    payload = {

        "origin": {
            "address": source
        },

        "destination": {
            "address": destination
        },

        "travelMode": "DRIVE",

        "routingPreference": "TRAFFIC_AWARE",

        "computeAlternativeRoutes": False,

        "extraComputations": [
            "TOLLS"
        ],

        "routeModifiers": {

            "avoidTolls": False,

            "avoidHighways": False,

            "avoidFerries": False,

            "vehicleInfo": {
                "emissionType": "DIESEL"
            },

            "tollPasses": [
                "IN_FASTAG"
            ]
        },

        "languageCode": "en-IN",

        "units": "METRIC"
    }


    response = requests.post(
        ROUTES_API_URL,
        headers=headers,
        json=payload,
        timeout=30
    )


    if response.status_code != 200:

        raise RuntimeError(
            f"Google Routes API Error "
            f"{response.status_code}: "
            f"{response.text}"
        )


    data = response.json()


    routes = data.get(
        "routes",
        []
    )


    if not routes:

        raise RuntimeError(
            f"No route found between "
            f"{source} and {destination}"
        )


    route = routes[0]


    # ==========================================
    # DISTANCE
    # ==========================================

    distance_meters = route.get(
        "distanceMeters",
        0
    )


    distance_km = (
        distance_meters / 1000
    )


    # ==========================================
    # DURATION
    # ==========================================

    duration = route.get(
        "duration",
        "N/A"
    )


    # ==========================================
    # TOLL
    # ==========================================

    toll_cost = 0


    toll_info = (
        route
        .get("travelAdvisory", {})
        .get("tollInfo", {})
    )


    estimated_prices = toll_info.get(
        "estimatedPrice",
        []
    )


    if estimated_prices:

        # India route should normally
        # return INR for supported tolls.

        price = estimated_prices[0]

        units = float(
            price.get("units", 0)
        )

        nanos = float(
            price.get("nanos", 0)
        )

        toll_cost = (
            units +
            nanos / 1_000_000_000
        )


    # ==========================================
    # RESULT
    # ==========================================

    return {

        "source": source,

        "destination": destination,

        "distance_km":
            round(distance_km, 2),

        "distance_meters":
            distance_meters,

        "duration":
            duration,

        "toll_cost":
            round(toll_cost, 2)
    }


# ==========================================
# TEST
# ==========================================

if __name__ == "__main__":

    result = get_route_distance(
        "Purulia, West Bengal, India",
        "Pune, Maharashtra, India"
    )


    print(
        "\n===== LIVE ROUTE RESULT ====="
    )


    print(
        "Route:",
        result["source"],
        "→",
        result["destination"]
    )


    print(
        "Distance:",
        result["distance_km"],
        "km"
    )


    print(
        "Duration:",
        result["duration"]
    )


    print(
        "Estimated Toll:",
        "₹",
        result["toll_cost"]
    )