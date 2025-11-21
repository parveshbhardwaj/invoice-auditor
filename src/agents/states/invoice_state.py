from pydantic import BaseModel, Field
from typing import Optional, List

class LineItem(BaseModel):
    item_code: str = Field(default="")
    description: str = Field(default="")
    qty: float = Field(default=0.0)
    unit_price: float = Field(default=0.0)
    total: float = Field(default=0.0)

class InvoiceProcessingState(BaseModel):
    invoice_path: str = Field(description="Original file path of the invoice.")
    status: str = Field("Pending", description="Current status: Pending/Approved/Manual Review/Rejected")
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    currency: Optional[str] = None
    total_amount: Optional[float] = None
    # line_items: List[LineItem] = Field(default_factory=list)
    language: Optional[str] = None
    translation_confidence: Optional[float] = None
    validation_report: Optional[dict] = None
    report_json: Optional[dict] = None
    report_html: Optional[str] = None