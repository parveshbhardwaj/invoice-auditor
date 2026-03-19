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

@app.get("/api/vendors/{vendor_name}", response_model=Vendor)
def get_vendor_by_id(vendor_name: str):
    """Get a specific vendor by vendor_id."""
    data = load_json_data('vendors.json')
    vendor = next((v for v in data if v['vendor_name'] == vendor_name), None)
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

# Dummy data, this has to be deleted later

# Define the sample data within your application
SAMPLE_INVOICE_DATA = [
  {
    "invoice_file_name": "invoice_file_A",
    "vendor_name": "Tech Solutions Inc.",
    "invoice_date": "2024-10-15",
    "total_bill": 1250.75
  },
  {
    "invoice_file_name": "invoice_file_A",
    "vendor_name": "Office Supplies Co.",
    "invoice_date": "2024-10-18",
    "total_bill": 89.20
  },
  {
    "invoice_file_name": "invoice_file_A",
    "vendor_name": "Cleaning Services LLC",
    "invoice_date": "2024-10-20",
    "total_bill": 450.00
  },
  {
    "invoice_file_name": "invoice_file_B",
    "vendor_name": "Consulting Partners",
    "invoice_date": "2024-11-01",
    "total_bill": 5500.00
  },
  {
    "invoice_file_name": "invoice_file_B",
    "vendor_name": "Travel Agency",
    "invoice_date": "2024-11-05",
    "total_bill": 320.50
  },
  {
    "invoice_file_name": "invoice_file_C",
    "vendor_name": "Cloud Providers Inc.",
    "invoice_date": "2024-11-10",
    "total_bill": 945.10
  }
]

@app.get("/invoices")
def get_invoices():
    """
    Returns the structured sample invoice data as a JSON response.
    """
    return SAMPLE_INVOICE_DATA
# Delete Till here


# Run the Application
if __name__ == "__main__":

    # Uvicorn imported here to avoid unnecessary dependency if the module is imported elsewhere
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
