from src.agents.states.invoice_state import InvoiceProcessingState

async def translate_invoice_data(state: InvoiceProcessingState ) -> dict:
    # ... translation logic ...
    print(f"Executing translation agent for {state.invoice_path}.")
    return {"translated_data": {"invoice_id": "12345"}}