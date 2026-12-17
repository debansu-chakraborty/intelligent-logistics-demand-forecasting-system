from fastapi import FastAPI
from typing import List, Dict
from fastapi.middleware.cors import CORSMiddleware

from optimization.optimizer import run_optimizer, update_inventory


app = FastAPI()


# ==========================================
# CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Optimization API running 🚀"
    }


# ==========================================
# OPTIMIZATION API
# ==========================================

@app.post("/optimize")
def optimize(data: List[Dict]):

    # ==========================================
    # RUN OPTIMIZATION & DECISION ENGINE
    # ==========================================

    result = run_optimizer(data)


    # ==========================================
    # UPDATED INVENTORY
    # ==========================================

    updated_inventory = update_inventory(
        data,
        result["optimization"]["transfers"]
    )


    # ==========================================
    # JSON-FRIENDLY TRANSFERS
    # ==========================================

    transfers = {
        f"{src}->{dest}": qty
        for (src, dest), qty
        in result["optimization"]["transfers"].items()
        if qty > 0
    }


    # ==========================================
    # JSON-FRIENDLY ROUTES
    # ==========================================

    routes = [
        list(route)
        for route in result["routes"]
    ]


    # ==========================================
    # COST BREAKDOWN
    # ==========================================

    cost_breakdown = result["optimization"].get(
        "cost_breakdown",
        {
            "transport_cost": 0,
            "toll_cost": 0,
            "handling_cost": 0,
            "loading_unloading_cost": 0
        }
    )


    # ==========================================
    # ROUTE DETAILS
    # ==========================================

    route_details = result["optimization"].get(
        "route_details",
        []
    )


    # ==========================================
    # DECISION ENGINE DATA
    # ==========================================

    decision_type = result["optimization"].get(
        "decision_type",
        ""
    )


    decision_reason = result["optimization"].get(
        "decision_reason",
        ""
    )


    allocation_summary = result["optimization"].get(
        "allocation_summary",
        []
    )


    fulfilled_demand = result["optimization"].get(
        "fulfilled_demand",
        {}
    )


    unmet_demand = result["optimization"].get(
        "unmet_demand",
        {}
    )


    demand_coverage_percentage = result["optimization"].get(
        "demand_coverage_percentage",
        100
    )


    # ==========================================
    # FINAL RESPONSE
    # ==========================================

    return {

        # --------------------------------------
        # INVENTORY ANALYSIS
        # --------------------------------------

        "extra_warehouses":
            result["extra_warehouses"],

        "shortage_warehouses":
            result["shortage_warehouses"],


        # --------------------------------------
        # ROUTES & TRANSFERS
        # --------------------------------------

        "routes":
            routes,

        "transfers":
            transfers,


        # --------------------------------------
        # COST INFORMATION
        # --------------------------------------

        "total_cost":
            result["optimization"]["total_cost"],

        "cost_breakdown":
            cost_breakdown,

        "route_details":
            route_details,


        # --------------------------------------
        # DECISION ENGINE
        # --------------------------------------

        "decision_type":
            decision_type,

        "decision_reason":
            decision_reason,

        "allocation_summary":
            allocation_summary,

        "fulfilled_demand":
            fulfilled_demand,

        "unmet_demand":
            unmet_demand,

        "demand_coverage_percentage":
            demand_coverage_percentage,


        # --------------------------------------
        # FINAL INVENTORY
        # --------------------------------------

        "updated_inventory":
            updated_inventory
    }