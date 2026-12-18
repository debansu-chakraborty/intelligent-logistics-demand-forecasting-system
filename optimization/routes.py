def generate_routes(surplus: dict, shortage: dict):
    """All directed (source, destination) pairs: surplus -> shortage."""
    return [(i, j) for i in surplus for j in shortage]
