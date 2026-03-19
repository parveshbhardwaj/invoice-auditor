import json
import yaml
from pathlib import Path
import os
from src.agents.states.invoice_state import InvoiceProcessingState

# Load rules from the YAML file for reporting configuration
def load_rules():
    rules_path = Path(__file__).parent.parent / "configs/rules.yaml"
    with open(rules_path, 'r') as f:
        return yaml.safe_load(f)

rules = load_rules()

def report_invoice_data(state: InvoiceProcessingState) -> dict:
    """
    Generates a JSON report of the final state.
    """
    print("Executing reporting agent.")
    
    final_status = state.status
    
    report_data = {
        "invoice_name": state.invoice_name, # Use invoice_name as the unique ID
        "recommendation": final_status,
        "details": {
            "validation_report": state.validation_report.model_dump() if state.validation_report else {},
            "translation_confidence": state.translation_confidence,
        },
        "extracted_text": state.extracted_text
    }
    
    return {
        "report_json": report_data
    }
