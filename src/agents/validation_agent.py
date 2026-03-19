import httpx
import json
from pathlib import Path
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_cohere import ChatCohere
from src.agents.states.invoice_state import InvoiceProcessingState, ValidationReport
from dotenv import load_dotenv

# LLM and Parser Setup
load_dotenv()

try:
    llm = ChatCohere(model='command-a-03-2025')
except Exception as e:
    print(f"Error initializing Cohere client: {e}")
    llm = None

parser = PydanticOutputParser(pydantic_object=ValidationReport)

prompt_template = """
You are an expert financial auditor. Your task is to validate an invoice based on the full invoice text, a set of rules, and data from an ERP system.

**1. Business Rules:**
---
{rules}
---
**2. Additional Business Rules:**
---
-> An Invoice is acceptable even if all the line items found in ERP data are not present in the invoice. Means Inovice should be flagged to approve in this scenario.

**3. Full Invoice Text:**
---
{invoice_text}
---

**4. ERP Data (for cross-referencing):**
---
{erp_data}
---

**Instructions:**
1.  **Validate:** Thoroughly analyze the "Full Invoice Text" and compare it against the "Business Rules" and the "ERP Data".
2.  **Summarize Findings:** Write a concise, human-readable paragraph summarizing all discrepancies, missing fields, and other errors you find. If there are no issues, state that the invoice is compliant with all rules.
3.  **Recommend:** Based on your findings and the `validation_policies` in the "Business Rules" and additional business rules, determine a final recommendation. The recommendation must be one of: 'Approve', 'ManualReview', or 'Reject'.
4.  **Generate Report:** Your final output must be a JSON object that strictly follows the format below.

{format_instructions}
"""

prompt = PromptTemplate(
    template=prompt_template,
    input_variables=["rules", "invoice_text", "erp_data"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

# Helper Functions
def load_rules_as_text():
    """Loads the rules.yaml file and returns it as a string."""
    rules_path = Path(__file__).parent.parent / "configs/rules.yaml"
    with open(rules_path, 'r') as f:
        return f.read()

def get_erp_data(state: InvoiceProcessingState) -> dict:
    """Fetches relevant data from the mock ERP using the extracted data."""
    erp_data = {}
    extracted_data = state.extracted_data
    if not extracted_data:
        return {"error": "No data was extracted to query ERP."}

    with httpx.Client() as client:
        if extracted_data.vendor_name:
            try:
                response = client.get(f"http://localhost:8000/api/vendors/{extracted_data.vendor_name}")
                if response.status_code == 200:
                    erp_data["vendor"] = response.json()
                    print(f"ERP Call Success: Found vendor {extracted_data.vendor_name}.")
                else:
                    erp_data["vendor_error"] = f"Vendor Name {extracted_data.vendor_name} not found in ERP."
                    print(f"ERP Call Failed: Vendor {extracted_data.vendor_name} not found (Status: {response.status_code}).")
            except httpx.RequestError:
                erp_data["vendor_error"] = "Could not connect to ERP."
        
        if extracted_data.po_number:
            try:
                response = client.get(f"http://localhost:8000/api/pos/{extracted_data.po_number}")
                if response.status_code == 200:
                    erp_data["purchase_order"] = response.json()
                    print(f"ERP Call Success: Found PO {extracted_data.po_number}.")
                else:
                    erp_data["po_error"] = f"PO Number {extracted_data.po_number} not found in ERP."
                    print(f"ERP Call Failed: PO {extracted_data.po_number} not found (Status: {response.status_code}).")
            except httpx.RequestError:
                erp_data["po_error"] = "Could not connect to ERP."
    return erp_data

# Main Agent Function
def validate_invoice_data(state: InvoiceProcessingState) -> dict:
    """
    Performs LLM-driven validation using the full invoice text.
    """
    print("Executing LLM-driven validation agent.")
    
    if not llm:
        return {"status": "Validation Failed: Cohere client not initialized"}
    if not state.extracted_text:
        return {"status": "Validation Failed: No invoice text available"}

    rules_text = load_rules_as_text()
    erp_data = get_erp_data(state)

    chain = prompt | llm | parser
    try:
        validation_report = chain.invoke({
            "rules": rules_text,
            "invoice_text": state.extracted_text,
            "erp_data": json.dumps(erp_data, indent=2)
        })
        
        print("LLM validation complete. Successfully generated validation report.")
        return {
            "validation_report": validation_report,
            "status": validation_report.recommendation
        }

    except Exception as e:
        import traceback
        print(f"An error occurred during LLM validation:")
        traceback.print_exc()
        return {"status": "Validation Failed: LLM or Parsing Error"}