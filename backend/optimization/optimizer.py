from .solver import (
    calculate_extra_shortage,
    create_routes,
    optimize_transfer
)

# 🔥 Inventory Update Function (separate রাখতে হবে)
def update_inventory(warehouses, transfers):

    # Start with actual stock
    updated = {}

    for w in warehouses:
        name = w["name"]
        stock = w["stock"]

        updated[name] = stock

    # Apply transfers to actual inventory
    for (src, dest), qty in transfers.items():

        if qty > 0:

            # Source sends inventory
            updated[src] -= qty

            # Destination receives inventory
            updated[dest] += qty

    return updated

def run_optimizer(warehouses):

    # 🔥 list → dictionary convert
    warehouse_dict = {}

    for w in warehouses:
        warehouse_dict[w["name"]] = {
            "stock": w["stock"],
            "demand": w["demand"]
        }

    # 🔥 main logic
    extra_warehouses, shortage_warehouses = calculate_extra_shortage(warehouse_dict)

    routes = create_routes(
        extra_warehouses,
        shortage_warehouses
    )

    result = optimize_transfer(
        extra_warehouses,
        shortage_warehouses
    )

    return {
        "extra_warehouses": extra_warehouses,
        "shortage_warehouses": shortage_warehouses,
        "routes": routes,
        "optimization": result
    }


if __name__ == "__main__":

    from data import warehouses

    result = run_optimizer(warehouses)

    print("Extra Warehouses")
    print(result["extra_warehouses"])

    print()

    print("Shortage Warehouses")
    print(result["shortage_warehouses"])

    print()

    print("Possible Routes")
    for route in result["routes"]:
        print(route)

    print()

    print("=== TRANSFER PLAN ===")

    for (src, dest), qty in result["optimization"]["transfers"].items():
        if qty > 0:
            print(f"{src} → {dest} : {qty}")

    total_units = sum(result["optimization"]["transfers"].values())

    print("\nTotal Units Transferred:", total_units)
    print("Total Cost:", result["optimization"]["total_cost"])

    # 🔥 NEW FEATURE
    updated_inventory = update_inventory(
        warehouses,
        result["optimization"]["transfers"]
    )

    print("\n=== UPDATED INVENTORY ===")
    for city, stock in updated_inventory.items():
        print(f"{city} : {stock}")