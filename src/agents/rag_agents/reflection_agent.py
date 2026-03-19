from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_cohere import ChatCohere
from dotenv import load_dotenv

# --- Initialization ---
load_dotenv()

try:
    llm = ChatCohere(model='command-a-03-2025', temperature=0)
except Exception as e:
    print(f"Error initializing Cohere client for reflection: {e}")
    llm = None

# --- RAG Triad Evaluation Prompts ---

relevance_prompt = PromptTemplate(
    template="""
    You are an expert evaluator. Your task is to assess whether the retrieved documents are relevant to the user's question.
    Provide a binary score: 'yes' if relevant, 'no' if not.

    Question: {question}
    Retrieved Documents:
    ---
    {context}
    ---
    Score:
    """,
    input_variables=["question", "context"],
)

groundedness_prompt = PromptTemplate(
    template="""
    You are an expert evaluator. Your task is to assess whether the generated answer is grounded in the provided context.
    The answer must not contain information that is not present in the context.
    Provide a binary score: 'yes' if grounded, 'no' if not.

    Generated Answer: {generation}
    Context:
    ---
    {context}
    ---
    Score:
    """,
    input_variables=["generation", "context"],
)

# --- Agent Function ---

async def reflect_on_answer(state: dict) -> dict:
    """
    Evaluates the generated answer for relevance and groundedness.
    """
    print("Executing reflection agent.")
    
    if not llm:
        print("Reflection client not initialized. Approving answer by default.")
        return {**state, "reflection_outcome": "Approve"}

    question = state.get("question")
    documents = state.get("documents", [])
    generation = state.get("generation", "")
    
    if not documents or not generation:
        return {**state, "reflection_outcome": "Retry"} # Cannot evaluate without context or generation

    context = "\n\n---\n\n".join([doc.page_content for doc in documents])
    
    try:
        # 1. Check Relevance
        relevance_chain = relevance_prompt | llm | StrOutputParser()
        relevance_score = await relevance_chain.invoke({"question": question, "context": context})
        
        if 'no' in relevance_score.lower():
            print("Reflection failed: Retrieved documents are not relevant.")
            return {**state, "reflection_outcome": "Retry"}

        # 2. Check Groundedness
        groundedness_chain = groundedness_prompt | llm | StrOutputParser()
        groundedness_score = await groundedness_chain.ainvoke({"generation": generation, "context": context})

        if 'no' in groundedness_score.lower():
            print("Reflection failed: Answer is not grounded in the context.")
            return {**state, "reflection_outcome": "Retry"}
            
        print("Reflection successful: Answer is relevant and grounded.")
        return {**state, "reflection_outcome": "Approve"}

    except Exception as e:
        print(f"An error occurred during reflection: {e}")
        return {**state, "reflection_outcome": "Approve"} # Default to approve on error