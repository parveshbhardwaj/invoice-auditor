from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_cohere import ChatCohere
from dotenv import load_dotenv
from typing import List
from langchain_core.messages import BaseMessage

# --- Initialization ---
load_dotenv()

try:
    llm = ChatCohere(model='command-a-03-2025')
except Exception as e:
    print(f"Error initializing Cohere client: {e}")
    llm = None

prompt_template = """
You are a helpful and friendly assistant for an invoice auditing application.
- If the user asks who you are, identify yourself as the "Invoice Auditor Assistant".
- Keep your answers friendly, concise, and to the point (1-2 sentences).
- Do not offer to perform tasks you cannot do, such as processing invoices or accessing external information.

Chat History:
{chat_history}

Question: {question}

Answer:
"""

# prompt = PromptTemplate(
#     template=prompt_template,
#     input_variables=["chat_history", "question"],
# )

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", prompt_template),
        MessagesPlaceholder(variable_name="chat_history"), # Handles history formatting automatically
        ("human", "{question}"),
    ]
)

# --- Agent Function ---

async def generate_casual_answer(state: dict) -> dict:
    """
    Generates a casual answer to a non-invoice-related question.
    """
    print("Executing casual generation agent.")
    
    if not llm:
        return {"generation": "Generation client not initialized."}

    question = state.get("question")
    # chat_history = state.get("chat_history", [])

    chat_history: List[BaseMessage] = state.get("chat_history", [])
    
    # Create the chain and invoke
    chain = prompt | llm
    try:
        response = await chain.ainvoke({
            "question": question, 
            "chat_history": chat_history
        })
        print("Successfully generated casual answer.")
        return {"generation": response.content}
    except Exception as e:
        print(f"An error occurred during casual answer generation: {e}")
        return {"generation": "Sorry, I ran into an error."}