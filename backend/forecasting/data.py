from datetime import date
from collections import defaultdict


# ============================================================
# HISTORICAL DEMAND DATA
# ============================================================

# NOTE:
# This is temporary sample data.
# Replace it with the actual team dataset later.

HISTORICAL_DEMAND = [

    {
        "date": date(2026, 8, 1),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 120
    },

    {
        "date": date(2026, 8, 2),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 135
    },

    {
        "date": date(2026, 8, 3),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 128
    },

    {
        "date": date(2026, 8, 4),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 150
    },

    {
        "date": date(2026, 8, 5),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 142
    },

    {
        "date": date(2026, 8, 6),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 160
    },

    {
        "date": date(2026, 8, 7),
        "warehouse": "Kolkata",
        "product": "General",
        "demand": 155
    }

]


# ============================================================
# VALIDATE SINGLE RECORD
# ============================================================

def validate_record(record):

    required_fields = [
        "date",
        "warehouse",
        "product",
        "demand"
    ]

    for field in required_fields:

        if field not in record:

            raise ValueError(
                f"Missing required field: {field}"
            )

    # --------------------------------------------------------
    # Date validation
    # --------------------------------------------------------

    if not isinstance(
        record["date"],
        date
    ):

        raise ValueError(
            "Date must be a datetime.date object."
        )

    # --------------------------------------------------------
    # Warehouse validation
    # --------------------------------------------------------

    if (
        not isinstance(
            record["warehouse"],
            str
        )
        or
        not record["warehouse"].strip()
    ):

        raise ValueError(
            "Warehouse must be a non-empty string."
        )

    # --------------------------------------------------------
    # Product validation
    # --------------------------------------------------------

    if (
        not isinstance(
            record["product"],
            str
        )
        or
        not record["product"].strip()
    ):

        raise ValueError(
            "Product must be a non-empty string."
        )

    # --------------------------------------------------------
    # Demand validation
    # --------------------------------------------------------

    demand = record["demand"]

    if not isinstance(
        demand,
        (int, float)
    ):

        raise ValueError(
            "Demand must be numeric."
        )

    if demand < 0:

        raise ValueError(
            "Demand cannot be negative."
        )

    return True


# ============================================================
# VALIDATE COMPLETE DATASET
# ============================================================

def validate_dataset(data):

    if not data:

        raise ValueError(
            "Historical demand dataset is empty."
        )

    valid_records = []

    for index, record in enumerate(data):

        try:

            validate_record(record)

            valid_records.append(record)

        except ValueError as error:

            raise ValueError(
                f"Invalid record at index "
                f"{index}: {error}"
            )

    return valid_records


# ============================================================
# REMOVE DUPLICATES
# ============================================================

def remove_duplicates(data):

    seen = set()

    cleaned_data = []

    for record in data:

        key = (
            record["date"],
            record["warehouse"].strip().lower(),
            record["product"].strip().lower()
        )

        if key in seen:

            continue

        seen.add(key)

        cleaned_data.append(record)

    return cleaned_data


# ============================================================
# NORMALIZE RECORDS
# ============================================================

def normalize_records(data):

    normalized = []

    for record in data:

        normalized.append({

            "date":
                record["date"],

            "warehouse":
                record["warehouse"]
                .strip()
                .title(),

            "product":
                record["product"]
                .strip()
                .title(),

            "demand":
                float(
                    record["demand"]
                )

        })

    return normalized


# ============================================================
# SORT RECORDS
# ============================================================

def sort_records(data):

    return sorted(
        data,
        key=lambda x: (
            x["warehouse"],
            x["product"],
            x["date"]
        )
    )


# ============================================================
# CHECK DUPLICATE TIME-SERIES DATES
# ============================================================

def find_duplicate_dates(data):

    grouped = defaultdict(list)

    for record in data:

        key = (
            record["warehouse"],
            record["product"],
            record["date"]
        )

        grouped[key].append(record)

    duplicates = {

        key: records

        for key, records
        in grouped.items()

        if len(records) > 1
    }

    return duplicates


# ============================================================
# COMPLETE PREPROCESSING PIPELINE
# ============================================================

def preprocess_demand_data(data):

    # --------------------------------------------------------
    # 1. Validate
    # --------------------------------------------------------

    validated = validate_dataset(
        data
    )

    # --------------------------------------------------------
    # 2. Normalize
    # --------------------------------------------------------

    normalized = normalize_records(
        validated
    )

    # --------------------------------------------------------
    # 3. Remove duplicates
    # --------------------------------------------------------

    cleaned = remove_duplicates(
        normalized
    )

    # --------------------------------------------------------
    # 4. Sort
    # --------------------------------------------------------

    cleaned = sort_records(
        cleaned
    )

    # --------------------------------------------------------
    # 5. Final validation
    # --------------------------------------------------------

    validate_dataset(
        cleaned
    )

    return cleaned


# ============================================================
# DATA SUMMARY
# ============================================================

def get_data_summary(data):

    cleaned_data = preprocess_demand_data(
        data
    )

    warehouses = sorted(
        set(
            record["warehouse"]
            for record in cleaned_data
        )
    )

    products = sorted(
        set(
            record["product"]
            for record in cleaned_data
        )
    )

    dates = [
        record["date"]
        for record in cleaned_data
    ]

    total_demand = sum(
        record["demand"]
        for record in cleaned_data
    )

    return {

        "total_records":
            len(cleaned_data),

        "warehouses":
            warehouses,

        "products":
            products,

        "start_date":
            min(dates),

        "end_date":
            max(dates),

        "total_demand":
            round(
                total_demand,
                2
            )
    }


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    processed_data = preprocess_demand_data(
        HISTORICAL_DEMAND
    )

    summary = get_data_summary(
        HISTORICAL_DEMAND
    )

    print(
        "\n===== DEMAND DATA VALIDATION ====="
    )

    print(
        "Status: VALID"
    )

    print(
        "Total Records:",
        summary["total_records"]
    )

    print(
        "Warehouses:",
        summary["warehouses"]
    )

    print(
        "Products:",
        summary["products"]
    )

    print(
        "Start Date:",
        summary["start_date"]
    )

    print(
        "End Date:",
        summary["end_date"]
    )

    print(
        "Total Demand:",
        summary["total_demand"]
    )