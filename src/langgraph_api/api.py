from contextlib import asynccontextmanager
from src.langgraph_workflows.invoice_auditor_workflow import InvoiceAuditorWorkflow
from langgraph.graph import StateGraph
from fastapi import FastAPI, HTTPException,Request
import uvicorn

from pydantic import BaseModel
from langgraph.types import Command
from src.db import DBAdapter
import traceback
from typing import Optional
import json
from src.agents.states import InvoiceProcessingState, ExtractedInvoiceData, LineItem


# Create the FastAPI app instance
app = FastAPI()

# Define the lifespan context manager
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # --- STARTUP PHASE ---
#     # This code runs AFTER Uvicorn's event loop has started
#     db_manager = app.state.db_manager
#     await db_manager.initialize_async_connection() # Initialize the async DB connection
#     workflow_manager = InvoiceAuditorWorkflow(db_manager)
#     workflow_manager.build_workflow()
#     app.state.workflow_manager = workflow_manager 

#     print("FastAPI lifespan: Application startup complete. Server ready.")
    
#     yield # <-- The server starts accepting requests here

#     # --- SHUTDOWN PHASE ---
#     # This code runs when the server is shutting down
#     print("FastAPI lifespan: Application shutdown starting. Closing DB connection...")
#     await db_manager.close()
#     print("FastAPI lifespan: Application shutdown complete. DB connection closed.")

# # Attach the lifespan to the app's router
# app.router.lifespan_context = lifespan

# Pydantic model for receiving feedback via POST request
class ResumeInvoiceRequest(BaseModel):
    thread_id: str
    user_id: str
    invoice_path: str
    invoice_name: str
    invoice_date: str
    status: str
    vendor_name: str 
    po_number: str
    currency: str
    total_amount: float
    human_feedback_message: Optional[str] = None
    line_items: str
    modification_date: str
    language: str


@app.get("/status")
def check_status():
    """Simple health check."""
    return {"status": "Running", "workflow_initialized": True}

@app.get("/user-invoices/{user_id}")
# Function is synchronous again (or async wrapper for FastAPI performance)
def retrieve_user_invoices(request: Request,user_id: str): 
    """Endpoint to list all thread IDs currently paused for human review."""
    db_adapter = request.app.state.db_adapter

    try:
        if db_adapter.get_checkpoint_saver() is None:
            # Handle case where DB manager isn't ready yet (shouldn't happen with lifespan)
            raise HTTPException(status_code=503, detail="Database service not initialized yet.")
            
        invoice_list = db_adapter.retrieve_user_invoices(user_id)
        return invoice_list
    except Exception as e:
        # Log the full traceback to your console for debugging
        traceback.print_exc() 
        raise HTTPException(status_code=500, detail=f"Internal Server Error while fetching paused threads: {str(e)}")


@app.post("/resume-workflow")
def resume_workflow(request: Request, request_data: ResumeInvoiceRequest):
    """
    Endpoint to process updated invoice data from the UI and resume the LangGraph workflow.
    """
    thread_id = request_data.thread_id
    db_adapter = request.app.state.db_adapter
    workflow_manager = request.app.state.workflow_manager
    # Deserialize the 'line_items' JSON string into a Python list of dicts
    try:
        line_items_dicts = json.loads(request_data.line_items)
        pydantic_line_items = [LineItem(**item) for item in line_items_dicts]
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid line_items JSON format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing line items into Pydantic models: {str(e)}")

    # Reconstruct ExtractedInvoiceData object using data from the request payload
    extracted_data_obj = ExtractedInvoiceData(
        # Assuming vendor_name maps to vendor_name in the Pydantic model based on your schema
        vendor_name=request_data.vendor_name, 
        po_number=request_data.po_number,
        invoice_date=request_data.invoice_date,
        currency=request_data.currency,
        total_amount=request_data.total_amount,
        line_items=pydantic_line_items
    )

    # Construct the full InvoiceProcessingState object to use as input
    input_state_update = InvoiceProcessingState(
        invoice_path=request_data.invoice_path,
        status=request_data.status, 
        extracted_data=extracted_data_obj,
        language=request_data.language 
    )

    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        # Check if a state exists for this thread before invoking:
        print(f"Resuming workflow for thread_id: {thread_id} with updated data...")
        # This will run until the next pause or completion
        print(f"Invoking workflow manager with new state : {input_state_update.model_dump_json(indent=2)}")
        input_state_update_dict = input_state_update.model_dump()
        result = workflow_manager.invoke(Command(resume=input_state_update_dict), config=config)
        
        print(f"Workflow resumed. Final result: {result}")
        if db_adapter:
            db_adapter.process_and_save_extracted_data(result,thread_id)
        print(f"Database updated for thread_id: {thread_id} after resuming workflow.")
        return {"message": f"Workflow {thread_id} resumed successfully."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resuming workflow: {str(e)}")



# Function to start the FastAPI server in a separate thread
def start_fastapi_server(db_adapter: DBAdapter, workflow_manager: StateGraph):
 
    # Attach the shared instance to the FastAPI app state
    app.state.db_adapter = db_adapter 
    app.state.workflow_manager = workflow_manager

    # Uvicorn config
    uvicorn_config = uvicorn.Config(app, host="0.0.0.0", port=8001, log_level="info")
    server = uvicorn.Server(uvicorn_config)
    
    # Run the server
    server.run()