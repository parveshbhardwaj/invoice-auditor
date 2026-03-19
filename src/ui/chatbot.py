import streamlit as st
import asyncio

import sys
import pathlib
# Get the absolute path of the current directory (project root, assuming app.py is outside src)
current_dir = pathlib.Path(__file__).parent.absolute()
print(f"Current directory: {current_dir}")
src_dir = current_dir / "src"

# Add the 'src' directory to sys.path
sys.path.append(str(src_dir))

from src.langgraph_workflows import RAGWorkflow

# Setup LangChain/Streamlit Integration

# Initialize the Workflow Manager (Singleton pattern for Streamlit session)
if 'workflow_manager' not in st.session_state:
    # This creates the RAGWorkflow instance that holds the compiled graph
    # and the dictionary `self.store` for session history
    st.session_state.workflow_manager = RAGWorkflow()

# Extract the runnable chain wrapped with RunnableWithMessageHistory
# This is the object we will `invoke`
rag_chain_with_history = st.session_state.workflow_manager.workflow

# A consistent session ID for the current user's chat session
username = st.session_state.get('username')
SESSION_ID = f"streamlit_user_session-{username}"

# Event Loop Management for Streamlit (Necessary for async calls) ---
def get_or_create_eventloop():
    """Gets the current event loop or creates a new one if it doesn't exist."""
    try:
        return asyncio.get_event_loop()
    except RuntimeError as ex:
        if "There is no current event loop in thread" in str(ex):
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return asyncio.get_event_loop()

loop = get_or_create_eventloop()

# Streamlit UI Function

st.header("Invoice Chatbot")
st.write("Ask a question about the processed invoices.")

# Initialize chat history using a simple key
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input
if prompt := st.chat_input("What is the status of invoice INV-APPROVE-001?"):
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Add user message to session state history *before* calling the model
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Get the assistant's response
    with st.spinner("Thinking..."):
        try:
            # 1. Define the input expected by the graph (just the question string)
            inputs = {"question": prompt}
            
            # 2. Define the config required by RunnableWithMessageHistory
            #    This manages finding/saving history for this specific session_id
            config = {"configurable": {"session_id": SESSION_ID}}
            
            # 3. Run the async chain invocation
            # The history management happens *automatically* inside this invoke call
            response_state = loop.run_until_complete(rag_chain_with_history.ainvoke(inputs, config=config))
            
            # The result dictionary contains the final state, we extract 'generation'
            response = response_state.get("generation", "Sorry, I couldn't find an answer.")

        except Exception as e:
            response = f"An error occurred: {e}"
            st.error(response)

    # Display assistant response in chat message container
    with st.chat_message("assistant"):
        st.markdown(response)
        
    # Add assistant response to chat history (used for UI re-render on next input)
    st.session_state.messages.append({"role": "assistant", "content": response})

