# main_app.py
from src.monitoring.invoice_monitor import InvoiceMonitor # Assuming this uses the global queue approach
from src.langgraph_workflows.invoice_auditor_workflow import InvoiceAuditorWorkflow
from src.agents.states.invoice_state import InvoiceProcessingState
from langgraph.graph import StateGraph
import os
import queue
import asyncio
import threading
from src.langgraph_api.api import start_fastapi_server
import uuid
from src.db import DBManager , DBAdapter
import traceback
import time


# A thread-safe queue to store detected file paths
detected_files_queue = queue.Queue()

# Define a dedicated async function to run the workflow task safely
async def run_workflow_task(app, input_data, config):
    """Helper function to run a single workflow and handle its results/errors safely."""
    try:
        # Await the full execution of the workflow
        result = await app.ainvoke(input_data, config=config)
        # Check if the process finished or paused (interrupt occurred)
        if result.get('__interrupt__'):
            print(f"[Async Main Helper] Workflow {config['configurable']['thread_id']} PAUSED for review.")
        else:
            print(f"[Async Main Helper] Workflow {config['configurable']['thread_id']} FINISHED. Status: {result.get('status')}")
    except Exception as e:
        # Print errors that occur during the workflow's run time
        print(f"[Async Main Helper] Error during workflow invocation for {config['configurable']['thread_id']}: {e}")
        traceback.print_exc()

# Define the main application logic as an asynchronous function
def monitor_langgraph_trigger(dp_adapter : DBAdapter, workflow_instance: StateGraph):
    
    watch_dir = r'./data/incoming' 

    if not os.path.exists(watch_dir):
         os.makedirs(watch_dir)
         print(f"Created directory: {watch_dir}")

    # Start the monitor in the background (runs synchronously in its own thread)
    invoice_monitor = InvoiceMonitor(watch_dir, detected_files_queue)
    observer_instance = invoice_monitor.start_invoice_monitor()

    # Check if the observer started successfully
    if observer_instance is None:
        print("Failed to start the invoice monitor. Exiting.")
        return
 
    try:
        print("\nMain application loop (async) is running. Waiting for files in the queue...")
        
        # A set to track outstanding asynchronous workflow tasks
        pending_tasks = set()

        while True:
            # Check for new files from the synchronous monitor queue
            try:
                # Check the synchronous queue without blocking the event loop
                new_file_path = detected_files_queue.get_nowait() 
                
                print(f"[Sync Main] Retrieved file path from queue: {new_file_path}")

                # Prepare input data as a dictionary
                input_data = {"invoice_path": new_file_path, "status": "pending"}

                # Generate a unique thread ID for this new invoice process
                thread_id = str(uuid.uuid4()) 
                # Create the configuration dictionary required by the checkpointer
                config = {"configurable": {"thread_id": thread_id}}

                print(f"[Sync Main] Starting workflow for thread_id: {thread_id} with workflow_instance: {workflow_instance}")
                print(f"[Sync Main] Workflow Instance App: {workflow_instance.get_graph()}")

                result = workflow_instance.invoke(input_data,config=config)
                # Check for pause manually if needed
                if result.get('__interrupt__'):
                     print(f"[Sync Main] Workflow {thread_id} PAUSED for review.")
                    #  print(f"[Sync Main] Current paused threads: {workflow_instance.app.checkpointer.list(config=config)}")
                     print(f"[Sync Main] Result details:")
                     print(f"interrupt : {result['__interrupt__']}")
                else:
                     print(f"[Sync Main] Workflow {thread_id} FINISHED. Status: {result.get('status')}")
                
                print(f"state before pause: {result.get('__state__')}")
                print(f"invoice_path: {result.get('invoice_path')}")
                print(f"status: {result.get('status')}")
                print(f"validation_report: {result.get('validation_report')}")
                print(f"translation_confidence: {result.get('translation_confidence')}")
                print(f"language: {result.get('language')}")
                print(f"missing_fields: {result.get('missing_fields')}")
                print(f"discrepancy_summary: {result.get('discrepancy_summary')}")
                print(f"extracted_data: {result.get('extracted_data')}")
                print(f" result type :{type(result)}")

                print(f" result : {result}")

                dp_adapter.process_and_save_extracted_data(result,thread_id)
        
            except queue.Empty:
                    time.sleep(0.01) # Sleep briefly to prevent busy looping
            except Exception as e:
                traceback.print_exc()
                print(f"[Sync Main] Error during workflow invocation: {e}")

    except KeyboardInterrupt:
        print("\nProgram stopped by user. Shutting down observer.")
    except Exception as e:
        traceback.print_exc()
        print(f"An unexpected error occurred: {e}")
    finally:
        # Ensure the observer is cleanly shut down when the main program exits
        # observer_instance.stop()
        # observer_instance.join()
        invoice_monitor.stop() 
        invoice_monitor.join()
        # Cancel any remaining pending async tasks
        for task in pending_tasks:
            task.cancel()


if __name__ == "__main__":

    # Initialize the DBManager instance
    db_adapter = DBAdapter(DBManager(db_path="./invoice_auditor.db"))

    invoice_workflow_manager = InvoiceAuditorWorkflow(db_adapter=db_adapter)
    workflow_instance = invoice_workflow_manager.build_workflow()


    # Start the FastAPI server in a separate *background thread*
    print("Starting FastAPI server in background thread...")
    # Call the imported function, passing the manager instance and the compiled app instance
    api_thread = threading.Thread(
        target=lambda: start_fastapi_server(db_adapter,workflow_instance),
        daemon=True # To ensure the thread stops when the main process stops
    )
    api_thread.start()
    print(f"FastAPI server started in background thread.")

    try:
        # Run the monitor
        print("Starting Monitor and LangGraph integration...")
        monitor_langgraph_trigger(db_adapter,workflow_instance)

    except (KeyboardInterrupt, SystemExit):
        print("Program exit requested.")
    finally:
        # Ensure the monitor's database connection is closed cleanly
        print("Closing monitor database connection...")
        db_adapter.close_adapter_connection()
        print("Monitor database connection closed.")