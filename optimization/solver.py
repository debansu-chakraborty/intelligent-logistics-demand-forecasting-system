"""MILP inventory redistribution (Equations 1-7 of the report) using PuLP/CBC."""
from pulp import LpMinimize, LpProblem, LpVariable, lpSum, value, PULP_CBC_CMD, LpStatus

from .config import VEHICLE_CAPACITY
from .costs import get_route_cost_breakdown
from .routes import generate_routes


def calculate_extra_shortage(stock: dict, demand: dict):
    """Eq (1) and (2): surplus s_i and shortage d_j per warehouse."""
    surplus, shortage = {}, {}
    for w in stock:
        diff = stock[w] - demand[w]
        if diff > 0:
            surplus[w] = diff
        elif diff < 0:
            shortage[w] = -diff
    return surplus, shortage


def _empty(decision, reason, surplus, shortage):
    total_short = sum(shortage.values())
    return {
        "status": "Optimal", "transfers": {}, "total_cost": 0.0,
        "cost_breakdown": {"transport_cost": 0.0, "toll_cost": 0.0,
                           "handling_cost": 0.0, "loading_unloading_cost": 0.0},
        "route_details": [], "decision_type": decision, "decision_reason": reason,
        "allocation_summary": [],
        "fulfilled_demand": {k: 0 for k in shortage},
        "unmet_demand": dict(shortage),
        "demand_coverage_percentage": 100.0 if total_short == 0 else 0.0,
    }


def optimize_transfer(stock: dict, demand: dict, coords=None):
    surplus, shortage = calculate_extra_shortage(stock, demand)

    if not shortage:
        r = _empty("NO_TRANSFER_REQUIRED",
                   "Every warehouse already has enough stock for its demand.",
                   surplus, shortage)
        return {**r, "surplus_warehouses": surplus, "shortage_warehouses": shortage}
    if not surplus:
        r = _empty("NO_SURPLUS_AVAILABLE",
                   f"Shortage of {sum(shortage.values()):g} units exists, but no "
                   f"warehouse has surplus stock.", surplus, shortage)
        return {**r, "surplus_warehouses": surplus, "shortage_warehouses": shortage}

    routes = generate_routes(surplus, shortage)
    route_cost = {r: get_route_cost_breakdown(r[0], r[1], VEHICLE_CAPACITY, coords)
                  ["total_cost"] for r in routes}
    big_m = max(1000 * max(route_cost.values()), 100000)

    model = LpProblem("Inventory_Redistribution", LpMinimize)
    x = LpVariable.dicts("Transfer", routes, lowBound=0, cat="Continuous")
    n = LpVariable.dicts("Trips", routes, lowBound=0, cat="Integer")
    u = LpVariable.dicts("Unmet", list(shortage), lowBound=0, cat="Continuous")

    model += lpSum(route_cost[r] * n[r] for r in routes) + big_m * lpSum(u.values())
    for r in routes:                                   # (4) capacity coupling
        model += x[r] <= VEHICLE_CAPACITY * n[r]
    for i in surplus:                                  # (5) supply limit
        model += lpSum(x[(i, j)] for j in shortage) <= surplus[i]
    for j in shortage:                                 # (6) demand balance
        model += lpSum(x[(i, j)] for i in surplus) + u[j] == shortage[j]
    model.solve(PULP_CBC_CMD(msg=0))
    status = LpStatus[model.status]

    transfers, details, summary = {}, [], []
    totals = {"transport_cost": 0.0, "toll_cost": 0.0,
              "handling_cost": 0.0, "loading_unloading_cost": 0.0}
    total_cost = 0.0
    for r in routes:
        qty = round(value(x[r]) or 0.0, 2)
        if qty <= 0.0001:
            continue
        transfers[r] = qty
        d = get_route_cost_breakdown(r[0], r[1], qty, coords)
        details.append(d)
        total_cost += d["total_cost"]
        for k in totals:
            totals[k] += d[k]
        summary.append(f"{r[0]} -> {r[1]}: {qty:g} units, {d['distance_km']} km, "
                       f"{d['trips_required']} trip(s), total cost Rs. {d['total_cost']}")

    unmet = {j: round(value(u[j]) or 0.0, 2) for j in shortage}
    fulfilled = {j: round(shortage[j] - unmet[j], 2) for j in shortage}
    total_short = sum(shortage.values())
    coverage = round(sum(fulfilled.values()) / total_short * 100, 1)

    if sum(unmet.values()) > 0.0001:
        dtype = "LIMITED_SUPPLY_ALLOCATION"
        reason = (f"Total surplus ({sum(surplus.values()):g}) is less than total "
                  f"shortage ({total_short:g}). Available stock was sent along the "
                  f"cheapest routes; the rest is unmet demand.")
    else:
        dtype = "FULL_DEMAND_OPTIMIZATION"
        reason = (f"Available surplus of {sum(surplus.values()):g} units covers the "
                  f"total shortage of {total_short:g} units at minimum cost.")
    return {
        "status": "Optimal" if status == "Optimal" else status,
        "transfers": transfers, "total_cost": round(total_cost, 2),
        "cost_breakdown": {k: round(v, 2) for k, v in totals.items()},
        "route_details": details, "decision_type": dtype, "decision_reason": reason,
        "allocation_summary": summary, "fulfilled_demand": fulfilled,
        "unmet_demand": unmet, "demand_coverage_percentage": coverage,
        "surplus_warehouses": surplus, "shortage_warehouses": shortage,
    }
