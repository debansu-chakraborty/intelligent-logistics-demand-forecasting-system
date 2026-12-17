def create_routes(extra_warehouses, shortage_warehouses):

    routes = []

    for source in extra_warehouses:
        for destination in shortage_warehouses:
            routes.append((source, destination))

    return routes