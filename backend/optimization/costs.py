import math

from .distance import get_route_distance


# ============================================================
# VEHICLE CONFIGURATION
# ============================================================

# Default truck carrying capacity
VEHICLE_CAPACITY = 1000  # units


# ============================================================
# LOGISTICS COST CONFIGURATION
# ============================================================

# Transport cost per kilometre per truck trip
TRANSPORT_COST_PER_KM = 2.0

# Handling cost per truck trip
HANDLING_COST = 300

# Loading + unloading cost per truck trip
LOADING_UNLOADING_COST = 200


# ============================================================
# VEHICLE / TRIP CALCULATION
# ============================================================

def calculate_trip_details(quantity, vehicle_capacity=VEHICLE_CAPACITY):

    quantity = float(quantity)

    if quantity <= 0:
        return {
            "vehicle_capacity": vehicle_capacity,
            "trips_required": 0,
            "full_trips": 0,
            "last_trip_quantity": 0
        }

    trips_required = math.ceil(
        quantity / vehicle_capacity
    )

    full_trips = int(
        quantity // vehicle_capacity
    )

    last_trip_quantity = quantity % vehicle_capacity

    # If quantity is exactly divisible by capacity,
    # there is no separate partial trip.
    if last_trip_quantity == 0:
        last_trip_quantity = vehicle_capacity

    return {
        "vehicle_capacity": vehicle_capacity,
        "trips_required": trips_required,
        "full_trips": full_trips,
        "last_trip_quantity": round(
            last_trip_quantity,
            2
        )
    }


# ============================================================
# LIVE ROUTE COST BREAKDOWN
# ============================================================

def get_route_cost_breakdown(
    source,
    destination,
    quantity=1,
    vehicle_capacity=VEHICLE_CAPACITY
):

    # --------------------------------------------------------
    # LIVE ROUTE INFORMATION
    # --------------------------------------------------------

    route = get_route_distance(
        source,
        destination
    )

    distance_km = route[
        "distance_km"
    ]

    duration = route.get(
        "duration",
        "N/A"
    )

    toll_cost_per_trip = route.get(
        "toll_cost",
        0
    )


    # --------------------------------------------------------
    # TRIP CALCULATION
    # --------------------------------------------------------

    trip_details = calculate_trip_details(
        quantity,
        vehicle_capacity
    )

    trips_required = trip_details[
        "trips_required"
    ]


    # --------------------------------------------------------
    # TRANSPORT COST
    #
    # One truck trip travels the complete route.
    # --------------------------------------------------------

    transport_cost_per_trip = (
        distance_km
        * TRANSPORT_COST_PER_KM
    )

    total_transport_cost = (
        transport_cost_per_trip
        * trips_required
    )


    # --------------------------------------------------------
    # TOLL COST
    # --------------------------------------------------------

    total_toll_cost = (
        toll_cost_per_trip
        * trips_required
    )


    # --------------------------------------------------------
    # HANDLING COST
    # --------------------------------------------------------

    total_handling_cost = (
        HANDLING_COST
        * trips_required
    )


    # --------------------------------------------------------
    # LOADING / UNLOADING COST
    # --------------------------------------------------------

    total_loading_unloading_cost = (
        LOADING_UNLOADING_COST
        * trips_required
    )


    # --------------------------------------------------------
    # TOTAL ROUTE COST
    # --------------------------------------------------------

    total_route_cost = (

        total_transport_cost

        +

        total_toll_cost

        +

        total_handling_cost

        +

        total_loading_unloading_cost

    )


    # --------------------------------------------------------
    # RETURN
    # --------------------------------------------------------

    return {

        "distance_km":
            round(
                distance_km,
                2
            ),

        "duration":
            duration,

        "vehicle_capacity":
            vehicle_capacity,

        "trips_required":
            trips_required,

        "full_trips":
            trip_details[
                "full_trips"
            ],

        "last_trip_quantity":
            trip_details[
                "last_trip_quantity"
            ],

        # Cost for ONE truck trip
        "transport_cost_per_trip":
            round(
                transport_cost_per_trip,
                2
            ),

        "toll_cost_per_trip":
            round(
                toll_cost_per_trip,
                2
            ),

        "handling_cost_per_trip":
            HANDLING_COST,

        "loading_unloading_cost_per_trip":
            LOADING_UNLOADING_COST,

        # Total cost for required trips
        "transport_cost":
            round(
                total_transport_cost,
                2
            ),

        "toll_cost":
            round(
                total_toll_cost,
                2
            ),

        "handling_cost":
            round(
                total_handling_cost,
                2
            ),

        "loading_unloading_cost":
            round(
                total_loading_unloading_cost,
                2
            ),

        "total_route_cost":
            round(
                total_route_cost,
                2
            )
    }


# ============================================================
# TOTAL ROUTE COST
# ============================================================

def calculate_route_cost(
    source,
    destination,
    quantity=1,
    vehicle_capacity=VEHICLE_CAPACITY
):

    breakdown = get_route_cost_breakdown(
        source,
        destination,
        quantity,
        vehicle_capacity
    )

    return breakdown[
        "total_route_cost"
    ]


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    result = get_route_cost_breakdown(
        "Purulia, West Bengal, India",
        "Pune, Maharashtra, India",
        quantity=2500
    )

    print("\n===== VEHICLE / ROUTE TEST =====")

    print(
        "Distance:",
        result["distance_km"],
        "km"
    )

    print(
        "Vehicle Capacity:",
        result["vehicle_capacity"],
        "units"
    )

    print(
        "Quantity:",
        2500,
        "units"
    )

    print(
        "Trips Required:",
        result["trips_required"]
    )

    print(
        "Last Trip:",
        result["last_trip_quantity"],
        "units"
    )

    print(
        "Transport Cost:",
        "₹",
        result["transport_cost"]
    )

    print(
        "Toll Cost:",
        "₹",
        result["toll_cost"]
    )

    print(
        "Handling Cost:",
        "₹",
        result["handling_cost"]
    )

    print(
        "Loading/Unloading:",
        "₹",
        result["loading_unloading_cost"]
    )

    print(
        "Total Route Cost:",
        "₹",
        result["total_route_cost"]
    )