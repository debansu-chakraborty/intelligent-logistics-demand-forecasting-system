from .routes import create_routes

from .costs import (
    calculate_route_cost,
    get_route_cost_breakdown,
    VEHICLE_CAPACITY
)

from pulp import *


# ============================================================
# SURPLUS & SHORTAGE CALCULATION
# ============================================================

def calculate_extra_shortage(warehouses):

    extra_warehouses = {}
    shortage_warehouses = {}

    for city, info in warehouses.items():

        stock = info["stock"]
        demand = info["demand"]

        extra = max(
            0,
            stock - demand
        )

        shortage = max(
            0,
            demand - stock
        )

        if extra > 0:
            extra_warehouses[city] = extra

        if shortage > 0:
            shortage_warehouses[city] = shortage

    return (
        extra_warehouses,
        shortage_warehouses
    )


# ============================================================
# OPTIMIZATION ENGINE
# ============================================================

def optimize_transfer(
    extra_warehouses,
    shortage_warehouses
):

    model = LpProblem(
        "Warehouse_Optimization",
        LpMinimize
    )

    # ========================================================
    # CREATE POSSIBLE ROUTES
    # ========================================================

    routes = create_routes(
        extra_warehouses,
        shortage_warehouses
    )

    # ========================================================
    # TRANSFER VARIABLES
    #
    # Quantity of inventory transferred
    # ========================================================

    transfer = LpVariable.dicts(
    "Transfer",
    routes,
    lowBound=0,
    cat="Continuous"
)
    # ========================================================
    # VEHICLE / TRIP VARIABLES
    #
    # Number of trucks required for each route
    # ========================================================

    trips = LpVariable.dicts(
    "Trips",
    routes,
    lowBound=0,
    cat="Integer"
)

    # ========================================================
    # UNMET DEMAND VARIABLES
    # ========================================================

    unmet_demand = LpVariable.dicts(
    "UnmetDemand",
    shortage_warehouses.keys(),
    lowBound=0,
    cat="Continuous"
)

    # ========================================================
    # ROUTE COST INFORMATION
    # ========================================================

    route_cost = {}

    route_information = {}

    for route in routes:

        source, destination = route

        # Cost of one full truck trip
        breakdown = get_route_cost_breakdown(
            source,
            destination,
            quantity=VEHICLE_CAPACITY,
            vehicle_capacity=VEHICLE_CAPACITY
        )

        route_information[route] = breakdown

        route_cost[route] = breakdown[
            "total_route_cost"
        ]

    # ========================================================
    # SHORTAGE PENALTY
    #
    # We make unmet demand very expensive so that the
    # optimizer tries to fulfill demand whenever supply exists.
    # ========================================================

    if route_cost:

        max_route_cost = max(
            route_cost.values()
        )

        shortage_penalty = max(
            max_route_cost * 1000,
            100000
        )

    else:

        shortage_penalty = 100000

    # ========================================================
    # OBJECTIVE FUNCTION
    #
    # Minimize:
    #
    # 1. Actual truck trip costs
    # 2. Penalty for unmet demand
    # ========================================================

    model += (

        lpSum(
            route_cost[route] * trips[route]
            for route in routes
        )

        +

        lpSum(
            shortage_penalty * unmet_demand[destination]
            for destination in shortage_warehouses
        )

    )

    # ========================================================
    # VEHICLE CAPACITY CONSTRAINT
    #
    # Example:
    #
    # Transfer = 2500
    # Capacity = 1000
    #
    # Trips must be at least 3.
    #
    # transfer <= capacity × trips
    # ========================================================

    for route in routes:

        model += (

            transfer[route]

            <=

            VEHICLE_CAPACITY
            *
            trips[route]

        )

    # ========================================================
    # SUPPLY CONSTRAINT
    # ========================================================

    for source in extra_warehouses:

        model += (

            lpSum(
                transfer[
                    (source, destination)
                ]

                for destination
                in shortage_warehouses
            )

            <=

            extra_warehouses[source]

        )

    # ========================================================
    # DEMAND CONSTRAINT
    #
    # Fulfilled demand + unmet demand = shortage
    # ========================================================

    for destination in shortage_warehouses:

        model += (

            lpSum(
                transfer[
                    (source, destination)
                ]

                for source
                in extra_warehouses
            )

            +

            unmet_demand[destination]

            ==

            shortage_warehouses[destination]

        )

    # ========================================================
    # SOLVE
    # ========================================================

    model.solve()

    solver_status = LpStatus[
        model.status
    ]

    # ========================================================
    # TRANSFERS
    # ========================================================

    transfers = {}

    for route in routes:

        quantity = value(
            transfer[route]
        )

        if quantity is None:
            quantity = 0

        if abs(quantity) < 0.000001:
            quantity = 0

        transfers[route] = round(
            quantity,
            2
        )

    # ========================================================
    # TRIP RESULTS
    # ========================================================

    trip_results = {}

    for route in routes:

        number_of_trips = value(
            trips[route]
        )

        if number_of_trips is None:
            number_of_trips = 0

        number_of_trips = int(
            round(number_of_trips)
        )

        trip_results[route] = number_of_trips

    # ========================================================
    # UNMET DEMAND
    # ========================================================

    unmet_result = {}

    for destination in shortage_warehouses:

        quantity = value(
            unmet_demand[destination]
        )

        if quantity is None:
            quantity = 0

        if abs(quantity) < 0.000001:
            quantity = 0

        unmet_result[destination] = round(
            quantity,
            2
        )

    # ========================================================
    # FULFILLED DEMAND
    # ========================================================

    fulfilled_demand = {}

    for destination in shortage_warehouses:

        shortage = shortage_warehouses[
            destination
        ]

        fulfilled = (
            shortage
            -
            unmet_result[destination]
        )

        fulfilled_demand[destination] = round(
            max(
                0,
                fulfilled
            ),
            2
        )

    # ========================================================
    # COST BREAKDOWN
    # ========================================================

    cost_breakdown = {

        "transport_cost": 0,

        "toll_cost": 0,

        "handling_cost": 0,

        "loading_unloading_cost": 0

    }

    # ========================================================
    # ROUTE DETAILS
    # ========================================================

    route_details = []

    for route, quantity in transfers.items():

        if quantity <= 0:
            continue

        source, destination = route

        # Actual number of trips selected by optimizer
        trips_required = trip_results[route]

        # Get live route information
        breakdown = get_route_cost_breakdown(
            source,
            destination,
            quantity=quantity,
            vehicle_capacity=VEHICLE_CAPACITY
        )

        # ====================================================
        # COST PER TRIP
        # ====================================================

        transport_cost_per_trip = breakdown[
            "transport_cost_per_trip"
        ]

        toll_cost_per_trip = breakdown[
            "toll_cost_per_trip"
        ]

        handling_cost_per_trip = breakdown[
            "handling_cost_per_trip"
        ]

        loading_unloading_cost_per_trip = breakdown[
            "loading_unloading_cost_per_trip"
        ]

        # ====================================================
        # ACTUAL TOTAL COST
        #
        # Use optimizer-selected trips.
        # ====================================================

        total_transport_cost = (
            transport_cost_per_trip
            *
            trips_required
        )

        total_toll_cost = (
            toll_cost_per_trip
            *
            trips_required
        )

        total_handling_cost = (
            handling_cost_per_trip
            *
            trips_required
        )

        total_loading_unloading_cost = (
            loading_unloading_cost_per_trip
            *
            trips_required
        )

        total_route_cost = (

            total_transport_cost

            +

            total_toll_cost

            +

            total_handling_cost

            +

            total_loading_unloading_cost

        )

        # ====================================================
        # COST PER UNIT
        # ====================================================

        if quantity > 0:

            total_cost_per_unit = (
                total_route_cost
                /
                quantity
            )

        else:

            total_cost_per_unit = 0

        # ====================================================
        # LAST TRIP QUANTITY
        # ====================================================

        if trips_required > 0:

            previous_trips_capacity = (
                (trips_required - 1)
                *
                VEHICLE_CAPACITY
            )

            last_trip_quantity = (
                quantity
                -
                previous_trips_capacity
            )

            # Safety
            if last_trip_quantity <= 0:

                last_trip_quantity = (
                    VEHICLE_CAPACITY
                )

        else:

            last_trip_quantity = 0

        # ====================================================
        # ROUTE DETAILS
        # ====================================================

        route_details.append({

            "source":
                source,

            "destination":
                destination,

            "quantity":
                quantity,

            "vehicle_capacity":
                VEHICLE_CAPACITY,

            "trips_required":
                trips_required,

            "full_trips":
                max(
                    0,
                    trips_required - 1
                ),

            "last_trip_quantity":
                round(
                    last_trip_quantity,
                    2
                ),

            "distance_km":
                breakdown[
                    "distance_km"
                ],

            "duration":
                breakdown[
                    "duration"
                ],

            # -------------------------------
            # PER TRIP COST
            # -------------------------------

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
                round(
                    handling_cost_per_trip,
                    2
                ),

            "loading_unloading_cost_per_trip":
                round(
                    loading_unloading_cost_per_trip,
                    2
                ),

            # -------------------------------
            # TOTAL COST
            # -------------------------------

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

            "total_cost_per_unit":
                round(
                    total_cost_per_unit,
                    2
                ),

            "total_route_cost":
                round(
                    total_route_cost,
                    2
                )

        })

        # ====================================================
        # OVERALL COST
        # ====================================================

        cost_breakdown[
            "transport_cost"
        ] += total_transport_cost

        cost_breakdown[
            "toll_cost"
        ] += total_toll_cost

        cost_breakdown[
            "handling_cost"
        ] += total_handling_cost

        cost_breakdown[
            "loading_unloading_cost"
        ] += total_loading_unloading_cost

    # ========================================================
    # ROUND COSTS
    # ========================================================

    for key in cost_breakdown:

        cost_breakdown[key] = round(
            cost_breakdown[key],
            2
        )

    # ========================================================
    # TOTAL COST
    # ========================================================

    total_cost = round(
        sum(
            cost_breakdown.values()
        ),
        2
    )

    # ========================================================
    # TOTAL UNITS
    # ========================================================

    total_units_transferred = round(
        sum(
            transfers.values()
        ),
        2
    )

    # ========================================================
    # DEMAND SUMMARY
    # ========================================================

    total_shortage = round(
        sum(
            shortage_warehouses.values()
        ),
        2
    )

    total_unmet_demand = round(
        sum(
            unmet_result.values()
        ),
        2
    )

    total_fulfilled = round(
        total_shortage
        -
        total_unmet_demand,
        2
    )

    # ========================================================
    # DEMAND COVERAGE
    # ========================================================

    if total_shortage > 0:

        demand_coverage_percentage = round(

            (
                total_fulfilled
                /
                total_shortage
            )
            *
            100,

            2
        )

    else:

        demand_coverage_percentage = 100

    # ========================================================
    # TOTAL TRIPS
    # ========================================================

    total_trips = sum(
        trip_results.values()
    )

    # ========================================================
    # DECISION ENGINE
    # ========================================================

    decision_type = ""

    decision_reason = ""

    selected_routes = [

        route

        for route, quantity
        in transfers.items()

        if quantity > 0

    ]

    # ========================================================
    # NO SHORTAGE
    # ========================================================

    if not shortage_warehouses:

        decision_type = (
            "NO_TRANSFER_REQUIRED"
        )

        decision_reason = (

            "All warehouses already have "
            "sufficient inventory to satisfy "
            "their current demand. No "
            "redistribution is required."

        )

    # ========================================================
    # NO SURPLUS
    # ========================================================

    elif not extra_warehouses:

        decision_type = (
            "NO_SURPLUS_AVAILABLE"
        )

        decision_reason = (

            "Warehouse demand exceeds available "
            "inventory, but no warehouse currently "
            "has surplus stock available for "
            "redistribution."

        )

    # ========================================================
    # OPTIMIZATION DECISION
    # ========================================================

    else:

        total_surplus = round(
            sum(
                extra_warehouses.values()
            ),
            2
        )

        # ----------------------------------------------------
        # LIMITED SUPPLY
        # ----------------------------------------------------

        if total_surplus < total_shortage:

            decision_type = (
                "LIMITED_SUPPLY_ALLOCATION"
            )

            decision_reason = (

                f"Available surplus is only "
                f"{total_surplus:g} units, while "
                f"total shortage is "
                f"{total_shortage:g} units. "
                f"The optimizer allocated the "
                f"available inventory using the "
                f"lowest-cost feasible routes. "
                f"{total_fulfilled:g} units were "
                f"fulfilled and "
                f"{total_unmet_demand:g} units "
                f"remain unmet."

            )

        # ----------------------------------------------------
        # FULL DEMAND
        # ----------------------------------------------------

        else:

            decision_type = (
                "FULL_DEMAND_OPTIMIZATION"
            )

            decision_reason = (

                f"Available surplus of "
                f"{total_surplus:g} units is "
                f"sufficient to cover the total "
                f"shortage of "
                f"{total_shortage:g} units. "
                f"The optimizer selected the "
                f"lowest-cost feasible allocation."

            )

        # ====================================================
        # SELECTED ROUTE EXPLANATION
        # ====================================================

        if selected_routes:

            route_text = []

            for route in selected_routes:

                source, destination = route

                quantity = transfers[route]

                details = next(

                    item

                    for item
                    in route_details

                    if (
                        item["source"] == source
                        and
                        item["destination"] == destination
                    )

                )

                route_text.append(

                    f"{source} → {destination}: "
                    f"{quantity:g} units, "
                    f"{details['distance_km']:.2f} km, "
                    f"{details['trips_required']} "
                    f"trip(s), "
                    f"total cost "
                    f"₹{details['total_route_cost']:,.2f}"

                )

            decision_reason += (

                " Selected allocation: "
                +
                "; ".join(
                    route_text
                )
                +
                "."

            )

    # ========================================================
    # ALLOCATION SUMMARY
    # ========================================================

    allocation_summary = []

    for destination in shortage_warehouses:

        fulfilled = fulfilled_demand[
            destination
        ]

        remaining = unmet_result[
            destination
        ]

        if remaining <= 0:

            allocation_summary.append({

                "warehouse":
                    destination,

                "status":
                    "DEMAND_COVERED",

                "fulfilled":
                    fulfilled,

                "remaining_shortage":
                    0

            })

        else:

            allocation_summary.append({

                "warehouse":
                    destination,

                "status":
                    "SHORTAGE_REMAINING",

                "fulfilled":
                    fulfilled,

                "remaining_shortage":
                    remaining

            })

    # ========================================================
    # FINAL RESULT
    # ========================================================

    return {

        "status":
            solver_status,

        "total_cost":
            total_cost,

        "transfers":
            transfers,

        "cost_breakdown":
            cost_breakdown,

        "route_details":
            route_details,

        "fulfilled_demand":
            fulfilled_demand,

        "unmet_demand":
            unmet_result,

        "total_units_transferred":
            total_units_transferred,

        "total_trips":
            total_trips,

        "vehicle_capacity":
            VEHICLE_CAPACITY,

        "total_shortage":
            total_shortage,

        "total_fulfilled":
            total_fulfilled,

        "total_unmet_demand":
            total_unmet_demand,

        "demand_coverage_percentage":
            demand_coverage_percentage,

        "decision_type":
            decision_type,

        "decision_reason":
            decision_reason,

        "allocation_summary":
            allocation_summary
    }