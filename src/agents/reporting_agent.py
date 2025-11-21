from src.agents.states.invoice_state import InvoiceProcessingState

async def report_invoice_data(state: InvoiceProcessingState ) -> dict:
    # ... reporting logic ...
    print(f"Executing reporting agent for {state.invoice_path}.")
    return {"report_data": {"invoice_id": "12345"}}