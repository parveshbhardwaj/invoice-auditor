from pathlib import Path
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_cohere import ChatCohere
from src.agents.states.invoice_state import InvoiceProcessingState, ExtractedInvoiceData, LineItem
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize the Cohere client
try:
    llm = ChatCohere(model='command-a-03-2025')
except Exception as e:
    print(f"Error initializing Cohere client: {e}")
    llm = None

# Set up a parser for the essential IDs
parser = PydanticOutputParser(pydantic_object=ExtractedInvoiceData)

prompt_template = """
From the following invoice text, extract the vendor_name, po_number, invoice_date, currency, total_amount, and all line_items.
{format_instructions}

Invoice Text:
---
{invoice_text}
---
"""
prompt = PromptTemplate(
    template=prompt_template,
    input_variables=["invoice_text"],
    partial_variables={"format_instructions": parser.get_format_instructions()},
)

def extract_structured_data(state: InvoiceProcessingState) -> dict:
    """
    Uses an LLM to extract structured data (vendor_name, po_number, currency, total_amount)
    from the invoice text.
    """
    print("Executing essential ID extraction agent.")
    
    if not llm:
        return {"status": "Extraction Failed: Cohere client not initialized"}
    if not state.extracted_text:
        return {"status": "Extraction Failed: No Text"}

    chain = prompt | llm | parser
    try:
        extracted_data = chain.invoke({"invoice_text": state.extracted_text})
        
        print(f"Successfully extracted structured data from LLM. {extracted_data}")
        return {"extracted_data": extracted_data}

    except Exception as e:
        import traceback
        print(f"An error occurred during structured data extraction:")
        traceback.print_exc()
        return {"status": "Extraction Failed: ID Parsing Error"}