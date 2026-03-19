from langchain_core.prompts import MessagesPlaceholder, ChatPromptTemplate
from langchain_cohere import ChatCohere
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage
from typing import List

# --- Initialization ---
load_dotenv()

try:
    llm = ChatCohere(model='command-a-03-2025')
except Exception as e:
    print(f"Error initializing Cohere client: {e}")
    llm = None

prompt_template = """
You are a specialized assistant for answering questions about invoice audit reports. Your answers must be grounded in the provided context.

**Instructions:**
1.  **Answer the Question:** Use *only* the information in the "Context" section to answer the "Question".
2.  **Be Concise:** Your answer must be three sentences maximum.
3.  **Do Not Hallucinate:** If the context does not contain the answer, you *must* state: "I cannot answer this question based on the available information." Do not add any other information.
4.  **Stay on Topic:** Do not answer any questions that are not directly related to the provided context about invoices.

Context:
{context}

"""

# prompt = PromptTemplate(
#     template=prompt_template,
#     input_variables=["chat_history", "question", "context"],
# )

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", prompt_template),
        MessagesPlaceholder(variable_name="chat_history"), # Handles history formatting automatically
        ("human", "{question}"),
    ]
)

# --- Agent Function ---

async def generate_answer(state: dict) -> dict:
    """
    Generates an answer to the user's question based on the retrieved context.
    """
    print("Executing generation agent.")
    
    if not llm:
        return {"generation": "Generation client not initialized."}

    question = state.get("question")
    documents = state.get("documents")
    # chat_history = state.get("chat_history", [])

    chat_history: List[BaseMessage] = state.get("chat_history", [])
    
    if not documents:
        return {"generation": "No relevant documents were found to answer the question."}

    # Format the context
    context = "\n\n---\n\n".join([doc.page_content for doc in documents])
    
    # Create the chain and invoke
    chain = prompt | llm
    try:
        response = await chain.ainvoke({
            "question": question,
            "context": context,
            "chat_history": chat_history
        })
        print("Successfully generated answer.")
        return {"generation": response.content}
    except Exception as e:
        print(f"An error occurred during answer generation: {e}")
        return {"generation": "Sorry, I ran into an error while generating the answer."}