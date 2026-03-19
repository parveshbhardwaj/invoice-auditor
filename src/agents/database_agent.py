import json
from src.db.db_adapter import DBAdapter 
from src.agents.states.invoice_state import InvoiceProcessingState

def save_node_function_state(db_adapter: DBAdapter, state: InvoiceProcessingState) -> dict:
    """
    Extracts data from the workflow state and performs an UPSERT operation in the DB.
    Requires db_adapter to be partially applied during graph setup.
    """
    print("\n Executing DB Save Node ")
    
     # Extract all necessary data from the state dictionary
    details_data = {
        'thread_id': state.get('thread_id'),
        'user_id': state.get('user_id'),
        'invoice_name': state.get('invoice_name'),
        'status': state.get('status'),
        'date': state.get('date'),
        'vendor_name': state.get('vendor_name'),
        'po_number': state.get('po_number'),
        'currency': state.get('currency'),
        'total_amount': state.get('total_amount'),
        'message': state.get('message'),
        'recommendation': state.get('recommendation'),
        'language': state.get('language'),
        'translation_confidence': state.get('translation_confidence'),
        'descrepancy_summary': state.get('descrepancy_summary'),
        'missing_fields': state.get('missing_fields'),
    }
    line_items_list = state.get('line_items', [])

    if not details_data.get('invoice_name'):
        return {"db_save_status": "Failed: Missing invoice name"}

    try:
        db_adapter.upsert_full_invoice_record(details_data, line_items_list)
        print(f"DB Node Success: Invoice {details_data['invoice_name']} saved.")
        return {"db_save_status": "Success"}
            
    except Exception as e:
        print(f"DB Node Error saving data: {e}")
        return {"db_save_status": f"Failed: {str(e)}"}

def save_node_function(state: InvoiceProcessingState, *, db_adapter: DBAdapter) -> dict:
    """
    Passes the entire LangGraph 'state' Pydantic object to the db_adapter's 
    processing function to handle saving logic internally.
    The adapter is passed via functools.partial during graph setup (using a keyword).
    """
    print("\n Executing Standalone DB Save Node")
    
    # The 'state' Pydantic object itself is the 'data' payload for the adapter function
    data_payload = state.model_dump() # Convert Pydantic object to dict for adapter function input
    print(f"DB Node: Prepared data payload for saving: {data_payload}")
    
    # # Extract the thread ID directly from the state for the function signature
    thread_id = state.thread_id
    invoice_name = state.invoice_name

    if not thread_id or not invoice_name:
        print("DB Node Error: Missing thread_id or invoice_name.")
        return {"db_save_status": "Failed: Missing identifiers"}

    try:
        # Call the existing adapter function
        # This function handles all the internal data parsing and DB manager calls
        success = db_adapter.process_and_save_extracted_data(data_payload, thread_id)
        
        if success:
            print(f"DB Node Success: Invoice {invoice_name} (Thread {thread_id}) saved.")
            return {"db_save_status": "Success"}
        else:
            print("DB Node did not save data (likely missing 'extracted_data' in state).")
            return {"db_save_status": "Skipped"}
            
    except Exception as e:
        # It is crucial to handle potential errors here so the graph doesn't crash
        print(f"DB Node Error saving data: {e}")
        return {"db_save_status": f"Failed: {str(e)}"}

