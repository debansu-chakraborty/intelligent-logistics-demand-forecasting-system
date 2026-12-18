"""Central place for all cost / vehicle settings (Table 3.5 of the report).
Change a number here and the whole system uses it."""

VEHICLE_CAPACITY = 1000          # units per truck trip (Q)
COST_PER_KM = 2.0                # Rs per km per trip (r)
HANDLING_COST_PER_TRIP = 300.0   # Rs per trip
LOADING_UNLOADING_PER_TRIP = 200.0  # Rs per trip

# Used only when the Google Routes API is not available (no key / no internet).
ROAD_FACTOR = 1.22               # road distance ~ straight line x this factor
AVG_SPEED_KMPH = 40.0            # used to estimate travel time offline
