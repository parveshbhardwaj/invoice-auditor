import json
from pathlib import Path
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.agents.states.invoice_state import InvoiceProcessingState

# Configuration
VECTOR_STORE_PATH = "./vector_store"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Initialization
try:
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
except Exception as e:
    print(f"Error initializing indexing components: {e}")
    embeddings = None
    text_splitter = None

# Agent Function

def format_document_for_indexing(state: InvoiceProcessingState) -> str:
    """Converts the report and original text into a single document for indexing."""
    report_json = state.report_json or {}
    
    text = f"Invoice Audit Report for File: {state.invoice_name}\n"
    text += f"Final Recommendation: {report_json.get('recommendation', 'N/A')}\n\n"
    
    details = report_json.get('details', {})
    if details:
        text += "--- Audit Details ---\n"
        text += f"Summary: {details.get('validation_report', {}).get('discrepancy_summary', 'No summary provided.')}\n"
            
    if state.extracted_text:
        text += "\n\n--- Full Invoice Text ---\n"
        text += state.extracted_text
            
    return text

def index_document(state: InvoiceProcessingState) -> dict:
    """
    Takes the final state, formats the document, and upserts it into the FAISS vector store
    using the invoice_name as the unique ID.
    """
    print("Executing indexing agent with upsert logic.")
    
    if not embeddings or not text_splitter:
        return {"status": "Indexing Failed: Components not initialized"}
        
    invoice_name = state.invoice_name
    if not invoice_name:
        return {"status": "Indexing Failed: Missing invoice_name for unique ID."}
    user_id = state.user_id
    if not user_id:
        return {"status": "Indexing Failed: Missing user_id for unique ID."}    

    # Format the document
    document_text = format_document_for_indexing(state)
    
    # Split the document into chunks with metadata
    chunks = text_splitter.split_text(document_text)
    metadata = [{"invoice_name": invoice_name, "user_id" :user_id} for _ in chunks]
    
    # Upsert the document
    try:
        vector_store_path = Path(VECTOR_STORE_PATH)
        index_file = vector_store_path / "index.faiss"

        if index_file.exists():
            vector_store = FAISS.load_local(str(vector_store_path), embeddings, allow_dangerous_deserialization=True)
            
            # Find existing document chunks to delete
            if vector_store.index_to_docstore_id:
                ids_to_delete = [
                    doc_id for doc_id, doc in vector_store.docstore._dict.items()
                    if doc.metadata.get("invoice_name") == invoice_name and doc.metadata.get("user_id") == user_id
                ]
                if ids_to_delete:
                    vector_store.delete(ids_to_delete)
                    print(f"Deleted {len(ids_to_delete)} old chunks for file: {invoice_name}")

            # Add new chunks
            vector_store.add_texts(texts=chunks, metadatas=metadata)
            print(f"Upserted {len(chunks)} new chunks for file: {invoice_name}")
        else:
            # Ensure the directory exists before creating the store
            vector_store_path.mkdir(exist_ok=True)
            vector_store = FAISS.from_texts(texts=chunks, embedding=embeddings, metadatas=metadata)
            print(f"Created new vector store with {len(chunks)} chunks for file: {invoice_name}")
            
        vector_store.save_local(VECTOR_STORE_PATH)
        print(f"Vector store saved to: {VECTOR_STORE_PATH}")
        
    except Exception as e:
        print(f"An error occurred during indexing: {e}")
        return {"status": f"Indexing Failed: {e}"}

    return {}