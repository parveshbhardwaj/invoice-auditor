from src.agents.states.invoice_state import InvoiceProcessingState

async def extract_invoice_data(state: InvoiceProcessingState ) -> dict:
    # ... extraction logic ...
    print(f"Executing extraction agent for {state.invoice_path}.")
    return {"extracted_data": {"invoice_id": "12345"}}