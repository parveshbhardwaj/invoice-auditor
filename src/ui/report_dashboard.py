# streamlit_app.py
import streamlit as st
import asyncio
import queue
import os
import sys
import atexit

# Calculate the path to the directory that holds 'src'
# os.path.abspath(__file__) -> .../project_root/src/ui/streamlit_app.py
# os.path.dirname(...)    -> .../project_root/src/ui/
# os.path.dirname(...)    -> .../project_root/src/
# os.path.dirname(...)    -> .../project_root/ (This is the top-level directory)

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Insert the project root at the *beginning* of the system path
if project_root not in sys.path:
    sys.path.insert(0, project_root)
from src.langgraph_workflows.invoice_auditor_workflow import InvoiceAuditorWorkflow
from src.monitoring.invoice_monitor import InvoiceMonitor # Import your monitor class

st.set_page_config(page_title="Invoice Auditor HITL")
st.title("Invoice Auditor Human-in-the-Loop")

# --- Initialization ---
if "workflow_manager" not in st.session_state:
    st.session_state.workflow_manager = InvoiceAuditorWorkflow().build_workflow()
if "processing_workflows" not in st.session_state:
    # Dictionary to store ongoing workflows: {thread_id: status}
    st.session_state.processing_workflows = {}
if "detected_files_queue" not in st.session_state:
    st.session_state.detected_files_queue = queue.Queue()
if "monitor_started" not in st.session_state:
    st.session_state.monitor_started = False
if "pending_review" not in st.session_state:
    # Store workflows waiting for human input: {thread_id: review_details}
    st.session_state.pending_review = {}

WATCH_DIR = r'./data/incoming'

# Function to run the monitor (runs in its own thread, managed outside of async loop)
def start_monitor():
    if not st.session_state.monitor_started:
        if not os.path.exists(WATCH_DIR):
            os.makedirs(WATCH_DIR)
        invoice_monitor = InvoiceMonitor(WATCH_DIR, st.session_state.detected_files_queue)
        st.session_state.observer_instance = invoice_monitor.start_invoice_monitor()
        st.session_state.monitor_started = True
        st.success(f"Monitoring started for {WATCH_DIR}")

        # --- Use atexit to stop the monitor when the program closes ---
        def stop_monitor_cleanup():
            if 'observer_instance' in st.session_state and st.session_state.observer_instance:
                print("Stopping invoice monitor observer...") # For debugging purposes
                st.session_state.observer_instance.stop()
                st.session_state.observer_instance.join()
                # We don't need to update session_state here, as the process is exiting anyway

        # Register the cleanup function
        atexit.register(stop_monitor_cleanup)

start_monitor()

# Function to run the async workflow within the Streamlit context
async def run_workflow(file_path):
    thread_id = os.path.basename(file_path) + "_" + str(hash(file_path))[:8]
    st.session_state.processing_workflows[thread_id] = "Running..."
    input_data = {"invoice_path": file_path, "status": "pending"}

    # Invoke the async function from the manager
    result_event = await st.session_state.workflow_manager.ainvoke(input_data, thread_id)
    
    if result_event and '__interrupt__' in result_event:
        st.session_state.processing_workflows[thread_id] = "Paused for Human Review"
        st.session_state.pending_review[thread_id] = {"path": file_path, "details": "Invoice details need review."}
    else:
        st.session_state.processing_workflows[thread_id] = f"Completed: {result_event['status']}"

# Function to resume a paused workflow
async def resume_workflow(thread_id, feedback_value):
    st.session_state.processing_workflows[thread_id] = "Resuming with Human Feedback..."
    del st.session_state.pending_review[thread_id]
    
    # Resume the workflow (input_data will be handled by the manager's logic for resume command)
    result_event = await st.session_state.workflow_manager.ainvoke(
        input_data={}, # Empty dict is fine, manager handles the Command object
        thread_id=thread_id,
        resume_value=feedback_value
    )
    
    if result_event and '__interrupt__' in result_event:
        st.session_state.processing_workflows[thread_id] = "Paused again for Human Review"
        # Update details in pending_review if needed
    else:
        st.session_state.processing_workflows[thread_id] = f"Completed: {result_event['status']}"

# --- UI Rendering ---

st.header("Pending Files Queue")
# Check the queue in the Streamlit main loop (this is synchronous)
try:
    while True:
        file_path = st.session_state.detected_files_queue.get_nowait()
        print(f"loop {file_path}")
        if file_path:
            st.info(f"New file detected: {file_path}")

            # Use asyncio.create_task to run the async function in the background
            asyncio.create_task(run_workflow(file_path))
except queue.Empty:
    pass

st.header("Workflows Needing Review")
if st.session_state.pending_review:
    for thread_id, details in st.session_state.pending_review.items():
        with st.expander(f"Review for Invoice {thread_id[:8]}"):
            st.write(f"File Path: {details['path']}")
            st.write(f"Reason: {details['details']}")
            feedback = st.text_area(f"Your feedback for {thread_id[:8]}:", key=f"feedback_{thread_id}")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Approve/Send Feedback", key=f"approve_{thread_id}"):
                    # Rerunning asyncio tasks needs careful management. Simplest way is a full rerun.
                    asyncio.create_task(resume_workflow(thread_id, feedback or "Approved"))
                    st.rerun() # Rerun the app to update UI and process the new async task
            with col2:
                if st.button("Reject", key=f"reject_{thread_id}"):
                    asyncio.create_task(resume_workflow(thread_id, "Rejected"))
                    st.rerun()
else:
    st.write("No workflows are currently waiting for human input.")

st.header("All Active Workflows Status")
if st.session_state.processing_workflows:
    for thread_id, status in st.session_state.processing_workflows.items():
        st.write(f"- `{thread_id[:15]}...`: **{status}**")
else:
    st.write("No workflows running.")

# Add a button to manually check the queue and update the UI
if st.button("Check for New Files / Refresh UI"):
    st.rerun()
