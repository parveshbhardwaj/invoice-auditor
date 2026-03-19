import cohere
from dotenv import load_dotenv
import os

# --- Initialization ---
load_dotenv()

try:
    co = cohere.Client(os.environ.get("COHERE_API_KEY"))
except Exception as e:
    print(f"Error initializing Cohere client for reranking: {e}")
    co = None

# --- Agent Function ---

async def rerank_documents(state: dict) -> dict:
    """
    Reranks the retrieved documents based on their relevance to the question.
    """
    print("Executing rerank agent.")
    
    if not co:
        print("Cohere client not initialized. Skipping reranking.")
        return state # Pass through the original documents

    question = state.get("question")
    documents = state.get("documents", [])
    
    if not documents:
        return state

    try:
        # Extract the page content for the reranker
        docs_content = [doc.page_content for doc in documents]
        
        # Call the Cohere Rerank API
        reranked_results = co.rerank(
            query=question,
            documents=docs_content,
            top_n=3, # Return the top 3 most relevant documents
            model="rerank-english-v3.0"
        )
        
        # Create a new list of documents in the reranked order
        reranked_docs = [documents[result.index] for result in reranked_results.results]
        
        print(f"Reranked {len(documents)} documents down to {len(reranked_docs)}.")
        return {**state, "documents": reranked_docs}

    except Exception as e:
        print(f"An error occurred during document reranking: {e}")
        return state # Return original state on error