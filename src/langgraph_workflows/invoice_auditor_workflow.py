# Import necessary classes and functions from the LangGraph library and local agent modules.
from langgraph.graph import StateGraph, END 

# Import specific agent functions that will serve as nodes in the graph.
from src.agents.extractor_agent import extract_invoice_data
from src.agents.translation_agent import translate_invoice_data
from src.agents.validation_agent import validate_invoice_data
from src.agents.reporting_agent import report_invoice_data

# Import the definition of the shared state that nodes will read from and write to.
from src.agents.states.invoice_state import InvoiceProcessingState  


class InvoiceAuditorWorkflow:
    """
    Manages the definition and construction of the invoice processing workflow 
    using LangGraph.
    """
    def __init__(self):
        """Initialize the workflow class."""
        print("Initializing Invoice Auditor Workflow.")
 

    def build_workflow(self) -> StateGraph:
        """
        Defines the structure of the state machine: nodes, entry point, 
        and transitions (edges).
        """

        # Initialize the StateGraph with the defined state schema (InvoiceProcessingState).
        workflow_builder = StateGraph(InvoiceProcessingState)

 
        # Add the functional nodes to the graph. 
        # Each string name ("extract", "translate", etc.) acts as a unique identifier for that step.
        workflow_builder.add_node("extract", extract_invoice_data)
        workflow_builder.add_node("translate", translate_invoice_data)
        workflow_builder.add_node("validate", validate_invoice_data)
        workflow_builder.add_node("report", report_invoice_data)


        # --- Define the Flow/Transitions (Edges) ---
        
        # Set the starting point for any execution of this workflow.
        # Execution begins at the "extract" node.
        workflow_builder.set_entry_point("extract")

        # Define sequential transitions (unconditional edges) between steps:

        # After the "extract" node runs, the workflow moves immediately to "translate".
        workflow_builder.add_edge("extract", "translate")

        # After the "translate" node runs, the workflow moves immediately to "validate".
        workflow_builder.add_edge("translate", "validate")

        # After the "validate" node runs, the workflow moves immediately to "report".
        # Note: A more complex workflow might use a conditional edge here to handle validation failures.
        workflow_builder.add_edge("validate", "report")

        # After the final "report" node runs, the workflow reaches the special END state and stops.
        workflow_builder.add_edge("report", END)

        # --- Finalize the Graph ---
        
        # Compile the graph structure into a runnable LangGraph application instance.
        app = workflow_builder.compile()

        # Return the executable application/workflow.
        return app
