from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

from optimizer import run_optimizer, update_inventory

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # সব allow
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# 🔥 Request schema
class Warehouse(BaseModel):
    name: str
    stock: int
    demand: int


@app.get("/")
def home():
    return {"message": "Optimization API running 🚀"}


# 🔥 Dynamic API (REPLACED)
@app.post("/optimize")
def optimize(data: List[Warehouse]):

    # convert input → dict
    warehouses = [w.dict() for w in data]

    result = run_optimizer(warehouses)

    updated_inventory = update_inventory(
        warehouses,
        result["optimization"]["transfers"]
    )

    # tuple → string
    transfers = {
        f"{src}->{dest}": qty
        for (src, dest), qty in result["optimization"]["transfers"].items()
    }

    return {
        "extra_warehouses": result["extra_warehouses"],
        "shortage_warehouses": result["shortage_warehouses"],
        "routes": result["routes"],
        "transfers": transfers,
        "total_cost": result["optimization"]["total_cost"],
        "updated_inventory": updated_inventory
    }