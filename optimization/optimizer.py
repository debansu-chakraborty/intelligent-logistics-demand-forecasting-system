"""Glue: API payload -> solver -> JSON-friendly result with updated stock."""
from .solver import optimize_transfer


def update_inventory(stock: dict, demand: dict, transfers: dict):
    """Apply transfers. Returns physical stock after transfer and net balance
    after also serving this period's demand."""
    physical = dict(stock)
    for (src, dst), qty in transfers.items():
        physical[src] -= qty
        physical[dst] += qty
    return {w: {"post_transfer_stock": round(physical[w], 2),
                "demand": demand[w],
                "net_after_demand": round(physical[w] - demand[w], 2),
                "status": "Demand Covered" if physical[w] >= demand[w]
                          else "Demand Not Fully Covered"}
            for w in physical}


def run_optimization(warehouses: list):
    """warehouses: list of dicts {name, stock, demand, lat?, lon?}"""
    stock = {w["name"]: float(w["stock"]) for w in warehouses}
    demand = {w["name"]: float(w["demand"]) for w in warehouses}
    coords = {w["name"]: (w["lat"], w["lon"]) for w in warehouses
              if w.get("lat") is not None and w.get("lon") is not None}
    result = optimize_transfer(stock, demand, coords)
    result["transfers"] = {f"{s}->{d}": q for (s, d), q in result["transfers"].items()}
    # rebuild tuple-keyed dict for update_inventory
    tf = {tuple(k.split("->")): q for k, q in result["transfers"].items()}
    result["updated_inventory"] = update_inventory(stock, demand, tf)
    return result
