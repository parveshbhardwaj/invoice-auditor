from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from pathlib import Path


# --- Configuration ---
VECTOR_STORE_PATH = "./vector_store"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
# --- Initialization ---
try:
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
except Exception as e:
    print(f"Error initializing HuggingFace embeddings: {e}")
    embeddings = None

# --- Agent Function ---

async def retrieve_documents(state: dict) -> dict:
    """
    Dynamically loads the vector store and retrieves relevant documents.
    """
    print("Executing retrieval agent.")
    
    if not embeddings:
        return {"documents": [], "question": state["question"], "error": "Embeddings not initialized."}

    if not Path(VECTOR_STORE_PATH).exists():
        print("Vector store not found. Returning empty documents.")
        return {"documents": [], "question": state["question"]}

    question = state.get("question")
    if not question:
        return {"documents": [], "question": "", "error": "No question provided."}

    try:
        # Load the vector store on each call to get the latest version
        vector_store = FAISS.load_local(VECTOR_STORE_PATH, embeddings, allow_dangerous_deserialization=True)
        retriever = vector_store.as_retriever(search_kwargs={"k": 5})
        
        retrieved_docs = retriever.invoke(question)
        print(f"Retrieved {len(retrieved_docs)} documents from the latest vector store.")
        return {"documents": retrieved_docs, "question": question}
        
    except Exception as e:
        print(f"An error occurred during document retrieval: {e}")
        return {"documents": [], "question": question, "error": str(e)}