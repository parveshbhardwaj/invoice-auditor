from pydantic import BaseModel, Field
from typing import Optional, List

class LineItem(BaseModel):
    """Represents a single line item in an invoice."""
    item_code: Optional[str] = Field(None, description="The item or SKU code.")
    description: str = Field(description="The description of the item.")
    qty: float = Field(description="The quantity of the item.")
    unit_price: float = Field(description="The price per unit of the item.")

class ExtractedInvoiceData(BaseModel):
    """The essential structured data extracted from the invoice."""
    vendor_name: Optional[str] = Field(None, description="The unique identifier for the vendor.")
    po_number: Optional[str] = Field(None, description="The purchase order number, if available.")
    invoice_date: Optional[str] = Field(None, description="The date the invoice was issued.")
    currency: Optional[str] = Field(None, description="The currency of the invoice (e.g., USD, EUR).")
    total_amount: Optional[float] = Field(None, description="The total amount of the invoice.")
    line_items: List[LineItem] = Field(default_factory=list, description="A list of all line items in the invoice.")

class ValidationReport(BaseModel):
    """A concise summary of the validation findings."""
    recommendation: str = Field(description="The final recommendation: 'Approve', 'Manual Review', or 'Reject'.")
    discrepancy_summary: str = Field(description="A concise, human-readable summary of all found discrepancies and errors.")

class InvoiceProcessingState(BaseModel):
    """The overall state of the invoice processing workflow."""
    invoice_path: str = Field(description="Original file path of the invoice.")
    invoice_name: Optional[str] = Field(None, description="The name of the invoice file.")
    status: str = Field("workflow_initialized", description="Current status: Running/Approved/ManualReview/Rejected")
    user_id: Optional[str] = Field(None, description="The user ID associated with the invoice.")
    human_review : Optional[bool] = Field(False, description="Flag indicating if human review is required.")
    human_feedback_message : Optional[str] = Field(None, description="Feedback message from human reviewer, if any.")
    # Core data fields
    extracted_text: Optional[str] = None
    extracted_data: Optional[ExtractedInvoiceData] = None
    
    # Workflow metadata
    language: Optional[str] = Field(None, description="The language of the document as detected by the extractor.")
    translation_confidence: Optional[float] = Field(None, description="The confidence score of the translation, if performed.")
    meta_data: Optional[dict] = None
    
    # Final output fields
    validation_report: Optional[ValidationReport] = None
    report_json: Optional[dict] = None
    report_html: Optional[str] = None