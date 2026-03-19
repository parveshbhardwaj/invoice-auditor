# Import necessary classes and functions from the LangGraph library and local agent modules.
from langgraph.graph import StateGraph, END 
import functools

# Import specific agent functions that will serve as nodes in the graph.
from src.agents import extract_invoice_data
from src.agents import translate_invoice_data
from src.agents import validate_invoice_data
from src.agents import report_invoice_data
from src.agents import index_document
from src.agents import extract_structured_data
from src.agents import save_node_function
from langgraph.types import interrupt

from src.db import DBAdapter 

# Import the definition of the shared state that nodes will read from and write to.
from src.agents.states import InvoiceProcessingState  

# src/langgraph_workflows/invoice_auditor_workflow.py

from langgraph.types import interrupt
# Import the Pydantic state class
from src.agents.states import InvoiceProcessingState 

def human_review_node(state: InvoiceProcessingState) -> dict:
    """
    Pauses execution for manual review. When resumed, it updates the state 
    based on the user's feedback provided during the resume API call.
    """
    
    # 1. Check the current status in the state
    # If the status is still "ManualReview", we need to pause.
   
    print("\n Pausing for Human Review")
    
    # We pass a useful message to the API caller indicating what they should do.
    resume_value= interrupt({"message": "Please use the API to submit a final decision (Reviewed) to resume this workflow."})
    

    print(f"\n Resuming from Human Review ")
    print(f" resume value: {resume_value}")
    print(f"Human review completed.")
    # print(f"User provided data: {user_data}")

    status = resume_value.get('status', 'Reviewed')
    human_feedback_message = resume_value.get('human_feedback_message', '')
    extracted_data = resume_value.get('extracted_data', None)

    print(f"New Status : {status}")
    print(f"Extracted Data: {extracted_data}")
    print(f"User comments: {human_feedback_message}")

    # Return the updated fields to merge back into the main state
    return {
        "status": status, 
        "human_review": True,
        "human_feedback_message": human_feedback_message,
        "extracted_data": extracted_data
    }

def route_based_on_recommendation(state: InvoiceProcessingState):

    if state.status == "ManualReview":
        return "human_review"
    else:
        return "normal_flow"

class InvoiceAuditorWorkflow:
    """
    Manages the definition and construction of the invoice processing workflow 
    using LangGraph.
    """
    def __init__(self,db_adapter: DBAdapter):
        """Initialize the workflow class."""
        print("Initializing Invoice Auditor Workflow and Checkpointer.")
        # Setup the SQLite connection and checkpointer
        # Initialize with a DB instance.
        self.db_adapter = db_adapter
        self.app = None
 

    def build_workflow(self) -> StateGraph:
        """
        Defines the structure of the state machine: nodes, entry point, 
        and transitions (edges).
        """

        # Initialize the StateGraph with the defined state schema (InvoiceProcessingState).
        workflow_builder = StateGraph(InvoiceProcessingState)
        # db_bounded_save_node = functools.partial(save_node_function, db_adapter=self.db_adapter)

        # Add the functional nodes to the graph. 
        # Each string name ("extract", "translate", etc.) acts as a unique identifier for that step.
        workflow_builder.add_node("extract_raw_text", extract_invoice_data)
        workflow_builder.add_node("translate", translate_invoice_data)
        workflow_builder.add_node("extract_structured_data", extract_structured_data)
        workflow_builder.add_node("validate", validate_invoice_data)
        workflow_builder.add_node("report", report_invoice_data)
        workflow_builder.add_node("human_review", human_review_node)
        # workflow_builder.add_node("indexing", index_document) 
        # workflow_builder.add_node("save_to_db", db_bounded_save_node)
        

        # Define the Flow/Transitions (Edges)
        # Set the starting point for any execution of this workflow.
        # Execution begins at the "extract_raw_text" node.
        workflow_builder.set_entry_point("extract_raw_text")

        # Define sequential transitions (unconditional edges) between steps:
        # After the "extract_raw_text" node runs, the workflow moves immediately to "translate".
        workflow_builder.add_edge("extract_raw_text", "translate")
        # After the "translate" node runs, the workflow transform the data to strcutured 
        # using "extract_structured_data".
        workflow_builder.add_edge("translate", "extract_structured_data")
        # After the "extract_structured_data" node runs, the workflow moves immediately to "validate".
        workflow_builder.add_edge("extract_structured_data", "validate") 
        # After the "validate" node runs, the workflow moves immediately to "report".
        workflow_builder.add_edge("validate", "report")
        # After the final "report" node runs, the workflow pauses for human feedback.
        # workflow_builder.add_edge("report", "indexing")

        # Conditional Edge from Process Feedback
        workflow_builder.add_conditional_edges(
            "report",
            route_based_on_recommendation,
            {
                "human_review": "human_review",
                "normal_flow": END, 
            }
        )

        # Edge to Resume from Human Review. Upon receiving feedback,
        # the workflow continues to the "validate" .
        workflow_builder.add_edge("human_review", "validate")
        
        # Compile the graph structure into a runnable LangGraph application instance.
        print(f"Compiling the workflow graph into an executable application. {self.db_adapter.get_checkpoint_saver()}")
        self.app = workflow_builder.compile(checkpointer=self.db_adapter.get_checkpoint_saver())

        # Return the executable application/workflow.
        return self.app