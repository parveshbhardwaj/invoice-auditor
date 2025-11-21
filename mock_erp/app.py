"""
API Endpoints for Supply Chain Management (Vendors, SKUs, and POs)

This script implements a simple FastAPI application to retrieve data
from static JSON files for Vendor Master, SKU Master, and Purchase Order records.

**Architecture Rationale:**
As the current requirement is simple (fetching static data from local JSON files with basic GET operations), 
all logic is consolidated into a single file to prioritize simplicity, speed of development, and readability.
Complex architectural patterns (like Clean Architecture or Hexagonal Architecture) were intentionally avoided
as they would constitute over-engineering for this specific scope.

Endpoints provided:
- GET /api/vendors, GET /api/vendors/{vendor_id}
- GET /api/skus, GET /api/skus/{item_code}
- GET /api/pos, GET /api/pos/{po_number}

"""

import json
import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Pydantic Models
class Vendor(BaseModel):
    vendor_id: str
    vendor_name: str
    country: str
    currency: str

class SkuMaster(BaseModel):
    item_code: str
    category: str
    uom: str
    gst_rate: int

class LineItem(BaseModel):
    item_code: str
    description: str
    qty: int
    unit_price: float
    currency: str

class PurchaseOrder(BaseModel):
    po_number: str
    vendor_id: str
    line_items: List[LineItem]


# Data Loading Utility Function
def load_json_data(filename: str):
    """Loads data from the static JSON files."""
    # This finds the 'data' directory relative to the script location
    dir_path = os.path.dirname(os.path.realpath(__file__))
    file_path = os.path.join(dir_path, 'data', filename)
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise RuntimeError(f"Data file not found: {file_path}")


# FastAPI Application Instance
app = FastAPI(title="Supply Chain Management")


# Vendor Endpoints
@app.get("/api/vendors", response_model=List[Vendor])
def get_all_vendors():
    """Get all vendors."""
    return load_json_data('vendors.json')

@app.get("/api/vendors/{vendor_id}", response_model=Vendor)
def get_vendor_by_id(vendor_id: str):
    """Get a specific vendor by vendor_id."""
    data = load_json_data('vendors.json')
    vendor = next((v for v in data if v['vendor_id'] == vendor_id), None)
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return vendor


# SKU Master Endpoints
@app.get("/api/skus", response_model=List[SkuMaster])
def get_all_skus():
    """Get all SKUs."""
    return load_json_data('sku_master.json')

@app.get("/api/skus/{item_code}", response_model=SkuMaster)
def get_sku_by_id(item_code: str):
    """Get a specific SKU by item_code."""
    data = load_json_data('sku_master.json')
    sku = next((s for s in data if s['item_code'] == item_code), None)
    if not sku:
        raise HTTPException(status_code=404, detail="SKU not found")
    return sku


# Purchase Order Endpoints 
@app.get("/api/pos", response_model=List[PurchaseOrder])
def get_all_po():
    """Get all Purchase Orders."""
    return load_json_data('po_records.json')

@app.get("/api/pos/{po_number}", response_model=PurchaseOrder)
def get_po_by_id(po_number: str):
    """Get a specific Purchase Order by PO number."""
    data = load_json_data('po_records.json')
    po = next((p for p in data if p['po_number'] == po_number), None)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase Order not found")
    return po


# Run the Application
if __name__ == "__main__":

    # Uvicorn imported here to avoid unnecessary dependency if the module is imported elsewhere
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
