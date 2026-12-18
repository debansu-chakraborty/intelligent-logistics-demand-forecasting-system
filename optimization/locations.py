"""Built-in coordinates (lat, lon) of cities, used for the OFFLINE distance
estimate when no Google API key is set. Add your own cities here, or send
lat/lon directly from the dashboard."""

CITY_COORDS = {
    "kolkata": (22.5726, 88.3639), "howrah": (22.5958, 88.2636),
    "purulia": (23.3322, 86.3616), "manbazar": (23.0589, 86.6572),
    "durgapur": (23.5204, 87.3119), "asansol": (23.6739, 86.9524),
    "bankura": (23.2324, 87.0746), "siliguri": (26.7271, 88.3953),
    "burdwan": (23.2324, 87.8615), "bardhaman": (23.2324, 87.8615),
    "kharagpur": (22.3460, 87.2320), "midnapore": (22.4257, 87.3199),
    "haldia": (22.0667, 88.0698), "malda": (25.0108, 88.1411),
    "berhampore": (24.1000, 88.2500), "jalpaiguri": (26.5167, 88.7333),
    "darjeeling": (27.0360, 88.2627), "cooch behar": (26.3452, 89.4482),
    "barasat": (22.7230, 88.4800), "ranchi": (23.3441, 85.3096),
    "jamshedpur": (22.8046, 86.2029), "dhanbad": (23.7957, 86.4304),
    "bhubaneswar": (20.2961, 85.8245), "patna": (25.5941, 85.1376),
    "delhi": (28.6139, 77.2090), "mumbai": (19.0760, 72.8777),
    "bengaluru": (12.9716, 77.5946), "bangalore": (12.9716, 77.5946),
    "chennai": (13.0827, 80.2707), "hyderabad": (17.3850, 78.4867),
    "pune": (18.5204, 73.8567), "ahmedabad": (23.0225, 72.5714),
    "jaipur": (26.9124, 75.7873), "lucknow": (26.8467, 80.9462),
}


def lookup(name: str):
    return CITY_COORDS.get(name.strip().lower())
