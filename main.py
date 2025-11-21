# main_app.py
from src.monitoring.invoice_monitor import InvoiceMonitor # Assuming this uses the global queue approach
from src.langgraph_workflows.invoice_auditor_workflow import InvoiceAuditorWorkflow
from src.agents.states.invoice_state import InvoiceProcessingState
import os
import queue
import asyncio

# A thread-safe queue to store detected file paths
detected_files_queue = queue.Queue()

# Define the main application logic as an asynchronous function
async def main_app_async():
    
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

    # Initialize the LangGraph Invoice Auditor Workflow
    invoice_auditor_workflow = InvoiceAuditorWorkflow()
    built_workflow = invoice_auditor_workflow.build_workflow()
   
    try:
        print("\nMain application loop (async) is running. Waiting for files in the queue...")
        
        # A set to track outstanding asynchronous workflow tasks
        pending_tasks = set()

        while True:
            # Check for new files from the synchronous monitor queue
            try:
                # Check the synchronous queue without blocking the event loop
                new_file_path = detected_files_queue.get_nowait() 
                
                print(f"[Async Main] Retrieved file path from queue: {new_file_path}")

                # Prepare input data as a dictionary
                input_data = {"invoice_path": new_file_path, "status": "pending"}

                # Create an asynchronous task for this workflow invocation
                # This task immediately starts running concurrently with other I/O operations
                task = asyncio.create_task(built_workflow.ainvoke(input_data))
                pending_tasks.add(task)
        
            except queue.Empty:
                pass # No new files, continue loop

            # Process completed tasks ---
            if pending_tasks:
                # Use asyncio.wait to check which tasks are done without blocking indefinitely
                # Setting a small timeout allows the loop to go back to checking the queue
                done, pending_tasks = await asyncio.wait(
                    pending_tasks, 
                    timeout=0.1, 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                for task in done:
                    # Await the result of the finished task (handles potential exceptions raised within the task)
                    result = await task 
                    print(f"[Async Main] A workflow task finished. Result status: {result['status']}")

            # Yield control back to the event loop frequently
            await asyncio.sleep(0.01) 

    except KeyboardInterrupt:
        print("\nProgram stopped by user. Shutting down observer.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        # Ensure the observer is cleanly shut down when the main program exits
        observer_instance.stop()
        observer_instance.join()
        # Cancel any remaining pending async tasks
        for task in pending_tasks:
            task.cancel()


if __name__ == "__main__":
    # This is the synchronous entry point that starts the asyncio event loop
    try:
        asyncio.run(main_app_async())
    except KeyboardInterrupt:
        # Handle cases where Ctrl+C is pressed right at the start
        print("Program exit requested.")