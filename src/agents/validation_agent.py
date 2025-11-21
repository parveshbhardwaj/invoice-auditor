from src.agents.states.invoice_state import InvoiceProcessingState

async def validate_invoice_data(state: InvoiceProcessingState ) -> dict:
    # ... validation logic ...
    print(f"Executing validation agent for {state.invoice_path}.")
    return {"validated_data": {"invoice_id": "12345"}}


async def validate_business_data(state: InvoiceProcessingState ) -> dict:
    # ... business validation logic ...
    print(f"Executing business validation agent for {state.invoice_path}.")
    return {"business_validated_data": {"invoice_id": "12345"}}